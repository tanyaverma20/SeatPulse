import os, sqlite3, csv, io, secrets, hashlib, hmac, json
from datetime import datetime, timedelta, timezone
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from contextlib import contextmanager
from pathlib import Path
DB=os.getenv('DB_PATH','seatpulse.db'); HOLD=int(os.getenv('HOLD_MINUTES','30'))
ACTIVE=('Reserved','Confirmed','Checked In')
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def password(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),s.encode(),200000).hex()
@contextmanager
def db():
 c=sqlite3.connect(DB,timeout=20); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); c.execute('BEGIN IMMEDIATE')
 try: yield c; c.commit()
 except: c.rollback(); raise
 finally: c.close()
def rows(c,q,p=()): return [dict(r) for r in c.execute(q,p)]
def one(c,q,p=()): return c.execute(q,p).fetchone()
def init():
 with db() as c:
  c.executescript(Path(__file__).with_name('schema.sql').read_text())
  for role,email,key in [('organizer','organizer@seatpulse.demo','ORGANIZER_PASSWORD'),('staff','staff@seatpulse.demo','STAFF_PASSWORD')]:
   p=os.getenv(key,'DemoSeat!2026') if os.getenv('DEMO_MODE')=='1' else os.getenv(key)
   if not p: raise RuntimeError('Set role passwords or DEMO_MODE=1')
   s=secrets.token_hex(16); c.execute('INSERT OR IGNORE INTO users(email,role,salt,hash) VALUES(?,?,?,?)',(email,role,s,password(p,s)))
  if os.getenv('DEMO_MODE')=='1' and not one(c,'SELECT id FROM events'):
   day=now()[:10]; e=c.execute('INSERT INTO events(name,description,start_date,end_date,venue) VALUES(?,?,?,?,?)',('Nexus Business Summit','Technology and operations conference',day,day,'Convention Centre')).lastrowid
   for title,cap,loc in [('Future of FinTech',3,'Hall A'),('AI in Enterprise',20,'Hall B'),('Product Innovation Lab',15,'Studio C')]:
    sid=c.execute('INSERT INTO sessions(event_id,title,start_time,duration,location,capacity) VALUES(?,?,?,?,?,?)',(e,title,day+'T10:00',60,loc,cap)).lastrowid
    c.execute('INSERT INTO assignments VALUES(2,?)',(sid,))
    for i in range(3):
     rid=reserve(c,sid,f'Demo Attendee {i+1}',f'demo{i+1}@example.com',1)
     if i==0: transition(c,rid,'Confirmed',1); transition(c,rid,'Checked In',1)
class Error(Exception): pass
def require(ok,msg):
 if not ok: raise Error(msg)
def audit(c,rid,old,new,actor,note=''):
 c.execute('INSERT INTO history(registration_id,old_status,new_status,actor_id,note,at) VALUES(?,?,?,?,?,?)',(rid,old,new,actor,note,now()))
def occupancy(c,sid): return one(c,"SELECT count(*) n FROM registrations WHERE session_id=? AND status IN ('Reserved','Confirmed','Checked In')",(sid,))['n']
def sync(c,sid):
 s=one(c,'SELECT capacity,full FROM sessions WHERE id=?',(sid,)); full=occupancy(c,sid)>=s['capacity']; c.execute('UPDATE sessions SET full=?,dismissed=CASE WHEN full<>? THEN 0 ELSE dismissed END WHERE id=?',(full,full,sid))
def expire(c):
 for r in rows(c,"SELECT id,session_id FROM registrations WHERE status='Reserved' AND expires_at<=?",(now(),)):
  c.execute("UPDATE registrations SET status='Expired' WHERE id=?",(r['id'],)); audit(c,r['id'],'Reserved','Expired',None); sync(c,r['session_id'])
def reserve(c,sid,name,email,actor):
 name=name.strip(); email=email.strip().lower(); require(name and '@' in email and '.' in email.split('@')[-1] and ' ' not in email,'Invalid name or email'); require(not one(c,'SELECT id FROM registrations WHERE session_id=? AND email=?',(sid,email)),'Duplicate email'); s=one(c,'SELECT capacity FROM sessions WHERE id=?',(sid,)); require(s and occupancy(c,sid)<s['capacity'],'Session is at capacity'); t=now(); expiry=(datetime.now(timezone.utc)+timedelta(minutes=HOLD)).isoformat(timespec='seconds'); rid=c.execute("INSERT INTO registrations(session_id,name,email,status,reserved_at,expires_at) VALUES(?,?,?,'Reserved',?,?)",(sid,name,email,t,expiry)).lastrowid; audit(c,rid,None,'Reserved',actor); sync(c,sid); return rid
def transition(c,rid,target,actor):
 r=one(c,'SELECT * FROM registrations WHERE id=?',(rid,)); require(r,'Registration not found'); old=r['status']; require(target in {'Reserved':['Confirmed','Cancelled'],'Confirmed':['Checked In','Cancelled']}.get(old,[]),f'Cannot move {old} to {target}'); c.execute('UPDATE registrations SET status=? WHERE id=?',(target,rid)); audit(c,rid,old,target,actor); sync(c,r['session_id'])
def allowed(c,u,sid): require(one(c,'SELECT id FROM sessions WHERE id=?',(sid,)) and (u['role']=='organizer' or one(c,'SELECT 1 FROM assignments WHERE user_id=? AND session_id=?',(u['id'],sid))),'Session unavailable or access denied')
def scope(u): return ('1=1',[]) if u['role']=='organizer' else ('s.id IN (SELECT session_id FROM assignments WHERE user_id=?)',[u['id']])
