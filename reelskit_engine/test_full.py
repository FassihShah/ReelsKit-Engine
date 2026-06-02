"""Full pipeline test — bypasses DeepSeek, tests all new quality improvements."""
import sys, os, time
sys.path.insert(0, ".")
import winreg
def _reg_path(hive, subkey):
    try:
        with winreg.OpenKey(hive, subkey) as k:
            return winreg.QueryValueEx(k, "PATH")[0]
    except Exception:
        return ""
_sys_path = _reg_path(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")
_usr_path = _reg_path(winreg.HKEY_CURRENT_USER, r"Environment")
os.environ["PATH"] = _sys_path + ";" + _usr_path + ";" + os.environ.get("PATH", "")
os.environ["PYTHONIOENCODING"] = "utf-8"

from steps import image_fetcher, voice_generator, caption_generator, music_handler, video_assembler

script = {
    "title": "3 Habits That Change Your Life",
    "hook": "Most people never do this. But winners do it every single day.",
    "scenes": [
        {
            "scene_number": 1,
            "narration": "Wake up before the world gets loud. That silence is your edge. Own your mornings and you own your life.",
            "visual_style": "zoom_in",
            "mood": "dramatic",
            "image_prompt": "Lone person silhouette standing at cliff edge at sunrise, portrait orientation, fiery orange sky behind them, dramatic cinematic lighting, vertical composition, ultra detailed, 8K",
            "image_keyword": "sunrise silhouette",
        },
        {
            "scene_number": 2,
            "narration": "Move your body every day. Just ten minutes. It rewires your brain and makes you unstoppable.",
            "visual_style": "pan_left",
            "mood": "energetic",
            "image_prompt": "Athletic person running through misty forest trail at golden hour, portrait vertical composition, motion blur, vivid greens and golds, cinematic, dynamic energy",
            "image_keyword": "running forest",
        },
        {
            "scene_number": 3,
            "narration": "Write one sentence of gratitude every morning. One line. It changes how your brain sees the entire world.",
            "visual_style": "zoom_out",
            "mood": "hopeful",
            "image_prompt": "Close-up of hands writing in leather journal at cozy wooden desk, warm golden morning light, steaming coffee beside it, portrait orientation, shallow depth of field, cinematic warmth",
            "image_keyword": "journal writing",
        },
    ],
}

start = time.time()

print("\n[Step 1] Fetching high-quality scene images...")
image_fetcher.fetch_images(script["scenes"])

print("\n[Step 2] Generating ElevenLabs voiceover...")
durations = voice_generator.generate_voiceover(script["scenes"], script["hook"])
print(f"  Durations: {[f'{d:.1f}s' for d in durations]}, total: {sum(durations):.1f}s")

print("\n[Step 3] Background music...")
music_path = music_handler.get_music(sum(durations))

print("\n[Step 4] Generating cinematic captions...")
ass_path = caption_generator.generate_captions(script["scenes"], durations, script["hook"])

print("\n[Step 5] Assembling final video...")
final = video_assembler.assemble_final_video(
    scenes=script["scenes"],
    durations=durations,
    music_path=music_path,
    ass_path=ass_path,
    title=script["title"],
)

elapsed = time.time() - start
sz_mb = final.stat().st_size / 1024 / 1024
print(f"\n{'='*60}")
print(f"  OUTPUT: {final}")
print(f"  SIZE:   {sz_mb:.1f} MB")
print(f"  TIME:   {elapsed:.0f}s ({elapsed/60:.1f} min)")
print(f"{'='*60}")
