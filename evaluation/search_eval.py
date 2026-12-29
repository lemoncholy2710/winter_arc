"""Top-3 hit rate for keyword (BM25), semantic and hybrid search on the test questions.

Run on Colab (needs sentence-transformers):  python -m evaluation.search_eval
A result is a hit if it is in the right lecture and starts within 30 s of answer_time.
"""
import json

import numpy as np

from search import build_index, load_segments, tokenize
from semantic import build_embeddings, get_model

FILES = ["reference/questions_nidhi.json", "reference/questions_bhavya.json"]
K = 3
TOLERANCE = 30


def to_sec(mmss):
    m, s = mmss.split(":")
    return int(m) * 60 + int(s)


def rrf(rankings, k=60):
    """Reciprocal rank fusion of several rankings (lists of row indices, best first)."""
    scores = {}
    for ranking in rankings:
        for rank, i in enumerate(ranking):
            scores[i] = scores.get(i, 0) + 1 / (k + rank + 1)
    return sorted(scores, key=scores.get, reverse=True)


def rank_all(query, bm25, vecs, depth=50):
    kw = list(np.argsort(-bm25.get_scores(tokenize(query)))[:depth])
    q = get_model().encode([query], normalize_embeddings=True)[0]
    sem = list(np.argsort(-(vecs @ q))[:depth])
    return {"keyword": kw, "semantic": sem, "hybrid": rrf([kw, sem])}


def is_hit(indices, rows, lecture_id, answer):
    return any(rows[i][0] == lecture_id and abs(rows[i][3] - answer) <= TOLERANCE
               for i in indices[:K])


if __name__ == "__main__":
    rows = load_segments()
    bm25 = build_index(rows)
    vecs = build_embeddings(rows)
    questions = []
    for f in FILES:
        questions += json.load(open(f, encoding="utf-8"))

    stats = {}
    for q in questions:
        answer = to_sec(q["answer_time"])
        marks = []
        for method, idx in rank_all(q["question"], bm25, vecs).items():
            ok = is_hit(idx, rows, q["lecture_id"], answer)
            for qtype in ("all", q["type"]):
                s = stats.setdefault((method, qtype), [0, 0])
                s[0] += ok
                s[1] += 1
            marks.append(f"{method[:3]}={'Y' if ok else '-'}")
        print(q["id"], q["type"][:4], *marks, "|", q["question"][:60])

    print()
    for qtype in ("all", "keyword", "paraphrase"):
        print(f"{qtype:10}", "   ".join(
            f"{m} {stats[(m, qtype)][0]}/{stats[(m, qtype)][1]}"
            for m in ("keyword", "semantic", "hybrid")))