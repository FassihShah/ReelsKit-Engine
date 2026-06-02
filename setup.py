#!/usr/bin/env python3
"""
ReelsKit Engine — One-command setup
Run this once after cloning:  python setup.py
"""
import os
import sys
import shutil
import subprocess
import platform
from pathlib import Path

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR  = ASSETS_DIR / "fonts"

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"

def ok(msg):   print(f"  {GREEN}[OK]{RESET}  {msg}")
def warn(msg): print(f"  {YELLOW}[!]{RESET}   {msg}")
def err(msg):  print(f"  {RED}[X]{RESET}  {msg}")
def info(msg): print(f"  {CYAN}-->{RESET}  {msg}")
def header(msg): print(f"\n{BOLD}{msg}{RESET}")


# ── 1. Python version ─────────────────────────────────────────────────────────

def check_python():
    header("Checking Python version...")
    v = sys.version_info
    if v < (3, 9):
        err(f"Python 3.9+ required. You have {v.major}.{v.minor}.")
        err("Download from: https://www.python.org/downloads/")
        sys.exit(1)
    ok(f"Python {v.major}.{v.minor}.{v.micro}")


# ── 2. pip dependencies ───────────────────────────────────────────────────────

def install_requirements():
    header("Installing Python dependencies...")
    req = BASE_DIR / "requirements.txt"
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", str(req), "--quiet"],
        capture_output=False,
    )
    if result.returncode != 0:
        err("pip install failed. Run manually: pip install -r requirements.txt")
        sys.exit(1)
    ok("All Python packages installed")


# ── 3. FFmpeg ─────────────────────────────────────────────────────────────────

