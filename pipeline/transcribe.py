"""Transcribe an audio file with faster-whisper and print timestamped segments.

Usage:
    python -m pipeline.transcribe data/audio/<clip>.wav
    python -m pipeline.transcribe data/audio/<clip>.wav --model small
"""
import argparse
import time

from faster_whisper import WhisperModel


def transcribe(audio_path, model_size: str = "base") -> list[dict]:
    """Return a list of {"start", "end", "text"} segments (times in seconds)."""
    # CPU + int8 runs on any laptop. On a Colab/Kaggle GPU use device="cuda", compute_type="float16".
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _info = model.transcribe(str(audio_path), beam_size=5, vad_filter=True)
    return [
        {"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()}
        for s in segments
    ]


def fmt(seconds: float) -> str:
    return f"{int(seconds // 60):02d}:{seconds % 60:04.1f}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("audio")
    parser.add_argument("--model", default="base", help="tiny, base, small, ... (default: base)")
    args = parser.parse_args()

    t0 = time.time()
    segments = transcribe(args.audio, args.model)
    for seg in segments:
        print(f"[{fmt(seg['start'])} -> {fmt(seg['end'])}] {seg['text']}")
    print(f"\n{len(segments)} segments in {time.time() - t0:.1f}s with model '{args.model}'")
