import importlib.util
import json
import os
import re
import sys
import traceback
import requests

sys.path.insert(0, os.path.abspath("pipeline"))

WIDTH = 1280
HEIGHT = 720
MAX_ATTEMPTS = 3

GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
    "gemini-3.6-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
]

GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
]

SYSTEM_PROMPT = """You are a Python procedural animation engineer creating pure code-to-video documentary scenes.
Write a single standalone Python module with NO external image files, NO network calls, NO matplotlib, NO cv2.
Only import standard library modules plus: numpy as np, PIL (Image, ImageDraw, ImageFont, ImageFilter), and pipeline.fx (vertical_gradient, apply_vignette, apply_film_grain, draw_lower_third).

REQUIRED SIGNATURE:
def render_frame(t: float, duration: float, width: int = 1280, height: int = 720) -> Image.Image:

RULES:
- Return an RGB PIL.Image of exact size (width, height).
- Use layered vector silhouettes, atmospheric gradients, fog/mist waves, particles, dramatic lighting, smooth mathematical camera motion (pan/zoom/tilt driven by t / max(duration, 0.01)).
- Call apply_vignette(img, 0.42), apply_film_grain(img, 6.0, seed=int(t * 24)), and draw_lower_third(img, ON_SCREEN_TEXT, t, duration) before returning.
- Output ONLY raw Python code. No explanations, no markdown code fences.
"""

def strip_fences(text):
    text = text.strip()
    m = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return text

def call_gemini(prompt):
    keys = [k.strip() for k in os.environ.get("GEMINI_API_KEY", "").split(",") if k.strip()]
    if not keys:
        return None
    custom = [m.strip() for m in os.environ.get("GEMINI_MODEL", "").split(",") if m.strip()]
    models = custom or GEMINI_MODELS
    last_err = None
    for key in keys:
        for model in models:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
                payload = {
                    "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.4},
                }
                r = requests.post(url, json=payload, timeout=90)
                r.raise_for_status()
                print(f"[LLM] Success via Gemini ({model})")
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            except Exception as e:
                last_err = e
                print(f"[LLM] Gemini ({model}) failed: {e}")
    raise last_err

def call_groq(prompt):
    keys = [k.strip() for k in os.environ.get("GROQ_API_KEY", "").split(",") if k.strip()]
    if not keys:
        return None
    custom = [m.strip() for m in os.environ.get("GROQ_MODEL", "").split(",") if m.strip()]
    models = custom or GROQ_MODELS
    last_err = None
    for key in keys:
        for model in models:
            try:
                url = "https://api.groq.com/openai/v1/chat/completions"
                headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
                payload = {
                    "model": model,
                    "temperature": 0.4,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                }
                r = requests.post(url, headers=headers, json=payload, timeout=90)
                r.raise_for_status()
                print(f"[LLM] Success via Groq ({model})")
                return r.json()["choices"][0]["message"]["content"]
            except Exception as e:
                last_err = e
                print(f"[LLM] Groq ({model}) failed: {e}")
    raise last_err

def call_llm(prompt):
    errors = []
    for name, fn in [("Gemini", call_gemini), ("Groq", call_groq)]:
        try:
            res = fn(prompt)
            if res:
                return strip_fences(res)
        except Exception as e:
            errors.append(f"{name}: {e}")
    raise RuntimeError("All LLM providers failed: " + " | ".join(errors))

def smoke_test(scene_path, duration):
    spec = importlib.util.spec_from_file_location("scene_test", scene_path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    img = mod.render_frame(min(0.5, duration / 2.0), duration, WIDTH, HEIGHT)
    if img.size != (WIDTH, HEIGHT) or img.mode != "RGB":
        raise ValueError(f"Expected RGB ({WIDTH}, {HEIGHT}), got {img.mode} {img.size}")

def write_fallback_scene(scene_path, clip):
    text = json.dumps(clip.get("on_screen_text", ""))
    code = f"""import math
import numpy as np
from PIL import Image, ImageDraw
from pipeline.fx import vertical_gradient, apply_vignette, apply_film_grain, draw_lower_third

ON_SCREEN_TEXT = {text}

def render_frame(t: float, duration: float, width: int = 1280, height: int = 720) -> Image.Image:
    p = t / max(duration, 0.01)
    img = vertical_gradient(width, height, (20, 30, 44), (62, 74, 88))
    draw = ImageDraw.Draw(img)
    cx = int(width * (0.35 + 0.30 * p))
    cy = int(height * 0.42 + 12 * math.sin(p * math.pi * 2))
    draw.ellipse([cx - 210, cy - 68, cx + 210, cy + 68], fill=(135, 145, 155), outline=(70, 80, 90), width=3)
    draw.rectangle([cx - 38, cy + 68, cx + 38, cy + 96], fill=(55, 62, 70))
    img = apply_vignette(img, 0.45)
    img = apply_film_grain(img, 6.0, seed=int(t * 24))
    return draw_lower_third(img, ON_SCREEN_TEXT, t, duration)
"""
    with open(scene_path, "w", encoding="utf-8") as f:
        f.write(code)

def main(job_dir):
    with open(os.path.join(job_dir, "script.json"), "r", encoding="utf-8") as f:
        script = json.load(f)
    with open(os.path.join(job_dir, "audio", "durations.json"), "r", encoding="utf-8") as f:
        durations = json.load(f)

    scenes_dir = os.path.join(job_dir, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)

    for clip in script["clips"]:
        idx = int(clip["clip_index"])
        dur = float(durations[str(idx)]["render_duration"])
        scene_path = os.path.join(scenes_dir, f"clip_{idx:02d}.py")

        base_prompt = f"""Create a rich, atmospheric procedural documentary scene for Clip {idx}.
Tone: {script.get("tone", "Cinematic Documentary")}
Duration: {dur} seconds
Visual Scene Prompt: {clip["visual_scene_prompt"]}
Camera Motion: {clip["camera_motion"]}
On-screen text constant: ON_SCREEN_TEXT = {json.dumps(clip.get("on_screen_text", ""))}
"""
        prompt = base_prompt
        success = False
        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(f"[GEN] clip_{idx:02d} attempt {attempt}/{MAX_ATTEMPTS}")
            try:
                code = call_llm(prompt)
                with open(scene_path, "w", encoding="utf-8") as f:
                    f.write(code + "\n")
                smoke_test(scene_path, dur)
                print(f"[OK] clip_{idx:02d} passed smoke test")
                success = True
                break
            except Exception:
                err = traceback.format_exc()
                print(f"[ERR] clip_{idx:02d} failed:\n{err}")
                prompt = base_prompt + f"\n\nYour previous code failed with this error:\n{err}\nFix it and return ONLY the complete corrected Python module."

        if not success:
            print(f"[FALLBACK] Using safe fallback renderer for clip_{idx:02d}")
            write_fallback_scene(scene_path, clip)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 pipeline/generate_scenes.py <job_dir>")
    main(sys.argv[1])
