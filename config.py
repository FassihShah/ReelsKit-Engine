import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
ASSETS_DIR = BASE_DIR / "assets"
FONTS_DIR = ASSETS_DIR / "fonts"
OUTPUT_DIR = BASE_DIR / "output"

ASSETS_DIR.mkdir(exist_ok=True)
FONTS_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

FONT_PATH = FONTS_DIR / "Poppins-Bold.ttf"
FONT_URLS = [
    "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Bold.ttf",
    "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Bold.ttf",
]
FONT_URL = FONT_URLS[0]

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
DEEPSEEK_MODEL = "deepseek-chat"

PEXELS_API_KEY        = os.getenv("PEXELS_API_KEY", "")
HF_API_KEY            = os.getenv("HF_API_KEY", "")
STABILITY_API_KEY     = os.getenv("STABILITY_API_KEY", "")
FAL_API_KEY           = os.getenv("FAL_API_KEY", "")
ELEVENLABS_API_KEY    = os.getenv("ELEVENLABS_API_KEY", "")
YOUTUBE_CLIENT_SECRET_PATH = os.getenv("YOUTUBE_CLIENT_SECRET_PATH", "client_secret.json")

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30
VIDEO_CRF = 18

NARRATION_VOLUME = 1.0
MUSIC_VOLUME = 0.20

CAPTION_FONT_SIZE = 145
CAPTION_MAX_WORDS = 1
CAPTION_MAX_DURATION = 1.0
CAPTION_PAUSE_THRESHOLD = 0.15


def require_env(var_name: str) -> str:
    val = os.getenv(var_name)
    if not val:
        print(f"\n[ERROR] Missing required environment variable: {var_name}")
        print(f"  Set it in reelskit_engine/.env or export it in your shell.")
        sys.exit(1)
    return val


# ── Font library ──────────────────────────────────────────────────────────────

FONTS = {
    "Bebas Neue":       "https://github.com/google/fonts/raw/main/ofl/bebasneue/BebasNeue-Regular.ttf",
    "Montserrat Bold":  "https://github.com/JulietaUla/Montserrat/raw/master/fonts/ttf/Montserrat-Bold.ttf",
    "Oswald Bold":      "https://github.com/google/fonts/raw/main/apache/oswald/static/Oswald-Bold.ttf",
    "Anton":            "https://github.com/google/fonts/raw/main/ofl/anton/Anton-Regular.ttf",
    "Raleway Bold":     "https://github.com/impallari/Raleway/raw/master/fonts/v3.000%20Fontself/Raleway-Bold.ttf",
    "Poppins Bold":     "https://github.com/google/fonts/raw/main/ofl/poppins/Poppins-Bold.ttf",
    "Archivo Black":    "https://github.com/google/fonts/raw/main/ofl/archivoblack/ArchivoBlack-Regular.ttf",
    "Lobster":          "https://github.com/google/fonts/raw/main/ofl/lobster/Lobster-Regular.ttf",
    "Pacifico":         "https://github.com/google/fonts/raw/main/ofl/pacifico/Pacifico-Regular.ttf",
    "Righteous":        "https://github.com/google/fonts/raw/main/ofl/righteous/Righteous-Regular.ttf",
    "Exo Bold":         "https://github.com/google/fonts/raw/main/ofl/exo2/static/Exo2-Bold.ttf",
    "Nunito Black":     "https://github.com/google/fonts/raw/main/ofl/nunito/static/Nunito-ExtraBold.ttf",
}

FONT_FILENAMES = {
    "Bebas Neue":       "BebasNeue-Regular.ttf",
    "Montserrat Bold":  "Montserrat-Bold.ttf",
    "Oswald Bold":      "Oswald-Bold.ttf",
    "Anton":            "Anton-Regular.ttf",
    "Raleway Bold":     "Raleway-Bold.ttf",
    "Poppins Bold":     "Poppins-Bold.ttf",
    "Archivo Black":    "ArchivoBlack-Regular.ttf",
    "Lobster":          "Lobster-Regular.ttf",
    "Pacifico":         "Pacifico-Regular.ttf",
    "Righteous":        "Righteous-Regular.ttf",
    "Exo Bold":         "Exo2-Bold.ttf",
    "Nunito Black":     "Nunito-Black.ttf",
}

