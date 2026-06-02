"""
Voice generator — quality-ordered pipeline:
  1. ElevenLabs  (best quality, emotional, free 10k chars/month)
  2. Kokoro ONNX (local, free, good quality — fallback)
  3. Edge TTS    (Microsoft, free, decent — last resort)
  4. Silence     (absolute fallback)
"""
import os
import sys
import subprocess
import asyncio
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import ASSETS_DIR
from dotenv import load_dotenv
load_dotenv()

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")

# ElevenLabs premade voice — Sarah (mature, reassuring, confident) works on free tier
ELEVENLABS_VOICE_ID = "EXAVITQu4vr4xnSDxMaL"  # Sarah — premade, free tier compatible

KOKORO_AVAILABLE = False
try:
    from kokoro_onnx import Kokoro
    import soundfile as sf
    KOKORO_AVAILABLE = True
except ImportError:
    pass

EDGE_TTS_AVAILABLE = False
try:
    import edge_tts
    EDGE_TTS_AVAILABLE = True
except ImportError:
    pass


def _run(args: list) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, encoding="utf-8", errors="replace")


def _get_duration(path: Path) -> float:
    r = _run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
               "-of", "csv=p=0", str(path)])
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {r.stderr}")
    return float(r.stdout.strip())


def _to_mp3(wav: Path, mp3: Path):
    r = _run(["ffmpeg", "-y", "-i", str(wav), "-q:a", "2", str(mp3)])
    if r.returncode != 0:
        raise RuntimeError(f"wav->mp3 failed: {r.stderr}")


def _silence(duration: float, mp3: Path) -> float:
    r = _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
               "-t", str(duration), "-q:a", "2", str(mp3)])
    if r.returncode != 0:
        raise RuntimeError(f"silence gen failed: {r.stderr}")
    return duration


# ── ElevenLabs ───────────────────────────────────────────────────────────────

def _elevenlabs(text: str, mp3: Path) -> float:
    if not ELEVENLABS_API_KEY:
        raise RuntimeError("No ElevenLabs API key")

    import requests as _req
    resp = _req.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}/stream",
        headers={
            "xi-api-key": ELEVENLABS_API_KEY,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        json={
            "text": text,
            "model_id": "eleven_turbo_v2_5",   # fastest + highest quality free model
            "voice_settings": {
                "stability": 0.45,             # lower = more expressive variation
                "similarity_boost": 0.80,
                "style": 0.35,                 # adds emotional expressiveness
                "use_speaker_boost": True,
            },
        },
        stream=True,
        timeout=60,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"ElevenLabs HTTP {resp.status_code}: {resp.text[:200]}")

    with open(mp3, "wb") as f:
        for chunk in resp.iter_content(chunk_size=4096):
            f.write(chunk)

    return _get_duration(mp3)


# ── Kokoro ───────────────────────────────────────────────────────────────────

def _kokoro(text: str, wav: Path, mp3: Path) -> float:
    kokoro = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
    samples, sr = kokoro.create(text, voice="af_heart", speed=0.92, lang="en-us")
    sf.write(str(wav), samples, sr)
    _to_mp3(wav, mp3)
    return _get_duration(mp3)


# ── Edge TTS ─────────────────────────────────────────────────────────────────

async def _edge_async(text: str, mp3: Path):
    clean = text.encode("ascii", errors="replace").decode("ascii")
    comm = edge_tts.Communicate(clean, voice="en-US-AriaNeural", rate="-3%", pitch="+0Hz")
    await comm.save(str(mp3))


def _edge(text: str, mp3: Path) -> float:
    asyncio.run(_edge_async(text, mp3))
    return _get_duration(mp3)


# ── Post-processing: normalize audio level ────────────────────────────────────

def _normalize(mp3: Path):
    """Apply loudnorm. Uses shutil.move for reliable Windows rename."""
    import shutil as _shutil
    tmp = mp3.with_name(mp3.stem + "_norm.mp3")
    r = _run([
        "ffmpeg", "-y", "-i", str(mp3),
        "-af", "loudnorm=I=-16:LRA=11:TP=-1.5",
        "-q:a", "2", str(tmp),
    ])
    if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 1000:
        try:
            _shutil.move(str(tmp), str(mp3))
        except Exception:
            # Move failed — keep original, clean up tmp
            tmp.unlink(missing_ok=True)
    else:
        tmp.unlink(missing_ok=True)
    # Safety: original must still exist
    if not mp3.exists():
        raise RuntimeError(f"Voice file lost during normalization: {mp3}")


# ── Main entry ────────────────────────────────────────────────────────────────

def generate_voiceover(scenes: list, hook: str) -> list:
    durations = []

    for scene in scenes:
        n = scene["scene_number"]
        narration = scene["narration"]
        if n == 1:
            narration = hook + "  " + narration  # double space = slight pause after hook

        wav_path = ASSETS_DIR / f"scene_{n}_voice.wav"
        mp3_path = ASSETS_DIR / f"scene_{n}_voice.mp3"

        print(f"  [voice_generator] Scene {n}: {len(narration)} chars...")

        duration = None

        # 1. ElevenLabs
        if ELEVENLABS_API_KEY:
            try:
                duration = _elevenlabs(narration, mp3_path)
                print(f"  [voice_generator] Scene {n}: ElevenLabs -> {duration:.2f}s")
            except Exception as e:
                print(f"  [voice_generator] Scene {n}: ElevenLabs failed ({e})")

        # 2. Kokoro
        if duration is None and KOKORO_AVAILABLE:
            try:
                duration = _kokoro(narration, wav_path, mp3_path)
                print(f"  [voice_generator] Scene {n}: Kokoro -> {duration:.2f}s")
            except Exception as e:
                print(f"  [voice_generator] Scene {n}: Kokoro failed ({type(e).__name__})")

        # 3. Edge TTS
        if duration is None and EDGE_TTS_AVAILABLE:
            try:
                duration = _edge(narration, mp3_path)
                print(f"  [voice_generator] Scene {n}: Edge TTS -> {duration:.2f}s")
            except Exception as e:
                print(f"  [voice_generator] Scene {n}: Edge TTS failed ({e})")

        # 4. Silence
        if duration is None:
            print(f"  [voice_generator] Scene {n}: all TTS failed, using silence")
            duration = _silence(10.0, mp3_path)

        # Normalize audio level
        try:
            _normalize(mp3_path)
        except Exception as e:
            print(f"  [voice_generator] Scene {n}: normalize warning ({e})")

        # Verify file exists before moving on — fail fast with clear message
        if not mp3_path.exists() or mp3_path.stat().st_size < 100:
            raise RuntimeError(
                f"Voice file missing or empty after generation: {mp3_path}\n"
                "  Check: antivirus quarantine, disk space, or file permissions."
            )

        durations.append(duration)

    return durations
