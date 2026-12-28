import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---------------- Core Easing ----------------
def lerp(a, b, t):
    return a + (b - a) * t

def ease_in_out_sine(t):
    t = max(0.0, min(1.0, float(t)))
    return -(math.cos(math.pi * t) - 1.0) / 2.0

def ease_out_cubic(t):
    t = max(0.0, min(1.0, float(t)))
    return 1.0 - (1.0 - t) ** 3

# Compatibility stub so old LLM imports never crash
def cairo_surface_to_pil(surface):
    w, h = surface.get_width(), surface.get_height()
    buf = surface.get_data()
    arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 4))
    return Image.fromarray(arr[:, :, [2, 1, 0]].copy(), mode="RGB")

# ---------------- Base Helpers (Forgiving Signatures) ----------------
def vertical_gradient(*args, **kwargs):
    if len(args) >= 1 and isinstance(args[0], Image.Image):
        width, height = args[0].size
        top_rgb = args[1] if len(args) > 1 else kwargs.get("top_rgb", (20, 28, 40))
        bottom_rgb = args[2] if len(args) > 2 else kwargs.get("bottom_rgb", (60, 72, 88))
    else:
        width = int(args[0]) if len(args) > 0 else int(kwargs.get("width", 1280))
        height = int(args[1]) if len(args) > 1 else int(kwargs.get("height", 720))
        top_rgb = args[2] if len(args) > 2 else kwargs.get("top_rgb", (20, 28, 40))
        bottom_rgb = args[3] if len(args) > 3 else kwargs.get("bottom_rgb", (60, 72, 88))
    t = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top = np.array(top_rgb[:3], dtype=np.float32)[None, None, :]
    bot = np.array(bottom_rgb[:3], dtype=np.float32)[None, None, :]
    arr = np.broadcast_to(top * (1.0 - t) + bot * t, (height, width, 3)).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")

def draw_fog_band(img, y_center=400, band_height=140, color_rgb=(210, 220, 232), alpha=70, phase=0.0, amplitude=18, **kwargs):
    if isinstance(band_height, (tuple, list)):
        c = band_height
        color_rgb = c[:3]
        if len(c) == 4:
            alpha = int(c[3])
        band_height = kwargs.get("height_spread", kwargs.get("radius", 140))
    if "height_spread" in kwargs:
        band_height = kwargs["height_spread"]
    if "height_ratio" in kwargs:
        band_height = int(img.size[1] * float(kwargs["height_ratio"]))
    if "radius" in kwargs:
        band_height = kwargs["radius"]
    if "color" in kwargs:
        c = kwargs["color"]
        color_rgb = c[:3]
        if len(c) == 4 and "opacity" not in kwargs and "alpha_multiplier" not in kwargs:
            alpha = int(c[3])
    if "opacity" in kwargs:
        op = kwargs["opacity"]
        alpha = int(op * 255) if isinstance(op, float) and op <= 1.0 else int(op)
    if "alpha_multiplier" in kwargs:
        am = float(kwargs["alpha_multiplier"])
        alpha = int(alpha * am) if am <= 1.0 else int(am)
    if isinstance(color_rgb, (tuple, list)) and len(color_rgb) == 4:
        alpha = int(color_rgb[3])
        color_rgb = color_rgb[:3]

    band_height = int(max(10, float(band_height)))
    y_center = float(y_center)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    pts = []
    step = max(16, w // 40)
    for x in range(0, w + step, step):
        y = y_center + math.sin((x / w) * math.pi * 3.0 + phase) * amplitude
        pts.append((x, y))
    pts.append((w, y_center + band_height))
    pts.append((0, y_center + band_height))
    draw.polygon(pts, fill=(int(color_rgb[0]), int(color_rgb[1]), int(color_rgb[2]), int(max(0, min(255, alpha)))))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(6, int(band_height * 0.22))))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def draw_glow(img, *args, **kwargs):
    if len(args) >= 1 and isinstance(args[0], (tuple, list)):
        cx, cy = float(args[0][0]), float(args[0][1])
        radius = float(args[1]) if len(args) > 1 else float(kwargs.get("radius", 120))
        color_rgb = args[2] if len(args) > 2 else kwargs.get("color_rgb", kwargs.get("color", (255, 195, 110)))
        alpha = args[3] if len(args) > 3 else kwargs.get("alpha", 120)
    else:
        cx = float(args[0]) if len(args) > 0 else float(kwargs.get("cx", img.size[0] / 2))
        cy = float(args[1]) if len(args) > 1 else float(kwargs.get("cy", img.size[1] / 2))
        radius = float(args[2]) if len(args) > 2 else float(kwargs.get("radius", 120))
        color_rgb = args[3] if len(args) > 3 else kwargs.get("color_rgb", kwargs.get("color", (255, 195, 110)))
        alpha = args[4] if len(args) > 4 else kwargs.get("alpha", 120)
    if "color" in kwargs:
        color_rgb = kwargs["color"]
    if isinstance(color_rgb, (tuple, list)) and len(color_rgb) == 4:
        alpha = int(color_rgb[3])
        color_rgb = color_rgb[:3]
    if "opacity" in kwargs:
        op = kwargs["opacity"]
        alpha = int(op * 255) if isinstance(op, float) and op <= 1.0 else int(op)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    r = max(1, int(radius))
    draw.ellipse([int(cx - r), int(cy - r), int(cx + r), int(cy + r)], fill=(int(color_rgb[0]), int(color_rgb[1]), int(color_rgb[2]), int(max(0, min(255, alpha)))))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(4, int(r * 0.55))))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

