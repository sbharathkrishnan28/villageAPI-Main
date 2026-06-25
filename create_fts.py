#!/usr/bin/env python3
"""Create FTS5 full-text search index for villages"""
import sqlite3

conn = sqlite3.connect('villages.db')
print("Creating FTS5 index...")
conn.execute('DROP TABLE IF EXISTS villages_fts')
conn.execute('CREATE VIRTUAL TABLE villages_fts USING fts5(name, content=villages, content_rowid=id)')
conn.execute("INSERT INTO villages_fts(villages_fts) VALUES('rebuild')")
conn.commit()
count = conn.execute('SELECT COUNT(*) FROM villages_fts').fetchone()[0]
print(f"FTS index created with {count} entries")
conn.close()
