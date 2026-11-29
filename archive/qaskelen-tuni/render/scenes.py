"""Procedural silhouette scenes for «Қаскелең түні». Drawn at 2x, downscaled for AA."""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_DIR = "/usr/share/fonts/truetype/google-fonts/ofl/firasans/"
F_BLACK = FONT_DIR + "FiraSans-Black.ttf"
F_BOLD = FONT_DIR + "FiraSans-Bold.ttf"
F_ITAL = FONT_DIR + "FiraSans-MediumItalic.ttf"

TEAL_DARK = (8, 22, 30)
TEAL = (22, 62, 74)
AMBER = (255, 176, 72)
SIL = (6, 9, 12)


def font(path, size):
    return ImageFont.truetype(path, size)


def vgrad(w, h, stops):
    """stops: list of (pos0..1, (r,g,b))"""
    y = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 1, 3))
    for c in range(3):
        xs = [s[0] for s in stops]
        ys = [s[1][c] for s in stops]
        out[:, 0, c] = np.interp(y[:, 0], xs, ys)
    arr = np.repeat(out, w, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def add_glow(img, cx, cy, r, color, strength=1.0):
    w, h = img.size
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    g = np.clip(1 - d, 0, 1) ** 2.2 * strength
    for c in range(3):
        a[..., c] += g * color[c]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def light_cone(img, top, bottom_l, bottom_r, color, alpha=70):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([top, bottom_r, bottom_l], fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(30))
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def mountains(d, w, base, amp, seed, color):
    rnd = random.Random(seed)
    pts = [(0, base)]
    x = 0
    y = base - amp * 0.4
    while x < w:
        x += rnd.randint(w // 30, w // 12)
        y = base - amp * (0.3 + 0.7 * rnd.random())
        pts.append((x, y))
    pts += [(w, base + 4000), (0, base + 4000)]
    d.polygon(pts, fill=color)


def person(d, x, feet, h, kind="man", facing=1, color=SIL):
    """Simple silhouette. kind: man, coat, woman, boss"""
    head_r = h * 0.065
    head_c = (x, feet - h + head_r)
    sh_y = feet - h + head_r * 2.3
    sh_w = h * (0.13 if kind != "woman" else 0.1)
    hip_y = feet - h * 0.47
    hem_y = feet - h * (0.27 if kind in ("coat", "boss") else 0.45)
    if kind == "woman":
        hem_y = feet - h * 0.2
    # legs
    lw = h * 0.045
    d.rectangle([x - sh_w * 0.55, hip_y, x - sh_w * 0.55 + lw, feet], fill=color)
    d.rectangle([x + sh_w * 0.55 - lw, hip_y, x + sh_w * 0.55, feet], fill=color)
    # torso / coat
    flare = 1.25 if kind in ("coat", "boss", "woman") else 1.0
    d.polygon([
        (x - sh_w, sh_y), (x + sh_w, sh_y),
        (x + sh_w * flare, hem_y), (x - sh_w * flare, hem_y)], fill=color)
    d.ellipse([x - sh_w, sh_y - h * 0.03, x + sh_w, sh_y + h * 0.05], fill=color)
    # arms
    d.polygon([(x - sh_w, sh_y + 5), (x - sh_w - h * 0.04, hip_y + h * 0.05),
               (x - sh_w + h * 0.01, hip_y + h * 0.06), (x - sh_w + h * 0.03, sh_y + 20)], fill=color)
    d.polygon([(x + sh_w, sh_y + 5), (x + sh_w + h * 0.04, hip_y + h * 0.05),
               (x + sh_w - h * 0.01, hip_y + h * 0.06), (x + sh_w - h * 0.03, sh_y + 20)], fill=color)
    # neck + head
    d.rectangle([x - head_r * 0.45, head_c[1], x + head_r * 0.45, sh_y + 5], fill=color)
    d.ellipse([head_c[0] - head_r, head_c[1] - head_r * 1.1, head_c[0] + head_r, head_c[1] + head_r * 1.1], fill=color)
    if kind == "woman":  # headscarf
        d.polygon([(x - head_r * 1.3, head_c[1] - head_r * 0.2), (x + head_r * 1.3, head_c[1] - head_r * 0.2),
                   (x + head_r * 0.2, sh_y + h * 0.06)], fill=color)
        d.ellipse([x - head_r * 1.25, head_c[1] - head_r * 1.3, x + head_r * 1.25, head_c[1] + head_r * 0.9], fill=color)
    if kind in ("boss",):  # wide shoulders, collar
        d.polygon([(x - sh_w * 1.15, sh_y + 10), (x + sh_w * 1.15, sh_y + 10), (x, sh_y + h * 0.12)], fill=color)
    return head_c, head_r


def wagon(d, x, base, w, h, color=(14, 18, 22), rib=(22, 28, 34)):
    d.rectangle([x, base - h, x + w, base - h * 0.12], fill=color)
    for i in range(1, 12):
        xx = x + w * i / 12
        d.line([(xx, base - h + 10), (xx, base - h * 0.14)], fill=rib, width=6)
    d.rectangle([x + w * 0.42, base - h * 0.85, x + w * 0.58, base - h * 0.16], outline=rib, width=8)
    for wx in (0.12, 0.24, 0.76, 0.88):
        cx = x + w * wx
        r = h * 0.09
        d.ellipse([cx - r, base - r * 2, cx + r, base], fill=(4, 6, 8))
    d.rectangle([x - 30, base - h * 0.2, x + w + 30, base - h * 0.16], fill=color)


def snow_layer(w, h, t, n=260, seed=3, size=6):
    rnd = random.Random(seed)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x0 = rnd.random() * w
        y0 = rnd.random() * h
        sp = 60 + rnd.random() * 140
        s = size * (0.4 + rnd.random())
        y = (y0 + sp * t) % h
        x = x0 + math.sin(t * 0.8 + y0) * 25
        a = int(120 + 120 * rnd.random())
        d.ellipse([x - s, y - s, x + s, y + s], fill=(235, 240, 245, a))
    return layer


def wrap(text, fnt, maxw, d):
    words = text.split()
    lines, cur = [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=fnt) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def text_block(img, text, cy, size, color=(255, 210, 63), fpath=F_BLACK, maxw=900, stroke=7, alpha=255):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fnt = font(fpath, size)
    lines = wrap(text, fnt, maxw, d)
    lh = size * 1.18
    y = cy - lh * len(lines) / 2
    for ln in lines:
        tw = d.textlength(ln, font=fnt)
        d.text(((img.size[0] - tw) / 2, y), ln, font=fnt, fill=color + (alpha,),
               stroke_width=stroke, stroke_fill=(0, 0, 0, alpha))
        y += lh
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


# ---------------- scenes (drawn at S x size) ----------------
W, H = 1080, 1920
OVER = 1.18  # oversize for camera moves
S = 2


def _canvas(stops):
    w, h = int(W * OVER * S), int(H * OVER * S)
    return vgrad(w, h, stops), w, h


def scene_station(with_brothers=False):
    img, w, h = _canvas([(0, (4, 10, 18)), (0.55, (18, 48, 60)), (0.75, (30, 60, 66)), (1, (10, 14, 18))])
    d = ImageDraw.Draw(img)
    mountains(d, w, h * 0.58, h * 0.16, 7, (14, 34, 44))
    mountains(d, w, h * 0.62, h * 0.08, 11, (10, 24, 32))
    plat = h * 0.74
    # station building with sign
    bx0, bx1 = w * 0.05, w * 0.55
    d.rectangle([bx0, plat - h * 0.16, bx1, plat], fill=(12, 18, 24))
    d.polygon([(bx0 - 30, plat - h * 0.16), (bx1 + 30, plat - h * 0.16), ((bx0 + bx1) / 2, plat - h * 0.21)], fill=(10, 15, 20))
    for i in range(5):
        wx = bx0 + 60 + i * (bx1 - bx0 - 120) / 4.6
        d.rectangle([wx, plat - h * 0.1, wx + 90, plat - h * 0.05], fill=(255, 170, 70) if i in (1, 3) else (24, 34, 40))
    sign_y = plat - h * 0.145
    d.rectangle([bx0 + 80, sign_y, bx1 - 80, sign_y + 110], fill=(18, 28, 34))
    f = font(F_BOLD, 92)
    tw = d.textlength("ЧЕМОЛГАН", font=f)
    d.text(((bx0 + bx1) / 2 - tw / 2, sign_y + 4), "ЧЕМОЛГАН", font=f, fill=(210, 220, 215))
    # train on the right
    for k in range(3):
        wagon(d, w * 0.58 + k * w * 0.42, plat - 10, w * 0.4, h * 0.11)
    # platform
    d.rectangle([0, plat, w, h], fill=(16, 20, 24))
    d.line([(0, plat), (w, plat)], fill=(60, 70, 72), width=10)
    # lamp
    lx = w * 0.62 if not with_brothers else w * 0.5
    d.rectangle([lx - 12, plat - h * 0.3, lx + 12, plat], fill=SIL)
    d.rectangle([lx - 70, plat - h * 0.3 - 20, lx + 70, plat - h * 0.3 + 10], fill=SIL)
    img = add_glow(img, lx, plat - h * 0.29, h * 0.22, (255, 170, 70), 0.9)
    img = light_cone(img, (lx, plat - h * 0.29), (lx - w * 0.35, plat + h * 0.05), (lx + w * 0.35, plat + h * 0.05), (255, 180, 90), 80)
    d = ImageDraw.Draw(img)
    if with_brothers:
        ph = h * 0.25
        person(d, lx - w * 0.12, plat + h * 0.04, ph * 1.06, "coat")
        person(d, lx + w * 0.12, plat + h * 0.04, ph, "man")
        # envelope between them
        ex, ey = lx - w * 0.02, plat + h * 0.04 - ph * 0.5
        d.rectangle([ex - 50, ey - 32, ex + 50, ey + 32], fill=(240, 200, 130))
        d.line([(ex - 50, ey - 32), (ex, ey + 4), (ex + 50, ey - 32)], fill=(170, 120, 60), width=6)
    return img


def scene_envelope():
    img, w, h = _canvas([(0, (10, 8, 6)), (1, (24, 16, 10))])
    img = add_glow(img, w / 2, h * 0.45, h * 0.45, (200, 120, 50), 0.6)
    d = ImageDraw.Draw(img)
    ew, eh = w * 0.7, w * 0.45
    x0, y0 = w / 2 - ew / 2, h * 0.43 - eh / 2
    d.rounded_rectangle([x0 + 30, y0 + 40, x0 + ew + 30, y0 + eh + 40], 20, fill=(0, 0, 0))
    d.rounded_rectangle([x0, y0, x0 + ew, y0 + eh], 20, fill=(226, 196, 140))
    d.line([(x0, y0), (w / 2, y0 + eh * 0.45), (x0 + ew, y0)], fill=(160, 120, 70), width=8)
    f = font(F_ITAL, 120)
    f2 = font(F_ITAL, 72)
    d.text((x0 + 120, y0 + eh * 0.52), "Сағат", font=f, fill=(40, 40, 90))
    d.text((x0 + 120, y0 + eh * 0.52 + 150), "Шамалған, жүк бекеті, 3-қойма", font=f2, fill=(40, 40, 90))
    # hands (silhouettes)
    for side in (-1, 1):
        hx = w / 2 + side * ew * 0.5
        d.ellipse([hx - 150, y0 + eh * 0.55, hx + 150, y0 + eh * 1.15], fill=(18, 12, 9))
        d.polygon([(hx - side * 40, y0 + eh), (hx + side * 260, h), (hx + side * 700, h), (hx + side * 140, y0 + eh * 0.8)], fill=(18, 12, 9))
    return img


def scene_train_layer():
    """returns (background, train strip) for horizontal motion"""
    bg, w, h = _canvas([(0, (4, 10, 18)), (0.6, (18, 48, 60)), (1, (10, 14, 18))])
    d = ImageDraw.Draw(bg)
    mountains(d, w, h * 0.58, h * 0.16, 7, (14, 34, 44))
    plat = h * 0.72
    d.rectangle([0, plat, w, h], fill=(16, 20, 24))
    bg = add_glow(bg, w * 0.2, plat - h * 0.25, h * 0.2, (255, 170, 70), 0.7)
    strip = Image.new("RGBA", (w * 3, h), (0, 0, 0, 0))
    ds = ImageDraw.Draw(strip)
    for k in range(7):
        wagon(ds, 40 + k * w * 0.43, plat - 10, w * 0.41, h * 0.13)
    # figure in open door of 2nd wagon
    person(ds, 40 + w * 0.43 + w * 0.205, plat - h * 0.03, h * 0.15, "coat")
    return bg, strip, plat


def scene_kitchen():
    img, w, h = _canvas([(0, (40, 24, 12)), (1, (20, 12, 6))])
    img = add_glow(img, w * 0.3, h * 0.35, h * 0.5, (255, 160, 70), 0.7)
    d = ImageDraw.Draw(img)
    # window
    wx0, wy0, wx1, wy1 = w * 0.42, h * 0.18, w * 0.92, h * 0.52
    win = vgrad(int(wx1 - wx0), int(wy1 - wy0), [(0, (6, 16, 30)), (1, (20, 46, 64))])
    img.paste(win, (int(wx0), int(wy0)))
    d = ImageDraw.Draw(img)
    mx = (wx0 + wx1) / 2
    my = (wy0 + wy1) / 2
    d.rectangle([wx0, wy0, wx1, wy1], outline=(30, 18, 10), width=40)
    d.line([(mx, wy0), (mx, wy1)], fill=(30, 18, 10), width=30)
    d.line([(wx0, my), (wx1, my)], fill=(30, 18, 10), width=30)
    # curtain
    d.polygon([(wx0 - 60, wy0 - 40), (wx0 + 140, wy0 - 40), (wx0 + 40, wy1 + 120), (wx0 - 60, wy1 + 120)], fill=(90, 30, 24))
    # table + teapot
    ty = h * 0.66
    d.rectangle([0, ty, w, h], fill=(26, 14, 8))
    d.rectangle([0, ty - 20, w * 0.7, ty + 10], fill=(60, 34, 18))
    tx = w * 0.2
    d.ellipse([tx - 110, ty - 190, tx + 110, ty - 10], fill=(150, 40, 30))
    d.polygon([(tx + 100, ty - 120), (tx + 230, ty - 200), (tx + 240, ty - 180), (tx + 110, ty - 70)], fill=(150, 40, 30))
    d.ellipse([tx - 30, ty - 230, tx + 30, ty - 180], fill=(150, 40, 30))
    for i, cx in enumerate((tx + 330, tx + 480)):
        d.ellipse([cx - 60, ty - 70, cx + 60, ty - 10], fill=(230, 220, 200))
    # grandmother silhouette at window
    person(d, w * 0.6, h * 0.86, h * 0.48, "woman", color=(14, 8, 5))
    return img


def scene_mercedes():
    img, w, h = _canvas([(0, (6, 10, 20)), (0.5, (30, 44, 66)), (0.62, (60, 60, 70)), (1, (12, 12, 14))])
    d = ImageDraw.Draw(img)
    gy = h * 0.68
    # house
    d.rectangle([w * 0.05, gy - h * 0.2, w * 0.6, gy], fill=(14, 16, 20))
    d.polygon([(w * 0.02, gy - h * 0.2), (w * 0.63, gy - h * 0.2), (w * 0.33, gy - h * 0.29)], fill=(10, 12, 16))
    d.rectangle([w * 0.14, gy - h * 0.14, w * 0.24, gy - h * 0.08], fill=(255, 170, 70))
    # fence
    for i in range(0, int(w), 70):
        d.rectangle([i, gy - h * 0.07, i + 40, gy], fill=(10, 12, 14))
    d.rectangle([0, gy, w, h], fill=(18, 18, 20))
    # W124-ish sedan
    cx, cb = w * 0.55, gy + h * 0.12
    L = w * 0.62
    car = (4, 5, 7)
    d.rounded_rectangle([cx - L / 2, cb - h * 0.075, cx + L / 2, cb - h * 0.02], 30, fill=car)
    d.polygon([(cx - L * 0.28, cb - h * 0.075), (cx - L * 0.18, cb - h * 0.125), (cx + L * 0.16, cb - h * 0.125),
               (cx + L * 0.27, cb - h * 0.075)], fill=car)
    d.polygon([(cx - L * 0.16, cb - h * 0.08), (cx - L * 0.1, cb - h * 0.117), (cx + L * 0.02, cb - h * 0.117),
               (cx + L * 0.02, cb - h * 0.08)], fill=(30, 40, 52))
    d.polygon([(cx + L * 0.04, cb - h * 0.08), (cx + L * 0.04, cb - h * 0.117), (cx + L * 0.14, cb - h * 0.117),
               (cx + L * 0.22, cb - h * 0.08)], fill=(30, 40, 52))
    for wxp in (-0.3, 0.3):
        r = h * 0.03
        d.ellipse([cx + L * wxp - r, cb - r * 1.7, cx + L * wxp + r, cb + r * 0.3], fill=(0, 0, 0))
        d.ellipse([cx + L * wxp - r * 0.5, cb - r * 1.2, cx + L * wxp + r * 0.5, cb - r * 0.2], fill=(40, 42, 46))
    # men
    for i, px in enumerate((w * 0.12, w * 0.24, w * 0.9)):
        person(d, px, gy + h * 0.16, h * 0.27, "coat")
    headlight = (cx + L / 2 - 70, cb - h * 0.055)
    return img, headlight, (w, h)


def scene_boss():
    img, w, h = _canvas([(0, (4, 6, 10)), (0.7, (16, 26, 34)), (1, (6, 8, 10))])
    img = add_glow(img, w * 0.5, h * 0.3, h * 0.35, (255, 160, 70), 0.55)
    d = ImageDraw.Draw(img)
    # gate posts
    d.rectangle([w * 0.05, h * 0.2, w * 0.17, h], fill=(10, 12, 14))
    d.rectangle([w * 0.83, h * 0.2, w * 0.95, h], fill=(10, 12, 14))
    hc, hr = person(d, w * 0.5, h * 1.25, h * 1.05, "boss")
    # half-lit face edge
    d.chord([hc[0] - hr, hc[1] - hr * 1.1, hc[0] + hr, hc[1] + hr * 1.1], -70, 70, fill=(70, 46, 24))
    # mustache + eyes
    d.ellipse([hc[0] + hr * 0.15, hc[1] - hr * 0.2, hc[0] + hr * 0.45, hc[1] - hr * 0.08], fill=(255, 220, 160))
    # prayer beads glint
    bx, by = w * 0.68, h * 0.84
    for i in range(14):
        a = i / 14 * math.pi
        x = bx + math.cos(a) * 70
        y = by + math.sin(a) * 120
        d.ellipse([x - 14, y - 14, x + 14, y + 14], fill=(200, 140, 60))
    return img


def finish(img):
    return img.resize((int(W * OVER), int(H * OVER)), Image.LANCZOS)
