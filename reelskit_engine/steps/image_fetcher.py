"""
Image fetcher — quality-ordered pipeline:
  1. Fal.ai FLUX.1-pro  (best AI quality, free credits)
  2. Hugging Face FLUX.1-schnell (free, unlimited rate-limited)
  3. Stability AI SD3.5 (free 25/month)
  4. Pollinations.ai    (free, no key, fallback)
  5. Lorem Picsum       (real photos, 100% reliable last resort)
"""
import os
import sys
import time
import random
import base64
import requests
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import ASSETS_DIR

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Load keys
from dotenv import load_dotenv
load_dotenv()
FAL_API_KEY       = os.getenv("FAL_API_KEY", "")
HF_API_KEY        = os.getenv("HF_API_KEY", "")
STABILITY_API_KEY = os.getenv("STABILITY_API_KEY", "")
PEXELS_API_KEY    = os.getenv("PEXELS_API_KEY", "")

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

MOOD_STYLE_MAP = {
    "dark":      "dark moody cinematic, film noir, desaturated palette, low key lighting, deep shadows",
    "hopeful":   "golden hour sunlight, warm glowing tones, optimistic, uplifting, vibrant and warm",
    "energetic": "high contrast dynamic shot, motion energy, vivid saturated colors, kinetic feel",
    "calm":      "soft diffused natural light, pastel tones, serene and peaceful, minimalist",
    "dramatic":  "cinematic dramatic lighting, chiaroscuro, rich deep colors, intense atmosphere",
}

MOOD_SUFFIXES = {
    "dark":      "dark moody cinematic, desaturated colors, low key lighting, film noir atmosphere",
    "hopeful":   "golden hour warm light, uplifting, vibrant sunlit colors, optimistic atmosphere",
    "energetic": "dynamic high contrast, vivid saturated colors, motion energy, powerful composition",
    "calm":      "soft diffused light, pastel muted tones, peaceful serene, minimal composition",
    "dramatic":  "dramatic side lighting, high contrast shadows, cinematic tension, intense atmosphere",
}


def build_pollinations_url(image_prompt: str, mood: str, width: int = 1080, height: int = 1920) -> str:
    import urllib.parse
    suffix = MOOD_SUFFIXES.get(mood, "")
    full_prompt = (
        f"{image_prompt}, {suffix}, ultra detailed, 8K, "
        "professional photography, no text, no watermark, no logo"
    )
    encoded = urllib.parse.quote(full_prompt)
    seed = random.randint(1000, 99999)
    return (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&model=flux&nologo=true&enhance=true&seed={seed}"
    )

NEGATIVE_PROMPT = (
    "text, watermark, logo, signature, blurry, low quality, distorted, ugly, "
    "deformed, cartoon, anime, illustration, painting, drawing, worst quality"
)


# ── Validation ──────────────────────────────────────────────────────────────

def _validate(path: Path, min_bytes: int = 20000) -> bool:
    if not path.exists() or path.stat().st_size < min_bytes:
        return False
    if not PIL_AVAILABLE:
        return True
    try:
        with Image.open(path) as img:
            return img.size[0] >= 400 and img.size[1] >= 225
    except Exception:
        return False


def _save_bytes(data: bytes, dest: Path) -> bool:
    dest.write_bytes(data)
    return _validate(dest)


def _save_stream(resp: requests.Response, dest: Path) -> bool:
    with open(dest, "wb") as f:
        for chunk in resp.iter_content(65536):
            f.write(chunk)
    return _validate(dest)


# ── Source 1: Fal.ai FLUX.1-pro ─────────────────────────────────────────────

def _fetch_fal(prompt: str, dest: Path) -> bool:
    if not FAL_API_KEY:
        return False
    try:
        import fal_client
        os.environ["FAL_KEY"] = FAL_API_KEY

        result = fal_client.run(
            "fal-ai/flux/dev",
            arguments={
                "prompt": prompt,
                "negative_prompt": NEGATIVE_PROMPT,
                "image_size": "landscape_16_9",
                "num_inference_steps": 28,
                "guidance_scale": 3.5,
                "num_images": 1,
                "output_format": "jpeg",
                "enable_safety_checker": False,
            },
        )
        images = result.get("images", [])
        if not images:
            return False
        img_url = images[0]["url"]
        resp = requests.get(img_url, timeout=30, headers=HEADERS)
        if resp.status_code == 200:
            return _save_bytes(resp.content, dest)
    except Exception as e:
        print(f"  [image_fetcher] Fal.ai error: {e}")
    return False


