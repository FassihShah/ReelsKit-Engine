# ReelsKit Engine

> **Almost completely free.** The only cost is ~$0.0003 per video for the DeepSeek script call. Every other step — voice, images, video clips, music, captions — runs on free APIs with multiple fallbacks. No subscriptions. No hidden costs.

A fully automated CLI that turns a topic string into a ready-to-upload vertical short-form video in one command. One run produces a video ready for **YouTube Shorts, Instagram Reels, TikTok, Facebook Reels** — all at once, since they all use the same 1080×1920 format.

DeepSeek writes the script and makes every creative decision — font, color grade, music mood, transitions. ElevenLabs narrates it. Real video clips or AI images fill the background. Word-by-word captions burn in automatically.

```bash
python make_video.py "5 signs you are mentally strong"
```

Output: a **1080×1920 MP4** + a `.txt` file with upload metadata — post it everywhere.

### Supported platforms

| Platform | Format | Max length | This pipeline |
|---|---|---|---|
| YouTube Shorts | 1080×1920 | 60s | ✅ |
| Instagram Reels | 1080×1920 | 90s | ✅ |
| TikTok | 1080×1920 | 10 min | ✅ |
| Facebook Reels | 1080×1920 | 90s | ✅ |
| Pinterest Idea Pins | 1080×1920 | 60s | ✅ |
| Snapchat Spotlight | 1080×1920 | 60s | ✅ |

> The video format is identical across all platforms. Upload the same MP4 everywhere.

### Cost at a glance

| What | Cost | How |
|---|---|---|
| Script writing | ~$0.0003/video | DeepSeek — cheaper than GPT by 100× |
| Voice | **Free** | ElevenLabs 10k chars/month free tier |
| Video backgrounds | **Free** | Pexels + Pixabay free APIs |
| AI images | **Free** | Pollinations (unlimited) → Stability AI (25/month) → HuggingFace → Fal.ai |
| Background music | **Free** | Pixabay royalty-free tracks |
| Captions | **Free** | Whisper runs locally on CPU |
| Fonts | **Free** | Google Fonts, auto-downloaded |
| **Total** | **~$0.0003/video** | Less than a cent per video |

---

## Table of Contents

