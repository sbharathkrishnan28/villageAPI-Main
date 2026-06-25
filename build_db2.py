#!/usr/bin/env python3
"""Build villages.db from all_villages.csv"""
import sqlite3, pandas as pd, hashlib, secrets, sys, os

print("Loading CSV...", flush=True)
df = pd.read_csv('all_villages.csv')
print(f"  Loaded {len(df)} rows", flush=True)

# Normalize
for col in ['state_name','district_name','subdistrict_name','area_name']:
    df[col] = df[col].fillna('Unknown').astype(str).str.strip()
for col in ['state_code','district_code','subdistrict_code','village_code']:
    df[col] = df[col].fillna(0).astype(float).astype(int).astype(str).str.strip()

# Remove existing DB
if os.path.exists('villages.db'):
    os.remove('villages.db')

conn = sqlite3.connect('villages.db')
conn.execute('PRAGMA journal_mode=OFF')
conn.execute('PRAGMA synchronous=OFF')
conn.execute('PRAGMA cache_size=50000')
conn.execute('PRAGMA temp_store=MEMORY')
c = conn.cursor()

print("Creating schema...", flush=True)
c.executescript('''
CREATE TABLE states (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE, name TEXT, name_lower TEXT
);
CREATE TABLE districts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT, name TEXT, name_lower TEXT, state_id INTEGER,
    UNIQUE(code, state_id)
);
CREATE TABLE subdistricts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT, name TEXT, name_lower TEXT,
    district_id INTEGER, state_id INTEGER,
    UNIQUE(code, district_id)
);
CREATE TABLE villages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT, name TEXT, name_lower TEXT,
    formatted_address TEXT,
    subdistrict_id INTEGER, district_id INTEGER, state_id INTEGER
);
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name TEXT, company TEXT,
    role TEXT DEFAULT 'client',
    plan TEXT DEFAULT 'free',
    api_key TEXT UNIQUE,
    api_secret TEXT,
    is_active INTEGER DEFAULT 1,
    created_at TEXT DEFAULT (datetime('now')),
    requests_today INTEGER DEFAULT 0,
    requests_total INTEGER DEFAULT 0,
    last_request_date TEXT
);
CREATE TABLE api_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, endpoint TEXT,
    status_code INTEGER, response_ms INTEGER,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER, rating INTEGER,
    message TEXT, endpoint TEXT,
    created_at TEXT DEFAULT (datetime('now'))
);
''')

# --- States ---
print("Inserting states...", flush=True)
states_df = df[['state_code','state_name']].drop_duplicates()
state_map = {}
for _, row in states_df.iterrows():
    c.execute('INSERT OR IGNORE INTO states (code,name,name_lower) VALUES (?,?,?)',
              (row['state_code'], row['state_name'], row['state_name'].lower()))
conn.commit()
for row in c.execute('SELECT id,code FROM states').fetchall():
    state_map[row[1]] = row[0]
print(f"  {len(state_map)} states", flush=True)

# --- Districts ---
print("Inserting districts...", flush=True)
dist_df = df[['district_code','district_name','state_code']].drop_duplicates()
dist_rows = []
for _, row in dist_df.iterrows():
    sid = state_map.get(row['state_code'])
    dist_rows.append((row['district_code'], row['district_name'], row['district_name'].lower(), sid))
c.executemany('INSERT OR IGNORE INTO districts (code,name,name_lower,state_id) VALUES (?,?,?,?)', dist_rows)
conn.commit()
district_map = {}
for row in c.execute('SELECT id,code,state_id FROM districts').fetchall():
    district_map[(row[1], row[2])] = row[0]
print(f"  {len(district_map)} districts", flush=True)

# --- Subdistricts ---
print("Inserting subdistricts...", flush=True)
sub_df = df[['subdistrict_code','subdistrict_name','district_code','state_code']].drop_duplicates()
sub_rows = []
for _, row in sub_df.iterrows():
    sid = state_map.get(row['state_code'])
    did = district_map.get((row['district_code'], sid))
    sub_rows.append((row['subdistrict_code'], row['subdistrict_name'], row['subdistrict_name'].lower(), did, sid))