# ── Source 2: Hugging Face FLUX.1-schnell ────────────────────────────────────

def _fetch_hf(prompt: str, dest: Path) -> bool:
    if not HF_API_KEY:
        return False
    # Try multiple HF models in order of quality
    models = [
        "black-forest-labs/FLUX.1-schnell",
        "stabilityai/stable-diffusion-xl-base-1.0",
    ]
    hf_headers = {
        "Authorization": f"Bearer {HF_API_KEY}",
        "Content-Type": "application/json",
    }
    for model in models:
        try:
            url = f"https://api-inference.huggingface.co/models/{model}"
            payload = {
                "inputs": prompt,
                "parameters": {
                    "negative_prompt": NEGATIVE_PROMPT,
                    "width": 768,
                    "height": 1344,
                    "num_inference_steps": 4 if "schnell" in model else 30,
                    "guidance_scale": 0.0 if "schnell" in model else 7.5,
                },
            }
            resp = requests.post(url, headers=hf_headers, json=payload, timeout=90)
            if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image"):
                if _save_bytes(resp.content, dest):
                    return True
            elif resp.status_code == 503:
                # Model loading — wait and retry once
                time.sleep(20)
                resp2 = requests.post(url, headers=hf_headers, json=payload, timeout=90)
                if resp2.status_code == 200 and _save_bytes(resp2.content, dest):
                    return True
            else:
                print(f"  [image_fetcher] HF {model}: HTTP {resp.status_code}")
        except Exception as e:
            print(f"  [image_fetcher] HF {model} error: {type(e).__name__}")
    return False


# ── Source 3: Stability AI SD3.5 ────────────────────────────────────────────

def _fetch_stability(prompt: str, dest: Path) -> bool:
    if not STABILITY_API_KEY:
        return False
    try:
        resp = requests.post(
            "https://api.stability.ai/v2beta/stable-image/generate/core",
            headers={
                "Authorization": f"Bearer {STABILITY_API_KEY}",
                "Accept": "image/*",
            },
            files={"none": ""},
            data={
                "prompt": prompt,
                "negative_prompt": NEGATIVE_PROMPT,
                "aspect_ratio": "9:16",
                "style_preset": "cinematic",
                "output_format": "jpeg",
            },
            timeout=60,
        )
        if resp.status_code == 200:
            return _save_bytes(resp.content, dest)
        else:
            print(f"  [image_fetcher] Stability: HTTP {resp.status_code} — {resp.text[:100]}")
    except Exception as e:
        print(f"  [image_fetcher] Stability error: {e}")
    return False


# ── Source 4: Pollinations.ai ────────────────────────────────────────────────

def _fetch_pollinations(image_prompt: str, mood: str, dest: Path) -> bool:
    url = build_pollinations_url(image_prompt, mood, width=768, height=1344)
    try:
        resp = requests.get(url, timeout=90, stream=True, headers=HEADERS)
        if resp.status_code == 200:
            return _save_stream(resp, dest)
    except Exception as e:
        print(f"  [image_fetcher] Pollinations error: {type(e).__name__}")
    return False


# ── Source 5: Picsum (last resort real photos) ───────────────────────────────

def _fetch_picsum(dest: Path, seed: int) -> bool:
    try:
        resp = requests.get(
            f"https://picsum.photos/seed/{seed}/1080/1920",
            timeout=20, allow_redirects=True, headers=HEADERS,
        )
        if resp.status_code == 200:
            return _save_bytes(resp.content, dest)
    except Exception:
        pass
    return False


# ── Gradient placeholder (absolute last resort) ───────────────────────────────