1. [Features](#features)
2. [Prerequisites](#prerequisites)
3. [Installation](#installation)
4. [API Keys](#api-keys)
5. [Usage](#usage)
6. [How It Works — Full Pipeline](#how-it-works--full-pipeline)
7. [Configuration](#configuration)
8. [Font Library](#font-library)
9. [Color Grades](#color-grades)
10. [Output Files](#output-files)
11. [Cost Breakdown](#cost-breakdown)
12. [Troubleshooting](#troubleshooting)

---

## Features

- **Almost completely free** — DeepSeek costs ~$0.0003 per video. Everything else is free APIs or runs locally
- **Multi-layer fallback on every step** — if one free API is exhausted or down, the next one takes over automatically. The pipeline never stops
- **One command** — topic string in, upload-ready vertical video out
- **Post everywhere** — same 1080×1920 MP4 works on YouTube Shorts, Instagram Reels, TikTok, Facebook Reels, Pinterest, and Snapchat
- **AI creative director** — DeepSeek picks font, color grade, caption color, music mood, and transition style per video
- **Real video backgrounds** — fetches stock video clips from Pexels and Pixabay (portrait/9:16), falls back to AI-generated images
- **ElevenLabs voice** — Sarah voice (free tier), `eleven_turbo_v2_5` model, with Kokoro ONNX and Edge TTS as local fallbacks
- **Word-by-word captions** — Whisper runs locally, timestamps every word; captions flash one word at a time in large bold text, no background box
- **12 display fonts** — downloaded automatically from Google Fonts, DeepSeek picks the right one per topic
- **5 color grades** — warm, cool, cinematic, vibrant, desaturated — applied to every scene
- **Dynamic Ken Burns** — zoom/pan always spans the full clip duration, never freezes mid-scene
- **Varied transitions** — crossfade, wipe, zoom cut, or black cut
- **Mood-based music** — epic, calm, melancholic, uplifting, or tense pool from Pixabay (royalty-free)
- **Upload metadata** — title, description, tags, and upload checklist saved to `.txt` alongside the video — ready to paste into any platform

---

## Prerequisites

- **Python 3.9+** — [python.org/downloads](https://python.org/downloads)
- **FFmpeg** — the setup script installs it automatically, or see manual instructions below

Everything else (Python packages, fonts, optional voice models) is handled by the setup script.

---

## Installation

### 1. Clone and run setup

```bash
git clone https://github.com/yourusername/reelskit-engine.git
cd reelskit-engine
python setup.py
```

`setup.py` does everything in one go:
- Installs all Python packages
- Installs FFmpeg (Windows/Mac/Linux — auto-detected)
- Creates your `.env` file from the template
- Downloads all 12 display fonts
- Offers to download the Kokoro local TTS model (310 MB, optional)
- Offers to pre-download the Whisper caption model (145 MB, optional)
- Prints a final checklist so you know exactly what's ready

### 2. Add your API keys

Open `.env` and fill in your keys. Only one is required:

```env
DEEPSEEK_API_KEY=your_key_here   # Required — get free at platform.deepseek.com
```

All other keys unlock progressively better quality but are optional. See the [API Keys](#api-keys) section for details.

### 3. Run

```bash
python make_video.py "5 signs you are mentally strong"
```

That's it. Your first video will be in `output/` in about 5–10 minutes.

### Manual FFmpeg install (if setup.py can't do it automatically)

```bash
# Windows
winget install ffmpeg

# macOS
brew install ffmpeg

# Linux
sudo apt install ffmpeg
```

---

## API Keys

`setup.py` creates your `.env` file automatically. Open it and add your keys — only one is strictly required to start:

```env
DEEPSEEK_API_KEY=sk-...          # Required — the only one that costs money (~$0.0003/video)
ELEVENLABS_API_KEY=sk_...        # Free tier — 10k chars/month, best voice quality
PEXELS_API_KEY=...               # Free — real video clip backgrounds
PIXABAY_API_KEY=...              # Free — additional video backgrounds
HF_API_KEY=hf_...                # Free — HuggingFace AI image fallback
STABILITY_API_KEY=sk-...         # Free — 25 AI images/month
FAL_API_KEY=...                  # Free $5 credit — highest quality AI images
YOUTUBE_CLIENT_SECRET_PATH=client_secret.json  # Only needed for --upload flag
```

### Where to get each key

| Key | URL | Free tier |
|---|---|---|
| `DEEPSEEK_API_KEY` | platform.deepseek.com | ~$0.0003/video |
| `ELEVENLABS_API_KEY` | elevenlabs.io | 10,000 chars/month |
| `HF_API_KEY` | huggingface.co/settings/tokens | Free, rate-limited |
| `STABILITY_API_KEY` | platform.stability.ai | 25 images/month |
| `FAL_API_KEY` | fal.ai/dashboard | $5 free credits |
| `PEXELS_API_KEY` | pexels.com/api | Free, 200 req/hour |
| `PIXABAY_API_KEY` | pixabay.com/api/docs | Free |

Only `DEEPSEEK_API_KEY` is strictly required. All others enable progressively better quality — the pipeline always falls back gracefully.

---

## Usage

```bash
cd reelskit_engine

# Generate a 6-scene vertical video (~50 seconds) — post to Shorts, Reels, TikTok
python make_video.py "5 signs you are mentally strong"

# Custom scene count
python make_video.py "7 habits of highly effective people" --scenes 7

# Keep temp files in assets/ for debugging
python make_video.py "my topic" --keep-assets

# Upload to YouTube after rendering
python make_video.py "my topic" --upload
```

### Quick test (skips DeepSeek, renders in ~3 minutes)
```bash
python test_full.py
```

---

## How It Works — Full Pipeline

### Step 0 — Font Download
All 12 display fonts are downloaded to `assets/fonts/` — by `setup.py` during install, and again at the start of each `make_video.py` run as a safety check. Already-present fonts are skipped instantly. Fonts are never re-downloaded once cached.

---

### Step 1 — Script Writing (`steps/script_writer.py`)

**API:** DeepSeek Chat (`deepseek-chat` model)

DeepSeek acts as a creative director, not just a scriptwriter. It returns a JSON object with:

**Global style decisions** (apply to the whole video):
| Field | What it does |
|---|---|
| `font_choice` | One of 12 display fonts matched to the topic energy |
| `font_reasoning` | One sentence explaining why |
| `caption_color_spoken` | Hex color for the word being spoken (e.g. `#FFD700`) |
| `caption_color_unspoken` | Hex color for other words (usually white) |
| `caption_size` | Font size in pixels, clamped 110–155 |
| `caption_position` | `lower_third`, `center`, or `upper_third` |
| `color_grade` | `warm`, `cool`, `cinematic`, `vibrant`, or `desaturated` |
| `music_mood` | `epic`, `calm`, `melancholic`, `uplifting`, or `tense` |
| `transition_style` | `crossfade`, `wipe`, `zoom_cut`, or `black_cut` |

**Per-scene data** (one entry per scene):
| Field | What it does |
|---|---|
| `narration` | 25–40 words of spoken text |
| `bg_type` | `video` or `image` |
| `video_keyword` | 2–3 word Pexels search term if `bg_type=video` |
| `visual_style` | Ken Burns effect: `zoom_in`, `zoom_out`, `pan_left`, `pan_right`, `pan_up`, `slow_zoom` |
| `mood` | `dark`, `hopeful`, `energetic`, `calm`, `dramatic` |
| `image_prompt` | Detailed Flux prompt if `bg_type=image` |

After parsing, `validate_and_correct()` silently fixes any out-of-range or invalid values — out-of-bounds font sizes get clamped, unknown font names fall back to Montserrat Bold, etc.

**Retry logic:** if DeepSeek returns invalid JSON or wrong scene count, the error is fed back to the model and it retries up to 3 times automatically.

---

### Step 2 — Voice Generation (`steps/voice_generator.py`)

**For each scene**, tries four TTS engines in order:

1. **ElevenLabs** — REST API, `eleven_turbo_v2_5` model, Sarah voice (`EXAVITQu4vr4xnSDxMaL`). Settings: `stability=0.45`, `similarity_boost=0.80`, `style=0.35`. Streams MP3 directly.
2. **Kokoro ONNX** — local model (`kokoro-v1.0.onnx`), voice `af_heart`, speed=0.92. Generates WAV → FFmpeg converts to MP3.
3. **Edge TTS** — Microsoft cloud, `en-US-AriaNeural`, rate=`-3%`.
4. **Silence** — 10s silent MP3 as absolute last resort.

**Scene 1 special handling:** the hook line is prepended to scene 1's narration with a double space (`hook + "  " + narration`) which creates a natural spoken pause.

**Post-processing:** every MP3 goes through `loudnorm=I=-16:LRA=11:TP=-1.5` for consistent volume across scenes. Uses `shutil.move` for the rename (reliable on Windows).

**Safety check:** after each voice file is generated, the file is verified to exist on disk. If missing (e.g. quarantined by antivirus), the pipeline raises immediately with a clear error pointing to the exact file.

Output: `assets/scene_1_voice.mp3` … `scene_N_voice.mp3` + a list of durations in seconds.

---

### Step 3 — Background Fetching (`steps/image_fetcher.py`)

Voice durations from Step 2 are needed here so video clips can be filtered by minimum length.

**For each scene**, routes based on `bg_type`:

#### Video backgrounds (`bg_type: "video"`)
Tries Pexels then Pixabay video search using the `video_keyword`:
1. Searches for portrait-orientation clips at least as long as the scene duration
2. Downloads the highest-quality MP4
3. Crops to **1080×1920** with FFmpeg (`scale=-2:1920, crop=1080:1920`)
4. Trims to exact scene duration with a random start offset for variety
5. Falls back to image if both Pexels and Pixabay fail

#### Image backgrounds (`bg_type: "image"`)
Tries five AI/photo sources in order:

| Priority | Source | Quality | Notes |
|---|---|---|---|
| 1 | **Fal.ai FLUX.1-dev** | Best | Requires credits |
| 2 | **HuggingFace FLUX.1-schnell** | High | Free, rate-limited, 768×1344 |
| 3 | **Stability AI SD3.5 Core** | High | 25 free/month, `9:16` ratio, cinematic preset |
| 4 | **Pollinations.ai** | Good | Free, no key needed, 768×1344 |
| 5 | **Pexels Photos** | Real photos | Free with key, portrait orientation |
| 6 | **Picsum** | Real photos | Always works, last resort |
| 7 | **Gradient placeholder** | Minimal | Mood-colored gradient via Pillow |

Every downloaded image is validated: minimum 20KB and minimum 400×225px via Pillow.

**Prompt construction:** `"{image_prompt}, {mood_suffix}, ultra detailed, 8K resolution, professional photography, masterpiece, cinematic color grading, sharp focus, no text, no watermarks"`

---

### Step 4 — Music (`steps/music_handler.py`)

Picks a track from the mood pool that DeepSeek selected (`epic`, `calm`, `melancholic`, `uplifting`, `tense`). Each pool has several Pixabay royalty-free MP3 URLs. Tries mood pool first, then falls back to known-good URLs, then generates silence if all fail.

Result is cached as `assets/background_music.mp3` and reused across runs until the assets folder is cleaned.

---

### Step 5 — Captions (`steps/caption_generator.py`)

**Sub-step A — Combine audio:**
All scene MP3s are concatenated into one file using FFmpeg concat demuxer. Verifies every voice file exists before attempting concat.

**Sub-step B — Whisper transcription:**
`faster-whisper` (base model, CPU, int8 quantization) transcribes the combined audio with `word_timestamps=True` — every word gets an exact start and end timestamp. Falls back to evenly-distributed timing if Whisper fails.

**Sub-step C — Word grouping:**
With `CAPTION_MAX_WORDS=1`, every single word becomes its own caption block. Blocks also break on pauses >0.15s or durations >1.0s.

**Sub-step D — ASS file generation:**
Builds a `.ass` subtitle file using the style choices from DeepSeek's `global_style`:

- **Font:** one of 12 display fonts from `assets/fonts/`
- **Size:** 110–155px (DeepSeek-chosen, validated)
- **Color:** spoken word in DeepSeek-chosen hex (e.g. `#FFD700` yellow, `#FF4444` red, `#00FFF0` cyan)
- **Unspoken color:** usually white or light grey
- **BorderStyle=1:** outline only — no background box
- **Outline:** 8px thick black stroke — readable on any background
- **Shadow:** 2px drop shadow for depth
- **Position:** `lower_third` (320px from bottom), `center`, or `upper_third`
- **ALL CAPS:** every word is uppercased in Python before writing

The font is found by libass via the `fontsdir=assets/fonts` parameter passed to FFmpeg's `ass=` filter.

---

### Step 6 — Video Assembly (`steps/video_assembler.py`)

Four FFmpeg passes:

#### Pass A — Per-scene video rendering
For each scene:

**Image scenes:** FFmpeg loops the still JPEG through:
```
scale=1080:1920 → crop=1080:1920 → zoompan (Ken Burns) → color grade → fps=30 → yuv420p
```

**Ken Burns formulas** use `on/frames` so motion always spans the full clip duration:
| Style | Motion |
|---|---|
| `zoom_in` | 1.0× → 1.55× zoom toward center |
| `zoom_out` | 1.55× → 1.0× zoom away from center |
| `pan_left` | 1.25× zoom + drifts right across frame |
| `pan_right` | 1.25× zoom + drifts left across frame |
| `pan_up` | 1.25× zoom + drifts upward |
| `slow_zoom` | 1.0× → 1.22× subtle push |

**Video scenes:** already cropped to 1080×1920 in Step 3. Only color grade is applied.

**Color grades** (applied to all scenes):
| Grade | Effect |
|---|---|
| `warm` | Contrast +8%, saturation +20%, red curve lifted |
| `cool` | Saturation -10%, blue curve lifted, slightly desaturated |
| `cinematic` | Contrast +12%, lifted blacks, warm-toned curve |
| `vibrant` | Saturation +45%, punchy and colorful |
| `desaturated` | Saturation -45%, high contrast, moody |

#### Pass B — Scene concatenation with transitions
All scene videos joined using the transition style DeepSeek chose:

| Style | How |
|---|---|
| `crossfade` | FFmpeg `xfade=transition=fade`, 0.1s |
| `wipe` | Alternates `xfade=wipeleft` / `wiperight`, 0.1s |
| `zoom_cut` | Hard cut via concat demuxer, no crossfade |
| `black_cut` | `xfade=transition=fadeblack`, 0.18s |

#### Pass C — Audio mix
- Narration: concat → `loudnorm=I=-14:LRA=7:TP=-2` → full volume
- Music: trimmed to video length, 1.5s fade in, 2.5s fade out → 20% volume
- Mixed with `amix=inputs=2:duration=first`

#### Pass D — Final encode
```
video_no_audio + mixed_audio
→ fade in 0.5s / fade out 1.5s
→ ass=yt_captions_tmp.ass:fontsdir=assets/fonts
→ libx264, medium preset, CRF 18
→ AAC 192k
→ +faststart (YouTube streaming)
```

**Windows caption workaround:** FFmpeg's `ass=` filter cannot handle Windows drive-letter paths (`C:\...`). The ASS file is copied to `yt_captions_tmp.ass` (relative path, no drive letter) in the current working directory before encoding.

---

### Step 7 — Metadata
Writes a `.txt` file next to the video with:
- **Title** — SEO-optimized, under 60 chars
- **Description** — with `#Shorts` auto-appended
- **Tags** — comma-separated, paste directly into YouTube Studio
- **Upload checklist** — category, visibility, vertical format confirmation

---

## Configuration

All constants live in `config.py`. Key settings:

```python
# Video format
VIDEO_WIDTH  = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS    = 30
VIDEO_CRF    = 18        # Lower = higher quality, larger file

# Audio mix
NARRATION_VOLUME = 1.0   # Voice at full volume
MUSIC_VOLUME     = 0.20  # Background music at 20%

# Captions
CAPTION_MAX_WORDS         = 1      # Words per flash
CAPTION_MAX_DURATION      = 1.0    # Max seconds per block
CAPTION_PAUSE_THRESHOLD   = 0.15   # Break block on silence gap > this
```

---

## Font Library

All 12 fonts are downloaded automatically to `assets/fonts/` on first run. DeepSeek picks one per video based on topic energy.

| Font | Best for |
|---|---|
| **Bebas Neue** | Aggressive, sport, action |
| **Montserrat Bold** | Clean, professional, educational |
| **Oswald Bold** | Strong, authoritative, news |
| **Anton** | Impactful, shocking, high-energy |
| **Raleway Bold** | Elegant, wellness, lifestyle |
| **Poppins Bold** | Friendly, general purpose |
| **Archivo Black** | Modern, tech, business |
| **Lobster** | Casual, food, lifestyle |
| **Pacifico** | Fun, positive, travel |
| **Righteous** | Bold, urban, streetwear |
| **Exo Bold** | Futuristic, sci-fi, gaming |
| **Nunito Black** | Soft, relatable, personal growth |

---

## Color Grades

| Grade | Look | Best for |
|---|---|---|
| `warm` | Golden tones, lifted shadows | Motivation, lifestyle |
| `cool` | Blue-shifted, desaturated | Tech, business, mystery |
| `cinematic` | High contrast, lifted blacks, film look | Drama, storytelling |
| `vibrant` | Punchy saturation +45% | Energy, fitness, positivity |
| `desaturated` | Moody, muted tones | Dark topics, fear, urgency |

---

## Output Files

Every run produces two files in `output/`:

```
output/
  5_Signs_You_Are_Mentally_Strong_20260601_1430.mp4   ← upload this
  5_Signs_You_Are_Mentally_Strong_20260601_1430.txt   ← paste into YouTube Studio
```

The `.txt` contains:
```
TITLE
-----
5 Signs You Are Mentally Strong

DESCRIPTION
-----------
[150-word description with #Shorts]

TAGS
----
mental strength, mindset, motivation, Shorts

SETTINGS
--------
Made for kids: No
Visibility:    Public
Format:        Vertical 1080x1920 — works on YouTube Shorts, Reels, TikTok
```

---

## Cost Breakdown

**This pipeline is designed to be almost completely free.** The only unavoidable cost is the DeepSeek API call for script writing — roughly $0.0003 per video (three hundredths of a cent). At that rate, $1 buys you over 3,000 videos.

Every other component uses free tiers, free APIs, or runs locally. Each step has multiple fallbacks so production never stops when one service hits its limit.

### What each step costs

| Step | Primary | Fallback 1 | Fallback 2 | Fallback 3 | Cost |
|---|---|---|---|---|---|
| Script | DeepSeek Chat | — | — | — | ~$0.0003/video |
| Voice | ElevenLabs (free tier) | Kokoro ONNX (local) | Edge TTS (Microsoft free) | Silence | **$0** |
| Video BG | Pexels (free API) | Pixabay (free API) | → image fallback | — | **$0** |
| Image BG | Fal.ai FLUX | HuggingFace FLUX | Stability AI | Pollinations | **$0** |
| Image BG | ↑ exhausted? | ↑ connection error? | ↑ 25/month limit? | **Pollinations (unlimited)** | **$0** |
| Music | Pixabay mood pool | Known-good URLs | Silent audio | — | **$0** |
| Captions | Whisper (local CPU) | Timing fallback | — | — | **$0** |
| Fonts | Google Fonts GitHub | Google Fonts CSS API | System fonts | — | **$0** |

### Free tier limits

| Service | Free limit | Resets |
|---|---|---|
| ElevenLabs | 10,000 characters/month | Monthly |
| Stability AI | 25 images/month | Monthly |
| Fal.ai | $5 one-time credit | One-time |
| HuggingFace | Rate-limited, no hard cap | Continuous |
| Pollinations | Unlimited | Never |
| Pexels | 200 requests/hour | Hourly |
| Pixabay | No documented cap | — |
| Kokoro ONNX | Unlimited (runs locally) | Never |
| Whisper | Unlimited (runs locally) | Never |

### The math

A typical 6-scene Short uses:
- 1 DeepSeek API call → ~$0.0003
- 6 ElevenLabs TTS calls → ~600 chars each → ~3,600 chars total (out of 10,000 free/month)
- 6 backgrounds → Pexels/Pixabay (free) or Pollinations (free)
- 1 music track → Pixabay (free)
- 1 Whisper transcription → local CPU (free)

**You can make ~2–3 videos per day and stay entirely within free tier limits on all services.**

---

## Project Structure

```
reelskit_engine/
├── make_video.py              ← Entry point CLI
├── config.py                  ← All constants, API keys, font/style tables
├── test_full.py               ← Quick test (bypasses DeepSeek)
├── requirements.txt
├── .env                       ← Your API keys (never commit this)
├── .env.example               ← Template
│
├── steps/
│   ├── script_writer.py       ← DeepSeek API — script + style decisions
│   ├── image_fetcher.py       ← 7-source image/video background pipeline
│   ├── voice_generator.py     ← 4-engine TTS pipeline
│   ├── music_handler.py       ← Mood-based music pool + download
│   ├── caption_generator.py   ← Whisper transcription + ASS subtitle builder
│   ├── video_assembler.py     ← All FFmpeg operations
│   └── uploader.py            ← YouTube Data API v3 (optional)
│
├── assets/                    ← Temp files, cleaned after each run
│   └── fonts/                 ← 12 display fonts (persists between runs)
│
├── output/                    ← Final videos + metadata .txt files
│
├── kokoro-v1.0.onnx           ← 310MB local TTS model (download separately)
└── voices-v1.0.bin            ← 26MB Kokoro voice pack (download separately)
```

---

## Troubleshooting

### `ModuleNotFoundError: No module named 'dotenv'`
Run from the correct directory with the correct Python:
```bash
cd reelskit_engine
python make_video.py "topic"
# Or use the explicit Python path:
"C:\Users\YourName\AppData\Local\Programs\Python\Python311\python.exe" make_video.py "topic"
```

### FFmpeg not found
The pipeline reads PATH from the Windows registry at startup. If you just installed FFmpeg via `winget`, open a new terminal — or just run the script, it will pick up the updated registry PATH automatically.

### Voice file missing after generation
Windows Defender may quarantine freshly created MP3 files. Fix: add `reelskit_engine/assets/` to Windows Defender's exclusion list. Go to: **Windows Security → Virus & threat protection → Manage settings → Add or remove exclusions**.

### `FFmpeg failed during 'scene crossfade concat'`
Certain xfade transitions aren't in every FFmpeg build. The pipeline uses only confirmed-supported transitions: `wipeleft`, `wiperight`, `wipeup`, `wipedown`, `circleopen`, `smoothleft`, `smoothright`, `pixelize`, `dissolve`, `fade`, `fadeblack`.

### Captions not rendering / wrong font
All fonts are installed to `%LOCALAPPDATA%\Microsoft\Windows\Fonts\` so libass can find them. The `fontsdir=assets/fonts` parameter is also passed to the `ass=` filter. If a specific font fails, libass falls back to the next available font.

### Video backgrounds taking too long
Pexels/Pixabay video download + crop can take 2–3 minutes per scene. For faster runs, generate a topic where DeepSeek tends to choose `bg_type: "image"` scenes (abstract topics, concept-heavy content), or add `--scenes 4` to reduce scene count.

### ElevenLabs 402 — library voice
The pipeline uses Sarah (`EXAVITQu4vr4xnSDxMaL`) which is a premade voice available on ElevenLabs free tier. If you get a 402 error with a different voice ID, update `ELEVENLABS_VOICE_ID` in `voice_generator.py` to one from `GET /v1/voices` that has `category: "premade"`.

---

## YouTube Upload Setup (optional)

To enable `--upload`:

1. Create a project at [console.cloud.google.com](https://console.cloud.google.com)
2. Enable the **YouTube Data API v3**
3. Create **OAuth 2.0** credentials (Desktop app type)
4. Download `client_secret.json` and place it in `reelskit_engine/`
5. Set `YOUTUBE_CLIENT_SECRET_PATH=client_secret.json` in `.env`
6. Run with `--upload` — a browser window will open for OAuth the first time

---

## License

MIT
