PRAGMA foreign_keys=ON;
CREATE TABLE batches(id TEXT PRIMARY KEY,name TEXT NOT NULL,places INTEGER NOT NULL CHECK(places>0),days TEXT NOT NULL,starts TEXT NOT NULL,ends TEXT NOT NULL,monthly_fee_inr INTEGER NOT NULL);
CREATE TABLE people(phone TEXT PRIMARY KEY CHECK(length(phone)=10));
CREATE TABLE entries(id INTEGER PRIMARY KEY,batch_id TEXT NOT NULL REFERENCES batches(id),phone TEXT NOT NULL REFERENCES people(phone),status TEXT NOT NULL CHECK(status IN ('member','waiting','offer','left')),joined_at TEXT NOT NULL,UNIQUE(batch_id,phone));
CREATE TABLE payments(batch_id TEXT NOT NULL REFERENCES batches(id),phone TEXT NOT NULL REFERENCES people(phone),month TEXT NOT NULL,paid_at TEXT NOT NULL,PRIMARY KEY(batch_id,phone,month));
CREATE TABLE history(id INTEGER PRIMARY KEY,at TEXT NOT NULL,batch_id TEXT NOT NULL,phone TEXT NOT NULL,action TEXT NOT NULL,message TEXT NOT NULL);
CREATE INDEX entries_status_idx ON entries(batch_id,status);