ALLOWED_FONTS = list(FONTS.keys())

# ── Color grades ──────────────────────────────────────────────────────────────

COLOR_GRADES = {
    "warm":        "eq=contrast=1.08:brightness=0.02:saturation=1.2,curves=r='0/0 0.5/0.54 1/1':g='0/0 0.5/0.505 1/1':b='0/0 0.5/0.49 1/0.96'",
    "cool":        "eq=contrast=1.05:brightness=0.0:saturation=0.9,curves=r='0/0 0.5/0.49 1/0.97':g='0/0 0.5/0.505 1/1':b='0/0 0.5/0.52 1/1'",
    "cinematic":   "eq=contrast=1.12:brightness=0.01:saturation=1.05:gamma=1.03,curves=r='0/0.04 0.5/0.52 1/1':g='0/0.02 0.5/0.505 1/1':b='0/0.04 0.5/0.495 1/0.97'",
    "vibrant":     "eq=contrast=1.05:brightness=0.01:saturation=1.45,curves=r='0/0 0.5/0.52 1/1':g='0/0 0.5/0.51 1/1':b='0/0 0.5/0.5 1/1'",
    "desaturated": "eq=contrast=1.15:brightness=0.0:saturation=0.55,curves=r='0/0 0.5/0.51 1/1':g='0/0 0.5/0.505 1/1':b='0/0 0.5/0.5 1/1'",
}

# ── Music pools by mood ───────────────────────────────────────────────────────

MUSIC_POOLS = {
    "epic": [
        "https://cdn.pixabay.com/download/audio/2022/03/10/audio_8b55a1f4e0.mp3",
        "https://cdn.pixabay.com/download/audio/2022/01/18/audio_d1718ab41b.mp3",
        "https://cdn.pixabay.com/download/audio/2021/10/25/audio_9b0aabd1fc.mp3",
        "https://cdn.pixabay.com/download/audio/2022/10/12/audio_9dc7e55c64.mp3",
    ],
    "calm": [
        "https://cdn.pixabay.com/download/audio/2022/05/27/audio_1808fbf07a.mp3",
        "https://cdn.pixabay.com/download/audio/2021/11/25/audio_5e84e47b2d.mp3",
        "https://cdn.pixabay.com/download/audio/2022/08/23/audio_d1718ab41b.mp3",
    ],
    "melancholic": [
        "https://cdn.pixabay.com/download/audio/2022/10/25/audio_946bc4d8ae.mp3",
    ],
    "uplifting": [
        "https://cdn.pixabay.com/download/audio/2022/04/27/audio_f3ab315f59.mp3",
        "https://cdn.pixabay.com/download/audio/2022/05/27/audio_1808fbf07a.mp3",
        "https://cdn.pixabay.com/download/audio/2021/11/25/audio_5e84e47b2d.mp3",
    ],
    "tense": [
        "https://cdn.pixabay.com/download/audio/2022/10/25/audio_946bc4d8ae.mp3",
        "https://cdn.pixabay.com/download/audio/2022/03/10/audio_8b55a1f4e0.mp3",
    ],
}

# ── Allowed values (used by validate_and_correct) ────────────────────────────

ALLOWED_COLOR_GRADES      = list(COLOR_GRADES.keys())
ALLOWED_MUSIC_MOODS       = list(MUSIC_POOLS.keys())
ALLOWED_TRANSITIONS       = ["crossfade", "wipe", "zoom_cut", "black_cut"]
ALLOWED_CAPTION_POSITIONS = ["lower_third", "center", "upper_third"]
ALLOWED_BG_TYPES          = ["video", "image"]
ALLOWED_VISUAL_STYLES     = ["zoom_in", "zoom_out", "pan_left", "pan_right", "pan_up", "slow_zoom"]
ALLOWED_MOODS             = ["dark", "hopeful", "energetic", "calm", "dramatic"]
