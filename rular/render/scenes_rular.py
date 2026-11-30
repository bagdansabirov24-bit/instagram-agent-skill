"""Scene library for «Қазақтың рулары». Each scene(ctx) -> dict(meshes, cam, look, labels, glow).
ctx: t (s from shot start), dur, k (sub-shot index), p (0..1 sub-shot progress), words (word timings),
     ep (episode dict), shot (shot dict).  All camera moves are purposeful: push-in, orbit, crane, dolly.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "3d"))
from core3d import Camera, Look, lerp, ease, cylinder, sphere, box
import assets as A

DAY = Look(sun=(-0.35, 0.18, -1))
GOLDEN = Look(sky_top=(60, 70, 130), sky_bot=(250, 170, 110), ground_near=(150, 100, 60), ground_far=(200, 140, 90),
              fog=(240, 170, 120), light=(-0.8, 0.35, -0.3), key=(1.0, 0.82, 0.62), fill=(0.45, 0.45, 0.75), sun=(-0.9, 0.12, -1))
NIGHTMAP = Look(sky_top=(22, 30, 48), sky_bot=(52, 62, 86), ground_near=(30, 40, 60), ground_far=(46, 58, 82),
                fog=(52, 62, 86), fog_start=40, fog_end=200, light=(-0.4, 0.9, 0.3))
EMB = Look(sky_top=(40, 50, 90), sky_bot=(210, 150, 100), ground_near=(110, 70, 50), ground_far=(170, 110, 70),
           fog=(200, 140, 100), light=(-0.4, 0.6, 0.8), sun=(0.0, 0.05, -1))


def word_time(ctx, needle, default=0.0):
    for w, a, b in ctx["words"]:
        if needle in w:
            return a
    return default


def orbit(center, radius, ang, h):
    c = np.asarray(center, float)
    return c + np.array([math.sin(ang) * radius, h, math.cos(ang) * radius])


# ------------------------------------------------------------------ emblem
def emblem_hook(ctx):
    p = ease(ctx["p"])
    spin = 1.6 * (1 - p) ** 2 + 0.12 * math.sin(ctx["t"] * 1.3)
    eye = lerp((0.5, 0.4, 34), (0.9, 0.5, 12.5), 1 - (1 - ctx["p"]) ** 3)
    cam = Camera(eye, (0, 0.2, 0), 40)
    ms = A.emblem(ctx["t"], spin, base=(0, 0.6, 0)) + A.mountains(seed=2, z0=-70, base_h=16)
    return dict(meshes=ms, cam=cam, look=EMB, glow=(540, 760, 520, (255, 200, 120), 0.35 + 0.25 * math.sin(ctx["t"] * 3)))


def emblem_title(ctx):
    ang = lerp(-0.55, 0.55, ease(ctx["p"]))
    cam = Camera(orbit((0, 0.6, 0), 13.0, float(ang), 0.8), (0, 0.4, 0), 40)
    ms = A.emblem(ctx["t"], 0.0, base=(0, 0.6, 0)) + A.mountains(seed=2, z0=-70, base_h=16)
    return dict(meshes=ms, cam=cam, look=EMB, glow=(540, 760, 480, (255, 200, 120), 0.3))


# ------------------------------------------------------------------ shezhire tree
def _ground_disc():
    return [cylinder(9, 9, 0.2, (176, 132, 80), n=28, layer=0, outline=False).move((0, -0.2, 0))]


def tree_union(ctx):
    T = ctx["t"]
    root = A.TreeNode("Кіші жүз", (0, 0.6, 0), appear=0.0, r=0.6, color=A.GOLD)
    al = A.TreeNode("Әлімұлы", (0, 4.2, 0), root, appear=word_time(ctx, "Әлімұлы", 1.2) - 0.3, r=0.55, hl=True)
    ba = A.TreeNode("Байұлы", (-3.2, 3.6, -0.8), root, appear=0.5, r=0.42, color=(200, 170, 110))
    je = A.TreeNode("Жетіру", (3.2, 3.6, -0.8), root, appear=0.7, r=0.42, color=(200, 170, 110))
    nodes = [root, ba, je, al]
    ms = A.tree_meshes(nodes, T) + _ground_disc() + A.mountains(seed=4)
    y = lerp(1.0, 3.6, ease(ctx["p"]))
    cam = Camera((1.5, float(y) + 1.0, 17.5 - 2.5 * ease(ctx["p"])), (0, float(y) + 0.3, 0), 44)
    labels = [(n.name, n.pos + np.array([0, 0.95, 0]), min(1, max(0, (T - n.appear - 0.3) * 3)), n.hl) for n in nodes]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


SIX = ["Шекті", "Шөмекей", "Төртқара", "Қаракесек", "Қарасақал", "Кете"]


def tree_six(ctx):
    T = ctx["t"]
    al = A.TreeNode("Әлімұлы", (0, 0.6, 0), appear=-1, r=0.6, hl=False)
    nodes = [al]
    for i, nm in enumerate(SIX):
        ang = -1.15 + 2.3 * i / 5
        pos = (math.sin(ang) * 4.4, 0.6 + math.cos(ang) * 4.4, 0.3 * (i % 2))
        nodes.append(A.TreeNode(nm, pos, al, appear=word_time(ctx, nm, 1 + i * 0.6) - 0.35, r=0.45, hl=(nm == "Шөмекей")))
    ms = A.tree_meshes(nodes, T) + _ground_disc() + A.mountains(seed=4)
    if ctx["k"] == 0:
        ang = lerp(-0.4, 0.25, ease(ctx["p"]))
        cam = Camera(orbit((0, 3.0, 0), 18.0, float(ang), 1.2), (0, 3.0, 0), 46)
    else:
        tgt = nodes[2].pos
        eye = lerp(orbit((0, 3.0, 0), 18.0, 0.25, 1.2), tgt + np.array([1.5, 0.8, 10.5]), ease(ctx["p"]))
        cam = Camera(eye, lerp((0, 3.0, 0), tgt, ease(ctx["p"])), 46)
    def off(n):
        if n.parent is None:
            return np.array([0, -1.1, 0])
        d = n.pos - n.parent.pos; d[2] = 0
        return d / (np.linalg.norm(d) + 1e-9) * 1.15
    labels = [(n.name, n.pos + off(n), min(1, max(0, (T - n.appear - 0.3) * 3)), n.hl) for n in nodes]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


FOUR = ["Тоқа", "Көнек", "Аспан", "Бозғыл"]


def tree_four(ctx):
    T = ctx["t"]
    sh = A.TreeNode("Шөмен (ата)", (0, 0.6, 0), appear=-1, r=0.55, color=A.GOLD)
    so = A.TreeNode("Шөмекей", (0, 3.6, 0), sh, appear=word_time(ctx, "Шөмен") - 0.2, r=0.55, hl=True)
    nodes = [sh, so]
    for i, nm in enumerate(FOUR):
        ang = -0.9 + 1.8 * i / 3
        pos = (math.sin(ang) * 3.6, 6.6 + 0.4 * math.cos(ang * 2), -math.cos(ang) * 0.9 + 0.5)
        nodes.append(A.TreeNode(nm, pos, so, appear=word_time(ctx, nm, 5 + i) - 0.35, r=0.42))
    ms = A.tree_meshes(nodes, T) + _ground_disc() + A.mountains(seed=6)
    if ctx["k"] == 0:
        eye = lerp((-4.0, 1.2, 15.0), (-2.0, 2.8, 12.5), ease(ctx["p"]))
        cam = Camera(eye, (0, 2.4, 0), 46)
    else:
        y = lerp(3.2, 5.2, ease(ctx["p"]))
        cam = Camera((1.8, float(y) + 0.8, 16.5), (0, float(y), 0), 48)
    labels = [(n.name, n.pos + np.array([0, 0.85, 0]), min(1, max(0, (T - n.appear - 0.3) * 3)), n.hl) for n in nodes]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


# ------------------------------------------------------------------ legend: banner
def banner_legend(ctx):
    T = ctx["t"]
    ms = A.banner(T, (0, 0, 0), s=1.0) + A.yurt((-6, 0, -9), 1.2, 0.4) + A.yurt((5, 0, -14), 1.1, -0.3)
    ms += A.mountains(seed=8) + A.grass_tufts(seed=9, n=50)
    p = ease(ctx["p"])
    eye = lerp((3.5, 0.8, 11.0), (2.2, 1.6, 6.8), p)
    tgt = lerp((0.8, 3.5, 0), (1.3, 5.2, 0), p)
    cam = Camera(eye, tgt, 46)
    labels = [("«ДОЙТ»", np.array([1.4, 5.3, 0.3]), min(1, max(0, (T - word_time(ctx, "«Дойт»") + 0.2) * 3)), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


# ------------------------------------------------------------------ hypothesis: ancient steppe
def steppe_hypothesis(ctx):
    T = ctx["t"]
    ms = A.mountains(seed=11, base_h=18) + A.hills(seed=12) + A.grass_tufts(seed=13, n=60, area=(-20, 20, -25, 6))
    if ctx["k"] == 0:
        ms += A.balbal((0, 0, 0), 1.3, 0.2) + A.balbal((-3.0, 0, -2.5), 1.1, 0.5) + A.balbal((2.8, 0, -4), 1.0, -0.3)
        eye = lerp((1.5, 7.0, 10.0), (1.2, 1.6, 6.5), ease(ctx["p"]))
        cam = Camera(eye, (0, 1.6, 0), 46)
        labels = [("ерте орта ғасыр", np.array([0, 3.6, 0]), min(1, ctx["p"] * 4), False)]
    else:
        for i in range(3):
            ms += A.horseman(T + i * 0.37, (-8 + T * 1.6 + i * 3.2, 0, -6 - i * 0.8), heading=0.0, gallop=0.6, s=0.9,
                             robe=[A.RED, A.BLUE_D, A.BROWN][i], flag=(i == 0))
        x = -6 + T * 1.6 + 2.0
        cam = Camera((x - 2 + 3 * ctx["p"], 1.8, 6.5), (x + 1, 2.0, -6), 44)
        labels = [("Шұмұғын тайпасы — болжам", np.array([x, 5.2, -6]), min(1, ctx["p"] * 4), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


# ------------------------------------------------------------------ map
def map_scene(ctx):
    T = ctx["t"]
    hl = min(1, max(0, (T - word_time(ctx, "Сырдың") + 0.2) * 1.5))
    ms = A.kz_map(T, hl)
    labels = []
    order = [("Қазалы", "Қазалы"), ("Ырғыз", "Ырғыз"), ("Ақтөбе", "Ақтөбе")]
    for nm, needle in order:
        t0 = word_time(ctx, needle, 99)
        rise = min(1, max(0, (T - t0 + 0.3) * 2))
        if rise > 0:
            x, z = A.ll(*A.PLACES[nm])
            ms += A.pin((x, z), rise)
            labels.append((nm, np.array([x, 0.4 + 0.9 * rise + 0.6, z]), rise, nm == "Қазалы"))
    if hl > 0:
        x, z = A.ll(64.6, 44.6)
        labels.append(("Сырдария", np.array([x, 0.5, z]), hl, False))
    if ctx["k"] == 0:
        p = ease(ctx["p"])
        eye = lerp((6.0, 13.0, 12.0), (-1.0, 9.0, 9.0), p)
        cam = Camera(eye, lerp((1.0, 0, 0), (-2.0, 0, 0.6), p), 45)
    else:
        p = ease(ctx["p"])
        c = np.array([*A.ll(61.6, 47.2)])
        eye = lerp((c[0] + 3.0, 7.0, c[1] + 6.5), (c[0] + 0.5, 5.0, c[1] + 5.2), p)
        cam = Camera(eye, (c[0] - 0.2, 0.3, c[1] + 0.3), 45)
    return dict(meshes=ms, cam=cam, look=NIGHTMAP, labels=labels)


# ------------------------------------------------------------------ batyrs
def rider_barlybai(ctx):
    T = ctx["t"]
    ms = A.horseman(T, (0, 0, 0), heading=-0.3, gallop=0.12, flag=True)
    ms += A.yurt((-5, 0, -6), 1.1, 0.3) + A.yurt((4.5, 0, -8), 1.0, -0.4) + A.banner(T, (-2.8, 0, -3), 0.6)
    ms += A.mountains(seed=15) + A.grass_tufts(seed=16, n=45)
    ang = lerp(0.9, -0.2, ease(ctx["p"]))
    cam = Camera(orbit((0.3, 2.2, 0), 10.5, float(ang), 0.4), (0.3, 2.4, 0), 44)
    labels = [("«Бағаналы»", np.array([0.2, 4.3, 0]), min(1, max(0, (T - word_time(ctx, "«Бағаналы»")) * 3)), True)]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


def rider_toganas(ctx):
    T = ctx["t"]
    x = -4 + T * 4.2
    ms = A.horseman(T, (x, 0, 0), heading=0.0, gallop=1.0, robe=A.BLUE_D, flag=True)
    ms += A.river(z=3.6, w=3.2) + A.reeds(seed=21, xs=(-30, 60), z=1.7, n=110) + A.reeds(seed=22, xs=(-30, 60), z=5.6, n=80)
    ms += A.mountains(seed=23, base_h=12) + A.hills(seed=24)
    if ctx["k"] == 0:
        cam = Camera((x + 1.0, 2.2, 10.0), (x + 0.5, 2.0, 0), 42)
    else:
        p = ease(ctx["p"])
        eye = lerp((x + 9, 0.8, 3.0), (x + 6, 1.0, 2.0), p)
        cam = Camera(eye, (x, 2.3, 0), 44)
    labels = [("Сыр бойы", np.array([x + 3, 0.3, 4.6]), 1.0, False)] if ctx["k"] == 0 else []
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


# ------------------------------------------------------------------ 1845
def fortress_1845(ctx):
    T = ctx["t"]
    if ctx["k"] == 0:
        p = ctx["p"]
        grow = min(1, p * 1.6)
        ms, anchors = A.timeline((1800, 1900), [1800, 1845, 1900], pos=(0, 2.0, 0), length=16, hl=1845, t=grow)
        ms += A.mountains(seed=31) + A.grass_tufts(seed=32, n=40)
        ms += A.yurt((-7, 0, -6), 1.0, 0.2) + A.yurt((7, 0, -7), 1.0, -0.3)
        u = (1845 - 1800) / 100
        cx = lerp(-8, -16 / 2 + 16 * u, ease(min(1, p * 1.3)))
        cam = Camera((float(cx) + 1.0, 3.6, 15.0 - 3.0 * ease(p)), (float(cx), 2.6, 0), 46)
        labels = [(str(y), pt, 1.0, big) for y, pt, big in anchors]
        return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)
    p = ease(ctx["p"])
    ms = A.fortress((0, 0, -6), 1.0) + A.mountains(seed=33) + A.grass_tufts(seed=34, n=40, area=(-18, 18, 0, 14))
    for i in range(4):
        z = 6 + i * 1.6 - T * 0.0
        ms += A.horseman(T + i * 0.31, (-3.6 + i * 2.4, 0, 9.0 - (ctx["t"] - ctx["t0"]) * 1.2 + (i % 2) * 1.2), heading=-math.pi / 2,
                         gallop=0.9, s=0.85, robe=[A.RED, A.BLUE_D, A.RED_D, A.BROWN][i], flag=(i % 2 == 0))
    eye = lerp((12.0, 2.5, 25.0), (8.0, 10.0, 23.0), p)
    cam = Camera(eye, (0, 2.5, -2), 46)
    labels = [("Қоқан бекінісі", np.array([0, 7.2, -6]), min(1, ctx["p"] * 3), False)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


# ------------------------------------------------------------------ ending
def yurt_question(ctx):
    T = ctx["t"]
    ms = A.yurt((0, 0, 0), 1.2) + A.yurt((-5.5, 0, -4), 1.0, 0.5) + A.yurt((5.0, 0, -5), 1.0, -0.4)
    ms += A.banner(T, (2.8, 0, 1.6), 0.7) + A.mountains(seed=41) + A.grass_tufts(seed=42, n=50)
    if ctx["k"] == 0:
        ang = lerp(-0.5, 0.15, ease(ctx["p"]))
        cam = Camera(orbit((0, 1.5, 0), 11.0, float(ang), 1.3), (0, 1.6, 0), 46)
    else:
        p = ease(ctx["p"])
        cam = Camera(lerp((1.0, 2.6, 10.5), (1.0, 6.5, 13.0), p), (0, 2.0, 0), 46)
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=[])


def end_subscribe(ctx):
    p = ease(ctx["p"])
    cam = Camera(lerp((0.6, 0.0, 17.0), (0.2, 0.0, 14.0), p), (0, 0.5, 0), 40)
    ms = A.emblem(ctx["t"], 0.25 * math.sin(ctx["t"] * 0.8), base=(0, 1.6, 0)) + A.mountains(seed=2, z0=-70, base_h=16)
    return dict(meshes=ms, cam=cam, look=EMB, glow=(540, 700, 480, (255, 200, 120), 0.3))


SCENES = {
    "emblem_hook": emblem_hook, "emblem_title": emblem_title, "tree_union": tree_union, "tree_six": tree_six,
    "tree_four": tree_four, "banner_legend": banner_legend, "steppe_hypothesis": steppe_hypothesis, "map": map_scene,
    "rider_barlybai": rider_barlybai, "rider_toganas": rider_toganas, "fortress_1845": fortress_1845,
    "yurt_question": yurt_question, "end_subscribe": end_subscribe,
}
