"""
Caption generator — cinematic word-level karaoke captions.

Style: Montserrat Bold, large text, NO background box.
  - Inactive words: white with thick black outline + subtle drop shadow
  - Active (spoken) word: bold yellow with glow/outline — pops off screen
  - Smooth karaoke timing from Whisper word timestamps
"""
import os
import sys
import subprocess
from pathlib import Path
from dataclasses import dataclass
from typing import List

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import (
    ASSETS_DIR, FONTS_DIR, FONT_PATH, FONT_URL, FONT_URLS,
    CAPTION_MAX_WORDS, CAPTION_MAX_DURATION, CAPTION_PAUSE_THRESHOLD,
)

WHISPER_AVAILABLE = False
try:
    from faster_whisper import WhisperModel
    WHISPER_AVAILABLE = True
except ImportError:
    pass


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class CaptionBlock:
    words: List[Word]
    start: float
    end: float


# ── Font download ─────────────────────────────────────────────────────────────

def download_font():
    if FONT_PATH.exists() and FONT_PATH.stat().st_size > 20000:
        return
    print(f"  [caption_generator] Downloading {FONT_PATH.name}...")
    import requests, shutil

    for url in FONT_URLS:
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and len(r.content) > 20000:
                FONT_PATH.write_bytes(r.content)
                print(f"  [caption_generator] Font saved ({FONT_PATH.stat().st_size//1024}KB)")
                return
        except Exception as e:
            print(f"  [caption_generator] Font URL failed: {e}")

    # System font fallback
    for candidate in [Path("C:/Windows/Fonts/impact.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")]:
        if candidate.exists():
            shutil.copy(candidate, FONT_PATH)
            print(f"  [caption_generator] Using system font: {candidate.name}")
            return

    raise RuntimeError("Could not obtain a font file for captions.")


def _install_font_to_user_dir():
    """Install font to Windows user fonts dir for DirectWrite/libass lookup."""
    import shutil, os
    user_fonts = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"
    user_fonts.mkdir(parents=True, exist_ok=True)
    dest = user_fonts / FONT_PATH.name
    if not dest.exists() and FONT_PATH.exists():
        shutil.copy(FONT_PATH, dest)


# ── Audio concat ──────────────────────────────────────────────────────────────

def _combine_audio(scene_mp3_paths: List[Path], output_path: Path):
    missing = [p for p in scene_mp3_paths if not p.exists()]
    if missing:
        raise RuntimeError(
            f"Cannot combine audio — {len(missing)} voice file(s) missing:\n"
            + "\n".join(f"  {p}" for p in missing)
            + "\n  Tip: check antivirus quarantine or re-run the pipeline."
        )
    list_file = ASSETS_DIR / "concat_list.txt"
    with open(list_file, "w", encoding="utf-8") as f:
        for p in scene_mp3_paths:
            f.write(f"file '{p.resolve()}'\n")
    result = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0",
         "-i", str(list_file), "-c", "copy", str(output_path)],
        capture_output=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(f"audio concat failed: {result.stderr}")


# ── Transcription ─────────────────────────────────────────────────────────────

def _transcribe(audio_path: Path) -> List[Word]:
    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(audio_path), word_timestamps=True)
    words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                text = w.word.strip()
                if text:
                    words.append(Word(text=text, start=w.start, end=w.end))
    return words


def _timing_fallback(scenes: list, durations: list, hook: str) -> List[Word]:
    words, t = [], 0.0
    for i, (scene, dur) in enumerate(zip(scenes, durations)):
        narration = (hook + "  " + scene["narration"]) if i == 0 else scene["narration"]
        tokens = narration.split()
        if not tokens:
            t += dur
            continue
        pw = dur / len(tokens)
        for tok in tokens:
            words.append(Word(tok, t, t + pw))
            t += pw
    return words


# ── Word grouping ─────────────────────────────────────────────────────────────

def _group(words: List[Word]) -> List[CaptionBlock]:
    blocks, group = [], []
    for word in words:
        if not word.text:
            continue
        break_now = (
            len(group) >= CAPTION_MAX_WORDS
            or (group and word.start - group[-1].end > CAPTION_PAUSE_THRESHOLD)
            or (group and word.end - group[0].start > CAPTION_MAX_DURATION)
        )
        if break_now and group:
            blocks.append(CaptionBlock(group, group[0].start, group[-1].end))
            group = []
        group.append(word)
    if group:
        blocks.append(CaptionBlock(group, group[0].start, group[-1].end))
    return blocks


