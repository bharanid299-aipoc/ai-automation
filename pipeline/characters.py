import math
from PIL import Image, ImageDraw

def draw_roblox_char(
    img,
    x,
    y,
    t,
    scale=1.0,
    skin_rgb=(245, 205, 48),     # Classic Roblox yellow
    shirt_rgb=(13, 105, 172),   # Classic blue torso
    pants_rgb=(75, 151, 75),    # Classic green legs
    hair_rgb=(58, 38, 24),
    action="idle",              # "idle", "walk", "run", "wave", "jump"
    facing=1,                   # 1 = right, -1 = left
    expression="happy",         # "happy", "shock", "angry", "sad"
    **kwargs,
):
    """Draw a reusable 2.5D blocky Roblox-style avatar onto an RGB/RGBA Pillow Image."""
    base = img.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    s = float(scale)
    def darken(c, amt=0.72):
        return (int(c[0] * amt), int(c[1] * amt), int(c[2] * amt), 255)
    def rgba(c, a=255):
        return (int(c[0]), int(c[1]), int(c[2]), a)

    # Animation angles / bounce
    bob = 0.0
    leg_swing = 0.0
    arm_swing = 0.0
    wave_ang = 0.0

    if action == "walk":
        bob = abs(math.sin(t * 7.0)) * 5 * s
        leg_swing = math.sin(t * 7.0) * 14 * s
        arm_swing = -leg_swing
    elif action == "run":
        bob = abs(math.sin(t * 12.0)) * 9 * s
        leg_swing = math.sin(t * 12.0) * 24 * s
        arm_swing = -leg_swing * 1.1
    elif action == "jump":
        bob = abs(math.sin(t * 5.0)) * 28 * s
        arm_swing = -18 * s
    elif action == "wave":
        bob = math.sin(t * 3.0) * 2 * s
        wave_ang = math.sin(t * 10.0) * 12 * s
    else:  # idle
        bob = math.sin(t * 2.5) * 2 * s

    cx = int(x)
    cy = int(y - bob)

    # Ground shadow
    d.ellipse([cx - 32 * s, y + 62 * s, cx + 32 * s, y + 76 * s], fill=(0, 0, 0, 90))

    # Dimensions
    leg_w, leg_h = 18 * s, 38 * s
    torso_w, torso_h = 40 * s, 44 * s
    arm_w, arm_h = 15 * s, 40 * s
    head_w, head_h = 34 * s, 32 * s
    side_d = 8 * s * facing  # 2.5D extrusion depth

    def draw_box(bx0, by0, bx1, by1, color):
        # 2.5D side bevel
        sx = [bx1, bx1 + side_d, bx1 + side_d, bx1] if facing > 0 else [bx0, bx0 + side_d, bx0 + side_d, bx0]
        sy = [by0, by0 - 4 * s, by1 - 4 * s, by1]
        d.polygon(list(zip(sx, sy)), fill=darken(color, 0.72))
        # Front face
        d.rectangle([bx0, by0, bx1, by1], fill=rgba(color), outline=darken(color, 0.55), width=max(1, int(2 * s)))

    # 1. Back leg & front leg
    draw_box(cx - 20 * s + leg_swing * 0.6, cy + 28 * s, cx - 2 * s + leg_swing * 0.6, cy + 28 * s + leg_h, pants_rgb)
    draw_box(cx + 2 * s - leg_swing * 0.6, cy + 28 * s, cx + 20 * s - leg_swing * 0.6, cy + 28 * s + leg_h, pants_rgb)

    # 2. Back arm
    draw_box(cx - 36 * s + arm_swing * 0.5, cy - 16 * s, cx - 21 * s + arm_swing * 0.5, cy - 16 * s + arm_h, skin_rgb)
    # Shirt sleeve
    draw_box(cx - 36 * s + arm_swing * 0.5, cy - 16 * s, cx - 21 * s + arm_swing * 0.5, cy - 2 * s, shirt_rgb)

    # 3. Torso
    draw_box(cx - 20 * s, cy - 16 * s, cx + 20 * s, cy + 28 * s, shirt_rgb)

    # 4. Head (slightly rounded Roblox cylinder look)
    hx0, hy0 = cx - head_w / 2, cy - 18 * s - head_h
    hx1, hy1 = cx + head_w / 2, cy - 18 * s
    d.rounded_rectangle([hx0, hy0, hx1, hy1], radius=int(8 * s), fill=rgba(skin_rgb), outline=darken(skin_rgb, 0.6), width=max(1, int(2 * s)))
    # Simple blocky hair cap
    d.rounded_rectangle([hx0 - 2 * s, hy0 - 5 * s, hx1 + 2 * s, hy0 + 10 * s], radius=int(5 * s), fill=rgba(hair_rgb))

    # Eyes & expression
    eye_shift = 4 * s * facing
    ex1, ex2 = cx - 7 * s + eye_shift, cx + 7 * s + eye_shift
    ey = hy0 + 15 * s
    d.ellipse([ex1 - 2.5 * s, ey - 3 * s, ex1 + 2.5 * s, ey + 3 * s], fill=(25, 25, 25, 255))
    d.ellipse([ex2 - 2.5 * s, ey - 3 * s, ex2 + 2.5 * s, ey + 3 * s], fill=(25, 25, 25, 255))

    mx, my = cx + eye_shift, hy0 + 24 * s
    if expression == "shock":
        d.ellipse([mx - 4 * s, my - 4 * s, mx + 4 * s, my + 4 * s], fill=(40, 20, 20, 255))
    elif expression == "angry":
        d.line([mx - 7 * s, my + 2 * s, mx + 7 * s, my - 1 * s], fill=(25, 25, 25, 255), width=max(1, int(2 * s)))
    elif expression == "sad":
        d.arc([mx - 7 * s, my, mx + 7 * s, my + 8 * s], start=180, end=360, fill=(25, 25, 25, 255), width=max(1, int(2 * s)))
    else:  # happy
        d.arc([mx - 8 * s, my - 5 * s, mx + 8 * s, my + 5 * s], start=0, end=180, fill=(25, 25, 25, 255), width=max(1, int(2 * s)))

    # 5. Front arm (supports waving)
    if action == "wave":
        draw_box(cx + 21 * s, cy - 36 * s + wave_ang * 0.4, cx + 36 * s, cy - 16 * s, skin_rgb)
    else:
        draw_box(cx + 21 * s - arm_swing * 0.5, cy - 16 * s, cx + 36 * s - arm_swing * 0.5, cy - 16 * s + arm_h, skin_rgb)
        draw_box(cx + 21 * s - arm_swing * 0.5, cy - 16 * s, cx + 36 * s - arm_swing * 0.5, cy - 2 * s, shirt_rgb)

    return Image.alpha_composite(base, overlay).convert("RGB")
