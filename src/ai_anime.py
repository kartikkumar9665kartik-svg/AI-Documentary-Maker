"""AI anime scene generator using Runway Dev's Kling API.
Requires RUNWAYML_API_SECRET. Generates short clips per script scene and joins them.
"""
import argparse
import json
import os
import subprocess
import time
from pathlib import Path

import requests

BASE = "https://api.dev.runwayml.com/v1"
VERSION = "2024-11-06"

def run(cmd):
    subprocess.run(cmd, check=True)

def api_headers():
    key = os.environ.get("RUNWAYML_API_SECRET")
    if not key:
        raise SystemExit("Missing RUNWAYML_API_SECRET. Add it in GitHub Settings > Secrets and variables > Actions.")
    return {"Authorization": f"Bearer {key}", "X-Runway-Version": VERSION, "Content-Type": "application/json"}

def make_prompt(scene, global_style, characters):
    narration = str(scene.get("narration", "")).strip()
    action = scene.get("action") or scene.get("visual") or scene.get("caption") or narration
    names = scene.get("characters", [])
    if isinstance(names, str):
        names = [names]
    character_text = "; ".join(
        f"{name}: {characters.get(name, '')}" for name in names if characters.get(name)
    )
    if not character_text:
        character_text = str(scene.get("character_description", ""))
    emotion = scene.get("emotion", "natural expressive emotion")
    camera = scene.get("camera", "cinematic anime camera movement, clear readable framing")
    return (
        f"{global_style}. Japanese 2D anime feature-film look, hand-drawn animation, "
        "clean consistent line art, rich painted backgrounds, expressive character acting. "
        f"Scene action: {action}. Characters: {character_text or 'characters visually consistent within this shot'}. "
        f"Emotion and facial acting: {emotion}. Camera: {camera}. "
        "Show continuous full-body motion with believable weight, gestures, blinking and changing facial expressions. "
        "No slideshow, no still-photo zoom, no subtitles, no written text, no logos. "
        f"Narration context (do not render as text): {narration}"
    )

def submit_and_wait(prompt, model, duration, ratio, headers, timeout):
    payload = {"model": model, "promptText": prompt, "duration": duration, "ratio": ratio}
    response = requests.post(f"{BASE}/text_to_video", headers=headers, json=payload, timeout=90)
    if response.status_code >= 400:
        raise RuntimeError(f"Runway create task failed ({response.status_code}): {response.text[:1200]}")
    task_id = response.json().get("id")
    if not task_id:
        raise RuntimeError(f"Runway response did not include task id: {response.text[:800]}")
    print(f"  submitted task {task_id}", flush=True)
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = requests.get(f"{BASE}/tasks/{task_id}", headers=headers, timeout=45)
        r.raise_for_status()
        task = r.json()
        status = task.get("status")
        if status == "SUCCEEDED":
            outputs = task.get("output") or []
            if not outputs:
                raise RuntimeError(f"Task succeeded without output URL: {task}")
            return outputs[0]
        if status in ("FAILED", "CANCELLED"):
            raise RuntimeError(f"Runway task {status}: {task}")
        time.sleep(8)
    raise TimeoutError(f"Runway task {task_id} did not finish within {timeout}s")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", default="inputs/script.json")
    ap.add_argument("--out", default="output/documentary.mp4")
    ap.add_argument("--model", choices=["kling_4_flash", "kling_4"], default="kling_4_flash")
    ap.add_argument("--duration", type=int, default=5, help="Generated seconds per scene (3-20 for Flash, 3-30 for Kling 4)")
    ap.add_argument("--ratio", choices=["1280:720", "720:1280"], default="1280:720")
    ap.add_argument("--timeout", type=int, default=1800)
    args = ap.parse_args()

    cfg = json.loads(Path(args.script).read_text(encoding="utf-8"))
    scenes = cfg.get("scenes") or []
    if not scenes:
        raise SystemExit("The script has no scenes.")
    max_duration = 20 if args.model == "kling_4_flash" else 30
    if not 3 <= args.duration <= max_duration:
        raise SystemExit(f"{args.model} duration must be between 3 and {max_duration} seconds.")
    headers = api_headers()
    style = cfg.get("anime_style_prompt") or (
        "A coherent historical documentary sequence in a mature Japanese anime visual style, "
        "cinematic 2D cel animation, hand-painted backgrounds, natural human proportions"
    )
    characters = cfg.get("characters", {})
    work = Path("work/ai_anime")
    work.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, scene in enumerate(scenes, 1):
        prompt = make_prompt(scene, style, characters)
        print(f"[AI ANIME] scene {i}/{len(scenes)} | {args.duration}s | {args.model}", flush=True)
        url = submit_and_wait(prompt, args.model, args.duration, args.ratio, headers, args.timeout)
        clip = work / f"scene_{i:04d}.mp4"
        with requests.get(url, stream=True, timeout=180) as r:
            r.raise_for_status()
            with clip.open("wb") as f:
                for chunk in r.iter_content(1024 * 1024):
                    if chunk:
                        f.write(chunk)
        if not clip.exists() or clip.stat().st_size < 10000:
            raise RuntimeError(f"Downloaded scene {i} is empty or too small.")
        clips.append(clip)

    list_file = work / "concat.txt"
    list_file.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in clips), encoding="utf-8")
    silent = work / "joined_silent.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", str(silent)])

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    voice = Path("inputs/voiceover.mp3")
    if voice.exists():
        run(["ffmpeg", "-y", "-i", str(silent), "-i", str(voice), "-map", "0:v:0", "-map", "1:a:0",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)])
    else:
        run(["ffmpeg", "-y", "-i", str(silent), "-c", "copy", "-movflags", "+faststart", str(out)])
    run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "default=noprint_wrappers=1", str(out)])
    print(f"AI_ANIME_DONE -> {out}", flush=True)

if __name__ == "__main__":
    main()
