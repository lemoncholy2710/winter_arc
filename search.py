import re
import sqlite3
import sys

from rank_bm25 import BM25Okapi


def tokenize(text):
    """Lowercase and keep only letters and digits, so case and punctuation don't matter."""
    return re.findall(r"[a-z0-9]+", text.lower())


def load_segments(db_path="lectures.db"):
    conn = sqlite3.connect(db_path)
    rows = conn.execute(
        """
        SELECT s.lecture_id, l.title, l.url, s.start_sec, s.text
        FROM segments s JOIN lectures l ON l.id = s.lecture_id
        ORDER BY s.lecture_id, s.start_sec
        """
    ).fetchall()
    conn.close()
    return rows


def build_index(rows):
    return BM25Okapi([tokenize(r[4]) for r in rows])


def search(query, rows, index, k=5):
    scores = index.get_scores(tokenize(query))
    ranked = sorted(range(len(rows)), key=lambda i: scores[i], reverse=True)[:k]
    return [(scores[i], rows[i]) for i in ranked if scores[i] > 0]


def mmss(seconds):
    return f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"


if __name__ == "__main__":
    query = " ".join(sys.argv[1:])
    if not query:
        print('Usage: python search.py "your query"')
        sys.exit(1)

    rows = load_segments()
    index = build_index(rows)
    results = search(query, rows, index)

    if not results:
        print("No matches.")
    for score, (lecture_id, title, url, start, text) in results:
        print(f"[{score:.2f}] {title} @ {mmss(start)}  ({url}?t={int(start)})")
        print(f"        {text}\n")