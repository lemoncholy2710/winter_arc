"""Run the offline pipeline for one lecture: link -> audio -> transcript JSON.

Output format (one file per lecture, in data/transcripts/):
    {"lecture_id": "trees", "title": "Lecture - 6 Trees", "url": "...",
     "segments": [{"start": 0.0, "end": 6.4, "text": "..."}]}

Usage:
    python process_lecture.py "<youtube url>" --lecture-id trees --title "Lecture - 6 Trees"
    python process_lecture.py "<youtube url>" --lecture-id trees --clip 120   # first 2 minutes only
    python process_lecture.py "<youtube url>" --lecture-id trees --model small
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from pipeline.audio import download_audio, make_clip
from pipeline.transcribe import transcribe

TRANSCRIPT_DIR = Path("data/transcripts")
DEFAULT_MODEL = "base"


def get_title(url: str, fallback: str) -> str:
    """Ask yt-dlp for the video title; use the fallback if that fails."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--get-title", url],
            capture_output=True, text=True, check=True,
        )
        return result.stdout.strip() or fallback
    except subprocess.CalledProcessError:
        return fallback


def process_lecture(url, lecture_id=None, title=None, model=DEFAULT_MODEL, clip=None) -> Path:
    """Return the path of the transcript JSON, creating it only if it doesn't exist yet."""
    audio = download_audio(url)
    lecture_id = lecture_id or audio.stem  # default: the YouTube video id

    # The default model gets the plain name (trees.json). Other models and clips are marked
    # in the filename so test runs never overwrite the real transcript.
    name = lecture_id
    if model != DEFAULT_MODEL:
        name += f"_{model}"
    if clip:
        name += f"_clip{int(clip)}s"
    out_path = TRANSCRIPT_DIR / f"{name}.json"

    if out_path.exists():  # cache: never transcribe the same thing twice
        print(f"Cached, skipping transcription: {out_path}")
        return out_path

    title = title or get_title(url, fallback=lecture_id)
    source = make_clip(audio, 0, clip) if clip else audio
    segments = transcribe(source, model)

    data = {"lecture_id": lecture_id, "title": title, "url": url, "segments": segments}
    TRANSCRIPT_DIR.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(segments)} segments to {out_path}")
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--lecture-id", help='short name, e.g. "trees" (default: the YouTube video id)')
    parser.add_argument("--title", help='e.g. "Lecture - 6 Trees" (default: the YouTube title)')
    parser.add_argument("--model", default=DEFAULT_MODEL, help="tiny, base, small, ... (default: base)")
    parser.add_argument("--clip", type=float, help="only process the first N seconds (for quick tests)")
    args = parser.parse_args()
    process_lecture(args.url, args.lecture_id, args.title, args.model, args.clip)
