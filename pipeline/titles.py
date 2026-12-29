"""Day 10: give every chapter a short, readable title.

Chapter files from Day 8 (data/chapters/<id>.json) have the first sentence of each chapter as its title.
This script asks an LLM (Claude, through the Anthropic API) for a 3-8 word title instead, using the text of the
chapter. If there is no API key, or a call fails, the chapter keeps its first-sentence title, so the pipeline
never breaks. The first-sentence title is always kept as "fallback_title" so you can compare the two.

Setup (once, PowerShell):
    pip install anthropic
    $env:ANTHROPIC_API_KEY = "sk-ant-..."        # lasts for this terminal window only; never put the key in a file

Usage (from the repo's root folder):
    python -m pipeline.titles                    # all lectures in data/chapters/
    python -m pipeline.titles --only gcd trees
    python -m pipeline.titles --dry-run          # print what would be sent, no API calls, no changes
    python -m pipeline.titles --no-llm           # force first-sentence titles (resets any LLM titles)
    python -m pipeline.titles --keywords         # free, no API key: titles made of each chapter's key words
"""
import argparse
import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

CHAPTER_DIR = Path("data/chapters")
WINDOW_DIR = Path("data/windows")
MODEL = "claude-haiku-5-5"
MAX_CHARS = 4000  # enough text to name a chapter; keeps each call tiny

PROMPT = """Below is a transcript excerpt from one chapter of a lecture titled "{lecture}".
Write a chapter title for it: 3 to 8 words, in the same language as the transcript, naming the topic
(not "The lecturer explains..."). Reply with the title only: no quotes, no full stop, no extra text.

Transcript:
{text}"""


def first_sentence(text: str, limit: int = 70) -> str:
    sentence = re.split(r"(?<=[.!?])\s", text.strip(), maxsplit=1)[0]
    return sentence if len(sentence) <= limit else sentence[: limit - 1].rstrip() + "…"


def chapter_texts(lecture_id: str, starts: list) -> list:
    """The text of every chapter, built from the windows that start inside it."""
    windows = json.loads((WINDOW_DIR / f"{lecture_id}.json").read_text(encoding="utf-8"))["windows"]
    ends = starts[1:] + [float("inf")]
    return [" ".join(w["text"] for w in windows if s <= w["start"] + 1 < e) for s, e in zip(starts, ends)]


STOPWORDS = set("""a about above after again all also am an and any are as at be because been before being below between both but
by can could did do does doing done down during each either else even every few first for from further get gets getting
go going gone got had has have having he her here hers him his how i if in into is it its just kind know let like look
make many may me more most much must my need no nor not now of off okay on once one only or other our out over own really
right said same say see she should so some such take than that the their them then there these they thing things think
this those through to too under until up us use used using very want was way we well were what when where which while who
whom why will with would yeah yes you your yours example next going say called basically actually simply let's lets
lecture course today suppose consider gonna sort something someone able first second third two three four five six
talking talk seen pretty fast care people anything understand understanding saying thinking looking doing happen
happens little bit lot different particular certain actually already always never still maybe quite taking put puts
give gives given time times back last class come comes came tell told ten year years minutes
board boards chalk slide slides screen draw draws drew drawing drawn write writes wrote written writing erase
diagram picture figure page front hand hold holding stand pick picked picking start starts started starting
stuff guys guy folks everybody everyone question questions answer answers problem problems part parts point points
number numbers case cases real value values change changes changed new old high low big small long short good bad
easy hard simple whole entire per""".split())


def tokens(text: str) -> list:
    # words with an apostrophe (you're, don't, we've) are speech, not topics: they become a None gap that no phrase spans
    words = re.findall(r"[a-zA-Z][a-zA-Z-]+(?:'[a-z]+)?", text.lower())
    return [w if "'" not in w and len(w) > 2 else "the" for w in words]


def phrases(text: str) -> Counter:
    """Count the single words and the two-word phrases (both words must be meaningful) of a chapter."""
    words = tokens(text)
    counts = Counter(w for w in words if w not in STOPWORDS)
    counts.update(f"{a} {b}" for a, b in zip(words, words[1:]) if a != b and a not in STOPWORDS and b not in STOPWORDS)
    return counts


