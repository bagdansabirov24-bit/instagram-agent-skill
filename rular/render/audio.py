"""Sound for «Қазақтың рулары»: narration placement + synthesized dombyra/kobyz-like bed,
steppe wind, hooves, drums; music ducked under the voice; final loudness −14 LUFS.

usage: python3 audio.py <work_dir>    (needs work/plan.json from render_episode.py and work/vo/NN.wav)
"""
import json, os, subprocess, sys, re
import numpy as np
import scipy.signal as sg
import scipy.io.wavfile as wf

SR = 48000
TEMPO = 1.04
rng = np.random.default_rng(7)


def load(path):
    sr, x = wf.read(path)
    x = x.astype(np.float32) / (32768 if x.dtype == np.int16 else 1)
    if x.ndim > 1:
        x = x.mean(1)
    if sr != SR:
        x = sg.resample_poly(x, SR, sr)
    return x


def vo_process(src, dst):
    af = ("highpass=f=80,equalizer=f=220:t=q:w=1.2:g=1.5,equalizer=f=3200:t=q:w=1.0:g=2.5,"
          "equalizer=f=7500:t=q:w=1.5:g=-1.5,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120:makeup=2,"
          f"atempo={TEMPO},aecho=0.9:0.6:37|59:0.10|0.06")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ar", str(SR), "-ac", "1", dst], check=True)


def karplus(freq, dur, bright=0.5, decay=0.996):
    n = int(dur * SR); N = int(SR / freq)
    buf = rng.uniform(-1, 1, N) * 0.8
    buf = sg.lfilter([bright, 1 - bright], [1], buf)
    out = np.zeros(n)
    b = buf.copy(); i = 0
    for k in range(n):
        out[k] = b[i]
        nxt = (i + 1) % N
        b[i] = decay * 0.5 * (b[i] + b[nxt])
        i = nxt
    return out


def note(m):
    return 440 * 2 ** ((m - 69) / 12)


