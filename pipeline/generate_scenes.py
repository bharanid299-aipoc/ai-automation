import time
import signal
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
]

STYLE_PRESETS = {
    "roblox_blocky": (
        "Bright Colorful Blocky 2.5D Roblox Style: sunny sky-blue to soft-white daytime gradients, vibrant green grass blocks, "
        "clean geometric platforms/buildings, crisp shadows. ALWAYS reuse draw_roblox_char(img, x, y, t, scale=..., shirt_rgb=..., pants_rgb=..., action='walk'|'run'|'idle'|'wave'|'jump', expression='happy'|'shock'|'angry'|'sad') "
        "from pipeline.characters instead of drawing characters from scratch."
    ),
    "documentary_25d": (
        "Cinematic 2.5D Documentary: muted slate blue, charcoal, and warm amber highlights. "
        "Soft atmospheric mist using draw_fog_band(), radial light blooms using draw_glow(), "
        "4 parallax layers (sky gradient, distant hills/waves at 0.15x, detailed subject at 0.5x, foreground fog at 1.0x)."
    ),
    "noir_cutout": (
        "High-Contrast Atmospheric Film Noir Cutout: NEVER use pure black #000000 sky—always use a rich slate-to-mist gradient "
        "(e.g. (22, 32, 46) to (68, 82, 98)). Do NOT scatter starfield dots; use slanted mist/rain particles (speed_x=-40, speed_y=180). "
        "Use dramatic diagonal searchlights, layered silhouettes with parallax offset_x drift, apply_planar_reflection() over water, "
        "and if the clip describes a crash/impact/wire hit, call camera_shake(img, t, impact_t=duration*0.68) with an amber spark burst."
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

EXACT pipeline.fx FUNCTION SIGNATURES (use ONLY these exact parameter names):
- lerp(a, b, t) -> float
- ease_in_out_sine(t) -> float
- ease_out_cubic(t) -> float
- vertical_gradient(width, height, top_rgb, bottom_rgb) -> RGB Image
- draw_fog_band(img, y_center, band_height, color_rgb=(210, 220, 232), alpha=70, phase=0.0, amplitude=18) -> RGB Image
- draw_glow(img, cx, cy, radius, color_rgb=(255, 195, 110), alpha=120) -> RGB Image
- apply_displacement_map(img, strength=6.0, freq=0.025, phase=0.0) -> RGB Image
- apply_flow_map(img, t, strength=8.0, scale=0.015) -> RGB Image
- generate_pbr_texture(width, height, base_rgb=(90, 98, 108), roughness=0.5, bump_strength=18.0, seed=42) -> RGB Image
- apply_planar_reflection(img, horizon_y, wave_strength=4.0, phase=0.0, reflectivity=0.45) -> RGB Image
- apply_emissive_bloom(img, threshold=190, blur_radius=18, intensity=0.85) -> RGB Image
- draw_volumetric_light(img, origin_xy, target_xy, spread=180, color_rgb=(255, 224, 150), alpha=70) -> RGB Image
- draw_soft_shadow(img, bbox, blur=16, alpha=110) -> RGB Image
- apply_ambient_occlusion(img, strength=0.35, radius=18) -> RGB Image
- apply_color_grade(img, contrast=1.12, saturation=0.88, shadow_tint=(0.94, 0.98, 1.06), highlight_tint=(1.05, 1.01, 0.94)) -> RGB Image
- draw_fractal_tree(draw, x, y, length, angle=-math.pi/2, depth=5, color=(18, 24, 30), width=6) -> None
- apply_alpha_mask(base_img, layer_img, mask_img) -> RGB Image
- scatter_instances(draw_fn, count, area_bbox, seed=7) -> None
- draw_particles(img, t, count=70, color_rgb=(220, 230, 240), speed_x=18.0, speed_y=45.0, size=2, seed=99) -> RGB Image
- apply_vignette(img, strength=0.42) -> RGB Image
- apply_film_grain(img, amount=5.5, seed=0) -> RGB Image
- finish_frame(img, on_screen_text, t, duration, target_w=1280, target_h=720, grain=5.5, vignette=0.42) -> RGB Image

IMPORTANT RULES:
- Whenever calling Image.alpha_composite(a, b), convert BOTH images with .convert("RGBA") first, then .convert("RGB") after.
- Use math.pi (never math.math.pi).
- Any overlay passed to Image.alpha_composite() MUST be created with Image.new('RGBA', img.size, (0, 0, 0, 0)) so dimensions always match.

- Do NOT pass radius/opacity/color/intensity to functions that don't have them above.

PRE-BUILT ART ASSETS (from pipeline.assets import draw_vintage_blimp, draw_ocean_waves, draw_suburban_row):
- draw_vintage_blimp(img, cx, cy, scale=1.0, tilt_deg=0.0, hull_color=(165,175,188), highlight_color=(225,232,240), shadow_color=(72,82,96)) -> RGB Image
- draw_ocean_waves(img, horizon_y, t, base_rgb=(18,28,40), crest_rgb=(95,118,138), layers=5) -> RGB Image
- draw_suburban_row(img, ground_y, offset_x=0.0, silhouette_rgb=(16,20,28), window_rgb=(245,198,108)) -> RGB Image
Whenever a scene features an airship/blimp, ocean, or suburban neighborhood, ALWAYS call these helpers instead of drawing plain ellipses/rectangles.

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
                content = r.json()["choices"][0]["message"].get("content") or ""
                if not content.strip():
                    raise ValueError("Empty content from model")
                return strip_code_fences(content)
            except Exception as e:
                last_err = e
                print(f"[LLM] Groq ({model}) failed: {e}")
    raise last_err


OPENROUTER_MODELS = [
    "openrouter/free",
]

def call_openrouter(prompt):
    keys = [k.strip() for k in os.environ.get("OPENROUTER_API_KEY", "").split(",") if k.strip()]
    if not keys:
        return None
    last_err = None
    for key in keys:
        for model in OPENROUTER_MODELS:
            try:
                r = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "temperature": 0.4,
                        "max_tokens": 4096,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": prompt},
                        ],
                    },
                    timeout=15,
                )
                r.raise_for_status()
                print(f"[LLM] Success via OpenRouter ({model})")
                content = r.json()["choices"][0]["message"].get("content") or ""
                if not content.strip():
                    raise ValueError("Empty content from model")
                return strip_code_fences(content)
            except Exception as e:
                last_err = e
                print(f"[LLM] OpenRouter ({model}) failed: {e}")
    raise last_err


def strip_code_fences(text):
    if not text:
        return ""
    text = str(text).strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text

def call_llm(prompt):
    errors = []
    for name, fn in [("Groq", call_groq), ("OpenRouter", call_openrouter), ("Gemini", call_gemini)]:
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
    def _timeout_handler(signum, frame):
        raise TimeoutError("smoke_test exceeded 15s")
    signal.signal(signal.SIGALRM, _timeout_handler)
    signal.alarm(15)
    try:
        img = mod.render_frame(min(0.5, duration / 2.0), duration, WIDTH, HEIGHT)
    finally:
        signal.alarm(0)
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
        f.write(strip_code_fences(code))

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
                head = "\n".join(code.splitlines()[:12]) if "code" in locals() else "<no code>"
                print(f"[ERR] clip_{idx:02d} failed:\n{err}\n[TRACE] Generated top lines:\n{head}\n---")
                prompt = base_prompt + f"\n\nYour previous code failed with this error:\n{err}\nFix it and return ONLY the complete corrected Python module."

        if not success:
            print(f"[FALLBACK] Using safe fallback renderer for clip_{idx:02d}")
            write_fallback_scene(scene_path, clip)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("Usage: python3 pipeline/generate_scenes.py <job_dir>")
    main(sys.argv[1])
