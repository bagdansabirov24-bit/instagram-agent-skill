"""Render single check frames at given global times: python3 frames_at.py <ep_dir> <work> t1 t2 ... -> <work>/check/"""
import sys, os, json
sys.argv, args = sys.argv[:3], sys.argv[3:]
import render_episode as R
ep = json.load(open(os.path.join(sys.argv[1], "shots.json")))
tm = json.load(open(os.path.join(sys.argv[2], "vo", "timings.json")))
R.TEMPO = float(ep.get("tempo", R.TEMPO))
shots, total = R.plan(ep, tm)
out = os.path.join(sys.argv[2], "check"); os.makedirs(out, exist_ok=True)
for a in args:
    R.frame_at((int(float(a) * R.FPS), shots, ep, out))
print("ok")
