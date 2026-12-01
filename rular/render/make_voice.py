"""Synthesize narration for every shot: <work>/vo/NN.wav + timings.json.
usage: python3 make_voice.py <episode_dir> <work_dir> [piper_dir]"""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voice as V

epdir, work = sys.argv[1], sys.argv[2]
pd = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser("~/tts")
ep = json.load(open(os.path.join(epdir, "shots.json")))
os.makedirs(os.path.join(work, "vo"), exist_ok=True)
tmp = tempfile.mkdtemp()
only = [int(x) for x in os.environ.get("ONLY", "").split(",") if x]
tj = os.path.join(work, "vo", "timings.json")
out = json.load(open(tj)) if only else [None] * len(ep["shots"])
for i, sh in enumerate(ep["shots"]):
    if only and i not in only:
        continue
    dur, words = V.synth_shot(os.path.join(pd, "piper", "piper"), os.path.join(pd, "kk-issai-high.onnx"), sh["text"],
                              os.path.join(work, "vo", f"{i:02d}.wav"), tmp)
    out[i] = dict(dur=dur, words=words)
    print(i, round(dur, 2), flush=True)
json.dump(out, open(tj, "w"), ensure_ascii=False, indent=1)
print("total vo", round(sum(o["dur"] for o in out), 1))