def check_ffmpeg():
    header("Checking FFmpeg...")

    # On Windows, refresh PATH from registry first (winget installs to user PATH)
    if platform.system() == "Windows":
        try:
            import winreg
            def _reg(hive, key):
                try:
                    with winreg.OpenKey(hive, key) as k:
                        return winreg.QueryValueEx(k, "PATH")[0]
                except Exception:
                    return ""
            sys_path = _reg(winreg.HKEY_LOCAL_MACHINE,
                            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")
            usr_path = _reg(winreg.HKEY_CURRENT_USER, r"Environment")
            os.environ["PATH"] = sys_path + ";" + usr_path + ";" + os.environ.get("PATH", "")
        except ImportError:
            pass

    if shutil.which("ffmpeg"):
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
        version_line = result.stdout.split("\n")[0] if result.stdout else "unknown"
        ok(f"FFmpeg found — {version_line}")
        return

    warn("FFmpeg not found. Installing...")
    system = platform.system()

    if system == "Windows":
        print("     Trying: winget install ffmpeg")
        r = subprocess.run(["winget", "install", "ffmpeg", "--silent"], capture_output=True)
        if r.returncode == 0:
            ok("FFmpeg installed via winget. Open a new terminal after setup completes.")
            return
        warn("winget install failed. Install FFmpeg manually:")
        print("       https://ffmpeg.org/download.html  OR  choco install ffmpeg")

    elif system == "Darwin":
        if shutil.which("brew"):
            print("     Running: brew install ffmpeg")
            subprocess.run(["brew", "install", "ffmpeg"])
            if shutil.which("ffmpeg"):
                ok("FFmpeg installed via Homebrew")
                return
        warn("Install FFmpeg manually: brew install ffmpeg")
        warn("If Homebrew is missing: https://brew.sh")

    else:
        for pkg_mgr, cmd in [
            ("apt-get", ["sudo", "apt-get", "install", "-y", "ffmpeg"]),
            ("dnf",     ["sudo", "dnf", "install", "-y", "ffmpeg"]),
            ("pacman",  ["sudo", "pacman", "-S", "--noconfirm", "ffmpeg"]),
        ]:
            if shutil.which(pkg_mgr):
                print(f"     Running: {' '.join(cmd)}")
                subprocess.run(cmd)
                if shutil.which("ffmpeg"):
                    ok(f"FFmpeg installed via {pkg_mgr}")
                    return
                break
        warn("Could not auto-install FFmpeg. Install manually: sudo apt install ffmpeg")

    if not shutil.which("ffmpeg"):
        err("FFmpeg is required. The pipeline will not work without it.")
        err("Install it and run setup.py again.")


# ── 4. .env file ─────────────────────────────────────────────────────────────

def setup_env():
    header("Setting up .env file...")
    env_path     = BASE_DIR / ".env"
    example_path = BASE_DIR / ".env.example"

    if env_path.exists():
        ok(".env already exists")
        return

    if example_path.exists():
        shutil.copy(example_path, env_path)
        ok(".env created from .env.example")
        warn("Open .env and add your API keys before running make_video.py")
        warn("Only DEEPSEEK_API_KEY is required — all others unlock better quality")
    else:
        warn(".env.example not found — create .env manually")


# ── 5. Fonts ──────────────────────────────────────────────────────────────────

def download_fonts():
    header("Downloading display fonts...")
    ASSETS_DIR.mkdir(exist_ok=True)
    FONTS_DIR.mkdir(exist_ok=True)

    import re
    try:
        import requests
    except ImportError:
        warn("requests not installed — skipping font download (will happen on first run)")
        return

    FONTS = {
        "Bebas Neue":      ("BebasNeue-Regular.ttf",  "https://github.com/google/fonts/raw/main/ofl/bebasneue/BebasNeue-Regular.ttf"),
        "Montserrat Bold": ("Montserrat-Bold.ttf",     "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Bold.ttf"),
        "Oswald Bold":     ("Oswald-Bold.ttf",         None),
        "Anton":           ("Anton-Regular.ttf",       "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf"),
        "Raleway Bold":    ("Raleway-Bold.ttf",        None),
        "Poppins Bold":    ("Poppins-Bold.ttf",        "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Bold.ttf"),
        "Archivo Black":   ("ArchivoBlack-Regular.ttf","https://github.com/google/fonts/raw/main/ofl/archivoblack/ArchivoBlack-Regular.ttf"),
        "Lobster":         ("Lobster-Regular.ttf",     "https://github.com/google/fonts/raw/main/ofl/lobster/Lobster-Regular.ttf"),
        "Pacifico":        ("Pacifico-Regular.ttf",    "https://github.com/google/fonts/raw/main/ofl/pacifico/Pacifico-Regular.ttf"),
        "Righteous":       ("Righteous-Regular.ttf",   "https://github.com/google/fonts/raw/main/ofl/righteous/Righteous-Regular.ttf"),
        "Exo Bold":        ("Exo2-Bold.ttf",           None),
        "Nunito Black":    ("Nunito-Black.ttf",        None),
    }

    CSS_API_NAMES = {
        "Oswald Bold":  "Oswald:700",
        "Raleway Bold": "Raleway:700",
        "Exo Bold":     "Exo+2:700",
        "Nunito Black": "Nunito:900",
    }
    SAFARI_UA = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_6_8) "
                      "AppleWebKit/534.59.10 (KHTML, like Gecko) Version/5.1.9 Safari/534.59.10"
    }

    downloaded, skipped, failed = 0, 0, 0

    for name, (filename, url) in FONTS.items():
        dest = FONTS_DIR / filename
        if dest.exists() and dest.stat().st_size > 10000:
            skipped += 1
            continue

        success = False

        # Try primary URL
        if url:
            try:
                r = requests.get(url, timeout=20)
                if r.status_code == 200 and len(r.content) > 10000:
                    dest.write_bytes(r.content)
                    success = True
            except Exception:
                pass

        # Fallback: Google Fonts CSS API (returns WOFF, usable by libass)
        if not success and name in CSS_API_NAMES:
            try:
                family = CSS_API_NAMES[name]
                css = requests.get(
                    f"https://fonts.googleapis.com/css?family={family}",
                    headers=SAFARI_UA, timeout=15,
                ).text
                font_urls = re.findall(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", css)
                if font_urls:
                    r2 = requests.get(font_urls[0], timeout=20)
                    ct = r2.headers.get("content-type", "")
                    if r2.status_code == 200 and len(r2.content) > 10000 and "html" not in ct:
                        dest.write_bytes(r2.content)
                        success = True
            except Exception:
                pass

        if success:
            print(f"    {GREEN}[OK]{RESET} {name}")
            downloaded += 1
        else:
            print(f"    {YELLOW}[!]{RESET} {name} — will retry on first run")
            failed += 1

    if downloaded:
        ok(f"{downloaded} fonts downloaded, {skipped} already cached, {failed} deferred")
    else:
        ok(f"All {skipped} fonts already cached")


# ── 6. Kokoro ONNX models (optional) ─────────────────────────────────────────

def download_kokoro():
    header("Kokoro local TTS models (optional fallback voice)...")

    onnx = BASE_DIR / "kokoro-v1.0.onnx"
    voices = BASE_DIR / "voices-v1.0.bin"

    if onnx.exists() and voices.exists():
        ok(f"Kokoro models already present ({onnx.stat().st_size // 1024 // 1024}MB + {voices.stat().st_size // 1024 // 1024}MB)")
        return

    print(f"  Kokoro provides a free local TTS voice when ElevenLabs limit is reached.")
    print(f"  Files: kokoro-v1.0.onnx (310 MB) + voices-v1.0.bin (26 MB)")
    answer = input(f"  Download now? [y/N]: ").strip().lower()

    if answer != "y":
        warn("Skipped — ElevenLabs + Edge TTS will be used as fallbacks")
        return

    try:
        import requests
    except ImportError:
        warn("requests not available — download manually")
        return

    BASE_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
    files = [
        ("kokoro-v1.0.onnx", onnx,   310),
        ("voices-v1.0.bin",  voices,  26),
    ]

    for filename, dest, size_mb in files:
        if dest.exists():
            ok(f"{filename} already exists")
            continue
        url = f"{BASE_URL}/{filename}"
        info(f"Downloading {filename} (~{size_mb} MB)...")
        try:
            with requests.get(url, stream=True, timeout=120) as r:
                r.raise_for_status()
                total = int(r.headers.get("content-length", 0))
                downloaded = 0
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(65536):
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total:
                            pct = downloaded * 100 // total
                            print(f"\r    {pct}% ({downloaded // 1024 // 1024} MB / {total // 1024 // 1024} MB)", end="", flush=True)
            print()
            ok(f"{filename} downloaded")
        except Exception as e:
            print()
            err(f"Failed to download {filename}: {e}")
            err(f"Download manually from: {url}")


# ── 7. Whisper model pre-download (optional) ──────────────────────────────────

def download_whisper():
    header("Whisper transcription model (for word-level captions)...")
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        warn("faster-whisper not installed yet — skipping Whisper pre-download")
        return

    cache = Path.home() / ".cache" / "huggingface" / "hub"
    if any(cache.glob("*whisper*base*")):
        ok("Whisper 'base' model already cached")
        return

    print("  Whisper 'base' model (~145 MB) is needed for accurate word-level captions.")
    print("  It downloads automatically on first video, but pre-downloading avoids the wait.")
    answer = input("  Download now? [y/N]: ").strip().lower()

    if answer != "y":
        warn("Skipped — will download automatically on first run (adds ~2 min)")
        return

    info("Downloading Whisper base model from HuggingFace...")
    try:
        WhisperModel("base", device="cpu", compute_type="int8")
        ok("Whisper base model downloaded and cached")
    except Exception as e:
        warn(f"Download failed: {e} — will retry on first run")


# ── 8. Final summary ──────────────────────────────────────────────────────────

def print_summary():
    env_path = BASE_DIR / ".env"
    ffmpeg_ok = bool(shutil.which("ffmpeg"))
    env_ok = env_path.exists()
    deepseek_set = False
    if env_ok:
        for line in env_path.read_text().splitlines():
            if line.startswith("DEEPSEEK_API_KEY=") and "your_" not in line and len(line) > 20:
                deepseek_set = True

    print(f"\n{'='*55}")
    print(f"  {BOLD}ReelsKit Engine - Setup Summary{RESET}")
    print(f"{'='*55}")
    print(f"  FFmpeg:          {'[OK] ready' if ffmpeg_ok else '[X] MISSING -- install manually'}")
    print(f"  Python packages: [OK] installed")
    print(f"  Fonts:           [OK] downloaded to assets/fonts/")
    print(f"  .env file:       {'[OK] exists' if env_ok else '[X] missing'}")
    print(f"  DeepSeek key:    {'[OK] set' if deepseek_set else '[!] not set -- open .env and add it'}")
    print(f"{'='*55}")

    if not ffmpeg_ok:
        print(f"\n  {RED}ACTION REQUIRED:{RESET} Install FFmpeg before running:")
        if platform.system() == "Windows":
            print("    winget install ffmpeg")
        elif platform.system() == "Darwin":
            print("    brew install ffmpeg")
        else:
            print("    sudo apt install ffmpeg")

    if not deepseek_set:
        print(f"\n  {YELLOW}ACTION REQUIRED:{RESET} Add your DeepSeek API key to .env")
        print(f"    Get one free at: https://platform.deepseek.com")
        print(f"    Cost: ~$0.0003 per video (< $1 for 3,000 videos)")

    if ffmpeg_ok and deepseek_set:
        print(f"\n  {GREEN}All set! Run your first video:{RESET} ")
        print(f'    python make_video.py "5 signs you are mentally strong"')
    else:
        print(f"\n  Complete the steps above, then run:")
        print(f'    python make_video.py "5 signs you are mentally strong"')
    print()


# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print(f"\n{BOLD}{'='*55}")
    print(f"  ReelsKit Engine - Setup")
    print(f"  YouTube Shorts / Instagram Reels / TikTok")
    print(f"{'='*55}{RESET}\n")

    check_python()
    install_requirements()
    check_ffmpeg()
    setup_env()
    download_fonts()
    download_kokoro()
    download_whisper()
    print_summary()
