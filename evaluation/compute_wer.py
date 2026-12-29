"""Day 5: word error rate (WER) of each Whisper model against the hand-written reference transcripts.

Inputs (from Day 4 and Bhavya):
    evaluation/clips.json                         the clips
    reference/<clip_id>.txt                       hand-written correct text (Bhavya's)
    evaluation/hypotheses/<clip_id>_<model>.json  what each Whisper model wrote

Both texts are cleaned the same way before scoring: lowercase, hyphens become spaces, punctuation is
removed, and spelled-out numbers (two, twenty one) become digits (2, 21). Lower WER is better.

Usage (from the repo's root folder):
    python -m evaluation.compute_wer
    python -m evaluation.compute_wer --no-numbers     # leave spelled-out numbers alone

Output (in evaluation/results/): wer_table.md, wer_by_clip.csv, errors.csv
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import jiwer

CLIPS_FILE = Path("evaluation/clips.json")
REF_DIR = Path("reference")
HYP_DIR = Path("evaluation/hypotheses")
OUT_DIR = Path("evaluation/results")
DEFAULT_MODELS = ["tiny", "base", "small"]

UNITS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: (i + 2) * 10 for i, w in enumerate(
    "twenty thirty forty fifty sixty seventy eighty ninety".split())}


def numbers_to_digits(words: list[str]) -> list[str]:
    """two -> 2, twenty -> 20, twenty one -> 21. Applied to BOTH texts, so it is fair to every model."""
    out, i = [], 0
    while i < len(words):
        w = words[i]
        if w in TENS:
            nxt = words[i + 1] if i + 1 < len(words) else None
            if nxt in UNITS and 1 <= UNITS[nxt] <= 9:
                out.append(str(TENS[w] + UNITS[nxt]))
                i += 2
                continue
            out.append(str(TENS[w]))
        elif w in UNITS:
            out.append(str(UNITS[w]))
        else:
            out.append(w)
        i += 1
    return out


def normalize(text: str, numbers: bool = True) -> str:
    text = text.lower().replace("\u2019", "'").replace("\u2018", "'")
    text = re.sub(r"[-\u2013\u2014]", " ", text)          # re-hash -> re hash
    text = text.replace("'", "")                           # don't -> dont (same on both sides)
    text = re.sub(r"(?<=\d)[.,](?=\d)", "", text)          # 1,000 -> 1000
    text = re.sub(r"[^\w\s]", " ", text)                   # remove all other punctuation
    words = text.split()
    if numbers:
        words = numbers_to_digits(words)
    return " ".join(words)


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--no-numbers", action="store_true", help="do not turn spelled-out numbers into digits")
    args = parser.parse_args()
    numbers = not args.no_numbers

    clips = json.loads(CLIPS_FILE.read_text(encoding="utf-8"))

    # Keep only clips that have a reference AND a hypothesis from every model, so models are compared fairly
    usable, refs = [], {}
    for c in clips:
        ref_file = REF_DIR / f"{c['clip_id']}.txt"
        missing = [m for m in args.models if not (HYP_DIR / f"{c['clip_id']}_{m}.json").exists()]
        if not ref_file.exists():
            print(f"SKIPPING {c['clip_id']}: no reference text yet ({ref_file})")
        elif missing:
            print(f"SKIPPING {c['clip_id']}: no Whisper output for {missing} (run compare_whisper first)")
        elif not normalize(ref_file.read_text(encoding="utf-8"), numbers):
            print(f"SKIPPING {c['clip_id']}: the reference file is empty")
        else:
            usable.append(c)
            refs[c["clip_id"]] = normalize(ref_file.read_text(encoding="utf-8"), numbers)
    if not usable:
        print("Nothing to score yet.")
        return 2

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clip_ids = [c["clip_id"] for c in usable]
    minutes = sum(c["duration"] for c in usable) / 60
    summary, per_clip_rows, error_rows = [], [], []

    for model in args.models:
        hyp_data = {cid: json.loads((HYP_DIR / f"{cid}_{model}.json").read_text(encoding="utf-8")) for cid in clip_ids}
        hyps = {cid: normalize(d["text"], numbers) for cid, d in hyp_data.items()}

        total = jiwer.process_words([refs[c] for c in clip_ids], [hyps[c] for c in clip_ids])
        speed = sum(d["duration"] for d in hyp_data.values()) / sum(d["seconds_to_transcribe"] for d in hyp_data.values())
        summary.append((model, total.wer, speed, total.substitutions, total.deletions, total.insertions))

        for k, cid in enumerate(clip_ids):
            one = jiwer.process_words(refs[cid], hyps[cid])
            per_clip_rows.append((cid, model, len(refs[cid].split()), one.substitutions,
                                  one.deletions, one.insertions, round(one.wer * 100, 1)))
            ref_w, hyp_w = total.references[k], total.hypotheses[k]
            for ch in total.alignments[k]:
                if ch.type != "equal":
                    error_rows.append((cid, model, ch.type,
                                       " ".join(ref_w[ch.ref_start_idx:ch.ref_end_idx]),
                                       " ".join(hyp_w[ch.hyp_start_idx:ch.hyp_end_idx])))

    # Files
    with open(OUT_DIR / "wer_by_clip.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "model", "reference_words", "substitutions", "deletions", "insertions", "wer_percent"])
        w.writerows(per_clip_rows)
    with open(OUT_DIR / "errors.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["clip_id", "model", "error_type", "reference_words", "whisper_words"])
        w.writerows(error_rows)

    lines = ["| Whisper model | WER | Speed (x realtime) |", "|---|---|---|"]
    lines += [f"| {m} | {pct(wer)} | {speed:.1f} |" for m, wer, speed, *_ in summary]
    lines += ["", f"Measured on {minutes:g} minutes of hand-corrected transcripts ({len(usable)} clips: {', '.join(clip_ids)}).",
              "", "Per clip (WER %):", "", "| Clip | " + " | ".join(args.models) + " |", "|---|" + "---|" * len(args.models)]
    for cid in clip_ids:
        vals = {m: wer for c, m, _, _, _, _, wer in per_clip_rows if c == cid}
        lines.append(f"| {cid} | " + " | ".join(f"{vals[m]}%" for m in args.models) + " |")
    (OUT_DIR / "wer_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(lines))
    print(f"\nNumbers turned into digits: {'yes' if numbers else 'no'}")
    print(f"Saved: {OUT_DIR / 'wer_table.md'}, {OUT_DIR / 'wer_by_clip.csv'}, {OUT_DIR / 'errors.csv'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