# ── ASS time formatting ───────────────────────────────────────────────────────

def _t(s: float) -> str:
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = int(s % 60)
    cs = int((s % 1) * 100)
    return f"{h}:{m:02d}:{sec:02d}.{cs:02d}"


# ── ASS file builder — cinematic karaoke style ────────────────────────────────

def build_ass_style(global_style: dict):
    """Build ASS Default + Highlight style lines from global_style dict."""
    font_name = global_style.get("font_choice", "Poppins Bold")
    size = global_style.get("caption_size", 130)
    color_spoken_hex = global_style.get("caption_color_spoken", "#FFD700")
    color_unspoken_hex = global_style.get("caption_color_unspoken", "#FFFFFF")
    position = global_style.get("caption_position", "lower_third")

    def hex_to_ass(h: str) -> str:
        h = h.lstrip("#")
        if len(h) != 6:
            h = "FFFFFF"
        r, g, b = h[0:2], h[2:4], h[4:6]
        return f"&H00{b}{g}{r}"

    if position == "lower_third":
        alignment, margin_v = 2, 320   # 320px from bottom clears YouTube Shorts UI
    elif position == "upper_third":
        alignment, margin_v = 8, 160
    else:  # center
        alignment, margin_v = 5, 0

    spoken_ass   = hex_to_ass(color_spoken_hex)
    unspoken_ass = hex_to_ass(color_unspoken_hex)
    outline_col  = "&H00000000"  # black outline
    back_col     = "&H00000000"  # fully transparent — no box

    # BorderStyle=1: outline+shadow only, no background box
    # Outline=8: thick black stroke keeps text readable on any background
    # Shadow=2: subtle drop shadow for depth
    default_style = (
        f"Style: Default,{font_name},{size},{unspoken_ass},{spoken_ass},"
        f"{outline_col},{back_col},-1,0,0,0,100,100,1.5,0,1,8,2,"
        f"{alignment},100,100,{margin_v},1"
    )
    highlight_style = (
        f"Style: Highlight,{font_name},{size},{spoken_ass},{spoken_ass},"
        f"{outline_col},{back_col},-1,0,0,0,100,100,1.5,0,1,8,2,"
        f"{alignment},100,100,{margin_v},1"
    )
    return default_style, highlight_style, alignment, margin_v


def _build_ass(blocks: List[CaptionBlock], global_style: dict = None) -> str:
    """
    Modern YouTube Shorts style — one word at a time, ALL CAPS.
    Font, color, and position driven by global_style from DeepSeek.
    """
    gs = global_style or {}
    default_style, highlight_style, alignment, margin_v = build_ass_style(gs)

    # Position tag: for alignment 5 (center) use \an5 with no pos override;
    # for 2 (bottom) or 8 (top) use \an tag and let margin_v control position.
    if alignment == 5:
        pos_tag = "{\\an5}"
    elif alignment == 8:
        pos_tag = "{\\an8}"
    else:
        pos_tag = "{\\an2}"

    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        default_style,
        highlight_style,
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    for block in blocks:
        s, e = _t(block.start), _t(block.end)
        text = " ".join(w.text.upper() for w in block.words)
        full_line = pos_tag + text
        lines.append(f"Dialogue: 0,{s},{e},Default,,0,0,0,,{full_line}")

    return "\n".join(lines) + "\n"


# ── Main entry ────────────────────────────────────────────────────────────────

def generate_captions(scenes: list, durations: list, hook: str, global_style: dict = None) -> Path:
    download_font()
    _install_font_to_user_dir()

    combined = ASSETS_DIR / "combined_narration.mp3"
    mp3_paths = [ASSETS_DIR / f"scene_{s['scene_number']}_voice.mp3" for s in scenes]
    _combine_audio(mp3_paths, combined)

    print("  [caption_generator] Transcribing with Whisper...")
    if WHISPER_AVAILABLE:
        try:
            words = _transcribe(combined)
            print(f"  [caption_generator] {len(words)} words transcribed")
        except Exception as e:
            print(f"  [caption_generator] Whisper failed ({e}), using timing fallback")
            words = _timing_fallback(scenes, durations, hook)
    else:
        words = _timing_fallback(scenes, durations, hook)

    blocks = _group(words)
    print(f"  [caption_generator] {len(blocks)} caption blocks")

    ass_content = _build_ass(blocks, global_style or {})
    ass_path = ASSETS_DIR / "captions.ass"
    ass_path.write_text(ass_content, encoding="utf-8")

    return ass_path
