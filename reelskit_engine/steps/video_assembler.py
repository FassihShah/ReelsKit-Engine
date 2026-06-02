import os
import sys
import subprocess
import re
from pathlib import Path
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import ASSETS_DIR, OUTPUT_DIR, FONTS_DIR, VIDEO_FPS, VIDEO_CRF, NARRATION_VOLUME, MUSIC_VOLUME


# Fallback color grade (used when global_style not provided)
COLOR_GRADE = (
    "eq=contrast=1.05:brightness=0.02:saturation=1.15:gamma=1.02,"
    "curves=r='0/0 0.5/0.52 1/1':g='0/0 0.5/0.505 1/1':b='0/0 0.5/0.495 1/0.97'"
)


def get_zoompan_filter(visual_style: str, frames: int) -> str:
    f = str(frames)
    styles = {
        "zoom_in":   f"zoompan=z='1.0+0.55*(on/{f})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f}:s=1080x1920",
        "zoom_out":  f"zoompan=z='1.55-0.55*(on/{f})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f}:s=1080x1920",
        "pan_left":  f"zoompan=z=1.25:x='iw/2-(iw/zoom/2)+(on/{f})*(iw*0.12)':y='ih/2-(ih/zoom/2)':d={f}:s=1080x1920",
        "pan_right": f"zoompan=z=1.25:x='iw/2-(iw/zoom/2)-(on/{f})*(iw*0.12)':y='ih/2-(ih/zoom/2)':d={f}:s=1080x1920",
        "pan_up":    f"zoompan=z=1.25:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)+(on/{f})*(ih*0.1)':d={f}:s=1080x1920",
        "slow_zoom": f"zoompan=z='1.0+0.22*(on/{f})':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f}:s=1080x1920",
    }
    return styles.get(visual_style, styles["slow_zoom"])


def build_scene_filter(visual_style: str, frames: int, color_grade: str) -> str:
    from config import COLOR_GRADES
    zoompan = get_zoompan_filter(visual_style, frames)
    grade = COLOR_GRADES.get(color_grade, COLOR_GRADE)
    return f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zoompan},{grade},fps=30,format=yuv420p"


def get_xfade_args(transition_style: str, offset: float, duration: float = 0.1):
    if transition_style == "crossfade":
        return f"xfade=transition=fade:duration={duration}:offset={offset:.4f}"
    elif transition_style == "wipe":
        direction = "wipeleft" if int(offset * 10) % 2 == 0 else "wiperight"
        return f"xfade=transition={direction}:duration={duration}:offset={offset:.4f}"
    elif transition_style == "zoom_cut":
        return None  # simple concat, no xfade
    elif transition_style == "black_cut":
        return f"xfade=transition=fadeblack:duration=0.18:offset={offset:.4f}"
    return f"xfade=transition=fade:duration={duration}:offset={offset:.4f}"


def pick_music_track(music_mood: str = "uplifting") -> str:
    import random as _random
    from config import MUSIC_POOLS
    pool = MUSIC_POOLS.get(music_mood, MUSIC_POOLS["uplifting"])
    return _random.choice(pool)


