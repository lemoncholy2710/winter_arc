"""Day 8: detect chapter boundaries from the window embeddings made on Day 7.

Idea: while the lecturer stays on one topic, the windows look alike. Where they stop looking alike, the topic
probably changed. Steps:
    1. gap score at every gap between two windows: how similar is the average of the last few windows
       to the average of the next few? (A few windows on each side is the smoothing: one odd window cannot
       fake a topic change, and the dip stays sharp at the real boundary.)
    2. candidates: gaps that are clearly below average and lower than their neighbours
    3. minimum chapter length: when two candidates are too close, keep only the stronger one

Output (same format as the hand-labelled files in reference/): data/chapters/<lecture_id>.json
    {"lecture_id": "gcd", "chapters": [{"start": 0, "title": "..."}, {"start": 217, "title": "..."}]}
Titles are just the first sentence of each chapter for now; Day 10 replaces them with LLM-written titles.

Usage (from the repo's root folder):
    python -m pipeline.chapters
    python -m pipeline.chapters --only gcd trees
    python -m pipeline.chapters --smooth 1 --out-dir data/chapters_nosmooth      # smoothing off, for Day 13
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

WINDOW_DIR = Path("data/windows")
DEFAULT_OUT_DIR = Path("data/chapters")


def gap_scores(vectors: np.ndarray, smooth: int = 2) -> np.ndarray:
    """scores[i] = similarity between the `smooth` windows ending at window i and the `smooth` windows after it.

    smooth = 1 compares just window i with window i + 1 (no smoothing). Low score = likely topic change.
    """
    n = len(vectors)
    scores = np.empty(n - 1)
    for i in range(n - 1):
        left = vectors[max(0, i - smooth + 1): i + 1].mean(axis=0)
        right = vectors[i + 1: i + 1 + smooth].mean(axis=0)
        scores[i] = left @ right / (np.linalg.norm(left) * np.linalg.norm(right))
    return scores


def detect_boundaries(scores: np.ndarray, window_starts: list[float], lecture_end: float,
                      threshold_std: float = 0.5, min_chapter: float = 90.0) -> list[int]:
    """Return the indices of the windows that start a new chapter (not counting window 0).

    scores[i] is the gap between window i and i + 1, so a dip at i means a new chapter starts at window i + 1.
    """
    if len(scores) < 3 or scores.std() < 1e-6:        # nothing to find (or only rounding noise)
        return []
    cutoff = scores.mean() - threshold_std * scores.std()
    candidates = []
    for i in range(len(scores)):
        left = scores[i - 1] if i > 0 else np.inf
        right = scores[i + 1] if i < len(scores) - 1 else np.inf
        if scores[i] < cutoff and scores[i] <= left and scores[i] <= right:   # a clear dip, lowest around
            candidates.append(i + 1)

    kept = []
    for w in sorted(candidates, key=lambda w: scores[w - 1]):                  # deepest dips first
        t = window_starts[w]
        if t < min_chapter or lecture_end - t < min_chapter:
            continue                                                           # would leave a stub at either end
        if all(abs(t - window_starts[k]) >= min_chapter for k in kept):
            kept.append(w)
    return sorted(kept)


def first_sentence(text: str, limit: int = 70) -> str:
    sentence = re.split(r"(?<=[.?!])\s", text.strip(), maxsplit=1)[0]
    return sentence if len(sentence) <= limit else sentence[: limit - 1].rstrip() + "\u2026"


def build_chapters(windows: list[dict], boundary_windows: list[int]) -> list[dict]:
    """Chapter 0 always starts at 0; every other chapter starts where its first window starts."""
    chapters = [{"start": 0, "title": first_sentence(windows[0]["text"])}]
    for w in boundary_windows:
        chapters.append({"start": int(round(windows[w]["start"])), "title": first_sentence(windows[w]["text"])})
    return chapters


def mmss(seconds: float) -> str:
    return f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--only", nargs="+", metavar="ID", help="only these lecture ids")
    parser.add_argument("--smooth", type=int, default=3,
                        help="windows averaged on each side of a gap; 1 = no smoothing (default 3, tuned on Day 9)")
    parser.add_argument("--threshold", type=float, default=0.0,
                        help="how far below the average a dip must be, in standard deviations (default 0.0, tuned on Day 9)")
    parser.add_argument("--min-chapter", type=float, default=75.0, help="shortest allowed chapter in seconds (default 75, tuned on Day 9)")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT_DIR))
    args = parser.parse_args()
    if args.smooth < 1:
        print("--smooth must be 1 or more")
        return 2

    ids = sorted(p.stem for p in WINDOW_DIR.glob("*.json"))
    if args.only:
        unknown = set(args.only) - set(ids)
        if unknown:
            print(f"Unknown lecture id(s): {', '.join(sorted(unknown))}")
            return 2
        ids = [i for i in ids if i in args.only]
    if not ids:
        print(f"No windows found in {WINDOW_DIR}/. Run python -m pipeline.windows first.")
        return 2

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for lid in ids:
        data = json.loads((WINDOW_DIR / f"{lid}.json").read_text(encoding="utf-8"))
        vectors = np.load(WINDOW_DIR / f"{lid}.npy")
        windows = data["windows"]
        if len(vectors) != len(windows):
            print(f"{lid}: the .npy and .json do not match ({len(vectors)} vs {len(windows)} windows). "
                  f"Re-run python -m pipeline.windows --force.")
            return 1

        scores = gap_scores(vectors, args.smooth)
        boundary_windows = detect_boundaries(scores, [w["start"] for w in windows], windows[-1]["end"],
                                             args.threshold, args.min_chapter)
        chapters = build_chapters(windows, boundary_windows)
        (out_dir / f"{lid}.json").write_text(json.dumps({
            "lecture_id": lid, "title": data["title"],
            "settings": {"smooth": args.smooth, "threshold_std": args.threshold, "min_chapter": args.min_chapter},
            "chapters": chapters}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{lid}: {len(chapters)} chapters, starting at " + ", ".join(mmss(c["start"]) for c in chapters))
    return 0


if __name__ == "__main__":
    sys.exit(main())
