import numpy as np
from PIL import Image, ImageDraw, ImageFont

def vertical_gradient(width, height, top_rgb, bottom_rgb):
    t = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
    top = np.array(top_rgb, dtype=np.float32)[None, None, :]
    bot = np.array(bottom_rgb, dtype=np.float32)[None, None, :]
    arr = np.broadcast_to(top * (1.0 - t) + bot * t, (height, width, 3)).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")

def apply_vignette(img, strength=0.45):
    arr = np.asarray(img, dtype=np.float32)
    h, w, _ = arr.shape
    y, x = np.ogrid[:h, :w]
    cx, cy = w / 2.0, h / 2.0
    dist = np.sqrt(((x - cx) / cx) ** 2 + ((y - cy) / cy) ** 2)
    mask = 1.0 - np.clip(dist - 0.35, 0.0, 1.2) * strength
    arr *= mask[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

def apply_film_grain(img, amount=7.0, seed=0):
    rng = np.random.default_rng(seed)
    arr = np.asarray(img, dtype=np.float32)
    noise = rng.normal(0.0, amount, (arr.shape[0], arr.shape[1], 1))
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")

def draw_lower_third(img, text, t, duration):
    if not text:
        return img
    # Smooth fade in (0.6s) and fade out (0.6s)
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
