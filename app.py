#!/usr/bin/env python3
"""Khelbaadi batch booking demo/API. Python standard library only."""
import json, os, re, sqlite3, threading
from datetime import datetime, timedelta
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

BASE = Path(__file__).resolve().parent
BATCHES = json.loads((BASE / "batches.json").read_text())
BATCH = {b["id"]: b for b in BATCHES}
DAY = {"Mon":0,"Tue":1,"Wed":2,"Thu":3,"Fri":4,"Sat":5,"Sun":6}
LOCK = threading.RLock()

def dt(s): return datetime.fromisoformat(s)
def iso(d): return d.isoformat(timespec="seconds")
def phone_key(p):
    digits = re.sub(r"\D", "", str(p))
    return digits[-10:] if len(digits) >= 10 else digits
def overlaps(a,b):
    x,y=BATCH[a],BATCH[b]
    return bool(set(x["days"]) & set(y["days"])) and x["starts"] < y["ends"] and y["starts"] < x["ends"]

class Booking:
    def __init__(self):
        self.entries = {}       # (batch, phone) -> state
        self.waiting = {b["id"]: [] for b in BATCHES}
        self.offers = {b["id"]: {} for b in BATCHES}
        self.paid = set()
        self.history = []
        self.now = None
        self.fee_checks_done = set()
    def log(self, at, action, batch, phone, message, result=None):
        self.history.append({"at":iso(at),"action":action,"batch":batch,"phone":phone,
                             "message":message,"result":result})
    def active_batches(self, phone):
        return [b for (bid,p),e in self.entries.items() if p==phone and e["status"] in ("member","waiting","offer") for b in [bid]]
    def member_count(self,b): return sum(1 for (bid,_),e in self.entries.items() if bid==b and e["status"]=="member")
    def offer_count(self,b): return len(self.offers[b])
    def fill(self,b,at):
        while self.member_count(b)+self.offer_count(b) < BATCH[b]["places"] and self.waiting[b]:
            p=self.waiting[b].pop(0)
            entry=self.entries.get((b,p))
            if not entry or entry["status"]!="waiting": continue
            expiry=at+timedelta(hours=24)
            entry.update(status="offer", offer_at=at, expires=expiry)
            self.offers[b][p]=expiry
            self.log(at,"offer",b,p,"A place was offered. It is held for 24 hours.")
    def due(self, target):
        if self.now is None:
            self.now=target
            self._run_due_at(target)
            return
        while True:
            candidates=[]
            # fee check at midnight on day 8 for every month crossed
            cursor=(self.now.replace(day=1,hour=0,minute=0,second=0,microsecond=0))
            while cursor <= target:
                try: fee=cursor.replace(day=8)
                except ValueError: fee=None
                if fee and self.now < fee <= target and fee not in self.fee_checks_done: candidates.append(fee)
                # next month
                cursor=(cursor.replace(day=28)+timedelta(days=4)).replace(day=1)
            for offers in self.offers.values():
                candidates += [exp for exp in offers.values() if self.now < exp <= target]
            if not candidates: break
            nxt=min(candidates)
            self.now=nxt
            self._run_due_at(nxt)
        self.now=target
        self._run_due_at(target)
    def _run_due_at(self, at):
        # Rule 9: fees first, then expiries, then fill in batches.json order.
        if at.day==8 and at.hour==0 and at.minute==0 and at.second==0:
            month=at.strftime("%Y-%m")
            if month not in self.fee_checks_done:
                self.fee_checks_done.add(month)
                month_start=at.replace(day=1)
                for b in BATCHES:
                    bid=b["id"]
                    for (bb,p),e in list(self.entries.items()):
                        if bb==bid and e["status"]=="member" and e["joined"] < month_start and (bid,p,month) not in self.paid:
                            e["status"]="left"
                            self.log(at,"fee_release",bid,p,f"Removed for unpaid {month} fee.")
        for b in BATCHES:
            bid=b["id"]
            for p,exp in list(self.offers[bid].items()):
                if exp <= at:
                    del self.offers[bid][p]
                    e=self.entries[(bid,p)]
                    e["status"]="left"
                    self.log(at,"offer_expired",bid,p,"The 24-hour offer expired.")
        for b in BATCHES: self.fill(b["id"],at)
    def event(self, ev):
        at=dt(ev["at"])
        if self.now and at < self.now: raise ValueError("Requests must be in chronological order.")
        self.due(at)
        action,b,p=ev["action"],ev["batch"],phone_key(ev["phone"])
        if b not in BATCH: raise ValueError("Unknown batch: "+b)
        if not p: raise ValueError("Invalid phone number")
        key=(b,p); e=self.entries.get(key); result=""
        if action=="join":
            if e and e["status"] in ("member","waiting","offer"): result="already_in"
            elif any(overlaps(b,other) for other in self.active_batches(p)): result="time_clash"
            elif self.member_count(b)+self.offer_count(b)<BATCH[b]["places"] and not self.waiting[b]:
                self.entries[key]={"status":"member","joined":at}
                self.paid={x for x in self.paid if x[0]!=b or x[1]!=p}
                result="member"; self.log(at,"join",b,p,"Joined as a member.",result)
            else:
                self.entries[key]={"status":"waiting","joined":at}
                self.waiting[b].append(p)
                result=f"waiting_{len(self.waiting[b])}"
                self.log(at,"join",b,p,f"Joined the waiting list at position {len(self.waiting[b])}.",result)
        elif action=="leave":
            if not e or e["status"] not in ("member","waiting","offer"): result="not_in"
            else:
                was_member=e["status"]=="member"
                if e["status"]=="waiting": self.waiting[b].remove(p)
                if e["status"]=="offer": self.offers[b].pop(p,None)
                e["status"]="left"; result="left"
                self.log(at,"leave",b,p,"Left the batch.",result)
                if was_member: self.fill(b,at)
                # update returned positions for remaining queue via state; no history event required
        elif action=="accept":
            if not e or e["status"]!="offer" or p not in self.offers[b] or at>=self.offers[b][p]: result="no_offer"
            else:
                self.offers[b].pop(p); e["status"]="member"; e["joined"]=at
                self.paid={x for x in self.paid if x[0]!=b or x[1]!=p}
                result="member"; self.log(at,"accept",b,p,"Accepted the offered place.",result)
        elif action=="pay":
            month=ev.get("month")
            if not e or e["status"]!="member": result="not_member"
            elif (b,p,month) in self.paid: result="already_paid"
            else:
                self.paid.add((b,p,month)); result="paid"
                self.log(at,"pay",b,p,f"Paid the {month} fee.",result)
        else: raise ValueError("Unknown action: "+action)
        return result
    def snapshot(self,b,at=None):
        members=sorted([p for (bb,p),e in self.entries.items() if bb==b and e["status"]=="member"])
        waiting=[p for p in self.waiting[b] if self.entries.get((b,p),{}).get("status")=="waiting"]
        offers={p:iso(exp) for p,exp in self.offers[b].items()}
        return {"batch":BATCH[b],"members":members,"waiting":[{"phone":p,"position":i+1} for i,p in enumerate(waiting)],"offers":offers,
                "free_places":BATCH[b]["places"]-len(members)-len(offers)}
    def final_state(self,at):
        result={"at":at,"batches":{}}
        for b in BATCHES:
            bid=b["id"]
            result["batches"][bid]={"members":sorted(p for (bb,p),e in self.entries.items() if bb==bid and e["status"]=="member"),
                "waiting":[p for p in self.waiting[bid] if self.entries.get((bid,p),{}).get("status")=="waiting"],
                "offers":{p:iso(x) for p,x in self.offers[bid].items()}}
        return result
    def person_history(self,phone):
        p=phone_key(phone)
        return [dict(h,phone="••••••"+p[-4:]) for h in self.history if h["phone"]==p]

