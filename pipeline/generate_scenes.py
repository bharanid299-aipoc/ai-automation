import importlib.util
import json
import os
import re
import sys
import traceback
import requests

sys.path.insert(0, os.path.abspath("."))

WIDTH = 1280
HEIGHT = 720
MAX_ATTEMPTS = 3

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
]

GROQ_MODELS = [
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
]

STYLE_PRESETS = {
    "documentary_25d": (
        "Cinematic 2.5D Documentary: muted slate blue, charcoal, and warm amber highlights. "
        "Soft atmospheric mist using draw_fog_band(), radial light blooms using draw_glow(), "
        "4 parallax layers (sky gradient, distant hills/waves at 0.15x, detailed subject at 0.5x, foreground fog at 1.0x)."
    ),
    "noir_cutout": (
        "High-Contrast Film Noir Cutout: stark charcoal, deep black, and warm cream/ivory silhouettes. "
        "Dramatic diagonal volumetric light beams/searchlights, animated rain streaks, hard-edged paper cutout shadows."
    ),
    "blueprint_schematic": (
        "Technical Blueprint Schematic: deep navy (#0b1a2e) background with subtle crisp grid lines, "
        "glowing cyan (#5ce1e6) and white line-art diagrams, animated dashed callout lines, sweeping radar arcs."
    ),
    "vintage_kodachrome": (
        "Vintage 1940s Kodachrome Film: warm desaturated sepia, muted teal, and golden amber tones. "
        "Soft glowing highlights, subtle projector gate jitter (+/- 1px), warm corner light leaks."
    ),
    "kinetic_infographic": (
        "Modern Minimal Kinetic Infographic: clean dark slate background, geometric map contours, "
        "pulsing location markers, smooth animated route paths, sliding timeline bars, crisp typography."
    ),
}

SYSTEM_PROMPT = """You are a senior Python procedural animation engineer creating high-craft, anti-aliased pure code-to-video documentary scenes.
Write a single standalone Python module with NO external image files, NO network calls, NO matplotlib, NO cv2.
Only import standard library modules plus:
- numpy as np
- pipeline.fx helpers: apply_displacement_map, apply_flow_map, generate_pbr_texture, apply_planar_reflection, apply_emissive_bloom, draw_volumetric_light, draw_soft_shadow, apply_ambient_occlusion, apply_color_grade, draw_fractal_tree, apply_alpha_mask, scatter_instances, draw_particles
- PIL (Image, ImageDraw, ImageFilter, ImageFont)
- pipeline.fx (lerp, ease_in_out_sine, ease_out_cubic, cairo_surface_to_pil, vertical_gradient, draw_fog_band, draw_glow, apply_vignette, apply_film_grain, draw_lower_third, finish_frame)

REQUIRED SIGNATURE:
def render_frame(t: float, duration: float, width: int = 1280, height: int = 720) -> Image.Image:

ART & SMOOTHNESS RULES:
1. Build 4 distinct depth layers: (1) multi-stop sky/background gradient, (2) distant horizon/environment moving at 0.15x speed, (3) detailed multi-part subject with rim lighting/highlights/windows/cables moving at 0.5x speed, (4) foreground drifting fog/rain/particles moving at 1.0x speed.
2. NEVER draw jagged plain rectangles or a single flat oval. Use Pillow + numpy + pipeline.fx helpers (do NOT import cairo) and pass through finish_frame(img, ON_SCREEN_TEXT, t, duration, width, height).
3. Always use smooth easing: p = ease_in_out_sine(t / max(duration, 0.01)). Include continuous secondary motion (drifting fog, rippling waves, flickering lights, or subtle bobbing).
4. Cast all coordinates passed to Python range() or Pillow integer draws with int().
5. Return an RGB PIL.Image of exact size (width, height) by ending render_frame() with finish_frame(...).
6. Output ONLY raw Python code. No explanations, no markdown code fences.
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
                    "generationConfig": {"temperature": 0.45},
                }
                r = requests.post(url, json=payload, timeout=45)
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
                    "temperature": 0.45,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                }
                r = requests.post(url, headers=headers, json=payload, timeout=45)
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
from PIL import ImageDraw
from pipeline.fx import ease_in_out_sine, vertical_gradient, draw_fog_band, finish_frame

ON_SCREEN_TEXT = {text}

def render_frame(t: float, duration: float, width: int = 1280, height: int = 720):
    p = ease_in_out_sine(t / max(duration, 0.01))
    img = vertical_gradient(width, height, (18, 28, 42), (62, 78, 96))
    img = draw_fog_band(img, int(height * 0.62), int(height * 0.25), alpha=65, phase=p * 3.0)
    draw = ImageDraw.Draw(img)
    cx = int(width * (0.35 + 0.30 * p))
    cy = int(height * 0.42 + 12 * math.sin(p * math.pi * 2))
    draw.ellipse([cx - 210, cy - 68, cx + 210, cy + 68], fill=(135, 145, 155), outline=(70, 80, 90), width=3)
    draw.rectangle([cx - 38, cy + 68, cx + 38, cy + 96], fill=(55, 62, 70))
    return finish_frame(img, ON_SCREEN_TEXT, t, duration, width, height)
"""
    with open(scene_path, "w", encoding="utf-8") as f:
        f.write(code)

def main(job_dir):
    with open(os.path.join(job_dir, "script.json"), "r", encoding="utf-8") as f:
        script = json.load(f)
    with open(os.path.join(job_dir, "audio", "durations.json"), "r", encoding="utf-8") as f:
        durations = json.load(f)

    style_key = script.get("animation_style", "documentary_25d")
    style_desc = STYLE_PRESETS.get(style_key, STYLE_PRESETS["documentary_25d"])

    scenes_dir = os.path.join(job_dir, "scenes")
    os.makedirs(scenes_dir, exist_ok=True)

    for clip in script["clips"]:
        idx = int(clip["clip_index"])
        dur = float(durations[str(idx)]["render_duration"])
        scene_path = os.path.join(scenes_dir, f"clip_{idx:02d}.py")

        base_prompt = f"""Create a rich, smooth, anti-aliased procedural documentary scene for Clip {idx}.
Animation Style ({style_key}): {style_desc}
Tone: {script.get("tone", "Cinematic Documentary")}
Duration: {dur} seconds
Visual Scene Prompt: {clip["visual_scene_prompt"]}
Camera Motion: {clip["camera_motion"]}
On-screen text constant: ON_SCREEN_TEXT = {json.dumps(clip.get("on_screen_text", ""))}
"""
        prompt = base_prompt
        success = False
        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(f"[GEN] clip_{idx:02d} ({style_key}) attempt {attempt}/{MAX_ATTEMPTS}")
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
