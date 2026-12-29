import sqlite3

conn = sqlite3.connect("lectures.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS lectures (
    id TEXT PRIMARY KEY,
    title TEXT,
    url TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lecture_id TEXT REFERENCES lectures(id),
    start_sec REAL,
    end_sec REAL,
    text TEXT
)
""")

conn.commit()
conn.close()
print("Tables created.")