def replay(input_file, output_file, state_file):
    engine=Booking(); lines=Path(input_file).read_text().splitlines()
    with open(output_file,"w") as f:
        for line in lines:
            ev=json.loads(line); result=engine.event(ev)
            f.write(json.dumps({"at":ev["at"],"action":ev["action"],"batch":ev["batch"],"phone":phone_key(ev["phone"]),"result":result},separators=(",",":"))+"\n")
    end=engine.final_state(iso(engine.now))
    Path(state_file).write_text(json.dumps(end,indent=2)+"\n")
    return engine,end

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY, name TEXT NOT NULL, places INTEGER NOT NULL CHECK(places>0), days TEXT NOT NULL, starts TEXT NOT NULL, ends TEXT NOT NULL, monthly_fee_inr INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS people(phone TEXT PRIMARY KEY CHECK(length(phone)=10));
CREATE TABLE IF NOT EXISTS entries(id INTEGER PRIMARY KEY, batch_id TEXT NOT NULL REFERENCES batches(id), phone TEXT NOT NULL REFERENCES people(phone), status TEXT NOT NULL CHECK(status IN ('member','waiting','offer','left')), joined_at TEXT NOT NULL, UNIQUE(batch_id,phone));
CREATE TABLE IF NOT EXISTS payments(batch_id TEXT NOT NULL REFERENCES batches(id), phone TEXT NOT NULL REFERENCES people(phone), month TEXT NOT NULL, paid_at TEXT NOT NULL, PRIMARY KEY(batch_id,phone,month));
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, at TEXT NOT NULL, batch_id TEXT NOT NULL, phone TEXT NOT NULL, action TEXT NOT NULL, message TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS entries_status_idx ON entries(batch_id,status);
"""

def init_db(path="booking.sqlite3"):
    con=sqlite3.connect(path)
    con.executescript(SCHEMA)
    for b in BATCHES:
        con.execute("INSERT OR IGNORE INTO batches VALUES(?,?,?,?,?,?,?)",(b["id"],b["name"],b["places"],json.dumps(b["days"]),b["starts"],b["ends"],b["monthly_fee_inr"]))
    con.commit(); con.close()

class Handler(BaseHTTPRequestHandler):
    engine=Booking()
    def send_json(self,obj,status=200):
        data=json.dumps(obj).encode()
        self.send_response(status); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        u=urlparse(self.path)
        if u.path.startswith("/api/batches/"):
            bid=u.path.rsplit("/",1)[-1]
            if bid not in BATCH: return self.send_json({"error":"Unknown batch"},404)
            with LOCK:
                at=parse_qs(u.query).get("at",[None])[0]
                if at: self.engine.due(dt(at))
                return self.send_json(self.engine.snapshot(bid))
        if u.path.startswith("/api/people/") and u.path.endswith("/history"):
            phone=u.path.split("/")[3]
            return self.send_json({"history":self.engine.person_history(phone)})
        if u.path in ("/","/parent"): return self.serve("parent.html")
        if u.path=="/desk": return self.serve("desk.html")
        if u.path=="/app.js": return self.serve("app.js","text/javascript")
        if u.path=="/style.css": return self.serve("style.css","text/css")
        return self.send_json({"error":"Not found"},404)
    def serve(self,name,ctype="text/html"):
        data=(BASE/"web"/name).read_bytes()
        self.send_response(200); self.send_header("Content-Type",ctype+"; charset=utf-8"); self.send_header("Content-Length",str(len(data))); self.end_headers(); self.wfile.write(data)
    def do_POST(self):
        if self.path!="/api/events": return self.send_json({"error":"Not found"},404)
        try:
            ev=json.loads(self.rfile.read(int(self.headers.get("Content-Length","0"))))
            with LOCK: result=self.engine.event(ev)
            self.send_json({"result":result})
        except Exception as ex: self.send_json({"error":str(ex)},400)
    def log_message(self,*args): pass

if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(); ap.add_argument("--host",default="127.0.0.1"); ap.add_argument("--port",type=int,default=8000); ap.add_argument("--db",action="store_true")
    args=ap.parse_args()
    if args.db: init_db()
    print(f"Booking app running at http://{args.host}:{args.port}")
    ThreadingHTTPServer((args.host,args.port),Handler).serve_forever()