def _gradient_placeholder(dest: Path, mood: str):
    colors = {
        "dark":      [(5, 5, 15), (25, 15, 45)],
        "hopeful":   [(220, 100, 20), (255, 190, 60)],
        "energetic": [(160, 10, 50), (240, 60, 10)],
        "calm":      [(60, 120, 180), (140, 190, 230)],
        "dramatic":  [(15, 5, 25), (70, 15, 55)],
    }
    c1, c2 = colors.get(mood, colors["calm"])
    if PIL_AVAILABLE:
        from PIL import Image as PI, ImageDraw, ImageFilter
        img = PI.new("RGB", (1080, 1920))
        draw = ImageDraw.Draw(img)
        for y in range(1920):
            t = y / 1920
            draw.line([(0, y), (1080, y)], fill=(
                int(c1[0]*(1-t) + c2[0]*t),
                int(c1[1]*(1-t) + c2[1]*t),
                int(c1[2]*(1-t) + c2[2]*t),
            ))
        img.filter(ImageFilter.GaussianBlur(30)).save(dest, "JPEG", quality=90)


# ── Video background fetcher ──────────────────────────────────────────────────

def fetch_video_background(keyword: str, duration_seconds: float, output_path: str, scene_number: int) -> bool:
    import subprocess as _sp
    _pexels_key = os.getenv("PEXELS_API_KEY", "")
    _pixabay_key = os.getenv("PIXABAY_API_KEY", "")

    def _run_ffmpeg_cmd(cmd):
        r = _sp.run(cmd, capture_output=True)
        return r.returncode == 0

    def _crop_to_portrait(src, dst, duration, offset=0):
        return _run_ffmpeg_cmd([
            "ffmpeg", "-y", "-ss", str(offset), "-i", src,
            "-t", str(duration),
            "-vf", "scale=-2:1920,crop=1080:1920,fps=30,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-an", dst,
        ])

    raw_path = output_path.replace(".mp4", "_raw.mp4")

    if _pexels_key:
        try:
            for page in [random.randint(1, 4), 1]:
                resp = requests.get(
                    "https://api.pexels.com/videos/search",
                    headers={"Authorization": _pexels_key},
                    params={"query": keyword, "orientation": "portrait", "size": "medium",
                            "per_page": 10, "page": page},
                    timeout=15,
                )
                if resp.status_code != 200:
                    continue
                videos = [v for v in resp.json().get("videos", []) if v.get("duration", 0) >= duration_seconds]
                if not videos:
                    continue
                video = random.choice(videos[:5])
                hd_files = sorted(
                    [f for f in video.get("video_files", [])
                     if f.get("quality") in ("hd", "sd") and f.get("file_type") == "video/mp4"],
                    key=lambda f: f.get("width", 0), reverse=True,
                )
                if not hd_files:
                    continue
                dl = requests.get(hd_files[0]["link"], timeout=60, stream=True)
                if dl.status_code == 200:
                    with open(raw_path, "wb") as f:
                        for chunk in dl.iter_content(8192):
                            f.write(chunk)
                    clip_dur = video.get("duration", duration_seconds)
                    offset = random.uniform(0, max(0, clip_dur - duration_seconds - 1))
                    if _crop_to_portrait(raw_path, output_path, duration_seconds, offset):
                        if os.path.exists(raw_path):
                            os.remove(raw_path)
                        print(f"  [image_fetcher] Scene {scene_number}: Pexels video OK")
                        return True
        except Exception as e:
            print(f"  [image_fetcher] Pexels video failed: {e}")

    if _pixabay_key:
        try:
            resp = requests.get(
                "https://pixabay.com/api/videos/",
                params={"key": _pixabay_key, "q": keyword, "video_type": "film",
                        "per_page": 10, "page": random.randint(1, 3),
                        "min_duration": int(duration_seconds)},
                timeout=15,
            )
            if resp.status_code == 200:
                hits = resp.json().get("hits", [])
                if hits:
                    hit = random.choice(hits[:5])
                    vd = hit.get("videos", {})
                    file_url = (vd.get("large", {}).get("url") or
                                vd.get("medium", {}).get("url") or
                                vd.get("small", {}).get("url"))
                    if file_url:
                        dl = requests.get(file_url, timeout=60, stream=True)
                        if dl.status_code == 200:
                            with open(raw_path, "wb") as f:
                                for chunk in dl.iter_content(8192):
                                    f.write(chunk)
                            clip_dur = hit.get("duration", duration_seconds)
                            offset = random.uniform(0, max(0, clip_dur - duration_seconds - 1))
                            if _crop_to_portrait(raw_path, output_path, duration_seconds, offset):
                                if os.path.exists(raw_path):
                                    os.remove(raw_path)
                                print(f"  [image_fetcher] Scene {scene_number}: Pixabay video OK")
                                return True
        except Exception as e:
            print(f"  [image_fetcher] Pixabay video failed: {e}")

    if os.path.exists(raw_path):
        os.remove(raw_path)
    return False