# ---------------- 1. Displacement Mapping ----------------
def apply_displacement_map(img, strength=6.0, freq=0.025, phase=0.0, **kwargs):
    arr = np.asarray(img.convert("RGB"), dtype=np.uint8)
    h, w, _ = arr.shape
    y, x = np.indices((h, w), dtype=np.float32)
    dx = np.sin(y * freq + phase) * strength
    dy = np.cos(x * freq + phase * 0.7) * (strength * 0.5)
    nx = np.clip((x + dx).astype(np.int32), 0, w - 1)
    ny = np.clip((y + dy).astype(np.int32), 0, h - 1)
    return Image.fromarray(arr[ny, nx].astype(np.uint8), mode="RGB")

# ---------------- 2. Flow Map (UV Advection) ----------------
def apply_flow_map(img, t, strength=8.0, scale=0.015, **kwargs):
    arr = np.asarray(img.convert("RGB"), dtype=np.uint8)
    h, w, _ = arr.shape
    y, x = np.indices((h, w), dtype=np.float32)
    u = np.sin(x * scale + t * 1.4) + np.cos(y * scale * 1.2 - t)
    v = np.cos(x * scale * 0.9 - t * 1.1) + np.sin(y * scale + t * 0.8)
    nx = np.clip((x + u * strength * 0.5).astype(np.int32), 0, w - 1)
    ny = np.clip((y + v * strength * 0.5).astype(np.int32), 0, h - 1)
    return Image.fromarray(arr[ny, nx].astype(np.uint8), mode="RGB")

# ---------------- 3. Procedural PBR-Style Texture ----------------
def generate_pbr_texture(width, height, base_rgb=(90, 98, 108), roughness=0.5, bump_strength=18.0, seed=42, **kwargs):
    width, height = int(width), int(height)
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, 1.0, (height // 4 + 1, width // 4 + 1)).astype(np.float32)
    bump = np.asarray(
        Image.fromarray(((noise - noise.min()) / (np.ptp(noise) + 1e-5) * 255).astype(np.uint8))
        .resize((width, height), Image.Resampling.BILINEAR)
        .filter(ImageFilter.GaussianBlur(radius=1.5)),
        dtype=np.float32,
    ) / 255.0
    gy, gx = np.gradient(bump)
    light_dir = np.array([-0.6, -0.5, 0.62], dtype=np.float32)
    nx, ny, nz = -gx * bump_strength, -gy * bump_strength, np.ones_like(gx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    ndotl = np.clip((nx * light_dir[0] + ny * light_dir[1] + nz * light_dir[2]) / norm, 0.25, 1.25)
    spec = (np.clip(ndotl, 0.0, 1.0) ** max(2.0, (1.0 - roughness) * 20.0)) * (1.0 - roughness) * 0.35
    base = np.array(base_rgb[:3], dtype=np.float32)[None, None, :]
    out = np.clip(base * ndotl[:, :, None] + spec[:, :, None] * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")

# ---------------- 4. Planar Reflections ----------------
def apply_planar_reflection(img, horizon_y, wave_strength=4.0, phase=0.0, reflectivity=0.45, **kwargs):
    w, h = img.size
    hy = max(10, min(h - 10, int(horizon_y)))
    top = img.crop((0, 0, w, hy))
    refl = top.transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((w, h - hy), Image.Resampling.BILINEAR)
    refl = apply_displacement_map(refl, strength=wave_strength, freq=0.08, phase=phase)
    base_arr = np.asarray(img, dtype=np.float32)
    refl_arr = np.asarray(refl, dtype=np.float32)
    fade = np.linspace(reflectivity, reflectivity * 0.15, h - hy, dtype=np.float32)[:, None, None]
    base_arr[hy:, :, :] = base_arr[hy:, :, :] * (1.0 - fade) + refl_arr * fade
    return Image.fromarray(np.clip(base_arr, 0, 255).astype(np.uint8), mode="RGB")

# ---------------- 5. Emissive + Bloom ----------------
def apply_emissive_bloom(img, threshold=190, blur_radius=18, intensity=0.85, **kwargs):
    arr = np.asarray(img, dtype=np.float32)
    lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    mask = np.clip((lum - threshold) / max(1.0, 255.0 - threshold), 0.0, 1.0)[:, :, None]
    bright = Image.fromarray(np.clip(arr * mask, 0, 255).astype(np.uint8), mode="RGB")
    bloom = np.asarray(bright.filter(ImageFilter.GaussianBlur(radius=blur_radius)), dtype=np.float32)
    out = np.clip(arr + bloom * intensity, 0, 255).astype(np.uint8)
    return Image.fromarray(out, mode="RGB")

# ---------------- 6. Volumetric Light Shafts ----------------
def draw_volumetric_light(img, origin_xy, target_xy, spread=180, color_rgb=(255, 224, 150), alpha=70, **kwargs):
    if "color" in kwargs:
        color_rgb = kwargs["color"][:3]
    if "opacity" in kwargs:
        op = kwargs["opacity"]
        alpha = int(op * 255) if isinstance(op, float) and op <= 1.0 else int(op)
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    ox, oy = origin_xy
    tx, ty = target_xy
    pts = [(ox, oy), (tx - spread, ty), (tx + spread, ty)]
    draw.polygon(pts, fill=(int(color_rgb[0]), int(color_rgb[1]), int(color_rgb[2]), int(alpha)))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=22))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

# ---------------- 7. Soft Shadows ----------------
def draw_soft_shadow(img, bbox, blur=16, alpha=110, **kwargs):
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    x0, y0, x1, y1 = [int(v) for v in bbox]
    draw.ellipse([x0, y0, x1, y1], fill=(5, 8, 12, int(alpha)))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=blur))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

