import sys, math, subprocess, wave
sys.path.insert(0, "/home/claude/work")
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
import scenes as s

FPS = 30
W, H = s.W, s.H
OUT = "/home/claude/work/out"

HOOK = "1996 жыл. Сол түні мен ағамды соңғы рет көрдім"
SHOTS = [
    ("station", 5.5, "Шамалған бекеті. Түн. Қар жауып тұр."),
    ("brothers", 6.0, "Ағам маған бір конверт берді де: «Апаға көрсетпе» деді."),
    ("envelope", 6.0, "Ішінде ақша емес. Бір мекенжай мен бір есім: Сағат."),
    ("train", 5.5, "Пойыз жүріп кетті. Ол қайтып оралмады."),
    ("kitchen", 5.5, "Апам үш апта бойы есікке қарап отырды."),
    ("mercedes", 6.0, "Ал төртінші аптада бізге басқа адамдар келді."),
    ("boss", 6.5, "— Ағаң маған қарыз, балам. Енді сен қайтарасың."),
    ("end", 3.5, ""),
]

print("drawing scenes…", flush=True)
ST = {}
ST["station"] = s.finish(s.scene_station())
ST["brothers"] = s.finish(s.scene_station(True))
ST["envelope"] = s.finish(s.scene_envelope())
bg, strip, plat = s.scene_train_layer()
ST["train"] = (s.finish(bg), strip.resize((strip.size[0] // 2, strip.size[1] // 2), Image.LANCZOS))
ST["kitchen"] = s.finish(s.scene_kitchen())
mimg, hl, _ = s.scene_mercedes()
ST["mercedes"] = (s.finish(mimg), (hl[0] / 2, hl[1] / 2))
ST["boss"] = s.finish(s.scene_boss())

BW, BH = int(W * s.OVER), int(H * s.OVER)


def cam(img, p, z0=1.0, z1=1.12, fx=0.5, fy=0.5):
    z = z0 + (z1 - z0) * p
    cw, ch = BW / z, BH / z
    cw, ch = min(cw, BW), min(ch, BH)
    x = (BW - cw) * fx
    y = (BH - ch) * fy
    return img.crop((int(x), int(y), int(x + cw), int(y + ch))).resize((W, H), Image.BILINEAR)


def frame(name, t, dur):
    p = t / dur
    if name in ("station", "brothers"):
        im = cam(ST[name], p, 1.0, 1.1, 0.5, 0.75)
        im = im.convert("RGBA")
        im.alpha_composite(s.snow_layer(W, H, t + (0 if name == "station" else 9), 180, 5, 3))
        im = im.convert("RGB")
    elif name == "envelope":
        im = cam(ST[name], p, 1.0, 1.15, 0.5, 0.45)
    elif name == "train":
        bgi, stp = ST[name]
        im = cam(bgi, 0.0, 1.0, 1.0).convert("RGBA")
        off = int(40 + (p ** 1.6) * 900)
        sw = int(stp.size[0])
        sc = W / BW
        crop = stp.crop((off, 0, off + BW, BH)).resize((W, H), Image.BILINEAR)
        im.alpha_composite(crop)
        im = im.convert("RGB")
    elif name == "kitchen":
        im = cam(ST[name], p, 1.0, 1.12, 0.6, 0.4)
    elif name == "mercedes":
        img, hl = ST[name]
        on = min(1, max(0, (t - 1.5) / 1.0))
        base = img
        if on > 0:
            base = s.add_glow(img, hl[0], hl[1], 420, (255, 235, 190), 1.3 * on)
            base = s.light_cone(base, (hl[0], hl[1]), (hl[0] + 900, hl[1] + 200), (hl[0] + 900, hl[1] - 120), (255, 240, 200), int(70 * on))
        im = cam(base, p, 1.0, 1.08, 0.5, 0.55)
    elif name == "boss":
        im = cam(ST[name], p, 1.0, 1.35, 0.5, 0.3)
        if t > dur - 1.6:
            k = max(0.0, 1 - (t - (dur - 1.6)) / 1.0)
            im = ImageEnhance.Brightness(im).enhance(k)
    else:  # end card
        im = Image.new("RGB", (W, H), (0, 0, 0))
    return im


def overlay(im, name, t, dur, gt):
    # hook at the very start
    if gt < 3.2:
        a = int(255 * min(1, gt / 0.25) * min(1, (3.2 - gt) / 0.3))
        im = s.text_block(im, HOOK, 520, 86, alpha=a)
    # episode badge
    if gt < 3.2:
        d = ImageDraw.Draw(im)
        f = s.font(s.F_BLACK, 40)
        d.rounded_rectangle([60, 140, 290, 210], 14, fill=(255, 210, 63))
        d.text((82, 147), "СЕРИЯ 1", font=f, fill=(0, 0, 0))
    sub = dict((n, tx) for n, _, tx in SHOTS)[name]
    if sub and t > 0.35:
        a = int(255 * min(1, (t - 0.35) / 0.25) * min(1, max(0, (dur - t)) / 0.25))
        im = s.text_block(im, sub, 1330, 60, color=(255, 255, 255), fpath=s.F_BOLD, maxw=880, stroke=6, alpha=a)
    if name == "end":
        a = int(255 * min(1, t / 0.5))
        im = s.text_block(im, "ҚАСКЕЛЕҢ ТҮНІ", 820, 110, alpha=a)
        im = s.text_block(im, "Жалғасы ертең · 20:00", 1000, 58, color=(255, 255, 255), fpath=s.F_BOLD, alpha=a, stroke=4)
    return im


def render_video():
    total = sum(d for _, d, _ in SHOTS)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-vf", "noise=alls=10:allf=t,vignette=PI/4.5,eq=saturation=1.05", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", f"{OUT}/video_noaudio.mp4"]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    gt = 0.0
    XF = 0.4
    for i, (name, dur, _) in enumerate(SHOTS):
        n = int(round(dur * FPS))
        for k in range(n):
            t = k / FPS
            im = frame(name, t, dur)
            if i > 0 and t < XF:  # crossfade from previous shot's last frame
                pn, pd, _ = SHOTS[i - 1]
                prev = frame(pn, pd - 1 / FPS, pd)
                im = Image.blend(prev, im, t / XF)
            im = overlay(im, name, t, dur, gt)
            pr.stdin.write(im.tobytes())
            gt += 1 / FPS
        print(name, "done", flush=True)
    pr.stdin.close(); pr.wait()
    return total


def render_audio(total):
    sr = 44100
    n = int(total * sr)
    t = np.arange(n) / sr
    rng = np.random.default_rng(1)
    # dark pad: A minor-ish, slow swell
    pad = np.zeros(n)
    for f, a in ((55, 0.5), (110, 0.35), (130.8, 0.22), (164.8, 0.2), (220, 0.1)):
        pad += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.11 * t))
    pad *= 0.5 + 0.5 * np.sin(2 * np.pi * t / 9 - 1.5) ** 2
    # wind: smoothed noise
    nz = rng.standard_normal(n)
    k = 400
    wind = np.convolve(nz, np.ones(k) / k, mode="same") * 6
    wind *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * t)
    mix = 0.22 * pad + 0.35 * wind
    # train rumble during shot 4
    starts = np.cumsum([0] + [d for _, d, _ in SHOTS])
    a0, a1 = starts[3], starts[4]
    m = (t >= a0) & (t < a1)
    tt = t[m] - a0
    rum = np.convolve(rng.standard_normal(n), np.ones(60) / 60, mode="same")[m] * 4
    clack = np.zeros_like(tt)
    for c in np.arange(0.6, a1 - a0, 0.45 - 0.0):
        clack += np.exp(-((tt - c) ** 2) / 0.0004) * np.sin(2 * np.pi * 90 * tt)
    mix[m] += (rum * 0.5 + clack * 0.5) * np.minimum(1, tt / 1.0)
    # heartbeat during boss shot
    b0, b1 = starts[6], starts[7]
    for c in np.arange(b0 + 0.5, b1 - 0.6, 0.85):
        for off, amp in ((0, 1.0), (0.18, 0.7)):
            mm = (t > c + off) & (t < c + off + 0.25)
            tt2 = t[mm] - (c + off)
            mix[mm] += amp * 0.9 * np.exp(-tt2 * 22) * np.sin(2 * np.pi * 52 * tt2)
    # final hit on end card
    e0 = starts[7]
    mm = t > e0
    tt3 = t[mm] - e0
    mix[mm] += 0.9 * np.exp(-tt3 * 2.5) * (np.sin(2 * np.pi * 41 * tt3) + 0.3 * np.sin(2 * np.pi * 82 * tt3))
    fade = np.minimum(1, t / 1.0) * np.minimum(1, (total - t) / 1.2)
    mix *= fade
    mix = mix / np.max(np.abs(mix)) * 0.85
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(f"{OUT}/audio.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())


if __name__ == "__main__":
    import os
    os.makedirs(OUT, exist_ok=True)
    total = render_video()
    render_audio(total)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/video_noaudio.mp4", "-i", f"{OUT}/audio.wav",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", f"{OUT}/qaskelen_tuni_s01e01.mp4"], check=True)
    print("ok", total)
