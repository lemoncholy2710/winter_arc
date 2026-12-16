"""Run process_lecture for every lecture in lectures.json.

Already-transcribed lectures are skipped (cached), and one failing lecture does not stop the rest,
so it is safe to re-run this after a crash or a network error.

Usage:
    python process_all.py
    python process_all.py --model small
    python process_all.py --only trees dna        # just these lecture ids
"""
import argparse
import json
import sys
import time
from pathlib import Path

from process_lecture import DEFAULT_MODEL, process_lecture


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--lectures", default="lectures.json", help="lecture list (default: lectures.json)")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="tiny, base, small, ... (default: base)")
    parser.add_argument("--only", nargs="+", metavar="ID", help="only process these lecture ids")
    args = parser.parse_args()

    lectures = json.loads(Path(args.lectures).read_text(encoding="utf-8"))
    if args.only:
        unknown = set(args.only) - {lec["lecture_id"] for lec in lectures}
        if unknown:
            print(f"Unknown lecture id(s): {', '.join(sorted(unknown))}")
            return 2
        lectures = [lec for lec in lectures if lec["lecture_id"] in args.only]

    done, failed = [], []
    started = time.time()
    for i, lec in enumerate(lectures, 1):
        print(f"\n=== [{i}/{len(lectures)}] {lec['lecture_id']}: {lec['title']}")
        t0 = time.time()
        try:
            process_lecture(lec["url"], lec["lecture_id"], lec["title"], args.model)
            done.append(lec["lecture_id"])
            print(f"    finished in {time.time() - t0:.0f}s")
        except Exception as exc:  # keep going; report at the end
            failed.append((lec["lecture_id"], f"{type(exc).__name__}: {exc}"))
            print(f"    FAILED: {type(exc).__name__}: {exc}")

    print(f"\n=== Summary ({time.time() - started:.0f}s) ===")
    print(f"OK ({len(done)}): {', '.join(done) or '-'}")
    if failed:
        print(f"FAILED ({len(failed)}):")
        for lecture_id, reason in failed:
            print(f"  - {lecture_id}: {reason}")
        print("Re-run `python process_all.py` to retry only the failed ones.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
