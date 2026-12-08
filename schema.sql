CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE NOT NULL,role TEXT NOT NULL CHECK(role IN ('organizer','staff')),salt TEXT NOT NULL,hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tokens(token TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),expires TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,name TEXT NOT NULL,description TEXT NOT NULL,start_date TEXT NOT NULL,end_date TEXT NOT NULL,venue TEXT NOT NULL,archived INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,event_id INTEGER NOT NULL REFERENCES events(id),title TEXT NOT NULL,start_time TEXT NOT NULL,duration INTEGER NOT NULL CHECK(duration>0),location TEXT NOT NULL,capacity INTEGER NOT NULL CHECK(capacity>0),full INTEGER NOT NULL DEFAULT 0,dismissed INTEGER NOT NULL DEFAULT 0,deleted_at TEXT);
CREATE TABLE IF NOT EXISTS assignments(user_id INTEGER REFERENCES users(id),session_id INTEGER REFERENCES sessions(id) ON DELETE CASCADE,PRIMARY KEY(user_id,session_id));
CREATE TABLE IF NOT EXISTS registrations(id INTEGER PRIMARY KEY,session_id INTEGER NOT NULL REFERENCES sessions(id),name TEXT NOT NULL,email TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('Reserved','Confirmed','Checked In','Cancelled','Expired')),reserved_at TEXT NOT NULL,expires_at TEXT NOT NULL,UNIQUE(session_id,email));
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,registration_id INTEGER NOT NULL REFERENCES registrations(id),old_status TEXT,new_status TEXT,actor_id INTEGER REFERENCES users(id),note TEXT NOT NULL,at TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS history_no_update BEFORE UPDATE ON history BEGIN SELECT RAISE(ABORT,'Immutable history'); END;
CREATE TRIGGER IF NOT EXISTS history_no_delete BEFORE DELETE ON history BEGIN SELECT RAISE(ABORT,'Immutable history'); END;
CREATE INDEX IF NOT EXISTS reg_status ON registrations(session_id,status,expires_at);

CREATE TABLE IF NOT EXISTS waitlist (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    joined_at TEXT NOT NULL,
    joined_by INTEGER NOT NULL REFERENCES users(id),
    offered_at TEXT,
    registration_id INTEGER UNIQUE REFERENCES registrations(id),
    UNIQUE(session_id,email)
);
CREATE INDEX IF NOT EXISTS waitlist_pending ON waitlist(session_id,id) WHERE registration_id IS NULL;

CREATE TABLE IF NOT EXISTS checkin_passes (
    registration_id INTEGER PRIMARY KEY REFERENCES registrations(id),
    digest TEXT NOT NULL UNIQUE
);
