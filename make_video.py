import argparse
import time
import os
import sys
import shutil
import subprocess
import io
from pathlib import Path

# Force UTF-8 I/O on Windows to prevent charmap codec errors with special characters
os.environ["PYTHONIOENCODING"] = "utf-8"
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass

# Refresh PATH so FFmpeg installed via winget/choco is found in same session
_machine_path = os.environ.get("PATH", "")
try:
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment") as k:
        _machine_path = winreg.QueryValueEx(k, "PATH")[0]
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment") as k:
        try:
            _user_path = winreg.QueryValueEx(k, "PATH")[0]
        except FileNotFoundError:
            _user_path = ""
    os.environ["PATH"] = _machine_path + ";" + _user_path + ";" + os.environ.get("PATH", "")
except Exception:
    pass

sys.path.insert(0, os.path.dirname(__file__))

from config import ASSETS_DIR, OUTPUT_DIR, FONT_PATH, FONT_URL
from steps import script_writer, image_fetcher, voice_generator, caption_generator, music_handler, video_assembler, uploader


def log(step: int, message: str):
    print(f"[{time.strftime('%H:%M:%S')}] STEP {step}: {message}")


def download_all_fonts():
    import re as _re
    import requests as _req
    from config import FONTS, FONT_FILENAMES

    # Google Fonts CSS API family names for fallback (old IE UA returns TTF URLs)
    _CSS_API_NAMES = {
        "Montserrat Bold": "Montserrat:700",
        "Oswald Bold":     "Oswald:700",
        "Raleway Bold":    "Raleway:700",
        "Poppins Bold":    "Poppins:700",
        "Exo Bold":        "Exo+2:700",
        "Nunito Black":    "Nunito:900",
        "Archivo Black":   "Archivo+Black",
        "Bebas Neue":      "Bebas+Neue",
        "Anton":           "Anton",
        "Lobster":         "Lobster",
        "Pacifico":        "Pacifico",
        "Righteous":       "Righteous",
    }
    # Safari 5 UA — Google Fonts returns WOFF (FreeType supports WOFF by magic bytes)
    _HEADERS_OLD_IE = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_6_8) AppleWebKit/534.59.10 (KHTML, like Gecko) Version/5.1.9 Safari/534.59.10"}

    font_dir = ASSETS_DIR / "fonts"
    font_dir.mkdir(parents=True, exist_ok=True)

    for font_name, url in FONTS.items():
        filename = FONT_FILENAMES[font_name]
        dest = font_dir / filename
        if dest.exists() and dest.stat().st_size > 10000:
            continue
        downloaded = False
        # Try primary GitHub URL
        try:
            r = _req.get(url, timeout=20)
            if r.status_code == 200 and len(r.content) > 10000:
                dest.write_bytes(r.content)
                print(f"  [Fonts] Downloaded: {font_name}")
                downloaded = True
        except Exception:
            pass
        # Fallback: Google Fonts CSS API with old IE user-agent (returns TTF)
        if not downloaded and font_name in _CSS_API_NAMES:
            try:
                family = _CSS_API_NAMES[font_name]
                css = _req.get(
                    f"https://fonts.googleapis.com/css?family={family}",
                    headers=_HEADERS_OLD_IE, timeout=15,
                ).text
                font_urls = _re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", css)
                if font_urls:
                    r2 = _req.get(font_urls[0], timeout=20)
                    ct2 = r2.headers.get("content-type", "")
                    if r2.status_code == 200 and len(r2.content) > 10000 and "html" not in ct2:
                        dest.write_bytes(r2.content)
                        print(f"  [Fonts] Downloaded (CSS API): {font_name}")
                        downloaded = True
            except Exception as e:
                pass
        if not downloaded:
            print(f"  [Fonts] Could not download: {font_name} (will use fallback)")


def check_ffmpeg():
    result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
    if result.returncode != 0:
        print("\n[ERROR] FFmpeg not found.")
        print("  Install FFmpeg:")
        print("  Windows: winget install ffmpeg  OR  choco install ffmpeg")
        print("  Mac:     brew install ffmpeg")
        print("  Linux:   sudo apt install ffmpeg")
        sys.exit(1)
    version_line = result.stdout.split("\n")[0]
    print(f"[ffmpeg] {version_line}")


def cleanup_assets():
    for f in ASSETS_DIR.iterdir():
        if f.is_file():
            try:
                f.unlink()
            except Exception:
                pass
    print("[cleanup] Temporary assets removed.")


