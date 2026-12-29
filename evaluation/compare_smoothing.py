"""Day 13: score chapter detection on every hand-labelled lecture, with and without smoothing.

Only lectures that have reference/chapters_<id>.json can be scored (trees, gcd, timing). The others (dna,
macroeconomics, mitochondria) still get chapters, but there is nothing to compare them with.

Two tables:
  A. Same threshold and min-chapter for every row, only `smooth` changes (smooth 1 = no smoothing).
  B. Each smooth value gets its own best threshold, picked on the tuning lectures (trees, gcd) only, so no-smoothing is not
     handicapped by settings chosen for smoothing. timing is scored with that choice and never used to pick it.

Writes evaluation/results/chapter_smoothing.md and .csv.

Usage (from the repo's root folder):
    python -m evaluation.compare_smoothing
"""
import csv
import json
from pathlib import Path

import numpy as np

from evaluation.eval_chapters import load_starts, score
from evaluation.tune_chapters import THRESHOLD, detect

WINDOW_DIR = Path("data/windows")
REFERENCE_DIR = Path("reference")
OUT_DIR = Path("evaluation/results")
TUNING = ["trees", "gcd"]
MIN_CHAPTER = 75
FINAL_THRESHOLD = 0.0
SMOOTH = [1, 2, 3, 4]
TOLERANCE = 60


def load(lid):
    data = json.loads((WINDOW_DIR / f"{lid}.json").read_text(encoding="utf-8"))
    return {"windows": data["windows"], "vectors": np.load(WINDOW_DIR / f"{lid}.npy"),
            "truth": load_starts(REFERENCE_DIR / f"chapters_{lid}.json")}


def run(lecture, smooth, threshold):
    detected = detect(lecture, smooth, threshold, MIN_CHAPTER)
    hits, p, r, f1 = score(lecture["truth"], detected, TOLERANCE)
    return {"found": len(detected), "hits": hits, "p": p, "r": r, "f1": f1}


def fmt(m):
    return f"{m['p']:.0%} / {m['r']:.0%} / {m['f1']:.0%} ({m['hits']} of {m['found']} detections right)"


def main():
    ids = sorted(p.stem.replace("chapters_", "") for p in REFERENCE_DIR.glob("chapters_*.json"))
    lectures = {lid: load(lid) for lid in ids}
    print(f"Scoring {', '.join(ids)}  (true boundaries: " + ", ".join(f"{i} {len(l['truth'])}" for i, l in lectures.items()) + ")")

    rows, md = [], []
    head = "| smooth | " + " | ".join(ids) + " | average F1 |\n|---|" + "---|" * (len(ids) + 1)

    md.append(f"### A. Same settings, only smoothing changes (threshold {FINAL_THRESHOLD}, min-chapter {MIN_CHAPTER})\n")
    md.append("Cells are precision / recall / F1.\n\n" + head)
    for s in SMOOTH:
        res = {lid: run(l, s, FINAL_THRESHOLD) for lid, l in lectures.items()}
        label = "1 (none)" if s == 1 else str(s) + (" (final)" if s == 3 else "")
        md.append(f"| {label} | " + " | ".join(fmt(res[i]) for i in ids) + f" | {np.mean([m['f1'] for m in res.values()]):.0%} |")
        for lid, m in res.items():
            rows.append({"table": "A", "smooth": s, "threshold": FINAL_THRESHOLD, "lecture": lid, **m})

    md.append(f"\n### B. Each smoothing value with its own best threshold (chosen on {' and '.join(TUNING)} only)\n")
    md.append(head.replace("| smooth |", "| smooth (threshold) |"))
    for s in SMOOTH:
        best = max(THRESHOLD, key=lambda t: (np.mean([run(lectures[l], s, t)["f1"] for l in TUNING]), -abs(t)))
        res = {lid: run(l, s, best) for lid, l in lectures.items()}
        label = f"{'1 (none)' if s == 1 else s} ({best})"
        md.append(f"| {label} | " + " | ".join(fmt(res[i]) for i in ids) + f" | {np.mean([m['f1'] for m in res.values()]):.0%} |")
        for lid, m in res.items():
            rows.append({"table": "B", "smooth": s, "threshold": best, "lecture": lid, **m})

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "chapter_smoothing.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(OUT_DIR / "chapter_smoothing.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("\n" + "\n".join(md))
    print(f"\nWrote {OUT_DIR / 'chapter_smoothing.md'} and .csv")


if __name__ == "__main__":
    main()
