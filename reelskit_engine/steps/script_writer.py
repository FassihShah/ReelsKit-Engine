import json
import time
import requests
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, require_env

SYSTEM_PROMPT = (
    "You are a senior YouTube Shorts creative director specializing in faceless viral content. "
    "You make precise, intentional creative decisions about fonts, colors, pacing, and visual style. "
    "Every decision must serve the topic emotional energy. "
    "Return only valid JSON, no markdown, no extra text."
)

USER_PROMPT_TEMPLATE = """Direct a YouTube Shorts video about: {topic}

Return ONLY this exact JSON structure. Every field is required. No extra keys.

{{
  "title": "SEO-optimized title under 60 chars",
  "description": "100-150 word description ending with #Shorts and 2 relevant hashtags",
  "tags": ["tag1", "tag2", "tag3"],
  "hook": "10-12 word explosive opening line. Spoken before scene 1. Creates immediate curiosity or shock.",

  "global_style": {{
    "font_choice": "Pick ONE font that matches the topic energy. Options: Bebas Neue (aggressive/sport), Montserrat Bold (clean/professional), Oswald Bold (strong/authoritative), Anton (impactful/shocking), Raleway Bold (elegant/wellness), Poppins Bold (friendly/general), Archivo Black (modern/tech), Lobster (casual/lifestyle), Pacifico (fun/positive), Righteous (bold/urban), Exo Bold (futuristic/sci), Nunito Black (soft/relatable)",
    "font_reasoning": "One sentence: why this font for this topic.",
    "caption_color_spoken": "Hex for the word being spoken right now. #FFD700=energy/motivation, #FF4444=intensity/fear, #00FFF0=tech/cool, #FF6B35=warmth/urgency, #A8FF3E=success/growth, #FFFFFF=calm/serious. Pick the one that fits.",
    "caption_color_unspoken": "Hex for words not yet spoken. Usually #FFFFFF or #D0D0D0.",
    "caption_size": 130,
    "caption_position": "lower_third OR center OR upper_third",
    "voice_speed": 0.95,
    "pause_after_hook_ms": 500,
    "color_grade": "warm OR cool OR cinematic OR vibrant OR desaturated",
    "color_grade_reasoning": "One sentence why.",
    "music_mood": "epic OR calm OR melancholic OR uplifting OR tense",
    "transition_style": "crossfade OR wipe OR zoom_cut OR black_cut"
  }},

  "scenes": [
    {{
      "scene_number": 1,
      "narration": "25-40 words. Punchy, conversational, no filler.",
      "bg_type": "video OR image",
      "video_keyword": "2-3 word Pexels search term if bg_type is video. Concrete and visual.",
      "visual_style": "zoom_in OR zoom_out OR pan_left OR pan_right OR pan_up OR slow_zoom",
      "mood": "dark OR hopeful OR energetic OR calm OR dramatic",
      "image_prompt": "Full 30-50 word Flux prompt if bg_type is image. Include subject, lighting, mood, style. No text in image. Portrait/vertical composition.",
      "emphasis_words": ["word1"]
    }}
  ]
}}

Generate exactly {num_scenes} scenes. Target total video length of 45-55 seconds."""


def validate_and_correct(data: dict) -> dict:
    from config import (ALLOWED_FONTS, ALLOWED_COLOR_GRADES, ALLOWED_MUSIC_MOODS,
                        ALLOWED_TRANSITIONS, ALLOWED_CAPTION_POSITIONS,
                        ALLOWED_BG_TYPES, ALLOWED_VISUAL_STYLES, ALLOWED_MOODS)

    if "global_style" not in data or not isinstance(data["global_style"], dict):
        data["global_style"] = {}
    gs = data["global_style"]

    if gs.get("font_choice") not in ALLOWED_FONTS:
        gs["font_choice"] = "Montserrat Bold"
    if gs.get("color_grade") not in ALLOWED_COLOR_GRADES:
        gs["color_grade"] = "warm"
    if gs.get("music_mood") not in ALLOWED_MUSIC_MOODS:
        gs["music_mood"] = "uplifting"
    if gs.get("transition_style") not in ALLOWED_TRANSITIONS:
        gs["transition_style"] = "crossfade"
    if gs.get("caption_position") not in ALLOWED_CAPTION_POSITIONS:
        gs["caption_position"] = "lower_third"
    if not isinstance(gs.get("caption_size"), int):
        gs["caption_size"] = 130
    gs["caption_size"] = max(110, min(155, gs["caption_size"]))
    if not isinstance(gs.get("voice_speed"), (int, float)):
        gs["voice_speed"] = 0.95
    gs["voice_speed"] = max(0.85, min(1.05, float(gs["voice_speed"])))
    if not isinstance(gs.get("pause_after_hook_ms"), int):
        gs["pause_after_hook_ms"] = 500
    if not gs.get("caption_color_spoken"):
        gs["caption_color_spoken"] = "#FFD700"
    if not gs.get("caption_color_unspoken"):
        gs["caption_color_unspoken"] = "#FFFFFF"

    for scene in data.get("scenes", []):
        if scene.get("bg_type") not in ALLOWED_BG_TYPES:
            scene["bg_type"] = "image"
        if scene.get("visual_style") not in ALLOWED_VISUAL_STYLES:
            scene["visual_style"] = "slow_zoom"
        if scene.get("mood") not in ALLOWED_MOODS:
            scene["mood"] = "calm"
        if not scene.get("video_keyword"):
            scene["video_keyword"] = scene.get("image_keyword", "nature background")
        if not scene.get("image_prompt"):
            scene["image_prompt"] = (
                f"cinematic background, {scene.get('mood', 'calm')} atmosphere, "
                "professional photography, no text, portrait orientation"
            )
        if not isinstance(scene.get("emphasis_words"), list):
            scene["emphasis_words"] = []

    data["global_style"] = gs
    return data


