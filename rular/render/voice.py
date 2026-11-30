"""Kazakh narration with Piper (kk-issai-high, speaker 1 = ISSAI KazakhTTS M1 "Iseke").

Order of preference from the bible/task: edge-tts kk-KZ-DauletNeural -> MMS/Piper.
edge-tts / Hugging Face may be blocked in the sandbox; Piper binary + voice are
downloaded from github.com/rhasspy/piper releases (v0.0.2 voice-kk-issai-high).

Produces per-shot wav files and word timings (list of (word, t0, t1) in seconds,
relative to the shot's audio start).
"""
import json, os, re, subprocess, wave
import numpy as np

SR = 22050
WORD_RE = re.compile(r"\S+")
BREAK_RE = re.compile(r"[,.!?:;—…]")


def _piper(piper_bin, model, text, out, speaker=1, length=1.02):
    subprocess.run([piper_bin, "-m", model, "-s", str(speaker), "--length_scale", str(length),
                    "--noise_scale", "0.6", "--noise_w", "0.75", "--sentence_silence", "0.25", "-f", out],
                   input=text.encode(), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def read_wav(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        return x, w.getframerate()


def write_wav(path, x, sr=SR):
    x = np.clip(x, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def trim(x, sr, thr=0.012, pad=0.04):
    env = np.convolve(np.abs(x), np.ones(int(sr * 0.01)) / int(sr * 0.01), "same")
    idx = np.where(env > thr)[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(pad * sr)); b = min(len(x), idx[-1] + int(pad * sr))
    return x[a:b]


def silences(x, sr, thr=0.01, min_len=0.09):
    win = int(sr * 0.01)
    env = np.convolve(np.abs(x), np.ones(win) / win, "same")
    quiet = env < thr
    out, start = [], None
    for i, q in enumerate(quiet[::win]):
        t = i * win
        if q and start is None:
            start = t
        elif not q and start is not None:
            if (t - start) / sr >= min_len:
                out.append((start / sr, t / sr))
            start = None
    return out


def word_weight(piper_bin, model, word, tmp):
    clean = re.sub(r"[«»\"()]", "", word)
    clean = re.sub(r"[,.!?:;—…]+$", "", clean) or word
    if not re.search(r"\w", clean):
        return 0.0
    _piper(piper_bin, model, clean, tmp)
    x, sr = read_wav(tmp)
    return len(trim(x, sr)) / sr


def synth_shot(piper_bin, model, text, out_wav, tmpdir):
    raw = os.path.join(tmpdir, "raw.wav")
    _piper(piper_bin, model, text, raw)
    x, sr = read_wav(raw)
    x = trim(x, sr, pad=0.06)
    dur = len(x) / sr
    words = WORD_RE.findall(text)
    words = [w for w in words if re.search(r"\w", w)] if any(re.search(r"\w", w) for w in words) else words
    # segments between punctuation breaks
    segs, cur = [], []
    for w in words:
        cur.append(w)
        if BREAK_RE.search(w[-1:]) or w.endswith("»,") or w.endswith("»!"):
            segs.append(cur); cur = []
    if cur:
        segs.append(cur)
    weights = {}
    for w in set(words):
        weights[w] = max(0.08, word_weight(piper_bin, model, w, os.path.join(tmpdir, "w.wav")))
    # internal pauses; choose the len(segs)-1 longest as segment boundaries
    gaps = [g for g in silences(x, sr) if 0.05 < g[0] and g[1] < dur - 0.05]
    gaps = sorted(sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[:len(segs) - 1])
    bounds = [0.0]
    for g in gaps:
        bounds += [g[0], g[1]]
    bounds.append(dur)
    spans = [(bounds[2 * i], bounds[2 * i + 1]) for i in range(len(bounds) // 2)]
    if len(spans) != len(segs):  # fallback: whole duration, weights only
        segs, spans = [words], [(0.0, dur)]
    timings = []
    for seg, (a, b) in zip(segs, spans):
        tot = sum(weights[w] for w in seg)
        t = a
        for w in seg:
            d = (b - a) * weights[w] / tot
            timings.append((w, round(t, 3), round(t + d, 3)))
            t += d
    write_wav(out_wav, x, sr)
    return dur, timings


def postprocess(in_wav, out_wav):
    """Highpass 80 Hz, presence EQ, light compression, very subtle room."""
    af = ("highpass=f=80,equalizer=f=220:t=q:w=1.2:g=1.5,equalizer=f=3200:t=q:w=1.0:g=2.5,"
          "equalizer=f=7500:t=q:w=1.5:g=-1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,"
          "aecho=0.85:0.5:38|61:0.12|0.07")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", in_wav, "-af", af, "-ar", "48000", out_wav], check=True)
