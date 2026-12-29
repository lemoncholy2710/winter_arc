"""Day 14: what does Whisper get wrong, and does it depend on the speaker or on technical terms?

Re-scores the Day 5 hypotheses (same cleaning as compute_wer.py) word by word, then answers:
  1. WER per speaker group (accent), plus an "adjusted" WER that ignores filler words and spelling variants
  2. Error rate on technical words (reference/technical_terms.txt) vs all other words
  3. What kinds of errors there are (filler words, technical terms, numbers, spelling variants, other)
  4. The words that go wrong most often

Writes evaluation/results/error_analysis.md and error_words.csv.

Usage (from the repo's root folder):
    python -m evaluation.analyze_errors
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import jiwer

from evaluation.compute_wer import CLIPS_FILE, HYP_DIR, OUT_DIR, REF_DIR, normalize

MODELS = ["tiny", "base", "small"]
TERMS_FILE = Path("reference/technical_terms.txt")
# Who is speaking in each clip. Edit if you disagree; these are only two groups of one or two clips each.
GROUP = {"trees_1300s": "Indian English (NPTEL)", "gcd_600s": "Indian English (NPTEL)",
         "timing_600s": "American English (MIT)"}
FILLERS = {"right", "yeah", "okay", "ok", "you", "know", "um", "uh", "hmm", "well", "so", "like", "actually"}
# Pairs that sound the same: Whisper wrote the word, just not the way the reference spells it.
# ("mysum" is a variable name in the timing lecture: Whisper writes "my sum", which splits into sum + an extra "my".)
SPELLING = {("okay", "ok"), ("wanna", "want to"), ("lets", "let us"), ("gonna", "going to"), ("mysum", "sum"), ("", "my")}


def kind(ref: str, hyp: str, technical: set) -> str:
    """Why this error happened, as a label. Order matters: the first match wins."""
    squash = lambda s: s.replace(" ", "").replace("_", "")
    if (ref and hyp and squash(ref) == squash(hyp)) or (ref, hyp) in SPELLING:
        return "spelling variant"          # mysum / my sum, l_n / ln: the same word written differently
    words = (ref or hyp).split()
    if all(w in FILLERS for w in words):
        return "filler word"
    if any(w in technical for w in ref.split()):
        return "technical term"
    if any(w.isdigit() for w in words):
        return "number"
    return "other"


def main() -> int:
    technical = {w.strip() for w in TERMS_FILE.read_text(encoding="utf-8").splitlines() if w.strip() and not w.startswith("#")}
    clips = json.loads(CLIPS_FILE.read_text(encoding="utf-8"))
    clip_ids = [c["clip_id"] for c in clips if (REF_DIR / f"{c['clip_id']}.txt").exists()]
    refs = {c: normalize((REF_DIR / f"{c}.txt").read_text(encoding="utf-8")) for c in clip_ids}

    stats = {}      # (model, group) -> Counter
    kinds = defaultdict(Counter)       # model -> Counter(kind -> error words)
    tech = defaultdict(lambda: [0, 0, 0, 0])  # model -> [technical words, technical wrong, other words, other wrong]
    bad_words = defaultdict(Counter)   # model -> Counter((ref, hyp))
    for model in MODELS:
        for cid in clip_ids:
            hyp = normalize(json.loads((HYP_DIR / f"{cid}_{model}.json").read_text(encoding="utf-8"))["text"])
            out = jiwer.process_words(refs[cid], hyp)
            ref_w, hyp_w = out.references[0], out.hypotheses[0]
            s = stats.setdefault((model, GROUP.get(cid, cid)), Counter())
            s["words"] += len(ref_w)
            wrong_ref = set()
            for ch in out.alignments[0]:
                if ch.type == "equal":
                    continue
                r = " ".join(ref_w[ch.ref_start_idx:ch.ref_end_idx])
                h = " ".join(hyp_w[ch.hyp_start_idx:ch.hyp_end_idx])
                n = max(ch.ref_end_idx - ch.ref_start_idx, ch.hyp_end_idx - ch.hyp_start_idx)
                k = kind(r, h, technical)
                s["errors"] += n
                if k in ("filler word", "spelling variant"):
                    s["ignorable"] += n
                kinds[model][k] += n
                bad_words[model][(r, h)] += 1
                wrong_ref.update(range(ch.ref_start_idx, ch.ref_end_idx))
            for i, w in enumerate(ref_w):
                t = tech[model]
                if w in technical:
                    t[0] += 1; t[1] += i in wrong_ref
                else:
                    t[2] += 1; t[3] += i in wrong_ref

    md = ["## 1. By speaker group (WER, and adjusted WER that ignores filler words and spelling variants)\n",
          "| Group | words | " + " | ".join(f"{m} WER" for m in MODELS) + " | " + " | ".join(f"{m} adjusted" for m in MODELS) + " |",
          "|---|---|" + "---|" * (2 * len(MODELS))]
    for g in dict.fromkeys(GROUP[c] for c in clip_ids):
        words = stats[(MODELS[0], g)]["words"]
        md.append(f"| {g} | {words} | " + " | ".join(f"{stats[(m, g)]['errors'] / words:.1%}" for m in MODELS) + " | "
                  + " | ".join(f"{(stats[(m, g)]['errors'] - stats[(m, g)]['ignorable']) / words:.1%}" for m in MODELS) + " |")

    md += ["\n## 2. Technical words vs other words (share of reference words that Whisper got wrong)\n",
           "| Model | technical words | wrong | other words | wrong |", "|---|---|---|---|---|"]
    for m in MODELS:
        a, b, c, d = tech[m]
        md.append(f"| {m} | {a} | {b} ({b / a:.1%}) | {c} | {d} ({d / c:.1%}) |")

    all_kinds = ["filler word", "spelling variant", "technical term", "number", "other"]
    md += ["\n## 3. What the errors are (words)\n", "| Model | " + " | ".join(all_kinds) + " |", "|---|" + "---|" * len(all_kinds)]
    for m in MODELS:
        total = sum(kinds[m].values())
        md.append(f"| {m} ({total}) | " + " | ".join(f"{kinds[m][k]} ({kinds[m][k] / total:.0%})" for k in all_kinds) + " |")

    md += ["\n## 4. Words that go wrong most often (base model)\n", "| Reference said | Whisper wrote | times |", "|---|---|---|"]
    for (r, h), n in bad_words["base"].most_common(12):
        md.append(f"| {r or '(nothing)'} | {h or '(nothing)'} | {n} |")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "error_analysis.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with open(OUT_DIR / "error_words.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model", "reference_words", "whisper_words", "times", "kind"])
        for m in MODELS:
            for (r, h), n in bad_words[m].most_common():
                w.writerow([m, r, h, n, kind(r, h, technical)])
    print("\n".join(md))
    print(f"\nTechnical terms used: {len(technical)} (edit {TERMS_FILE}).  Saved {OUT_DIR / 'error_analysis.md'} and error_words.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