def _call_deepseek(messages: list, attempt: int = 1) -> str:
    api_key = DEEPSEEK_API_KEY or require_env("DEEPSEEK_API_KEY")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": DEEPSEEK_MODEL,
        "messages": messages,
        "temperature": 0.8,
        "max_tokens": 4096,
    }
    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/chat/completions",
        headers=headers,
        json=payload,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()


def _clean_json(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        lines = raw.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        raw = "\n".join(lines).strip()
    return raw


def write_script(topic: str, num_scenes: int = 7) -> dict:
    api_key = DEEPSEEK_API_KEY or require_env("DEEPSEEK_API_KEY")

    user_prompt = USER_PROMPT_TEMPLATE.format(topic=topic, num_scenes=num_scenes)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    for attempt in range(1, 4):
        try:
            raw = _call_deepseek(messages, attempt)
            cleaned = _clean_json(raw)
            data = json.loads(cleaned)

            assert "title" in data, "Missing 'title'"
            assert "description" in data, "Missing 'description'"
            assert "hook" in data, "Missing 'hook'"
            assert "scenes" in data and isinstance(data["scenes"], list), "Missing or invalid 'scenes'"
            assert len(data["scenes"]) == num_scenes, f"Expected {num_scenes} scenes, got {len(data['scenes'])}"

            for i, scene in enumerate(data["scenes"]):
                for field in ("scene_number", "narration"):
                    assert field in scene, f"Scene {i+1} missing field '{field}'"

            data = validate_and_correct(data)
            return data

        except (json.JSONDecodeError, AssertionError, KeyError) as e:
            print(f"  [script_writer] Attempt {attempt}/3 failed: {e}")
            if attempt < 3:
                retry_msg = (
                    f"Your previous response had an error: {e}. "
                    f"Return ONLY valid JSON with exactly {num_scenes} scenes. "
                    "No markdown, no explanation, just the raw JSON object."
                )
                messages.append({"role": "assistant", "content": raw if 'raw' in dir() else ""})
                messages.append({"role": "user", "content": retry_msg})
                time.sleep(2 * attempt)
            else:
                raise RuntimeError(f"DeepSeek failed to return valid JSON after 3 attempts: {e}")
        except requests.HTTPError as e:
            status = e.response.status_code if e.response is not None else "?"
            if status == 402:
                raise RuntimeError(
                    "DeepSeek API: Payment Required (402).\n"
                    "  Your account has no credits. Top up at: https://platform.deepseek.com\n"
                    "  DeepSeek is very cheap — $0.14 per million tokens is enough for hundreds of videos."
                )
            if status == 401:
                raise RuntimeError(
                    "DeepSeek API: Unauthorized (401). Check your DEEPSEEK_API_KEY in .env"
                )
            print(f"  [script_writer] HTTP {status} error attempt {attempt}/3: {e}")
            if attempt < 3:
                time.sleep(3 * attempt)
            else:
                raise RuntimeError(f"DeepSeek API error after 3 attempts: {e}")
        except requests.RequestException as e:
            print(f"  [script_writer] Network error attempt {attempt}/3: {e}")
            if attempt < 3:
                time.sleep(3 * attempt)
            else:
                raise RuntimeError(f"DeepSeek API unreachable after 3 attempts: {e}")
