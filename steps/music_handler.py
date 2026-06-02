import os
import sys
import random
import subprocess
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import ASSETS_DIR, MUSIC_POOLS

import requests

# Known-good fallback URLs (confirmed working)
MUSIC_OPTIONS = [
    "https://cdn.pixabay.com/download/audio/2022/05/27/audio_1808fbf07a.mp3",
    "https://cdn.pixabay.com/download/audio/2021/11/25/audio_5e84e47b2d.mp3",
    "https://cdn.pixabay.com/download/audio/2022/10/25/audio_946bc4d8ae.mp3",
]


def pick_music_track(music_mood: str = "uplifting") -> str:
    pool = MUSIC_POOLS.get(music_mood, MUSIC_POOLS["uplifting"])
    return random.choice(pool)

MUSIC_PATH = ASSETS_DIR / "background_music.mp3"


def _is_valid_mp3(path: Path) -> bool:
    if not path.exists() or path.stat().st_size < 50000:
        return False
    result = subprocess.run(
        ["ffprobe", "-v", "quiet", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    try:
        duration = float(result.stdout.strip())
        return duration > 5.0
    except (ValueError, AttributeError):
        return False


def _download_music(url: str, dest: Path) -> bool:
    delays = [3, 6, 12]
    for i, delay in enumerate(delays):
        try:
            resp = requests.get(url, timeout=45, stream=True)
            if resp.status_code == 200:
                with open(dest, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=8192):
                        f.write(chunk)
                if _is_valid_mp3(dest):
                    return True
                dest.unlink(missing_ok=True)
            else:
                print(f"  [music_handler] HTTP {resp.status_code} (attempt {i+1}/3)")
        except requests.RequestException as e:
            print(f"  [music_handler] Request error (attempt {i+1}/3): {e}")

        if i < len(delays) - 1:
            import time
            time.sleep(delay)

    return False


def _generate_silent_music(duration: float, dest: Path):
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", str(duration),
            "-q:a", "2",
            str(dest),
        ],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


def get_music(total_duration: float = 120.0, music_mood: str = "uplifting") -> Path:
    if _is_valid_mp3(MUSIC_PATH):
        print(f"  [music_handler] Using cached music: {MUSIC_PATH}")
        return MUSIC_PATH

    # Build URL list: mood pool first, then known-good fallbacks
    mood_url = pick_music_track(music_mood)
    urls = [mood_url] + [u for u in MUSIC_OPTIONS if u != mood_url]

    for url in urls:
        print(f"  [music_handler] Downloading music ({music_mood})...")
        if _download_music(url, MUSIC_PATH):
            print(f"  [music_handler] Music downloaded: {MUSIC_PATH}")
            return MUSIC_PATH

    print("  [music_handler] All music sources failed, generating silence")
    _generate_silent_music(total_duration + 10, MUSIC_PATH)
    return MUSIC_PATH
