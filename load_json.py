import json
import sqlite3

with open("sample_transcript.json", encoding="utf-8") as f:
    data = json.load(f)

conn = sqlite3.connect("lectures.db")
cur = conn.cursor()

# Replace the lecture and its segments, so running this twice doesn't make duplicates
cur.execute("DELETE FROM segments WHERE lecture_id = ?", (data["lecture_id"],))
cur.execute(
    "INSERT OR REPLACE INTO lectures (id, title, url) VALUES (?, ?, ?)",
    (data["lecture_id"], data["title"], data["url"]),
)

for seg in data["segments"]:
    cur.execute(
        "INSERT INTO segments (lecture_id, start_sec, end_sec, text) VALUES (?, ?, ?, ?)",
        (data["lecture_id"], seg["start"], seg["end"], seg["text"]),
    )

conn.commit()

cur.execute("SELECT COUNT(*) FROM segments")
print("Segments in database:", cur.fetchone()[0])
conn.close()