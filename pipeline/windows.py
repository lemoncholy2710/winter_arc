"""Day 7: group transcript segments into windows of about 30 to 60 seconds and embed each window.

Whisper segments are only a few seconds long, too short to say what topic is being discussed. A window of
about 45 seconds is long enough to carry a topic. Day 8 compares neighbouring windows: where their
embeddings stop looking alike, the topic has probably changed.

For each lecture in data/transcripts/ it writes, in data/windows/:
    <lecture_id>.json   the windows (id, start, end, text) and the settings used
    <lecture_id>.npy    one row per window; rows are normalised, so cosine similarity = dot product

Usage (from the repo's root folder):
    python -m pipeline.windows
    python -m pipeline.windows --only gcd trees
    python -m pipeline.windows --window-seconds 60 --force
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

TRANSCRIPT_DIR = Path("data/transcripts")
WINDOW_DIR = Path("data/windows")
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
MAX_TOKENS = 256  # this model was trained on 128, but its position table allows more; 45 s is ~150-200 tokens


def make_windows(segments: list[dict], target: float = 45.0, min_len: float = 30.0, max_len: float = 60.0) -> list[dict]:
    """Group consecutive segments into windows of roughly `target` seconds.

    A window is closed once it reaches `target`, or earlier if adding the next segment would push it past
    `max_len` (as long as it already has `min_len`). A short leftover at the end joins the previous window.
    """
    groups, cur = [], []
    for seg in segments:
        if cur:
            length = cur[-1]["end"] - cur[0]["start"]
            length_with_next = seg["end"] - cur[0]["start"]
            if length >= target or (length_with_next > max_len and length >= min_len):
                groups.append(cur)
                cur = []
        cur.append(seg)
    if cur:
        groups.append(cur)
    if len(groups) > 1 and groups[-1][-1]["end"] - groups[-1][0]["start"] < min_len:
        groups[-2].extend(groups.pop())

    return [
        {
            "window_id": i,
            "start": round(g[0]["start"], 2),
            "end": round(g[-1]["end"], 2),
            "n_segments": len(g),
            "text": " ".join(s["text"].strip() for s in g),
        }
        for i, g in enumerate(groups)
    ]


def load_model(model_name: str = MODEL_NAME):
    from sentence_transformers import SentenceTransformer  # imported here so --help works without it

    print(f"Loading embedding model {model_name} (the first time it downloads)...")
    model = SentenceTransformer(model_name)
    model.max_seq_length = MAX_TOKENS
    return model


def embed(model, texts: list[str]) -> np.ndarray:
    """Return a (windows x dimensions) float32 array with every row scaled to length 1."""
    token_counts = [len(ids) for ids in model.tokenizer(texts)["input_ids"]]
    too_long = sum(n > MAX_TOKENS for n in token_counts)
    if too_long:
        print(f"  WARNING: {too_long} window(s) are longer than {MAX_TOKENS} tokens, so their ends are cut off. "
              f"Try a smaller --window-seconds.")
    vectors = model.encode(texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vectors, dtype=np.float32)


def mmss(seconds: float) -> str:
    return f"{int(seconds) // 60:02d}:{int(seconds) % 60:02d}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--only", nargs="+", metavar="ID", help="only these lecture ids")
    parser.add_argument("--window-seconds", type=float, default=45.0, help="target window length (default 45)")
    parser.add_argument("--min-seconds", type=float, default=30.0)
    parser.add_argument("--max-seconds", type=float, default=60.0)
    parser.add_argument("--model", default=MODEL_NAME)
    parser.add_argument("--force", action="store_true", help="redo lectures that already have output")
    args = parser.parse_args()

    # Only the main transcript of each lecture: skip test clips and other-model copies (trees_clip120s.json ...)
    lectures = []
    for path in sorted(TRANSCRIPT_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if path.stem == data["lecture_id"]:
            lectures.append(data)
    if args.only:
        unknown = set(args.only) - {d["lecture_id"] for d in lectures}
        if unknown:
            print(f"Unknown lecture id(s): {', '.join(sorted(unknown))}")
            return 2
        lectures = [d for d in lectures if d["lecture_id"] in args.only]
    if not lectures:
        print(f"No transcripts found in {TRANSCRIPT_DIR}/")
        return 2

    WINDOW_DIR.mkdir(parents=True, exist_ok=True)
    model = None
    for data in lectures:
        lid = data["lecture_id"]
        json_path, npy_path = WINDOW_DIR / f"{lid}.json", WINDOW_DIR / f"{lid}.npy"
        if json_path.exists() and npy_path.exists() and not args.force:
            print(f"{lid}: already done, skipping (use --force to redo)")
            continue

        windows = make_windows(data["segments"], args.window_seconds, args.min_seconds, args.max_seconds)
        if model is None:
            model = load_model(args.model)
        vectors = embed(model, [w["text"] for w in windows])

        json_path.write_text(json.dumps({
            "lecture_id": lid, "title": data["title"], "url": data["url"],
            "model": args.model, "window_seconds": args.window_seconds,
            "windows": windows}, ensure_ascii=False, indent=2), encoding="utf-8")
        np.save(npy_path, vectors)

        lengths = [w["end"] - w["start"] for w in windows]
        sims = (vectors[:-1] * vectors[1:]).sum(axis=1)  # similarity of each window to the next
        lowest = np.argsort(sims)[:3]
        print(f"{lid}: {len(windows)} windows, {min(lengths):.0f}-{max(lengths):.0f}s (average {np.mean(lengths):.0f}s), "
              f"embeddings {vectors.shape}")
        print("   biggest drops in similarity (likely topic shifts): " +
              ", ".join(f"{mmss(windows[i + 1]['start'])} ({sims[i]:.2f})" for i in sorted(lowest)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
