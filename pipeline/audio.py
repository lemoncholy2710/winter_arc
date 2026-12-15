"""Download lecture audio and cut short test clips.

Usage:
    python -m pipeline.audio "<youtube url>"              # full audio -> data/audio/<id>.wav
    python -m pipeline.audio "<youtube url>" --clip 120   # also cut the first 120 seconds
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

AUDIO_DIR = Path("data/audio")


def ffmpeg_exe() -> str:
    """Use ffmpeg from PATH if there is one, else the copy bundled with `imageio-ffmpeg`.

    The bundled copy means nobody has to install ffmpeg or fix their PATH by hand.
    """
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def download_audio(url: str, out_dir: Path = AUDIO_DIR) -> Path:
    """Download a video's audio as WAV. Skips the download if it already exists."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ytdlp = [sys.executable, "-m", "yt_dlp"]
    video_id = subprocess.run(
        ytdlp + ["--get-id", url], capture_output=True, text=True, check=True
    ).stdout.strip()
    out_path = out_dir / f"{video_id}.wav"
    if out_path.exists():
        return out_path
    subprocess.run(
        ytdlp + ["--ffmpeg-location", ffmpeg_exe(), "-x", "--audio-format", "wav",
                 "-o", str(out_dir / "%(id)s.%(ext)s"), url],
        check=True,
    )
    return out_path


def make_clip(src: Path, start: float = 0, duration: float = 120, dst: Path | None = None) -> Path:
    """Cut `duration` seconds starting at `start` into a mono 16 kHz WAV (what Whisper expects)."""
    src = Path(src)
    dst = Path(dst) if dst else src.with_name(f"{src.stem}_clip{int(duration)}s.wav")
    subprocess.run(
        [ffmpeg_exe(), "-y", "-loglevel", "error", "-ss", str(start), "-t", str(duration),
         "-i", str(src), "-ac", "1", "-ar", "16000", str(dst)],
        check=True,
    )
    return dst


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--clip", type=float, help="also cut a clip of this many seconds from the start")
    args = parser.parse_args()

    audio = download_audio(args.url)
    print(f"Audio: {audio}")
    if args.clip:
        print(f"Clip:  {make_clip(audio, 0, args.clip)}")
