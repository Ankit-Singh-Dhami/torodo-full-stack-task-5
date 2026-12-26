import sys, unittest, threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from app import Booking, phone_key

T="2026-12-01T10:00:00+05:30"
def ev(action,phone,batch="KB1",at=T,**kw):
    return {"at":at,"action":action,"batch":batch,"phone":phone,**kw}

class BookingRulesTests(unittest.TestCase):
    def test_phone_normalization(self):
        self.assertEqual(phone_key("+91 98765 43210"),"9876543210")
        self.assertEqual(phone_key("098765-43210"),"9876543210")
    def test_duplicate_and_time_clash(self):
        x=Booking(); self.assertEqual(x.event(ev("join","9876543210")),"member")
        self.assertEqual(x.event(ev("join","+91 98765 43210")),"already_in")
        # KB1 and KB4 overlap on Mon/Wed and 17:30 is inside KB1? KB1 ends 07:30, so use KB2/KB4.
        y=Booking(); y.event(ev("join","9999999999","KB2"))
        self.assertEqual(y.event(ev("join","9999999999","KB4")),"time_clash")
    def test_waiting_and_leave_promotes_offer(self):
        x=Booking()
        for i in range(13): x.event(ev("join",f"90000000{i:02d}"))
        self.assertEqual(x.event(ev("leave","9000000000")),"left")
        self.assertIn("9000000012",x.offers["KB1"])
    def test_offer_exact_expiry(self):
        x=Booking()
        for i in range(13): x.event(ev("join",f"91000000{i:02d}"))
        x.event(ev("leave","9100000000"))
        expiry="2026-12-02T10:00:00+05:30"
        self.assertEqual(x.event(ev("accept","9100000012",at=expiry)),"no_offer")
    def test_duplicate_payment_and_rejoin_cycle(self):
        x=Booking(); x.event(ev("join","9200000000"))
        self.assertEqual(x.event(ev("pay","9200000000",month="2026-12")),"paid")
        self.assertEqual(x.event(ev("pay","9200000000",month="2026-12")),"already_paid")
        x.event(ev("leave","9200000000"))
        x.event(ev("join","9200000000",at="2026-12-01T11:00:00+05:30"))
        self.assertEqual(x.event(ev("pay","9200000000",at="2026-12-01T11:01:00+05:30",month="2026-12")),"paid")
    def test_thirty_simultaneous_joins_never_overbook(self):
        x=Booking()
        # Fill 11 of 12 places; 30 calls contend for the last one.
        for i in range(11): x.event(ev("join",f"93000000{i:02d}"))
        results=[]; lock=threading.Lock()
        def worker(i):
            r=x.event(ev("join",f"94000000{i:02d}"))
            with lock: results.append(r)
        threads=[threading.Thread(target=worker,args=(i,)) for i in range(30)]
        for t in threads:t.start()
        for t in threads:t.join()
        self.assertEqual(sum(r=="member" for r in results),1)
        self.assertEqual(x.member_count("KB1"),12)
        self.assertEqual(len(x.waiting["KB1"]),29)

if __name__=="__main__": unittest.main()
