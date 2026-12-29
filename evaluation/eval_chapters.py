"""Score detected chapter boundaries against hand-labelled ground truth.

Usage:
    python -m evaluation.eval_chapters reference/chapters_trees.json data/chapters/trees.json
    python -m evaluation.eval_chapters TRUTH.json DETECTED.json --tolerance 60

Both files look like {"lecture_id": ..., "chapters": [{"start": seconds, ...}]}.
"""
import argparse
import json


def load_starts(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    starts = sorted(c["start"] for c in data["chapters"])
    return [s for s in starts if s > 0]  # the chapter at 0 is not a boundary


def count_hits(truth, detected, tolerance):
    """Each real boundary can be matched by at most one detected boundary."""
    unused = list(truth)
    hits = 0
    for d in detected:
        if not unused:
            break
        nearest = min(unused, key=lambda t: abs(t - d))
        if abs(nearest - d) <= tolerance:
            unused.remove(nearest)
            hits += 1
    return hits


def score(truth, detected, tolerance=60):
    hits = count_hits(truth, detected, tolerance)
    precision = hits / len(detected) if detected else 0.0
    recall = hits / len(truth) if truth else 0.0
    f1 = 2 * precision * recall / (precision + recall) if hits else 0.0
    return hits, precision, recall, f1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("truth")
    parser.add_argument("detected")
    parser.add_argument("--tolerance", type=int, default=60, help="seconds (default 60)")
    args = parser.parse_args()

    truth = load_starts(args.truth)
    detected = load_starts(args.detected)
    hits, precision, recall, f1 = score(truth, detected, args.tolerance)

    print(f"real boundaries: {len(truth)}, detected: {len(detected)}, matched: {hits}")
    print(f"precision {precision:.0%}   recall {recall:.0%}   F1 {f1:.0%}   (tolerance {args.tolerance}s)")