"""Cover for a «Қазақтың рулары» episode: emblem + clan name + one-line fact (1080x1920).
usage: python3 cover.py <episode_dir> <out.jpg>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "3d"))
from PIL import Image, ImageDraw
from core3d import render, grade, Camera
import assets as A
import overlay as O
import scenes_rular as SC

ep = json.load(open(os.path.join(sys.argv[1], "shots.json")))
cam = Camera((0.8, 0.2, 15.0), (0, 0.3, 0), 40)
ms = A.emblem(0, 0.22, base=(0, 0.9, 0), tamga=ep.get("tamga")) + A.mountains(seed=2, z0=-70, base_h=16)
img = render(ms, cam, SC.EMB, 1080, 1920, ss=1.25)
img = grade(img, 0, glow=(540, 760, 520, (255, 200, 120), 0.4)).convert("RGB")
O.badge(img, ep["number"])
O.title(img, ep["clan"].upper(), 1.0, y=250, size=150)
d = ImageDraw.Draw(img)
O.cta(img, ep["cover_fact"], None, 1.0, y=1290, size=50)
img.save(sys.argv[2], quality=95)
print("cover ok")