def music(total):
    n = int(total * SR)
    t = np.arange(n) / SR
    # kobyz-like bowed drone on D2 + A2 with vibrato and slow swells
    drone = np.zeros(n)
    for f0, amp in ((note(38), 0.5), (note(45), 0.28), (note(50), 0.12)):
        vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t + amp * 10)
        ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
        for h in range(1, 9):
            drone += amp / h ** 1.25 * np.sin(h * ph + h)
    drone *= 0.55 + 0.45 * np.sin(2 * np.pi * t / 9.0) ** 2
    b, a = sg.butter(2, 1600 / (SR / 2))
    drone = sg.lfilter(b, a, drone) * 0.16
    # dombyra-like plucks: two strings a fourth apart, "tөкпе"-style rhythm, D minor pentatonic
    pl = np.zeros(n + SR * 2)
    bpm = 96; beat = 60 / bpm
    melody = [62, 65, 67, 69, 67, 65, 62, 60, 62, 65, 69, 72, 69, 67, 65, 62]
    pattern = [(0, 1.0), (0.5, 0.55), (0.75, 0.5)]
    cache = {}
    k = 0; tb = 0.0
    while tb < total:
        m = melody[(k // 2) % len(melody)]
        for off, vel in pattern:
            st = int((tb + off * beat) * SR)
            for mm, vv in ((m - 12, 1.0), (m - 5 - 12, 0.6)):
                key = (mm, round(vel, 2))
                if key not in cache:
                    cache[key] = karplus(note(mm), 1.6, bright=0.35 + 0.3 * vel) * vel
                s = cache[key]
                if st + len(s) < len(pl):
                    pl[st:st + len(s)] += s * vv
        tb += beat; k += 1
    pl = pl[:n] * 0.09
    # steppe wind
    w = rng.normal(0, 1, n)
    b, a = sg.butter(2, [250 / (SR / 2), 1400 / (SR / 2)], "band")
    w = sg.lfilter(b, a, w)
    w *= (0.5 + 0.5 * np.sin(2 * np.pi * t / 6.5 + 1) ** 2) * 0.035
    return drone, pl, w


def hooves(n, a, b):
    out = np.zeros(n)
    t = a
    hit = np.exp(-np.arange(int(0.05 * SR)) / (0.008 * SR)) * np.sin(2 * np.pi * 140 * np.arange(int(0.05 * SR)) / SR)
    while t < b:
        for off in (0, 0.11, 0.22):
            st = int((t + off) * SR)
            if st + len(hit) < n:
                out[st:st + len(hit)] += hit * rng.uniform(0.6, 1.0)
        t += 0.42
    return out * 0.18


def drums(n, a, b):
    out = np.zeros(n)
    L = int(0.45 * SR); tt = np.arange(L) / SR
    tom = np.sin(2 * np.pi * (70 * tt + 60 * (1 - np.exp(-tt * 18)) / 18)) * np.exp(-tt * 7)
    t = a; i = 0
    while t < b:
        st = int(t * SR)
        if st + L < n:
            out[st:st + L] += tom * (1.0 if i % 4 == 0 else 0.6)
        t += 0.31 if i % 2 else 0.31; i += 1
    return out * 0.35


def whoosh(n, at):
    out = np.zeros(n)
    L = int(0.5 * SR)
    x = rng.normal(0, 1, L) * np.hanning(L)
    b, a = sg.butter(2, [600 / (SR / 2), 4000 / (SR / 2)], "band")
    x = sg.lfilter(b, a, x)
    st = int(max(0, at - 0.25) * SR)
    e = min(n, st + L)
    out[st:e] += x[:e - st] * 0.05
    return out


def main():
    work = sys.argv[1]
    global TEMPO
    plan = json.load(open(os.path.join(work, "plan.json")))
    TEMPO = plan.get("tempo", TEMPO)
    total = plan["total"]
    n = int(total * SR) + SR
    voice = np.zeros(n)
    for i, s in enumerate(plan["shots"]):
        dst = os.path.join(work, "vo", f"p{i:02d}.wav")
        vo_process(os.path.join(work, "vo", f"{i:02d}.wav"), dst)
        x = load(dst)
        st = int(s["start"] * SR)
        voice[st:st + len(x)] += x[: n - st]
    drone, pl, wind = music(n / SR)
    fx = np.zeros(n)
    for s in plan["shots"]:
        sc = s["scene"]; a, b = s["start"], s["start"] + s["len"]
        if sc == "rider_toganas":
            fx += hooves(n, a, b)
        if sc == "steppe_hypothesis":
            fx += hooves(n, a + s["subs"][-1], b) * 0.5
        if sc == "fortress_1845":
            fx += drums(n, a, b)
            fx += hooves(n, a + s["subs"][-1], b) * 0.8
        if "hooves" in s.get("fx", []):
            fx += hooves(n, a, b) * 0.8
        if "drums" in s.get("fx", []):
            fx += drums(n, a, b)
        fx += whoosh(n, a)
    # ducking: music lower while the voice speaks
    env = np.abs(voice)
    env = sg.lfilter([1 - 0.9995], [1, -0.9995], env)
    env = env / (env.max() + 1e-9)
    duck = 1 - 0.55 * np.clip(env * 6, 0, 1)
    mus = (drone + pl) * duck + wind * (0.6 + 0.4 * duck)
    fade = np.ones(n); fl = int(1.5 * SR); fade[-fl:] = np.linspace(1, 0, fl); fade[:int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
    mus *= fade
    L = voice * 1.0 + mus * 0.3 + fx * duck * 0.6
    R = voice * 1.0 + mus * 0.3 + fx * duck * 0.6
    # small stereo width for the bed
    R = R + np.roll(mus, int(0.012 * SR)) * 0.03
    st = np.stack([L, R], 1)
    st = st / (np.abs(st).max() + 1e-9) * 0.8
    raw = os.path.join(work, "mix_raw.wav")
    wf.write(raw, SR, (st * 32767).astype(np.int16))
    # two-pass loudnorm to -14 LUFS
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    js = json.loads(re.search(r"\{[^{}]*\}", r.stderr[r.stderr.rfind("Parsed_loudnorm"):], re.S).group(0))
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:"
          f"measured_LRA={js['input_lra']}:measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", af, "-ar", str(SR), os.path.join(work, "mix.wav")], check=True)
    print("mix ok", js["input_i"], "->", -14)


if __name__ == "__main__":
    main()