def _run_ffmpeg(args: list, step_desc: str):
    result = subprocess.run(
        ["ffmpeg", "-y"] + args,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg failed during '{step_desc}':\n{result.stderr[-2000:]}")
    return result


def _sanitize_title(title: str) -> str:
    sanitized = re.sub(r'[<>:"/\\|?*]', '', title)
    sanitized = re.sub(r'\s+', '_', sanitized.strip())
    return sanitized[:60]


def build_scene_videos(
    scenes: list,
    durations: list,
    bg_paths: list = None,
    bg_types: list = None,
    color_grade: str = "warm",
) -> list:
    scene_video_paths = []

    for i, (scene, duration) in enumerate(zip(scenes, durations)):
        n = scene["scene_number"]
        output_path = ASSETS_DIR / f"scene_{n}_silent.mp4"
        frames = max(int(duration * VIDEO_FPS), 1)
        visual_style = scene.get("visual_style", "slow_zoom")

        bg_path = bg_paths[i] if bg_paths else str(ASSETS_DIR / f"scene_{n}_image.jpg")
        bg_type = bg_types[i] if bg_types else "image"

        print(f"  [video_assembler] Scene {n}: rendering {visual_style} ({bg_type}, {duration:.2f}s)...")

        if bg_type == "video":
            from config import COLOR_GRADES
            grade = COLOR_GRADES.get(color_grade, COLOR_GRADE)
            _run_ffmpeg(
                [
                    "-i", str(bg_path),
                    "-vf", f"{grade},fps={VIDEO_FPS},format=yuv420p",
                    "-t", str(duration),
                    "-an", "-c:v", "libx264", "-preset", "fast", "-crf", str(VIDEO_CRF),
                    str(output_path),
                ],
                f"scene {n} video bg render",
            )
        else:
            vf = build_scene_filter(visual_style, frames, color_grade)
            _run_ffmpeg(
                [
                    "-loop", "1", "-i", str(bg_path),
                    "-vf", vf,
                    "-t", str(duration),
                    "-an", "-c:v", "libx264", "-preset", "fast", "-crf", str(VIDEO_CRF),
                    str(output_path),
                ],
                f"scene {n} image render",
            )

        scene_video_paths.append(str(output_path))
        print(f"  [video_assembler] Scene {n}: rendered -> {output_path}")

    return scene_video_paths


def concat_scenes_with_crossfade(
    scene_video_paths: list,
    durations: list,
    transition_style: str = "crossfade",
) -> Path:
    output_path = ASSETS_DIR / "video_no_audio.mp4"
    n = len(scene_video_paths)

    if n == 1:
        import shutil
        shutil.copy(scene_video_paths[0], output_path)
        return output_path

    crossfade_duration = 0.1
    inputs = []
    for p in scene_video_paths:
        inputs += ["-i", p]

    # zoom_cut = hard cut, use concat demuxer approach
    if transition_style == "zoom_cut":
        list_file = ASSETS_DIR / "scene_list.txt"
        with open(list_file, "w", encoding="utf-8") as f:
            for p in scene_video_paths:
                f.write(f"file '{Path(p).resolve()}'\n")
        _run_ffmpeg(
            ["-f", "concat", "-safe", "0", "-i", str(list_file),
             "-c", "copy", str(output_path)],
            "scene concat (zoom_cut)",
        )
        return output_path

    xfade_chain = ""
    prev_label = "[0:v]"
    for i in range(1, n):
        offset = sum(durations[:i]) - crossfade_duration * i
        offset = max(0.01, offset)
        xfade_expr = get_xfade_args(transition_style, offset, crossfade_duration)
        if xfade_expr is None:
            xfade_expr = f"xfade=transition=fade:duration={crossfade_duration}:offset={offset:.4f}"
        curr_label = f"[v{i}]" if i < n - 1 else "[vout]"
        xfade_chain += f"{prev_label}[{i}:v]{xfade_expr}{curr_label};"
        prev_label = f"[v{i}]"

    _run_ffmpeg(
        inputs + [
            "-filter_complex", xfade_chain.rstrip(";"),
            "-map", "[vout]",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(VIDEO_CRF),
            "-pix_fmt", "yuv420p", str(output_path),
        ],
        "scene crossfade concat",
    )
    return output_path


def mix_audio(scenes: list, durations: list, music_path: Path, total_duration: float) -> Path:
    output_path = ASSETS_DIR / "mixed_audio.mp3"
    n = len(scenes)

    list_file = ASSETS_DIR / "narration_list.txt"
    with open(list_file, "w", encoding="utf-8") as f:
        for scene in scenes:
            mp3 = ASSETS_DIR / f"scene_{scene['scene_number']}_voice.mp3"
            f.write(f"file '{mp3.resolve()}'\n")

    narration_combined = ASSETS_DIR / "narration_combined.mp3"
    _run_ffmpeg(
        [
            "-f", "concat", "-safe", "0",
            "-i", str(list_file),
            "-c", "copy",
            str(narration_combined),
        ],
        "narration concat",
    )

    fade_out_start = max(0, total_duration - 2.5)
    fade_in_end = min(1.5, total_duration * 0.05)

    _run_ffmpeg(
        [
            "-i", str(narration_combined),
            "-stream_loop", "-1", "-i", str(music_path),
            "-filter_complex",
            (
                # Narration: normalize + slight compression for consistency
                f"[0:a]loudnorm=I=-14:LRA=7:TP=-2,volume={NARRATION_VOLUME}[narr];"
                # Music: trim, fade in/out, sidechaining duck under voice
                f"[1:a]atrim=0:{total_duration + 2},"
                f"afade=t=in:st=0:d={fade_in_end:.2f},"
                f"afade=t=out:st={fade_out_start:.2f}:d=2.5,"
                f"volume={MUSIC_VOLUME}[mus];"
                # Mix with narration at full, music ducked
                f"[narr][mus]amix=inputs=2:duration=first:weights=1 1[aout]"
            ),
            "-map", "[aout]",
            "-q:a", "2",
            "-t", str(total_duration),
            str(output_path),
        ],
        "audio mix",
    )
    return output_path


def assemble_final_video(
    scenes: list,
    durations: list,
    music_path: Path,
    ass_path: Path,
    title: str,
    bg_paths: list = None,
    bg_types: list = None,
    global_style: dict = None,
) -> Path:
    gs = global_style or {}
    color_grade = gs.get("color_grade", "warm")
    transition_style = gs.get("transition_style", "crossfade")

    total_duration = sum(durations)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    sanitized = _sanitize_title(title)
    final_path = OUTPUT_DIR / f"{sanitized}_{timestamp}.mp4"

    print("  [video_assembler] Building per-scene videos...")
    scene_video_paths = build_scene_videos(scenes, durations, bg_paths, bg_types, color_grade)

    print("  [video_assembler] Concatenating scenes with crossfades...")
    video_no_audio = concat_scenes_with_crossfade(scene_video_paths, durations, transition_style)

    print("  [video_assembler] Mixing narration + music...")
    mixed_audio = mix_audio(scenes, durations, music_path, total_duration)

    print("  [video_assembler] Burning captions and encoding final video...")

    fade_out_start = max(0, total_duration - 1.5)

    # FFmpeg ass= filter on Windows: \: drive-letter escaping is broken in many builds.
    # Workaround: copy ASS to a relative filename in cwd (no path, no colon, no spaces).
    import shutil as _shutil
    tmp_ass_name = "yt_captions_tmp.ass"
    _shutil.copy(ass_path, tmp_ass_name)

    # Install font to user fonts dir so libass/DirectWrite can find it by family name
    try:
        import os as _os
        _user_fonts = Path(_os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"
        _user_fonts.mkdir(parents=True, exist_ok=True)
        for _f in FONTS_DIR.glob("*.ttf"):
            _dest = _user_fonts / _f.name
            if not _dest.exists():
                _shutil.copy(_f, _dest)
    except Exception as _e:
        print(f"  [video_assembler] Font install warning: {_e}")

    try:
        _run_ffmpeg(
            [
                "-i", str(video_no_audio),
                "-i", str(mixed_audio),
                "-vf",
                (
                    f"fade=t=in:st=0:d=0.5,"
                    f"fade=t=out:st={fade_out_start:.2f}:d=1.5,"
                    f"ass={tmp_ass_name}:fontsdir=assets/fonts"
                ),
                "-map", "0:v",
                "-map", "1:a",
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", str(VIDEO_CRF),
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                "-t", str(total_duration),
                str(final_path),
            ],
            "final encode with captions",
        )
    except RuntimeError as e:
        print(f"  [video_assembler] Caption burn-in failed, retrying without captions...")
        _run_ffmpeg(
            [
                "-i", str(video_no_audio),
                "-i", str(mixed_audio),
                "-vf",
                (
                    f"fade=t=in:st=0:d=0.5,"
                    f"fade=t=out:st={fade_out_start:.2f}:d=1.5"
                ),
                "-map", "0:v",
                "-map", "1:a",
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", str(VIDEO_CRF),
                "-c:a", "aac",
                "-b:a", "192k",
                "-movflags", "+faststart",
                "-t", str(total_duration),
                str(final_path),
            ],
            "final encode without captions (fallback)",
        )
        print("  [video_assembler] NOTE: Video generated without burned-in captions.")
    finally:
        Path(tmp_ass_name).unlink(missing_ok=True)

    return final_path
