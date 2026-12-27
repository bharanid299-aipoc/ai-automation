import math
import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

def lerp(a, b, t):
    return a + (b - a) * t

def ease_in_out_sine(t):
    t = max(0.0, min(1.0, t))
    return -(math.cos(math.pi * t) - 1.0) / 2.0

def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3

def cairo_surface_to_pil(surface):
    w, h = surface.get_width(), surface.get_height()
    buf = surface.get_data()
    arr = np.frombuffer(buf, dtype=np.uint8).reshape((h, w, 4))
    # Cairo ARGB32 on little-endian is BGRA -> convert to RGB
    rgb = arr[:, :, [2, 1, 0]]
    return Image.fromarray(rgb.copy(), mode="RGB")

def vertical_gradient(width, height, top_rgb, bottom_rgb):
    t = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top = np.array(top_rgb, dtype=np.float32)[None, None, :]
    bot = np.array(bottom_rgb, dtype=np.float32)[None, None, :]
    arr = np.broadcast_to(top * (1.0 - t) + bot * t, (height, width, 3)).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")

def draw_fog_band(img, y_center, band_height, color_rgb=(210, 220, 232), alpha=70, phase=0.0, amplitude=18):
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
    draw.polygon(pts, fill=(*color_rgb, int(alpha)))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(6, int(band_height * 0.22))))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def draw_glow(img, cx, cy, radius, color_rgb=(255, 195, 110), alpha=120):
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    r = int(radius)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(*color_rgb, int(alpha)))
    overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(4, int(r * 0.55))))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def apply_vignette(img, strength=0.42):
    arr = np.asarray(img, dtype=np.float32)
    h, w, _ = arr.shape
    y, x = np.ogrid[:h, :w]
    cx, cy = w / 2.0, h / 2.0
    dist = np.sqrt(((x - cx) / cx) ** 2 + ((y - cy) / cy) ** 2)
    mask = 1.0 - np.clip(dist - 0.35, 0.0, 1.2) * strength
    arr *= mask[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

def apply_film_grain(img, amount=5.5, seed=0):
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

    draw.rectangle(
        [x - pad_x, y - pad_y, x + tw + pad_x, y + th + pad_y],
        fill=(10, 14, 20, int(alpha * 0.72)),
    )
    draw.rectangle(
        [x - pad_x, y - pad_y, x - pad_x + 4, y + th + pad_y],
        fill=(218, 165, 65, alpha),
    )
    draw.text((x, y), text, font=font, fill=(242, 244, 248, alpha))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")

def finish_frame(img, on_screen_text, t, duration, target_w=1280, target_h=720, grain=5.5, vignette=0.42):
    if img.size != (target_w, target_h):
        img = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if img.mode != "RGB":
        img = img.convert("RGB")
    img = apply_vignette(img, vignette)
    img = apply_film_grain(img, grain, seed=int(t * 24))
    return draw_lower_third(img, on_screen_text, t, duration)