# ── Per-scene image fetcher ───────────────────────────────────────────────────

def fetch_scene_image(scene: dict, scene_number: int, image_path: str):
    dest = Path(image_path)
    mood = scene.get("mood", "hopeful")
    base_prompt = scene.get("image_prompt", "")
    mood_suffix = MOOD_STYLE_MAP.get(mood, "")
    full_prompt = (
        f"{base_prompt}, {mood_suffix}, "
        "ultra detailed, 8K resolution, professional photography, masterpiece, "
        "cinematic color grading, sharp focus, no text, no watermarks"
    )
    keyword = scene.get("image_keyword") or scene.get("video_keyword", "motivation")

    print(f"  [image_fetcher] Scene {scene_number}: generating ({mood}) — '{keyword}'")

    n = scene_number
    sources = [
        ("Fal.ai FLUX",      lambda p=full_prompt, d=dest: _fetch_fal(p, d)),
        ("HuggingFace FLUX", lambda p=full_prompt, d=dest: _fetch_hf(p, d)),
        ("Stability SD3.5",  lambda p=full_prompt, d=dest: _fetch_stability(p, d)),
        ("Pollinations",     lambda ip=base_prompt, m=mood, d=dest: _fetch_pollinations(ip, m, d)),
        ("Picsum",           lambda d=dest, s=n * 777 + random.randint(1, 500): _fetch_picsum(d, s)),
    ]

    for source_name, fn in sources:
        try:
            if fn():
                sz = dest.stat().st_size
                w, h = Image.open(dest).size if PIL_AVAILABLE else (0, 0)
                print(f"  [image_fetcher] Scene {n}: {source_name} OK -> {w}x{h} {sz//1024}KB")
                return
            else:
                print(f"  [image_fetcher] Scene {n}: {source_name} failed, trying next...")
        except Exception as e:
            print(f"  [image_fetcher] Scene {n}: {source_name} error ({e}), trying next...")

    # Pexels photo fallback
    _pexels_key = os.getenv("PEXELS_API_KEY", "")
    if _pexels_key:
        try:
            resp = requests.get(
                "https://api.pexels.com/v1/search",
                headers={"Authorization": _pexels_key},
                params={"query": keyword, "orientation": "portrait", "size": "large", "per_page": 5},
                timeout=15,
            )
            if resp.status_code == 200:
                photos = resp.json().get("photos", [])
                if photos:
                    photo = random.choice(photos)
                    src = photo["src"].get("large2x") or photo["src"].get("original")
                    dl = requests.get(src, timeout=30)
                    if dl.status_code == 200:
                        dest.write_bytes(dl.content)
                        if PIL_AVAILABLE:
                            img = Image.open(dest)
                            if img.width >= 400 and img.height >= 400:
                                print(f"  [image_fetcher] Scene {n}: Pexels photo OK")
                                return
        except Exception as e:
            print(f"  [image_fetcher] Pexels photo failed: {e}")

    _gradient_placeholder(dest, mood)
    print(f"  [image_fetcher] Scene {n}: using gradient placeholder")


# ── Routing: video or image per scene ────────────────────────────────────────

def fetch_scene_background(scene: dict, scene_number: int, assets_dir: str, voice_duration: float):
    bg_type = scene.get("bg_type", "image")

    if bg_type == "video":
        video_path = os.path.join(assets_dir, f"scene_{scene_number}_bg.mp4")
        success = fetch_video_background(
            scene.get("video_keyword", "nature"),
            voice_duration, video_path, scene_number,
        )
        if success:
            return video_path, "video"
        print(f"  [image_fetcher] Scene {scene_number}: video failed, falling back to image")

    image_path = os.path.join(assets_dir, f"scene_{scene_number}_image.jpg")
    fetch_scene_image(scene, scene_number, image_path)
    return image_path, "image"


# ── Backward-compat wrapper ───────────────────────────────────────────────────

def fetch_images(scenes: list) -> list:
    image_paths = []
    for scene in scenes:
        n = scene["scene_number"]
        image_path = str(ASSETS_DIR / f"scene_{n}_image.jpg")
        fetch_scene_image(scene, n, image_path)
        image_paths.append(image_path)
    return image_paths
