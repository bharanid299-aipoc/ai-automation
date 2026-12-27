import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def draw_vintage_blimp(img, cx, cy, scale=1.0, tilt_deg=0.0, hull_color=(165, 175, 188), highlight_color=(225, 232, 240), shadow_color=(72, 82, 96), **kwargs):
    """Draws a detailed 1940s Navy L-8 blimp with tapered hull, shaded ribs, tail fins, gondola, windows, and rigging."""
    bw, bh = int(680 * scale), int(340 * scale)
    layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ox, oy = bw // 2, int(bh * 0.44)
    rx, ry = int(230 * scale), int(78 * scale)

    # Tail fins (upper, lower, side stabilizers)
    fin_col = (*shadow_color[:3], 255)
    d.polygon([
        (ox - int(155 * scale), oy - int(32 * scale)),
        (ox - int(255 * scale), oy - int(96 * scale)),
        (ox - int(228 * scale), oy - int(12 * scale)),
    ], fill=fin_col)
    d.polygon([
        (ox - int(155 * scale), oy + int(32 * scale)),
        (ox - int(245 * scale), oy + int(84 * scale)),
        (ox - int(220 * scale), oy + int(10 * scale)),
    ], fill=fin_col)

    # Main hull base
    d.ellipse([ox - rx, oy - ry, ox + rx, oy + ry], fill=(*hull_color[:3], 255), outline=(*shadow_color[:3], 255), width=max(1, int(2 * scale)))
    # Crisp pale rim-light arc so hull separates from dark backgrounds
    d.arc([ox - rx, oy - ry, ox + rx, oy + ry], start=190, end=350, fill=(235, 242, 250, 190), width=max(1, int(2.5 * scale)))
    # Top rim highlight band
    d.ellipse([ox - int(rx * 0.88), oy - int(ry * 0.86), ox + int(rx * 0.88), oy + int(ry * 0.12)], fill=(*highlight_color[:3], 130))
    # Bottom underside shadow
    d.pieslice([ox - rx, oy - ry, ox + rx, oy + ry], start=10, end=170, fill=(*shadow_color[:3], 115))

    # Subtle curved structural rib lines
    for i in range(-4, 5):
        lx = ox + int(i * 42 * scale)
        d.arc([lx - int(26 * scale), oy - ry, lx + int(26 * scale), oy + ry], start=-80, end=80, fill=(*shadow_color[:3], 75), width=max(1, int(1.5 * scale)))

    # Nose cone cap
    d.ellipse([ox + rx - int(24 * scale), oy - int(18 * scale), ox + rx + int(6 * scale), oy + int(18 * scale)], fill=(*shadow_color[:3], 255))

    # Rigging cables down to gondola
    gx0, gy0 = ox - int(48 * scale), oy + ry + int(8 * scale)
    gx1, gy1 = ox + int(48 * scale), oy + ry + int(44 * scale)
    for tx in [-70, -35, 35, 70]:
        d.line([(ox + int(tx * scale), oy + int(ry * 0.85)), (ox + int(tx * 0.55 * scale), gy0 + int(4 * scale))], fill=(35, 42, 52, 220), width=max(1, int(1.5 * scale)))

    # Gondola cabin + lit amber windows
    d.rounded_rectangle([gx0, gy0, gx1, gy1], radius=max(2, int(8 * scale)), fill=(32, 38, 48, 255), outline=(18, 22, 28, 255), width=max(1, int(2 * scale)))
    for wx in range(-32, 36, 16):
        px = ox + int(wx * scale)
        d.rectangle([px - int(4 * scale), gy0 + int(10 * scale), px + int(4 * scale), gy0 + int(20 * scale)], fill=(255, 210, 120, 235))

    if abs(tilt_deg) > 0.1:
        layer = layer.rotate(tilt_deg, resample=Image.Resampling.BICUBIC, expand=True)

    paste_x = int(cx - layer.size[0] // 2)
    paste_y = int(cy - layer.size[1] // 2)
    base = img.convert("RGBA")
    base.alpha_composite(layer, dest=(paste_x, paste_y))
    return base.convert("RGB")

def draw_ocean_waves(img, horizon_y, t, base_rgb=(18, 28, 40), crest_rgb=(95, 118, 138), layers=5, **kwargs):
    w, h = img.size
    out = img.convert("RGBA")
    for i in range(layers):
        frac = i / max(1, layers - 1)
        y_base = horizon_y + frac * (h - horizon_y) * 0.92
        amp = 6 + frac * 14
        speed = 0.8 + frac * 1.4
        layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        pts = []
        for x in range(0, w + 24, 24):
            y = y_base + math.sin(x * (0.012 - frac * 0.004) + t * speed + i * 1.7) * amp
            pts.append((x, y))
        pts.extend([(w, h), (0, h)])
        col = tuple(int(base_rgb[c] * (0.7 + 0.5 * (1 - frac))) for c in range(3))
        d.polygon(pts, fill=(*col, 255))
        # Subtle specular crest line
        d.line(pts[:-2], fill=(*crest_rgb[:3], int(55 + frac * 55)), width=2)
        out = Image.alpha_composite(out, layer)
    return out.convert("RGB")

def draw_suburban_row(img, ground_y, offset_x=0.0, silhouette_rgb=(16, 20, 28), window_rgb=(245, 198, 108), **kwargs):
    w, h = img.size
    out = img.convert("RGBA")
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # Ground hill
    d.rectangle([0, int(ground_y), w, h], fill=(*silhouette_rgb, 255))
    spacing = 175
    start = -spacing + int(offset_x) % spacing
    idx = 0
    for x in range(start, w + spacing, spacing):
        hw = 110 + (idx % 3) * 18
        hh = 68 + (idx % 2) * 16
        top_y = int(ground_y) - hh
        # House body & gabled roof
        d.rectangle([x, top_y, x + hw, int(ground_y) + 4], fill=(*silhouette_rgb, 255))
        d.polygon([(x - 10, top_y), (x + hw // 2, top_y - 34), (x + hw + 10, top_y)], fill=(*silhouette_rgb, 255))
        # Warm lit windows
        for wx in (x + 20, x + hw - 38):
            d.rectangle([wx, top_y + 18, wx + 18, top_y + 38], fill=(*window_rgb, 220))
        idx += 1
    out = Image.alpha_composite(out, layer)
    return out.convert("RGB")
