"""Day 4: run Whisper tiny, base and small on the same 2-minute clips.

For each clip in evaluation/clips.json this cuts the audio, transcribes it with each model, and saves
the text plus how long it took. Day 5 compares these texts with the hand-written reference transcripts
to compute word error rate.

Run every model on the SAME machine, so the speed numbers are comparable (CPU, int8).

Usage (from the repo's root folder):
    python -m evaluation.compare_whisper
    python -m evaluation.compare_whisper --models tiny base      # only these models

Output: evaluation/hypotheses/<clip_id>_<model>.json (finished ones are skipped on re-runs).
"""
import argparse
import json
import sys
import time
from pathlib import Path

from pipeline.audio import AUDIO_DIR, download_audio, make_clip

CLIPS_FILE = Path("evaluation/clips.json")
LECTURES_FILE = Path("lectures.json")
CLIP_DIR = AUDIO_DIR / "clips"  # inside data/audio/, so Git ignores the audio
OUT_DIR = Path("evaluation/hypotheses")
DEFAULT_MODELS = ["tiny", "base", "small"]


def video_id(url: str) -> str:
    return url.rstrip("/").rsplit("/", 1)[-1].split("?")[0].split("&")[0]


def mmss(seconds: float) -> str:
    return f"{int(seconds // 60):02d}:{int(seconds % 60):02d}"


def prepare_clip(clip: dict, lectures: dict) -> Path:
    """Cut the clip's audio window from the full lecture audio (downloading it if needed)."""
    lecture = lectures[clip["lecture_id"]]
    full_audio = AUDIO_DIR / f"{video_id(lecture['url'])}.wav"
    if not full_audio.exists():
        full_audio = download_audio(lecture["url"])
    CLIP_DIR.mkdir(parents=True, exist_ok=True)
    return make_clip(full_audio, clip["start"], clip["duration"], CLIP_DIR / f"{clip['clip_id']}.wav")


def transcribe_timed(model, clip_path: Path) -> tuple[list[dict], float]:
    """Return (segments, seconds). Whisper decodes lazily, so the timer must cover reading all segments."""
    t0 = time.time()
    segments, _info = model.transcribe(str(clip_path), beam_size=5, vad_filter=True)
    segs = [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segments]
    return segs, time.time() - t0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS, help="default: tiny base small")
    args = parser.parse_args()

    clips = json.loads(CLIPS_FILE.read_text(encoding="utf-8"))
    lectures = {l["lecture_id"]: l for l in json.loads(LECTURES_FILE.read_text(encoding="utf-8"))}
    unknown = [c["lecture_id"] for c in clips if c["lecture_id"] not in lectures]
    if unknown:
        print(f"Clips refer to lectures that are not in lectures.json: {sorted(set(unknown))}")
        return 2

    print("Reference windows (what Bhavya should transcribe by ear):")
    for c in clips:
        url = lectures[c["lecture_id"]]["url"].split("?")[0]
        print(f"  {c['clip_id']}: {mmss(c['start'])}-{mmss(c['start'] + c['duration'])}  {url}?t={int(c['start'])}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clip_paths = {}
    for model_name in args.models:
        todo = [c for c in clips if not (OUT_DIR / f"{c['clip_id']}_{model_name}.json").exists()]
        if not todo:
            print(f"\n[{model_name}] all clips already done, skipping")
            continue
        from faster_whisper import WhisperModel  # imported here so --help works without it

        print(f"\n[{model_name}] loading model (the first time it downloads)...")
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        for c in todo:
            if c["clip_id"] not in clip_paths:
                clip_paths[c["clip_id"]] = prepare_clip(c, lectures)
            segs, secs = transcribe_timed(model, clip_paths[c["clip_id"]])
            result = {
                "clip_id": c["clip_id"], "lecture_id": c["lecture_id"], "model": model_name,
                "start": c["start"], "duration": c["duration"],
                "seconds_to_transcribe": round(secs, 2),
                "speed_x_realtime": round(c["duration"] / secs, 2),
                "text": " ".join(s["text"] for s in segs),
                "segments": segs,  # times are relative to the start of the clip
            }
            (OUT_DIR / f"{c['clip_id']}_{model_name}.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"  {c['clip_id']}: {len(segs)} segments, {secs:.0f}s ({result['speed_x_realtime']}x realtime)")

    # Summary table, read back from the saved files so cached runs are included
    print("\nModel   clips   avg speed (x realtime)")
    for model_name in args.models:
        files = [OUT_DIR / f"{c['clip_id']}_{model_name}.json" for c in clips]
        results = [json.loads(f.read_text(encoding="utf-8")) for f in files if f.exists()]
        if results:
            audio = sum(r["duration"] for r in results)
            secs = sum(r["seconds_to_transcribe"] for r in results)
            print(f"{model_name:<7} {len(results):<7} {audio / secs:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