def keyword_titles(all_texts: list) -> list:
    """all_texts: one list of chapter texts per lecture. Returns the same shape with a key-word title per chapter.

    A phrase scores high when it is frequent in this chapter but appears in few other chapters (TF-IDF),
    so words every chapter uses ("program", "value") lose to words that make this chapter different.
    """
    docs = [phrases(t) for lecture in all_texts for t in lecture]
    df = Counter(p for d in docs for p in d)
    n = len(docs)
    titles = []
    for d in docs:
        scored = sorted(((c * math.log((n + 1) / (df[p] + 0.5)) * (2.5 if " " in p else 1.0), p)
                         for p, c in d.items() if c >= 2), reverse=True)
        chosen = []
        for _, p in scored:
            if any(set(p.split()) & set(q.split()) for q in chosen):  # no repeated words across the picks
                continue
            chosen.append(p)
            if len(chosen) == 3:
                break
        titles.append(", ".join(chosen).capitalize() if chosen else "")
    it = iter(titles)
    return [[next(it) for _ in lecture] for lecture in all_texts]


def clean_title(raw: str) -> str:
    title = raw.strip().splitlines()[0].strip().strip("\"'“”*#").rstrip(".")
    return title


def llm_title(client, lecture: str, text: str) -> str:
    reply = client.messages.create(
        model=MODEL, max_tokens=40,
        messages=[{"role": "user", "content": PROMPT.format(lecture=lecture, text=text[:MAX_CHARS])}],
    )
    title = clean_title(reply.content[0].text)
    if not title or len(title.split()) > 12:
        raise ValueError(f"unusable title: {title!r}")
    return title


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--only", nargs="+", help="lecture ids (default: every file in data/chapters/)")
    parser.add_argument("--dir", type=Path, default=CHAPTER_DIR)
    parser.add_argument("--no-llm", action="store_true", help="use first-sentence titles only")
    parser.add_argument("--keywords", action="store_true", help="free: title = the chapter's key words (no API key)")
    parser.add_argument("--dry-run", action="store_true", help="show the prompt sizes, call nothing, change nothing")
    args = parser.parse_args()

    files = sorted(args.dir.glob("*.json"))
    if args.only:
        files = [f for f in files if f.stem in args.only]
    if not files:
        print(f"No chapter files found in {args.dir}. Run python -m pipeline.chapters first.")
        return 1

    kw_titles = {}
    if args.keywords:
        loaded = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(args.dir.glob("*.json"))}
        ids = list(loaded)
        texts = [chapter_texts(loaded[i]["lecture_id"], [c["start"] for c in loaded[i]["chapters"]]) for i in ids]
        kw_titles = dict(zip(ids, keyword_titles(texts)))  # idf uses every lecture, even with --only

    client = None
    if not args.no_llm and not args.dry_run and not args.keywords:
        if not os.environ.get("ANTHROPIC_API_KEY"):
            print("No ANTHROPIC_API_KEY set: using first-sentence titles (the fallback).\n")
        else:
            try:
                import anthropic
                client = anthropic.Anthropic()
            except ImportError:
                print("The anthropic package is missing (pip install anthropic): using first-sentence titles.\n")

    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        starts = [c["start"] for c in data["chapters"]]
        texts = chapter_texts(data["lecture_id"], starts)
        llm_count = 0
        for k, (chapter, text) in enumerate(zip(data["chapters"], texts)):
            fallback = chapter.get("fallback_title") or first_sentence(text)
            chapter["fallback_title"] = fallback
            if args.dry_run:
                print(f"  {data['lecture_id']} @ {chapter['start']}s: {len(text)} characters of text")
                continue
            title = fallback
            if args.keywords and kw_titles[path.stem][k]:
                title = kw_titles[path.stem][k]
            elif client:
                try:
                    title = llm_title(client, data.get("title", data["lecture_id"]), text)
                    llm_count += 1
                except Exception as error:  # one bad call must not stop the lecture
                    print(f"  {data['lecture_id']} @ {chapter['start']}s: LLM failed ({error}); keeping the first sentence")
            chapter["title"] = title
        if args.dry_run:
            continue
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        how = "key-word" if args.keywords else "LLM"
        print(f"{data['lecture_id']}: {len(data['chapters'])} chapters, {llm_count if not args.keywords else len(data['chapters'])} with {how} titles")
        for c in data["chapters"]:
            print(f"   {int(c['start'])//60:02d}:{int(c['start'])%60:02d}  {c['title']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
