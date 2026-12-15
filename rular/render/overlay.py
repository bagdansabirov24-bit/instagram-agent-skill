"""2D overlays for «Қазақтың рулары»: badge, titles, word-by-word subtitles, 3D labels, icons.
Safe zones: nothing below y = H-300, nothing within ~150 px of the right edge."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1080, 1920
SAFE_R = W - 150
SAFE_B = H - 300
CX = (40 + SAFE_R) // 2  # visual centre of the safe area
YELLOW = (255, 210, 63)
FONT_XB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_SB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
_F = {}


def font(path, size):
    k = (path, size)
    if k not in _F:
        _F[k] = ImageFont.truetype(path, size)
    return _F[k]


def text_w(d, s, f):
    return d.textlength(s, font=f)


def fit_font(d, s, path, size, maxw):
    while size > 20 and text_w(d, s, font(path, size)) > maxw:
        size -= 2
    return font(path, size)


def badge(img, num):
    d = ImageDraw.Draw(img, "RGBA")
    f = font(FONT_B, 34)
    s = f"№{num} · Қазақтың рулары"
    w = text_w(d, s, f)
    x, y = 44, 96
    d.rounded_rectangle((x, y, x + w + 44, y + 62), 31, fill=(20, 16, 14, 170), outline=(236, 184, 64, 255), width=3)
    d.text((x + 22, y + 11), s, font=f, fill=(255, 240, 210))


def title(img, s, a=1.0, y=210, size=74, color=(255, 255, 255), sub=None):
    if not s or a <= 0:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = fit_font(d, s, FONT_XB, size, SAFE_R - 80)
    w = text_w(d, s, f)
    x = CX - w / 2
    dy = (1 - a) * 30
    d.text((x, y + dy), s, font=f, fill=color + (int(255 * a),), stroke_width=7, stroke_fill=(30, 20, 14, int(235 * a)))
    if sub:
        f2 = fit_font(d, sub, FONT_B, 46, SAFE_R - 80)
        w2 = text_w(d, sub, f2)
        d.text((CX - w2 / 2, y + dy + size * 1.25), sub, font=f2, fill=YELLOW + (int(255 * a),), stroke_width=5, stroke_fill=(30, 20, 14, int(235 * a)))
    img.alpha_composite(layer) if img.mode == "RGBA" else img.paste(layer, (0, 0), layer)


def chunks(words, maxc=24):
    out, cur = [], []
    for i, w in enumerate(words):
        if cur and (sum(len(x) + 1 for x in cur) + len(w) > maxc):
            out.append(cur); cur = []
        cur.append(w)
        if w[-1:] in ".!?" and len(cur) >= 1:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def subtitles(img, words, t):
    """words: list of (word, t0, t1) for the current shot (shot-relative t)."""
    if not words:
        return
    toks = [w for w, _, _ in words]
    groups = chunks(toks)
    idx, gi = 0, None
    # find active word
    act = None
    for i, (w, a, b) in enumerate(words):
        if a <= t:
            act = i
    if act is None:
        return
    if t > words[-1][2] + 0.6:
        return
    k = 0
    for g_i, g in enumerate(groups):
        if k <= act < k + len(g):
            gi, start = g_i, k
        k += len(g)
    g = groups[gi]
    d = ImageDraw.Draw(img)
    f = font(FONT_XB, 66)
    space = text_w(d, " ", f)
    widths = [text_w(d, w, f) for w in g]
    tot = sum(widths) + space * (len(g) - 1)
    if tot > SAFE_R - 80:
        f = fit_font(d, " ".join(g), FONT_XB, 66, SAFE_R - 80)
        space = text_w(d, " ", f); widths = [text_w(d, w, f) for w in g]; tot = sum(widths) + space * (len(g) - 1)
    x = CX - tot / 2
    y = SAFE_B - 210
    for j, w in enumerate(g):
        cur = (start + j) == act
        col = YELLOW if cur else (255, 255, 255)
        yy = y - (6 if cur else 0)
        d.text((x, yy), w, font=f, fill=col, stroke_width=7, stroke_fill=(20, 14, 10))
        x += widths[j] + space


def label(img, s, pt, a=1.0, hl=False, size=40):
    if a <= 0 or pt is None:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font(FONT_B, size)
    w = text_w(d, s, f)
    x, y = pt
    x = min(max(x - w / 2 - 18, 40), SAFE_R - w - 36)
    y = min(max(y - 30, 330), SAFE_B - 330)
    bg = (160, 34, 38, int(225 * a)) if hl else (24, 18, 14, int(190 * a))
    d.rounded_rectangle((x, y, x + w + 36, y + size + 22), 14, fill=bg, outline=(236, 184, 64, int(255 * a)), width=3 if hl else 2)
    d.text((x + 18, y + 8), s, font=f, fill=(255, 246, 228, int(255 * a)))
    img.paste(layer, (0, 0), layer)


def bell(d, x, y, s, col):
    d.pieslice((x, y, x + s, y + s * 1.2), 180, 360, fill=col)
    d.polygon([(x, y + s * 0.6), (x + s, y + s * 0.6), (x + s * 1.12, y + s * 0.95), (x - s * 0.12, y + s * 0.95)], fill=col)
    d.ellipse((x + s * 0.38, y + s * 0.92, x + s * 0.62, y + s * 1.12), fill=col)
    d.ellipse((x + s * 0.43, y - s * 0.12, x + s * 0.57, y + s * 0.04), fill=col)


def down_arrow(d, x, y, s, col):
    d.rectangle((x + s * 0.38, y, x + s * 0.62, y + s * 0.55), fill=col)
    d.polygon([(x + s * 0.1, y + s * 0.5), (x + s * 0.9, y + s * 0.5), (x + s * 0.5, y + s)], fill=col)


def cta(img, line, icon, a=1.0, y=1250, size=54):
    """Call-to-action pill with a vector icon ('down' or 'bell') instead of an emoji."""
    if a <= 0:
        return
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = fit_font(d, line, FONT_XB, size, SAFE_R - 200)
    w = text_w(d, line, f)
    isz = int(size * 0.95)
    tot = w + (24 + isz if icon else 0)
    x = CX - tot / 2 - 30
    yy = y + (1 - a) * 40
    d.rounded_rectangle((x, yy, x + tot + 60, yy + size + 44), 24, fill=(160, 34, 38, int(235 * a)), outline=(236, 184, 64, int(255 * a)), width=4)
    d.text((x + 30, yy + 18 + (size - f.size) * 0.6), line, font=f, fill=(255, 255, 255, int(255 * a)))
    ic = (255, 210, 63, int(255 * a))
    if icon == "bell":
        bell(d, x + 30 + w + 24, yy + 22, isz * 0.85, ic)
    elif icon == "down":
        down_arrow(d, x + 30 + w + 24, yy + 22, isz * 0.9, ic)
    img.paste(layer, (0, 0), layer)
