"""Day 11: one command from a lecture link to chapters.

    python lecture_to_chapters.py "<youtube url>" --lecture-id trees --title "Lecture - 6 Trees"

Steps (each one is cached, so running it again on the same lecture is quick):
    1. download the audio and transcribe it             -> data/transcripts/<id>.json
    2. cut into ~45 s windows and embed them            -> data/windows/<id>.json + .npy
    3. find topic shifts (the settings tuned on Day 9)  -> data/chapters/<id>.json
    4. give each chapter a title                        -> same file (free key-word titles by default)

Then it prints the chapters, each with a link that opens the video at that moment.
Use --llm to get LLM titles instead (needs ANTHROPIC_API_KEY, see pipeline/titles.py).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from process_lecture import process_lecture

CHAPTER_DIR = Path("data/chapters")


def run_step(name: str, *args: str) -> None:
    print(f"\n=== {name}")
    result = subprocess.run([sys.executable, "-m", *args])
    if result.returncode != 0:
        sys.exit(f"Step '{name}' failed (exit code {result.returncode}). Fix that and run the same command again; "
                 f"finished steps are cached.")


def link_at(url: str, seconds: int) -> str:
    return f"{url}{'&' if '?' in url else '?'}t={int(seconds)}s"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--lecture-id", help='short name, e.g. "trees" (default: the YouTube video id)')
    parser.add_argument("--title", help="lecture title (default: the YouTube title)")
    parser.add_argument("--llm", action="store_true", help="LLM titles (needs ANTHROPIC_API_KEY) instead of key words")
    args = parser.parse_args()

    print("=== 1/4 audio and transcript")
    transcript = json.loads(process_lecture(args.url, args.lecture_id, args.title).read_text(encoding="utf-8"))
    lid = transcript["lecture_id"]

    run_step("2/4 windows and embeddings", "pipeline.windows", "--only", lid)
    run_step("3/4 chapter boundaries", "pipeline.chapters", "--only", lid)
    titles_args = ["pipeline.titles", "--only", lid] + ([] if args.llm else ["--keywords"])
    run_step("4/4 chapter titles", *titles_args)

    data = json.loads((CHAPTER_DIR / f"{lid}.json").read_text(encoding="utf-8"))
    print(f"\n{data['title']}  ({len(data['chapters'])} chapters)  ->  {CHAPTER_DIR / (lid + '.json')}")
    for c in data["chapters"]:
        s = int(c["start"])
        print(f"  {s // 60:02d}:{s % 60:02d}  {c['title']}\n         {link_at(transcript['url'], s)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
