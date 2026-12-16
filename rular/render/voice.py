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


def align(x, sr, text):
    """Word timings by dynamic programming: every real pause is matched to a word boundary (preferably one with
    punctuation or a dash), so that word lengths stay proportional to their letters. Returns [(word, t0, t1)]."""
    words, brk = [], []
    for tok in WORD_RE.findall(text):
        if re.search(r"\w", tok):
            words.append(tok); brk.append(bool(re.search(r"[,.!?:;—…][»\")]*$", tok)))
        elif words:
            brk[-1] = True          # stand-alone dash = pause after the previous word
    n, dur = len(words), len(x) / sr
    wt = [0.10 + 0.055 * len(re.sub(r"\W", "", w)) for w in words]
    cum = np.concatenate([[0], np.cumsum(wt)])
    gaps = [g for g in silences(x, sr, min_len=0.05) if g[0] > 0.08 and g[1] < dur - 0.08]
    lead = next((g[1] for g in silences(x, sr, min_len=0.05) if g[0] <= 0.08), 0.0)
    sc = (dur - lead - sum(b - a for a, b in gaps)) / cum[-1]
    pts = [(0.0, lead)] + gaps + [(dur, dur)]
    m = len(pts)
    cost = np.full((n + 1, m), np.inf); back = {}
    cost[0, 0] = 0
    for j in range(1, m):
        for i in range(1, n + 1):
            if (j == m - 1) != (i == n):
                continue
            for j0 in range(j):
                skipped = sum((b - a) for a, b in pts[j0 + 1:j])
                t0, t1 = pts[j0][1], pts[j][0]
                for i0 in range(i):
                    if not np.isfinite(cost[i0, j0]):
                        continue
                    exp = sc * (cum[i] - cum[i0])
                    c = (t1 - t0 - skipped - exp) ** 2 / exp
                    c += sum((b - a - 0.05) * 3 for a, b in pts[j0 + 1:j] if b - a > 0.1)   # long pause inside a word
                    c += 0.03 * sum(brk[i0:i - 1])                                          # punctuation without a pause
                    if j < m - 1 and not brk[i - 1]:
                        c += 0.05 + 0.8 * (pts[j][1] - pts[j][0])                           # pause without punctuation
                    c += cost[i0, j0]
                    if c < cost[i, j]:
                        cost[i, j] = c; back[i, j] = (i0, j0)
    path, st = [], (n, m - 1)
    while st != (0, 0):
        path.append((back[st], st)); st = back[st]
    out = []
    for (i0, j0), (i, j) in path[::-1]:
        t0, t1 = pts[j0][1], pts[j][0]
        for k in range(i0, i):
            u0 = (cum[k] - cum[i0]) / (cum[i] - cum[i0]); u1 = (cum[k + 1] - cum[i0]) / (cum[i] - cum[i0])
            out.append((words[k], round(float(t0 + (t1 - t0) * u0), 3), round(float(t0 + (t1 - t0) * u1), 3)))
    return out


def synth_shot(piper_bin, model, text, out_wav, tmpdir):
    raw = os.path.join(tmpdir, "raw.wav")
    _piper(piper_bin, model, text, raw)
    x, sr = read_wav(raw)
    x = trim(x, sr, pad=0.06)
    write_wav(out_wav, x, sr)
    return len(x) / sr, align(x, sr, text)


def postprocess(in_wav, out_wav):
    """Highpass 80 Hz, presence EQ, light compression, very subtle room."""
    af = ("highpass=f=80,equalizer=f=220:t=q:w=1.2:g=1.5,equalizer=f=3200:t=q:w=1.0:g=2.5,"
          "equalizer=f=7500:t=q:w=1.5:g=-1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,"
          "aecho=0.85:0.5:38|61:0.12|0.07")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", in_wav, "-af", af, "-ar", "48000", out_wav], check=True)