# ---------------- 8. Ambient Occlusion ----------------
def apply_ambient_occlusion(img, strength=0.35, radius=18, **kwargs):
    if "intensity" in kwargs:
        strength = float(kwargs["intensity"])
    arr = np.asarray(img, dtype=np.float32)
    gray = Image.fromarray(np.mean(arr, axis=2).astype(np.uint8), mode="L")
    blurred = np.asarray(gray.filter(ImageFilter.GaussianBlur(radius=radius)), dtype=np.float32) / 255.0
    ao = 1.0 - (1.0 - blurred) * strength
    return Image.fromarray(np.clip(arr * ao[:, :, None], 0, 255).astype(np.uint8), mode="RGB")

# ---------------- 9. Color Grading ----------------
def apply_color_grade(img, contrast=1.12, saturation=0.88, shadow_tint=(0.94, 0.98, 1.06), highlight_tint=(1.05, 1.01, 0.94), **kwargs):
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr = (arr - 0.5) * contrast + 0.5
    lum = (0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2])[:, :, None]
    arr = lum + (arr - lum) * saturation
    sh = np.array(shadow_tint, dtype=np.float32)[None, None, :]
    hi = np.array(highlight_tint, dtype=np.float32)[None, None, :]
    tint = sh * (1.0 - np.clip(lum, 0.0, 1.0)) + hi * np.clip(lum, 0.0, 1.0)
    return Image.fromarray(np.clip(arr * tint * 255.0, 0, 255).astype(np.uint8), mode="RGB")

# ---------------- 10. Fractal Trees ----------------
def draw_fractal_tree(draw, x, y, length, angle=-math.pi / 2, depth=5, color=(18, 24, 30), width=6, **kwargs):
    if depth <= 0 or length < 4:
        return
    x2 = x + math.cos(angle) * length
    y2 = y + math.sin(angle) * length
    draw.line([(int(x), int(y)), (int(x2), int(y2))], fill=color[:3], width=max(1, int(width)))
    draw_fractal_tree(draw, x2, y2, length * 0.72, angle - 0.42, depth - 1, color, width * 0.7)
    draw_fractal_tree(draw, x2, y2, length * 0.72, angle + 0.38, depth - 1, color, width * 0.7)

# ---------------- 11. Alpha Masking ----------------
def apply_alpha_mask(base_img, layer_img, mask_img):
    return Image.composite(layer_img.convert("RGB"), base_img.convert("RGB"), mask_img.convert("L"))

# ---------------- 12. Procedural Instancing ----------------
def scatter_instances(draw_fn, count, area_bbox, seed=7):
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = area_bbox
    for i in range(int(count)):
        x = float(rng.uniform(x0, x1))
        y = float(rng.uniform(y0, y1))
        scale = float(rng.uniform(0.65, 1.35))
        draw_fn(x, y, scale, i)

