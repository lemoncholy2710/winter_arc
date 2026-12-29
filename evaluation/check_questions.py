"""Day 12: help write and check the test questions (reference/questions_nidhi.json).

Each question says where the answer is: {"id": "A1", "question": "...", "lecture_id": "gcd",
"answer_time": "05:45", "type": "keyword" | "paraphrase"}.  answer_time = the moment (mm:ss) where the lecturer
starts giving the answer. A search result will later count as right if it is in the same lecture and
within 30 seconds of that time (the same rule Bhavya uses, so the two question sets can be pooled into 20).

Usage (from the repo's root folder):
    python -m evaluation.check_questions --browse gcd      # writes data/browse/gcd.txt: transcript to read, with times
    python -m evaluation.check_questions                   # checks your questions
"""
import argparse
import json
import re
import sys
from pathlib import Path

TRANSCRIPT_DIR = Path("data/transcripts")
QUESTION_FILE = Path("reference/questions_nidhi.json")
BROWSE_DIR = Path("data/browse")
TYPES = {"keyword", "paraphrase"}
SHOW_SECONDS = 25  # how much transcript to show on each side of the answer time
STOP = set("a an the of to in is are was be and or what how why when which who does do did it this that for on with as at by "
           "from can you i we they about explain mean means".split())


def mmss(seconds: float) -> str:
    return f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"


def parse_time(text: str):
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,2}):(\d{2})", text.strip())
    if not m:
        return None
    h, mi, s = int(m.group(1) or 0), int(m.group(2)), int(m.group(3))
    return h * 3600 + mi * 60 + s if s < 60 else None


def words(text: str) -> set:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 2}


def load_transcripts() -> dict:
    found = {}
    for path in sorted(TRANSCRIPT_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if path.stem == data["lecture_id"]:  # skip test clips and other-model copies
            found[data["lecture_id"]] = data
    return found


def browse(lecture_id: str, transcripts: dict) -> int:
    if lecture_id not in transcripts:
        print(f"No transcript for '{lecture_id}'. Choices: {', '.join(transcripts)}")
        return 2
    BROWSE_DIR.mkdir(parents=True, exist_ok=True)
    out = BROWSE_DIR / f"{lecture_id}.txt"
    lines, last_minute = [], -1
    for seg in transcripts[lecture_id]["segments"]:
        if int(seg["start"]) // 60 != last_minute:
            last_minute = int(seg["start"]) // 60
            lines.append("")
        lines.append(f"[{mmss(seg['start'])}] {seg['text'].strip()}")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}. Open it in VS Code or Notepad, read it, and note down moments where the lecturer answers something.")
    print("Do not commit data/browse/.")
    return 0


def check(transcripts: dict) -> int:
    questions = json.loads(QUESTION_FILE.read_text(encoding="utf-8"))
    problems, filled = 0, 0
    for q in questions:
        label = f"{q.get('id', '?')} [{q.get('lecture_id')}]"
        if not q.get("question", "").strip() or not q.get("answer_time", "").strip():
            print(f"{label}: not filled in yet")
            continue
        filled += 1
        t = parse_time(q["answer_time"])
        if q.get("lecture_id") not in transcripts:
            print(f"{label}: unknown lecture_id"); problems += 1; continue
        if t is None:
            print(f"{label}: answer_time must look like 05:45 (mm:ss)"); problems += 1; continue
        if q.get("type") not in TYPES:
            print(f"{label}: type must be 'keyword' or 'paraphrase'"); problems += 1
        segs = transcripts[q["lecture_id"]]["segments"]
        if t > segs[-1]["end"]:
            print(f"{label}: {q['answer_time']} is after the end of the lecture ({mmss(segs[-1]['end'])})"); problems += 1; continue
        near = [s for s in segs if t - SHOW_SECONDS <= s["start"] <= t + SHOW_SECONDS]
        text = " ".join(s["text"].strip() for s in near)
        qw = words(q["question"])
        overlap = len(qw & words(text)) / max(len(qw), 1)
        print(f"\n{label}  ({q['type']})  {q['question']}")
        print(f"   answer at {q['answer_time']}; transcript from {mmss(max(0, t - SHOW_SECONDS))} to {mmss(t + SHOW_SECONDS)}:")
        for s in near:
            print(f"     [{mmss(s['start'])}] {s['text'].strip()}")
        print(f"   {overlap:.0%} of the question's content words appear in this passage")
        if overlap < 0.2:
            print("   !! very few words match: is the timestamp right? (fine for a paraphrase, but check the passage answers the question)")
        if q["type"] == "keyword" and overlap < 0.5:
            print("   note: a 'keyword' question should reuse the lecturer's own words")
        if q["type"] == "paraphrase" and overlap > 0.6:
            print("   !! this is marked 'paraphrase' but copies the lecturer's words: rephrase it")
    done = [q for q in questions if q.get("question", "").strip()]
    by_lecture = {}
    for q in done:
        by_lecture[q["lecture_id"]] = by_lecture.get(q["lecture_id"], 0) + 1
    print(f"\n{filled} of {len(questions)} questions filled in; per lecture: {by_lecture}; problems: {problems}")
    return 1 if problems else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--browse", metavar="LECTURE_ID", help="write a readable transcript file for this lecture")
    args = parser.parse_args()
    transcripts = load_transcripts()
    if not transcripts:
        print(f"No transcripts in {TRANSCRIPT_DIR}/")
        return 2
    return browse(args.browse, transcripts) if args.browse else check(transcripts)


if __name__ == "__main__":
    sys.exit(main())
