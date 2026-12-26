"""Day 9: try many chapter-detection settings on the TUNING lectures and rank them.

Only the tuning lectures (default: trees and gcd) are scored. The held-out lecture (timing) is refused on
purpose: if you tune on it, its final score no longer says how well the settings work on a new lecture.

Scoring is exactly Bhavya's evaluation.eval_chapters (a detected boundary counts if it is within 60 s of a
real one). It needs data/windows/ from Day 7 and reference/chapters_<lecture>.json from Bhavya.

Usage (from the repo's root folder):
    python -m evaluation.tune_chapters
"""
import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

from evaluation.eval_chapters import load_starts, score
from pipeline.chapters import detect_boundaries, gap_scores

WINDOW_DIR = Path("data/windows")
HELD_OUT = {"timing"}

SMOOTH = [1, 2, 3, 4]
THRESHOLD = [-0.25, 0.0, 0.25, 0.5, 0.75, 1.0]
MIN_CHAPTER = [45, 60, 75, 90, 120]
BASELINE = (2, 0.5, 90)  # the defaults used on Day 8


def detect(lecture, smooth, threshold, min_chapter):
    windows, vectors = lecture["windows"], lecture["vectors"]
    boundary_windows = detect_boundaries(gap_scores(vectors, smooth), [w["start"] for w in windows],
                                         windows[-1]["end"], threshold, min_chapter)
    return [int(round(windows[w]["start"])) for w in boundary_windows]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--tune", nargs="+", default=["trees", "gcd"], help="lectures to tune on")
    parser.add_argument("--tolerance", type=int, default=60)
    parser.add_argument("--top", type=int, default=12, help="how many of the best settings to show")
    parser.add_argument("--allow-heldout", action="store_true", help="only if you really mean to peek at timing")
    args = parser.parse_args()

    blocked = HELD_OUT & set(args.tune)
    if blocked and not args.allow_heldout:
        print(f"Refusing to tune on {sorted(blocked)}: it is the held-out lecture. Tune on the others.")
        return 2

    lectures = {}
    for lid in args.tune:
        data = json.loads((WINDOW_DIR / f"{lid}.json").read_text(encoding="utf-8"))
        lectures[lid] = {"windows": data["windows"], "vectors": np.load(WINDOW_DIR / f"{lid}.npy"),
                         "truth": load_starts(f"reference/chapters_{lid}.json")}
    print(f"Tuning on {', '.join(args.tune)}  (true boundaries: "
          + ", ".join(f"{lid} {len(l['truth'])}" for lid, l in lectures.items()) + ")\n")

    rows = []
    for smooth, threshold, min_chapter in itertools.product(SMOOTH, THRESHOLD, MIN_CHAPTER):
        per = {}
        for lid, l in lectures.items():
            detected = detect(l, smooth, threshold, min_chapter)
            hits, p, r, f1 = score(l["truth"], detected, args.tolerance)
            per[lid] = (len(detected), hits, p, r, f1)
        rows.append({"s": smooth, "t": threshold, "m": min_chapter, "per": per,
                     "f1": np.mean([v[4] for v in per.values()]), "p": np.mean([v[2] for v in per.values()]),
                     "r": np.mean([v[3] for v in per.values()])})

    def show(r, label=""):
        cells = "  ".join(f"{lid}: {v[0]:>2} found, {v[1]:>2} hit, F1 {v[4]:.0%}" for lid, v in r["per"].items())
        print(f"smooth {r['s']}  threshold {r['t']:>5}  min-chapter {r['m']:>3}   "
              f"P {r['p']:.0%}  R {r['r']:.0%}  F1 {r['f1']:.0%}   | {cells} {label}")

    rows.sort(key=lambda r: (-r["f1"], r["s"], abs(r["t"] - 0.5), abs(r["m"] - 90)))
    print(f"Best {args.top} of {len(rows)} settings (average over the tuning lectures):")
    for r in rows[: args.top]:
        show(r)
    base = next(r for r in rows if (r["s"], r["t"], r["m"]) == BASELINE)
    print("\nDay 8 starting point:")
    show(base)

    print("\nHow much each setting matters (average F1 over all combinations of the others):")
    for key, name, values in (("s", "smooth", SMOOTH), ("t", "threshold", THRESHOLD), ("m", "min-chapter", MIN_CHAPTER)):
        print(f"  {name:<12}" + "   ".join(f"{v}: {np.mean([r['f1'] for r in rows if r[key] == v]):.0%}" for v in values))

    top = rows[0]["f1"]
    near_top = [r for r in rows if r["f1"] >= top - 0.03]
    print(f"\n{len(near_top)} settings are within 3 points of the best. Prefer a setting from the middle of that group "
          f"over the single best one, because the best one may just fit these two lectures.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