# ---------------- 13. Particles ----------------
def draw_particles(img, t, count=70, color_rgb=(220, 230, 240), speed_x=18.0, speed_y=45.0, size=2, seed=99, **kwargs):
    if "color" in kwargs:
        color_rgb = kwargs["color"][:3]
    w, h = img.size
    rng = np.random.default_rng(seed)
    xs = rng.uniform(0, w, count)
    ys = rng.uniform(0, h, count)
    alphas = rng.integers(60, 190, count)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    for i in range(count):
        px = int((xs[i] + t * speed_x) % w)
        py = int((ys[i] + t * speed_y) % h)
        r = max(1, int(size))
        draw.ellipse([px - r, py - r, px + r, py + r], fill=(int(color_rgb[0]), int(color_rgb[1]), int(color_rgb[2]), int(alphas[i])))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def camera_zoom(img, zoom=1.0, pan_x=0.0, pan_y=0.0):
    w, h = img.size
    zoom = max(1.0, float(zoom))
    cw, ch = w / zoom, h / zoom
    cx = (w / 2.0) + float(pan_x)
    cy = (h / 2.0) + float(pan_y)
    x0 = max(0.0, min(w - cw, cx - cw / 2.0))
    y0 = max(0.0, min(h - ch, cy - ch / 2.0))
    cropped = img.crop((x0, y0, x0 + cw, y0 + ch))
    return cropped.resize((w, h), Image.Resampling.BILINEAR)

def camera_shake(img, t, impact_t=None, duration=0.45, strength=6.0):
    if impact_t is None or t < impact_t or t > impact_t + duration:
        return img
    decay = 1.0 - (t - impact_t) / duration
    dx = int(math.sin((t - impact_t) * 65.0) * strength * decay)
    dy = int(math.cos((t - impact_t) * 52.0) * strength * decay * 0.7)
    return img.transform(img.size, Image.Transform.AFFINE, (1, 0, dx, 0, 1, dy), resample=Image.Resampling.BILINEAR)

# ---------------- Post-Processing ----------------
def apply_vignette(img, strength=0.42, **kwargs):
    if "intensity" in kwargs:
        strength = float(kwargs["intensity"])
    arr = np.asarray(img, dtype=np.float32)
    h, w, _ = arr.shape
    y, x = np.ogrid[:h, :w]
    cx, cy = w / 2.0, h / 2.0
    dist = np.sqrt(((x - cx) / cx) ** 2 + ((y - cy) / cy) ** 2)
    mask = 1.0 - np.clip(dist - 0.35, 0.0, 1.2) * strength
    arr *= mask[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

def apply_film_grain(img, amount=5.5, seed=0, **kwargs):
    if "intensity" in kwargs:
        amount = float(kwargs["intensity"])
    rng = np.random.default_rng(seed)
    arr = np.asarray(img, dtype=np.float32)
    noise = rng.normal(0.0, amount, (arr.shape[0], arr.shape[1], 1))
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")

def draw_lower_third(img, text, t, duration):
    if not text:
        return img
    fade_in = min(1.0, max(0.0, t / 0.6))
    fade_out = min(1.0, max(0.0, (duration - t) / 0.6))
    alpha = int(235 * min(fade_in, fade_out))
    if alpha <= 0:
        return img
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = img.size
    font_size = max(18, int(h * 0.036))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 20, 10
    x = int((w - tw) / 2)
    y = int(h * 0.84)
    draw.rectangle([x - pad_x, y - pad_y, x + tw + pad_x, y + th + pad_y], fill=(10, 14, 20, int(alpha * 0.72)))
    draw.rectangle([x - pad_x, y - pad_y, x - pad_x + 4, y + th + pad_y], fill=(218, 165, 65, alpha))
    draw.text((x, y), text, font=font, fill=(242, 244, 248, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def finish_frame(img, on_screen_text, t, duration, target_w=1280, target_h=720, grain=4.0, vignette=0.20):
    p = ease_in_out_sine(t / max(duration, 0.01))
    img = camera_zoom(img, zoom=1.0 + 0.07 * p, pan_x=(p - 0.5) * 18.0)
    if img.size != (target_w, target_h):
        img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    # Lift midtones & shadows so scenes aren't crushed dark (gamma 0.80)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    img = Image.fromarray(np.clip((arr ** 0.80) * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    img = apply_ambient_occlusion(img, strength=0.10, radius=16)
    img = apply_emissive_bloom(img, threshold=215, blur_radius=12, intensity=0.28)
    img = apply_color_grade(img, contrast=1.04, saturation=1.05, shadow_tint=(0.98, 1.00, 1.05), highlight_tint=(1.06, 1.03, 0.96))
    img = apply_vignette(img, min(0.20, vignette))
    img = apply_film_grain(img, grain, seed=int(t * 24))
    return draw_lower_third(img, on_screen_text, t, duration)
