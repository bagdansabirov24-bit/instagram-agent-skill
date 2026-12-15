"""Render a «Қазақтың рулары» episode: 3D toon frames + overlays, then mux with the audio mix.

usage: python3 render_episode.py <episode_dir> <work_dir> [--frames-only|--sample]
Expects <work_dir>/vo/NN.wav + timings.json (made by voice.py) and <work_dir>/mix.wav (made by audio.py).
"""
import json, math, os, sys, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "3d"))
from core3d import render, grade
import overlay as O
import scenes_rular as SC

FPS = 30
TEMPO = 1.04      # narration sped up slightly in post (pitch kept)
GAP = 0.25        # breath between shots
TAIL = 1.8        # hold on the last shot
RW, RH = 720, 1280
MAX_SUB = 6.3


def plan(ep, timings):
    shots, t = [], 0.0
    n = len(ep["shots"])
    for i, (sh, tm) in enumerate(zip(ep["shots"], timings)):
        words = [(w, a / TEMPO, b / TEMPO) for w, a, b in tm["words"]]
        # voice.py drops stand-alone dashes from the timings; show them in the subtitles after the previous word
        toks = []
        for tok in sh["text"].split():
            if any(ch.isalnum() for ch in tok):
                toks.append(tok)
            elif toks:
                toks[-1] += " " + tok
        if len(toks) == len(words):
            words = [(tok, a, b) for tok, (_, a, b) in zip(toks, words)]
        L = tm["dur"] / TEMPO + (TAIL if i == n - 1 else GAP)
        subs = [0.0]
        if sh["scene"] == "yurt_question":
            subs.append(next(a for w, a, b in words if w.startswith("Келесі")) - 0.05)
        elif L > MAX_SUB or (sh["scene"] in ("fortress_year", "timeline_caravan") and L > 4.0):   # fortress_year needs both halves (timeline + fortress)
            mid = L / 2
            cands = [a for w, a, b in words if 1.5 < a < L - 1.5]
            if cands:
                subs.append(min(cands, key=lambda a: abs(a - mid)) - 0.05)
        shots.append(dict(i=i, start=t, len=L, words=words, subs=subs, shot=sh, vo_dur=tm["dur"] / TEMPO))
        t += L
    return shots, t


def frame_at(args):
    fi, shots, ep, outdir = args
    t = fi / FPS
    s = next(x for x in shots[::-1] if x["start"] <= t + 1e-9)
    lt = t - s["start"]
    k = max(j for j, a in enumerate(s["subs"]) if a <= lt + 1e-9)
    a = s["subs"][k]; b = s["subs"][k + 1] if k + 1 < len(s["subs"]) else s["len"]
    ctx = dict(t=lt, dur=s["len"], k=k, p=(lt - a) / max(b - a, 1e-6), t0=a, words=s["words"], ep=ep, shot=s["shot"])
    sc = SC.SCENES[s["shot"]["scene"]](ctx)
    img = render(sc["meshes"], sc["cam"], sc["look"], RW, RH, ss=1.5)
    img = img.resize((O.W, O.H), Image.LANCZOS)
    img = grade(img, t, glow=sc.get("glow"))
    img = img.convert("RGB")
    # 3D labels
    for name, pt, al, hl in sc.get("labels", []):
        (scr,), z = sc["cam"].project([pt], O.W, O.H)
        if z[0] > 0.1:
            O.label(img, name, (float(scr[0]), float(scr[1])), a=al, hl=hl)
    O.badge(img, ep["number"])
    scene = s["shot"]["scene"]
    ta = min(1.0, (lt + (0.4 if s["i"] == 0 else 0)) / 0.35)
    if scene == "emblem_hook":
        for j, line in enumerate(s["shot"]["title"].split("\n")):
            O.title(img, line, 1.0, y=230 + j * 118, size=92, color=O.YELLOW)
    elif scene == "emblem_title":
        O.title(img, ep["clan"].upper(), ta, y=230, size=120, sub=ep.get("zhuz_line", "Кіші жүз · Әлімұлы"))
    elif scene == "yurt_question":
        O.title(img, s["shot"]["title"], ta, y=230, size=84, color=O.YELLOW)
        if k == 1:
            ca = min(1.0, (lt - a) / 0.35)
            O.cta(img, "Келесі ру қайсы?", "down", ca, y=470)
            O.cta(img, "Комментарийге жаз", None, ca, y=590)
    elif scene == "end_subscribe":
        O.title(img, ep["clan"].upper(), 1.0, y=230, size=110)
        O.cta(img, "@sabr.bogdan — тіркеліңіз", "bell", ta, y=1250, size=52)
    else:
        O.title(img, s["shot"]["title"], ta, y=230, size=68, sub=s["shot"].get("sub"))
    O.subtitles(img, s["words"], lt)
    img.save(os.path.join(outdir, f"f{fi:05d}.jpg"), quality=93)
    return fi


def main():
    epdir, work = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else ""
    ep = json.load(open(os.path.join(epdir, "shots.json")))
    timings = json.load(open(os.path.join(work, "vo", "timings.json")))
    global TEMPO
    TEMPO = float(os.environ.get("TEMPO", ep.get("tempo", TEMPO)))
    shots, total = plan(ep, timings)
    json.dump(dict(shots=[dict(start=s["start"], len=s["len"], vo_dur=s["vo_dur"], subs=s["subs"], scene=s["shot"]["scene"], fx=s["shot"].get("fx", [])) for s in shots], total=total, tempo=TEMPO),
              open(os.path.join(work, "plan.json"), "w"), indent=1)
    print("total", round(total, 2), "s")
    outdir = os.path.join(work, "frames"); os.makedirs(outdir, exist_ok=True)
    nf = int(math.ceil(total * FPS))
    if mode == "--sample":
        fis = []
        for s in shots:
            for j, a in enumerate(s["subs"]):
                b = s["subs"][j + 1] if j + 1 < len(s["subs"]) else s["len"]
                fis.append(int((s["start"] + (a + b) / 2) * FPS))
        outdir = os.path.join(work, "sample"); os.makedirs(outdir, exist_ok=True)
    else:
        fis = [i for i in range(nf) if not os.path.exists(os.path.join(outdir, f"f{i:05d}.jpg"))]
    with Pool(2) as pool:
        for n, _ in enumerate(pool.imap_unordered(frame_at, [(i, shots, ep, outdir) for i in fis], chunksize=4)):
            if n % 200 == 0:
                print("frame", n, "/", len(fis), flush=True)
    if mode:
        return
    out = os.path.join(work, f"{ep['number']:02d}-{ep['slug']}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(outdir, "f%05d.jpg"),
                    "-i", os.path.join(work, "mix.wav"), "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                    "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