def _save_metadata(video_path: Path, script: dict) -> Path:
    tags = script.get("tags", [])
    tag_str = ", ".join(tags)
    hashtags = " ".join(f"#{t.replace(' ', '')}" for t in tags if t)

    description = script.get("description", "")
    if "#Shorts" not in description:
        description = description.rstrip() + "\n\n#Shorts #Reels " + hashtags

    lines = [
        "=" * 60,
        "UPLOAD METADATA  (YouTube Shorts / Instagram Reels / TikTok)",
        "=" * 60,
        "",
        "TITLE",
        "-----",
        script.get("title", ""),
        "",
        "DESCRIPTION",
        "-----------",
        description,
        "",
        "TAGS  (paste into YouTube / TikTok tags)",
        "-----",
        tag_str,
        "",
        "CATEGORY (YouTube)",
        "------------------",
        "Howto & Style  (id: 26)  — or switch to Motivation/Education as needed",
        "",
        "SETTINGS",
        "--------",
        "Made for kids: No",
        "Visibility:    Public",
        "Format:        Vertical 1080x1920 — ready for YouTube Shorts, Instagram Reels, TikTok, Facebook Reels",
        "",
        "=" * 60,
    ]

    metadata_path = video_path.with_suffix(".txt")
    metadata_path.write_text("\n".join(lines), encoding="utf-8")
    return metadata_path


def main():
    parser = argparse.ArgumentParser(description="ReelsKit Engine — YouTube Shorts / Instagram Reels / TikTok")
    parser.add_argument("topic", help="Video topic (e.g. '7 ways to stay motivated')")
    parser.add_argument("--scenes", type=int, default=6, help="Number of scenes (default: 6, ~50s total)")
    parser.add_argument("--upload", action="store_true", help="Upload to YouTube after rendering")
    parser.add_argument("--keep-assets", action="store_true", help="Keep temporary asset files")
    args = parser.parse_args()

    start_time = time.time()
    print(f"\n{'='*60}")
    print(f"  ReelsKit Engine — 1080x1920 — Shorts / Reels / TikTok")
    print(f"  Topic: {args.topic}")
    print(f"  Scenes: {args.scenes}")
    print(f"{'='*60}\n")

    check_ffmpeg()

    log(0, "Downloading fonts...")
    download_all_fonts()

    log(1, "Writing script...")
    script = script_writer.write_script(args.topic, num_scenes=args.scenes)
    gs = script.get("global_style", {})
    print(f"  Title:      {script['title']}")
    print(f"  Hook:       {script['hook']}")
    print(f"  Font:       {gs.get('font_choice')} — {gs.get('font_reasoning','')}")
    print(f"  Grade:      {gs.get('color_grade')} | Music: {gs.get('music_mood')} | Transition: {gs.get('transition_style')}")

    log(2, "Generating voiceover...")
    durations = voice_generator.generate_voiceover(script["scenes"], script["hook"])
    total_duration = sum(durations)
    print(f"  Total duration: {total_duration:.1f}s ({total_duration/60:.1f} min)")

    log(3, "Fetching scene backgrounds...")
    bg_paths, bg_types = [], []
    for i, scene in enumerate(script["scenes"]):
        bg_path, bg_type = image_fetcher.fetch_scene_background(
            scene, scene["scene_number"], str(ASSETS_DIR), durations[i]
        )
        bg_paths.append(bg_path)
        bg_types.append(bg_type)
    video_count = bg_types.count("video")
    image_count = bg_types.count("image")
    print(f"  Backgrounds: {video_count} video, {image_count} image")

    log(4, "Preparing background music...")
    music_path = music_handler.get_music(total_duration, gs.get("music_mood", "uplifting"))

    log(5, "Generating captions...")
    ass_path = caption_generator.generate_captions(script["scenes"], durations, script["hook"], gs)

    log(6, "Assembling video...")
    final_path = video_assembler.assemble_final_video(
        scenes=script["scenes"],
        durations=durations,
        music_path=music_path,
        ass_path=ass_path,
        title=script["title"],
        bg_paths=bg_paths,
        bg_types=bg_types,
        global_style=gs,
    )

    log(7, "Saving YouTube metadata...")
    metadata_path = _save_metadata(final_path, script)

    youtube_url = None
    if args.upload:
        log(8, "Uploading to YouTube...")
        youtube_url = uploader.upload_to_youtube(final_path, script)

    if not args.keep_assets:
        cleanup_assets()

    elapsed = time.time() - start_time
    file_size_mb = final_path.stat().st_size / (1024 * 1024)

    print(f"\n{'='*60}")
    print(f"  DONE in {elapsed:.0f}s ({elapsed/60:.1f} min)")
    print(f"  Video:      {final_path}")
    print(f"  Metadata:   {metadata_path}")
    print(f"  Size:       {file_size_mb:.1f} MB")
    print(f"  Font:       {gs.get('font_choice','?')}")
    print(f"  Grade:      {gs.get('color_grade','?')}  |  Music: {gs.get('music_mood','?')}  |  Transition: {gs.get('transition_style','?')}")
    print(f"  Scenes:     {video_count} video bg + {image_count} image bg")
    if youtube_url:
        print(f"  YouTube:    {youtube_url}")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