c.executemany('INSERT OR IGNORE INTO subdistricts (code,name,name_lower,district_id,state_id) VALUES (?,?,?,?,?)', sub_rows)
conn.commit()
sub_map = {}
for row in c.execute('SELECT id,code,district_id FROM subdistricts').fetchall():
    sub_map[(row[1], row[2])] = row[0]
print(f"  {len(sub_map)} subdistricts", flush=True)

# --- Villages in chunks ---
print("Inserting villages...", flush=True)
CHUNK = 10000
village_rows = []
skipped = 0
for idx, row in enumerate(df.itertuples(), 1):
    sid = state_map.get(row.state_code)
    did = district_map.get((row.district_code, sid))
    subid = sub_map.get((row.subdistrict_code, did))
    name = row.area_name
    addr = f"{name}, {row.subdistrict_name}, {row.district_name}, {row.state_name}, India"
    village_rows.append((str(row.village_code), name, name.lower(), addr, subid, did, sid))
    if len(village_rows) >= CHUNK:
        c.executemany('INSERT INTO villages (code,name,name_lower,formatted_address,subdistrict_id,district_id,state_id) VALUES (?,?,?,?,?,?,?)', village_rows)
        conn.commit()
        village_rows = []
        print(f"  {idx}/{len(df)} rows...", flush=True)
if village_rows:
    c.executemany('INSERT INTO villages (code,name,name_lower,formatted_address,subdistrict_id,district_id,state_id) VALUES (?,?,?,?,?,?,?)', village_rows)
    conn.commit()

total_v = c.execute('SELECT COUNT(*) FROM villages').fetchone()[0]
print(f"  {total_v} villages inserted", flush=True)

# --- Indexes ---
print("Creating indexes...", flush=True)
c.executescript('''
CREATE INDEX idx_v_name    ON villages(name_lower);
CREATE INDEX idx_v_state   ON villages(state_id);
CREATE INDEX idx_v_dist    ON villages(district_id);
CREATE INDEX idx_v_sub     ON villages(subdistrict_id);
CREATE INDEX idx_d_state   ON districts(state_id);
CREATE INDEX idx_sd_dist   ON subdistricts(district_id);
CREATE INDEX idx_log_user  ON api_logs(user_id);
CREATE INDEX idx_log_date  ON api_logs(created_at);
''')
conn.commit()

# --- Seed users ---
print("Seeding users...", flush=True)
def add_user(email, pw, name, company, role, plan):
    ph = hashlib.sha256(pw.encode()).hexdigest()
    key = f"ak_{role[:3]}_{secrets.token_hex(12)}"
    sec = secrets.token_hex(32)
    c.execute('''INSERT OR IGNORE INTO users
                 (email,password_hash,name,company,role,plan,api_key,api_secret)
                 VALUES (?,?,?,?,?,?,?,?)''',
              (email, ph, name, company, role, plan, key, sec))
    return key, sec

ak, _ = add_user('admin@villageapi.in','admin123','Admin User','VillageAPI','admin','unlimited')
dk, _ = add_user('demo@example.com','demo123','Demo Client','Demo Corp','client','premium')
fk, _ = add_user('free@example.com','free123','Free User','Startup Inc','client','free')

# Insert some sample api_logs for demo analytics
import random
from datetime import datetime, timedelta
log_rows = []
for i in range(200):
    day_offset = random.randint(0,6)
    dt = (datetime.now() - timedelta(days=day_offset)).strftime('%Y-%m-%d %H:%M:%S')
    endpoints = ['/api/v1/villages/search','/api/v1/villages/autocomplete',
                 '/api/v1/states','/api/v1/states/1/districts']
    log_rows.append((2, random.choice(endpoints), 200, random.randint(10,95), dt))
c.executemany('INSERT INTO api_logs (user_id,endpoint,status_code,response_ms,created_at) VALUES (?,?,?,?,?)', log_rows)

conn.commit()
conn.close()
print(f"\nDatabase ready!", flush=True)
print(f"Admin key: {ak}", flush=True)
print(f"Demo  key: {dk}", flush=True)
print(f"Free  key: {fk}", flush=True)

with open('seed_keys.txt', 'w') as f:
    f.write(f"admin_api_key={ak}\ndemo_api_key={dk}\nfree_api_key={fk}\n")
print("Keys saved to seed_keys.txt", flush=True)
