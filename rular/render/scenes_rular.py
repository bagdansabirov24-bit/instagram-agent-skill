"""Scene library for «Қазақтың рулары». Each scene(ctx) -> dict(meshes, cam, look, labels, glow).
ctx: t (s from shot start), dur, k (sub-shot index), p (0..1 sub-shot progress), words (word timings),
     ep (episode dict), shot (shot dict).  All camera moves are purposeful: push-in, orbit, crane, dolly.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "3d"))
from core3d import Camera, Look, Mesh, lerp, ease, cylinder, sphere, box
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
    ms = A.emblem(ctx["t"], spin, base=(0, 0.6, 0), tamga=ctx["ep"].get("tamga")) + A.mountains(seed=2, z0=-70, base_h=16)
    return dict(meshes=ms, cam=cam, look=EMB, glow=(540, 760, 520, (255, 200, 120), 0.35 + 0.25 * math.sin(ctx["t"] * 3)))


def emblem_title(ctx):
    ang = lerp(-0.55, 0.55, ease(ctx["p"]))
    cam = Camera(orbit((0, 0.6, 0), 13.0, float(ang), 0.8), (0, 0.4, 0), 40)
    ms = A.emblem(ctx["t"], 0.0, base=(0, 0.6, 0), tamga=ctx["ep"].get("tamga")) + A.mountains(seed=2, z0=-70, base_h=16)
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
    ms = A.emblem(ctx["t"], 0.25 * math.sin(ctx["t"] * 0.8), base=(0, 1.6, 0), tamga=ctx["ep"].get("tamga")) + A.mountains(seed=2, z0=-70, base_h=16)
    return dict(meshes=ms, cam=cam, look=EMB, glow=(540, 700, 480, (255, 200, 120), 0.3))


SCENES = {
    "emblem_hook": emblem_hook, "emblem_title": emblem_title, "tree_union": tree_union, "tree_six": tree_six,
    "tree_four": tree_four, "banner_legend": banner_legend, "steppe_hypothesis": steppe_hypothesis, "map": map_scene,
    "rider_barlybai": rider_barlybai, "rider_toganas": rider_toganas, "fortress_1845": fortress_1845,
    "yurt_question": yurt_question, "end_subscribe": end_subscribe,
}


# ================================================================== generic, parameterised scenes (episode 2+)
# Parameters come from the shot dict in shots.json (ctx["shot"]).
NIGHT = Look(sky_top=(14, 20, 44), sky_bot=(70, 60, 96), ground_near=(60, 54, 70), ground_far=(80, 70, 92),
             fog=(70, 62, 96), fog_start=30, fog_end=160, light=(-0.5, 0.5, 0.6), key=(0.75, 0.75, 1.0), fill=(0.35, 0.3, 0.5), sun=(0.6, 0.25, -1))


def _fade(T, t0, speed=3.0):
    return min(1, max(0, (T - t0) * speed))


def tree_fan(ctx):
    """Root node with a fan of children; shot: root, children, hl, first_at."""
    sh, T = ctx["shot"], ctx["t"]
    root = A.TreeNode(sh["root"], (0, 0.6, 0), appear=-1, r=0.6, color=A.GOLD)
    nodes = [root]
    kids = sh["children"]; n = len(kids)
    t_first = word_time(ctx, sh.get("first_at", kids[0]), 0.8) - 0.3
    for i, nm in enumerate(kids):
        if sh.get("small"):   # many children: wider fan, two alternating rings
            ang = -1.4 + 2.8 * i / max(n - 1, 1)
            rings = (4.0, 7.4) if sh.get("rings", 2) == 2 else (3.4, 5.9, 8.4)   # rings=3 for 10+ children
            rr = rings[i % len(rings)]
            pos = (math.sin(ang) * rr * 0.72, 0.6 + math.cos(ang) * rr * 1.1, 0.3 * (i % len(rings)))
        else:
            ang = -1.15 + 2.3 * i / max(n - 1, 1)
            rr = 4.4 + (1.0 if n >= 6 and i % 2 else 0.0)   # stagger 6+ children so labels don't collide
            pos = (math.sin(ang) * rr, 0.6 + math.cos(ang) * rr, 0.3 * (i % 2))
        ap = t_first if nm == sh.get("hl") else t_first + 0.35 + 0.18 * i
        if sh.get("per_word"):
            ap = word_time(ctx, nm, t_first + 0.5 * i) - 0.35
        nodes.append(A.TreeNode(nm, pos, root, appear=ap, r=0.32 if sh.get("small") else 0.45, hl=(nm == sh.get("hl"))))
    ms = A.tree_meshes(nodes, T) + _ground_disc() + A.mountains(seed=4)
    hln = next((x for x in nodes if x.hl), nodes[1])
    if not sh.get("hl") or sh.get("wide"):   # wide: slow orbit of the whole fan, even with a highlighted child
        ang = lerp(-0.45, 0.35, (ctx["t"] / max(ctx["dur"], 1e-6)))
        cy, d0 = (4.4, 1.3) if sh.get("small") else (3.2, 1.0)
        d0 = sh.get("dist", d0)
        cam = Camera(orbit((0, cy - 0.2, 0), lerp(27.0, 23.0, ctx["t"] / max(ctx["dur"], 1e-6)) * d0, float(ang * 0.6), 1.2), (0, cy, 0), 46)
    elif ctx["k"] == 0:
        ang = lerp(-0.45, 0.2, ease(ctx["p"]))
        cam = Camera(orbit((0, 3.0, 0), 22.0, float(ang), 1.2), (0, 3.2, 0), 46)
    else:
        eye = lerp(orbit((0, 3.0, 0), 22.0, 0.2, 1.2), hln.pos + np.array([2.5, 0.8, 11.5]), ease(ctx["p"]))
        cam = Camera(eye, lerp((0, 3.0, 0), hln.pos, ease(ctx["p"])), 46)
    def off(nd):
        if nd.parent is None:
            return np.array([0, -1.1, 0])
        d = nd.pos - nd.parent.pos; d[2] = 0
        return d / (np.linalg.norm(d) + 1e-9) * 1.15
    labels = [(nd.name, nd.pos + off(nd), _fade(T, nd.appear + 0.3), nd.hl) for nd in nodes]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


def banner_word(ctx):
    sh, T = ctx["shot"], ctx["t"]
    ms = A.banner(T, (0, 0, 0), s=1.0) + A.yurt((-6, 0, -9), 1.2, 0.4) + A.yurt((5, 0, -14), 1.1, -0.3)
    ms += A.mountains(seed=8) + A.grass_tufts(seed=9, n=50)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        eye = lerp((-3.0, 0.6, 11.5), (1.5, 1.2, 8.0), p)
        tgt = lerp((0.6, 3.2, 0), (1.2, 4.6, 0), p)
    else:
        eye = lerp((1.5, 1.2, 8.0), (3.0, 2.4, 6.4), p)
        tgt = (1.3, 5.0, 0)
    cam = Camera(eye, tgt, 46)
    labels = [(sh["word"], np.array([1.4, 5.3, 0.3]), _fade(T, word_time(ctx, sh["needle"]) - 0.2), True)]
    if sh.get("tamga_at") and ctx["ep"].get("tamga"):
        g = _fade(T, word_time(ctx, sh["tamga_at"], 99) - 0.3, 2.5)
        if g > 0:
            ms += A.emblem(T, 0.5 * (1 - g) ** 2 - 0.25, base=(1.9, 3.1, 1.0), tamga=ctx["ep"]["tamga"], s=0.3 * (0.3 + 0.7 * g))
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def tree_two(ctx):
    sh, T = ctx["shot"], ctx["t"]
    root = A.TreeNode(sh["root"], (0, 0.6, 0), appear=-1, r=0.65, color=A.GOLD, hl=True)
    a = A.TreeNode(sh["children"][0], (-2.6, 4.4, 0), root, appear=word_time(ctx, sh["children"][0].split()[0], 2) - 0.35, r=0.55)
    b = A.TreeNode(sh["children"][1], (2.6, 4.4, 0), root, appear=word_time(ctx, sh["children"][1].split()[0], 3) - 0.35, r=0.55)
    nodes = [root, a, b]
    ms = A.tree_meshes(nodes, T) + _ground_disc() + A.mountains(seed=5)
    p = ease(ctx["p"])
    y = lerp(1.2, 3.4, p)
    cam = Camera((lerp(-2.5, 1.5, p), float(y) + 1.4, 21.0 - 2.0 * p), (0, float(y) + 0.4, 0), 44)
    labels = [(nd.name, nd.pos + np.array([0, 1.0 if nd.parent else -1.2, 0]), _fade(T, nd.appear + 0.3), nd.hl) for nd in nodes]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


def tree_branches(ctx):
    """Two sub-trees; camera dollies from branch A (sub-shot 0) to branch B (sub-shot 1)."""
    sh, T = ctx["shot"], ctx["t"]
    root = A.TreeNode("", (0, -1.4, 0), appear=-1, r=0.0001, color=A.GOLD)
    nodes = []
    for side, (name, kids) in zip((-1, 1), (sh["a"], sh["b"])):
        cx = side * 5.0
        ap = word_time(ctx, name, 0) - 0.4
        par = A.TreeNode(name, (cx, 0.6, 0), root, appear=min(ap, 0.2) if side < 0 else ap, r=0.6, color=A.GOLD)
        nodes.append(par)
        n = len(kids)
        for i, nm in enumerate(kids):
            spread = 1.3 if n > 4 else 0.95
            ang = -spread + 2 * spread * i / max(n - 1, 1)
            rr = 1.0 + (0.42 if n > 4 and i % 2 else 0.0)  # stagger crowded fans so labels don't collide
            pos = (cx + math.sin(ang) * 3.6 * rr, 0.6 + math.cos(ang) * 3.8 * rr, 0.3 * (i % 2))
            nodes.append(A.TreeNode(nm, pos, par, appear=word_time(ctx, nm, ap + 1 + i * 0.5) - 0.35, r=0.42))
    ms = A.tree_meshes(nodes, T) + [cylinder(13, 13, 0.2, (176, 132, 80), n=32, layer=0, outline=False).move((0, -0.2, 0))] + A.mountains(seed=6)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cx = lerp(-6.5, -5.0, p)
        cam = Camera((float(cx) - 1.5, 3.6, 17.5 - 1.5 * p), (float(cx), 2.8, 0), 46)
    else:
        cx = lerp(-5.0, 5.0, p)
        cam = Camera((float(cx) + 1.2, 3.6 + 0.8 * p, 16.0 + 3.0 * p), (float(cx), 2.8, 0), 46)
    def off(nd):
        if nd.parent is None or nd.parent.name == "":
            return np.array([0, -1.1, 0])
        d = nd.pos - nd.parent.pos; d[2] = 0
        return d / (np.linalg.norm(d) + 1e-9) * 1.1
    labels = [(nd.name, nd.pos + off(nd), _fade(T, nd.appear + 0.3), nd.parent is not None and nd.parent.name == "") for nd in nodes]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


def rider_bi(ctx):
    sh, T = ctx["shot"], ctx["t"]
    ms = A.horseman(T, (0, 0, 0), heading=0.4, gallop=0.1, robe=A.BLUE_D, flag=False)
    ms += A.yurt((-5.5, 0, -6), 1.2, 0.3) + A.yurt((4.5, 0, -9), 1.0, -0.4) + A.yurt((-1, 0, -13), 1.0, 0.1)
    ms += A.banner(T, (2.6, 0, -2.5), 0.6) + A.mountains(seed=17) + A.grass_tufts(seed=18, n=45)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        eye = orbit((0, 2.0, 0), lerp(16.0, 12.0, p), float(lerp(-0.9, -0.4, p)), lerp(4.5, 1.5, p))
    else:
        eye = orbit((0, 2.0, 0), lerp(12.0, 9.5, p), float(lerp(-0.4, 0.25, p)), 0.6)
    cam = Camera(eye, (0.2, 2.3, 0), 44)
    labels = [(sh["label"], np.array([0.2, 4.4, 0]), _fade(T, word_time(ctx, sh["needle"], ctx["dur"] - 2) - 0.2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def migration(ctx):
    """Caravan of riders moving away over the steppe (legend) — wide crane shot then tracking."""
    T = ctx["t"]
    ms = A.mountains(seed=27, base_h=17) + A.hills(seed=28) + A.grass_tufts(seed=29, n=60, area=(-20, 20, -25, 6))
    for i in range(6):
        ms += A.horseman(T * 0.7 + i * 0.29, (-6 + T * 1.1 + (i % 3) * 2.6, 0, -2 - i * 1.5), heading=-0.5, gallop=0.35, s=0.85,
                         robe=[A.RED, A.BLUE_D, A.BROWN, A.RED_D, A.BLUE_D, A.RED][i], flag=(i in (0, 3)))
    x = -6 + T * 1.1
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera((x - 4 + 2 * p, lerp(8.0, 3.0, p), 12.0), (x + 1, 1.0, -5), 44)
    else:
        cam = Camera((x - 1 + 2 * p, 1.6, 7.0), (x + 2, 1.8, -6), 44)
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=[])


def city_old(ctx):
    sh = ctx["shot"]
    p = ease(ctx["p"])
    ms = A.fortress((0, 0, -4), 1.1) + A.mountains(seed=35, base_h=15) + A.grass_tufts(seed=36, n=40, area=(-18, 18, 0, 14))
    ms += A.yurt((-8, 0, 5), 1.0, 0.3) + A.yurt((8, 0, 6), 1.0, -0.2)
    if ctx["k"] == 0:
        eye = orbit((0, 2.0, -4), lerp(26.0, 20.0, p), float(lerp(0.6, 0.15, p)), lerp(10.0, 4.0, p))
    else:
        eye = orbit((0, 2.0, -4), lerp(20.0, 17.0, p), float(lerp(0.15, -0.35, p)), 4.0)
    cam = Camera(eye, (0, 3.0, -4), 46)
    t_l = word_time(ctx, sh["label_at"], 0) - 0.2 if sh.get("label_at") else 0
    labels = [(sh["label"], np.array([0, 8.0, -4]), _fade(ctx["t"], t_l, 2), bool(sh.get("label_at")))]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def map_region(ctx):
    """Saryarka: highlighted region, rivers light up as they are named, Balkhash."""
    T = ctx["t"]
    hl = _fade(T, word_time(ctx, ctx["shot"].get("needle", "Сарыарқа"), 1) - 0.2, 1.5)
    rnames = ["Ертіс", "Нұра", "Есіл", "Торғай"]
    lit = [r for r in rnames if T > word_time(ctx, r, 99) - 0.25]
    glow = 0.0
    ms = A.kz_map(T, hl, area=A.SARYARKA, rivers=tuple(r for r in rnames if r not in lit) + ("Сырдария",), lakes=(A.BALKHASH,))
    if lit:
        ms += [m for m in A.kz_map(T, 0, rivers=tuple(lit), river_glow=1.0)[3:]]
    labels = []
    anchor = {"Ертіс": (77.6, 52.0), "Нұра": (71.8, 50.25), "Есіл": (68.8, 51.6), "Торғай": (64.2, 49.3)}
    for r in rnames:
        a = _fade(T, word_time(ctx, r, 99) - 0.2)
        if a > 0:
            x, z = A.ll(*anchor[r])
            labels.append((r, np.array([x, 0.9, z]), a, False))
    tb = word_time(ctx, "Балқаш", 99)
    if T > tb - 0.2:
        x, z = A.ll(75.5, 46.4)
        labels.append(("Балқаш", np.array([x, 0.8, z]), _fade(T, tb - 0.2), False))
    if hl > 0:
        x, z = A.ll(73.5, 48.0)
        labels.append(("САРЫАРҚА", np.array([x, 1.2, z]), hl, True))
    p = ease(ctx["p"])
    c = np.array([*A.ll(72.0, 50.2)])
    if ctx["k"] == 0:
        eye = lerp((c[0] - 6.0, 14.0, c[1] + 12.0), (c[0] - 2.5, 10.0, c[1] + 9.0), p)
        cam = Camera(eye, lerp((c[0] - 3.0, 0, c[1]), (c[0], 0, c[1] + 0.3), p), 45)
    else:
        eye = lerp((c[0] - 2.5, 10.0, c[1] + 9.0), (c[0] + 2.5, 8.5, c[1] + 8.0), p)
        cam = Camera(eye, (c[0] + 0.5, 0, c[1] + 0.6), 45)
    return dict(meshes=ms, cam=cam, look=NIGHTMAP, labels=labels)


def rider_batyr(ctx):
    sh, T = ctx["shot"], ctx["t"]
    if ctx["k"] == 0:
        ms = A.horseman(T, (0, 0, 0), heading=-0.3, gallop=0.15, flag=True)
        ms += A.yurt((-5, 0, -6), 1.1, 0.3) + A.banner(T, (-2.8, 0, -3), 0.6) + A.mountains(seed=45) + A.grass_tufts(seed=46, n=45)
        ang = lerp(0.9, -0.1, ease(ctx["p"]))
        cam = Camera(orbit((0.3, 2.2, 0), 10.5, float(ang), 0.4), (0.3, 2.4, 0), 44)
        labels = [(sh["label"], np.array([0.2, 4.3, 0]), _fade(T, word_time(ctx, sh["needle"]) - 0.1), True)]
        return dict(meshes=ms, cam=cam, look=DAY, labels=labels)
    t1 = T - ctx["t0"]
    ms = A.mountains(seed=47, base_h=15) + A.hills(seed=48) + A.grass_tufts(seed=49, n=50, area=(-18, 30, -10, 8))
    for i in range(4):
        ms += A.horseman(T + i * 0.31, (-5 + t1 * 3.4 + (i % 2) * 1.5, 0, -i * 1.6), heading=0.0, gallop=1.0, s=0.9,
                         robe=[A.RED, A.BLUE_D, A.RED_D, A.BROWN][i], flag=(i % 2 == 0))
    x = -4 + t1 * 3.4
    p = ease(ctx["p"])
    cam = Camera(lerp((x + 8, 0.7, 4.0), (x + 5, 1.2, 3.0), p), (x, 2.0, -1.5), 44)
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=[])


def yurt_night(ctx):
    """Evening aul, lit yurt doors — poets' scene; labels from shot['labels'] = [[needle, text], ...]."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.yurt((-2.4, 0, 0), 1.25, 0.2) + A.yurt((3.0, 0, -2.0), 1.05, -0.4) + A.yurt((-7, 0, -7), 1.0, 0.5) + A.yurt((6.5, 0, -9), 0.9, 0.1)
    ms += A.mountains(seed=51) + A.grass_tufts(seed=52, n=40)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera(lerp((-4.0, 6.0, 15.0), (-2.5, 2.4, 10.5), p), (-1.0, 1.8, -1), 46)
    else:
        cam = Camera(orbit((0.3, 1.8, -1), 10.5, float(lerp(-0.2, 0.45, p)), 0.8), (0.3, 1.9, -1), 46)
    labels = []
    pts = [np.array([-2.4, 4.2, 0]), np.array([3.0, 3.8, -2.0])]
    for (needle, txt), pt in zip(sh["labels"], pts):
        labels.append((txt, pt, _fade(T, word_time(ctx, needle, 99) - 0.2), needle == sh["labels"][0][0]))
    return dict(meshes=ms, cam=cam, look=NIGHT, labels=labels,
                glow=(540, 1000, 420, (255, 190, 110), 0.18))


def council(ctx):
    """Three banners around a great white yurt — the three biys (no portraits). Crane up + orbit."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.yurt((0, 0, -2.5), 1.6, 0.0) + A.mountains(seed=55) + A.grass_tufts(seed=56, n=40)
    pos = [(-3.0, 0, 1.8), (3.0, 0, 1.8)] if len(sh["names"]) == 2 else [(-4.2, 0, 1.0), (0, 0, 2.6), (4.2, 0, 1.0)]
    cols = [A.BLUE_D, A.RED, A.GOLD_D]
    labels = []
    for j, ((needle, txt), ps, col) in enumerate(zip(sh["names"], pos, cols)):
        ta = word_time(ctx, needle, 0.5) - 0.25
        g = min(1, max(0, (T - ta) * 2.5))
        if g > 0:
            ms += A.banner(T, ps, 0.5 * (0.4 + 0.6 * g), color=col)
        ly = 3.8 + (sh.get("mid_up", 0.0) if j == 1 else 0.0)   # optional lift of the centre label (avoids overlap on orbit)
        labels.append((txt, np.array([ps[0] + 0.5, ly, ps[2]]), g, txt == sh.get("hl")))
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        eye = orbit((0, 1.5, 0), lerp(15.0, 13.0, p), float(lerp(-0.6, -0.1, p)), lerp(1.2, 3.0, p))
    else:
        eye = orbit((0, 1.5, 0), lerp(13.0, 14.5, p), float(lerp(-0.1, 0.5, p)), lerp(3.0, 6.5, p))
    cam = Camera(eye, (0, 2.0, 0), 46)
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


# ------------------------------------------------------------------ episode 3+ additions
def steppe_ancient(ctx):
    """Ancient steppe with balbals (k=0) -> riders crossing (k=1); labels from shot l0 / l1."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.mountains(seed=11, base_h=18) + A.hills(seed=12) + A.grass_tufts(seed=13, n=60, area=(-20, 20, -25, 6))
    if ctx["k"] == 0:
        ms += A.balbal((0, 0, 0), 1.3, 0.2) + A.balbal((-3.0, 0, -2.5), 1.1, 0.5) + A.balbal((2.8, 0, -4), 1.0, -0.3)
        eye = lerp((1.5, 7.0, 10.0), (1.2, 1.6, 6.5), ease(ctx["p"]))
        cam = Camera(eye, (0, 1.6, 0), 46)
        labels = [(sh["l0"], np.array([0, 3.6, 0]), min(1, ctx["p"] * 4), False)]
    else:
        t1 = T - ctx["t0"]
        for i in range(3):
            ms += A.horseman(T + i * 0.37, (-8 + t1 * 1.6 + i * 3.2, 0, -6 - i * 0.8), heading=0.0, gallop=0.6, s=0.9,
                             robe=[A.RED, A.BLUE_D, A.BROWN][i], flag=(i == 0))
        x = -6 + t1 * 1.6 + 2.0
        cam = Camera((x - 2 + 3 * ctx["p"], 1.8, 6.5), (x + 1, 2.0, -6), 44)
        labels = [(sh["l1"], np.array([x, 5.2, -6]), min(1, ctx["p"] * 4), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


ZONE_LABELS = {"Шу": (73.9, 43.45), "Талас": (70.9, 43.35), "Іле": (77.0, 44.2)}
OBLASTS = {"Жамбыл": (72.0, 44.3), "Түркістан": (68.6, 43.1), "Алматы": (78.2, 44.6)}


def map_zone(ctx):
    """Zhetysu / Shu–Talas zone lights up; rivers glow when named (k=0); today's oblasts get pins (k=1)."""
    T = ctx["t"]
    hl = _fade(T, word_time(ctx, ctx["shot"].get("needle", "Жетісу"), 1) - 0.2, 1.5)
    rn = ["Шу", "Талас", "Іле"]
    lit = [r for r in rn if T > word_time(ctx, r, 99 if r != "Іле" else word_time(ctx, "Жетісу", 99)) - 0.25]
    ms = A.kz_map(T, hl, area=A.ZHETYSU_AREA, rivers=tuple(r for r in rn if r not in lit) + ("Сырдария",), lakes=(A.BALKHASH,))
    if lit:
        ms += [m for m in A.kz_map(T, 0, rivers=tuple(lit), river_glow=1.0)[3:]]
    labels = []
    for r in ("Шу", "Талас"):
        a = _fade(T, word_time(ctx, r, 99) - 0.2)
        if a > 0:
            x, z = A.ll(*ZONE_LABELS[r]); labels.append((r, np.array([x, 0.9, z]), a, False))
    if hl > 0:
        x, z = A.ll(75.0, 44.6); labels.append(("ЖЕТІСУ", np.array([x, 1.2, z]), hl, True))
    for nm, (lo, la) in OBLASTS.items():
        tw = word_time(ctx, nm, 99)
        if T > tw - 0.3:
            rise = _fade(T, tw - 0.3, 2.5)
            x, z = A.ll(lo, la)
            ms += A.pin((x, z), rise)
            labels.append((nm, np.array([x, 1.9, z]), rise, False))
    p = ease(ctx["p"])
    c = np.array([*A.ll(73.5, 44.0)])
    if ctx["k"] == 0:
        eye = lerp((c[0] - 5.0, 13.0, c[1] + 11.0), (c[0] - 1.5, 8.5, c[1] + 7.5), p)
        cam = Camera(eye, lerp((c[0] - 2.0, 0, c[1] - 1.0), (c[0], 0, c[1]), p), 45)
    else:
        eye = lerp((c[0] - 1.5, 8.5, c[1] + 7.5), (c[0] + 0.8, 9.5, c[1] + 8.0), p)
        cam = Camera(eye, (c[0] + 0.4, 0, c[1] + 0.2), 45)
    return dict(meshes=ms, cam=cam, look=NIGHTMAP, labels=labels)


def timeline_1465(ctx):
    """Timeline 1400–1550 grows; camera dollies along it to the highlighted year; two banners (Kerey, Zhanibek)."""
    sh, T = ctx["shot"], ctx["t"]
    tl_t = min(1.0, 0.25 + T / max(ctx["dur"] * 0.55, 1e-6))
    tm, anchors = A.timeline((1400, 1550), [1400, 1450, 1465, 1500, 1550], pos=(0, 0.5, 3.0), length=18.0, hl=1465, t=tl_t)
    ms = tm + A.yurt((-8.0, 0, -9), 1.3, 0.2) + A.yurt((8.0, 0, -11), 1.1, -0.3) + A.mountains(seed=61) + A.grass_tufts(seed=62, n=40, area=(-16, 16, -14, 0))
    x65 = -9.0 + 18.0 * (1465 - 1400) / 150
    labels = []
    for nm, ps, col in (("Керей", (x65 - 2.6, 0, -2.0), A.BLUE_D), ("Жәнібек", (x65 + 2.6, 0, -2.0), A.RED)):
        g = _fade(T, word_time(ctx, nm, 1) - 0.3, 2.5)
        if g > 0:
            ms += A.banner(T, ps, 0.5 * (0.4 + 0.6 * g), color=col)
            labels.append((nm, np.array([ps[0] + 0.5, 3.9, ps[2]]), g, False))
    ty = word_time(ctx, sh.get("needle", "алпыс"), 2) - 0.3
    for y, pt, big in anchors:
        a = _fade(T, ty, 3) if big else 0.85
        labels.append((str(y), pt, a, big))
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera(lerp((-9.0, 4.0, 16.0), (x65 - 2.0, 3.2, 13.0), p), lerp((-4.0, 1.5, 0), (x65, 1.8, 0), p), 46)
    else:
        cam = Camera(lerp((x65 - 2.0, 3.2, 13.0), (x65 + 0.8, 2.8, 11.5), p), (x65, 1.9, 0), 46)
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"steppe_ancient": steppe_ancient, "map_zone": map_zone, "timeline_1465": timeline_1465})

SCENES.update({
    "tree_fan": tree_fan, "banner_word": banner_word, "tree_two": tree_two, "tree_branches": tree_branches,
    "rider_bi": rider_bi, "migration": migration, "city_old": city_old, "map_region": map_region,
    "rider_batyr": rider_batyr, "yurt_night": yurt_night, "council": council,
})


# ------------------------------------------------------------------ episode 4+ additions (Адай)
def map_area(ctx):
    """Generic region map: shot area (assets attr name), needle, area_label [text, lon, lat],
    names [[needle, text, lon, lat]] (appear when spoken), static_names [[text, lon, lat]],
    pins [[needle, text, lon, lat]] (rise when spoken), center [lon, lat]. k=0 push-in, k=1 drift."""
    sh, T = ctx["shot"], ctx["t"]
    area = getattr(A, sh["area"])
    hl = _fade(T, word_time(ctx, sh.get("needle", ""), 1) - 0.2, 1.5)
    ms = A.kz_map(T, hl, area=area, rivers=tuple(sh.get("rivers", ["Сырдария"])), lakes=tuple(getattr(A, l) for l in sh.get("lakes", [])),
                  area_color=tuple(sh["area_color"]) if sh.get("area_color") else None)
    labels = []
    if hl > 0 and sh.get("area_label"):
        nm, lo, la = sh["area_label"]; x, z = A.ll(lo, la)
        labels.append((nm, np.array([x, 1.2, z]), hl, True))
    for needle, nm, lo, la in sh.get("names", []):
        a = _fade(T, word_time(ctx, needle, 99) - 0.2)
        if a > 0:
            x, z = A.ll(lo, la); labels.append((nm, np.array([x, 0.9, z]), a, False))
    for nm, lo, la in sh.get("static_names", []):
        x, z = A.ll(lo, la); labels.append((nm, np.array([x, 0.6, z]), min(1, T * 2), False))
    for pn in sh.get("pins", []):
        needle, nm, lo, la = pn[:4]
        dlo, dla = pn[4] if len(pn) > 4 else (0.0, 0.0)   # optional label offset (deg) to avoid overlaps
        tw = word_time(ctx, needle, 99)
        if T > tw - 0.3:
            rise = _fade(T, tw - 0.3, 2.5)
            x, z = A.ll(lo, la)
            ps = sh.get("pin_scale", 1.0)      # close-up maps need smaller pins
            pm = A.pin((x, z), rise)
            for m in pm:
                m.move((-x, -0.35, -z)); m.scale(ps); m.move((x, 0.35, z))
            ms += pm
            lx, lz = A.ll(lo + dlo, la + dla)
            labels.append((nm, np.array([lx, 0.35 + 1.55 * sh.get("pin_scale", 1.0), lz]), rise, False))
    p = ease(ctx["p"])
    c = np.array([*A.ll(*sh.get("center", (67.0, 48.0)))])
    zm = sh.get("zoom", 1.0)
    if ctx["k"] == 0:
        eye = lerp((c[0] + 6.0 * zm, 15.0 * zm, c[1] + 12.0 * zm), (c[0] + 1.5 * zm, 9.0 * zm, c[1] + 7.5 * zm), p)
        cam = Camera(eye, lerp((c[0] + 2.0 * zm, 0, c[1] - 1.0 * zm), (c[0], 0, c[1]), p), 45)
    else:
        eye = lerp((c[0] + 1.5 * zm, 9.0 * zm, c[1] + 7.5 * zm), (c[0] - 1.0 * zm, 9.8 * zm, c[1] + 8.0 * zm), p)
        cam = Camera(eye, (c[0] - 0.2, 0, c[1] + 0.2), 45)
    return dict(meshes=ms, cam=cam, look=NIGHTMAP, labels=labels)


def cliff_mosque(ctx):
    """Chalk escarpment with carved doorways (Oglandy-style underground mosque); crane down + push-in, then orbit."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.chalk_cliff((0, 0, -3), 1.0) + A.mountains(seed=71, base_h=10) + A.grass_tufts(seed=72, n=35, area=(-14, 14, 0, 12), color=(170, 150, 90))
    ms += A.horseman(T * 0.3, (4.5, 0, 4.0), heading=-2.4, gallop=0.0, s=0.8, robe=A.BLUE_D)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        eye = lerp((-3.0, 9.0, 20.0), (-1.0, 2.2, 12.0), p)
        cam = Camera(eye, lerp((0, 1.5, -3), (0, 1.6, -3), p), 46)
    else:
        cam = Camera(orbit((0, 1.6, -3), lerp(15.0, 12.5, p), float(lerp(-0.1, 0.45, p)), 1.4), (0, 1.8, -3), 46)
    t_l = word_time(ctx, sh["label_at"], 0) - 0.2 if sh.get("label_at") else 0
    labels = [(sh["label"], np.array([0, 6.4, -3]), _fade(T, t_l, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def fortress_year(ctx):
    """k=0: timeline over shot['years'] grows to shot['year']; k=1: fortress with riders approaching. Label: shot['label']."""
    sh, T = ctx["shot"], ctx["t"]
    y0, y1 = sh["years"]; yr = sh["year"]
    if ctx["k"] == 0:
        p = ctx["p"]
        grow = min(1, 0.2 + p * 1.6)
        mid = (y0 + y1) // 2
        marks = sh.get("marks") or sorted({y0, mid, yr})
        ms, anchors = A.timeline((y0, y1), marks, pos=(0, 2.0, 0), length=16, hl=yr, t=grow)
        ms += A.mountains(seed=31) + A.grass_tufts(seed=32, n=40)
        ms += A.yurt((-7, 0, -6), 1.0, 0.2) + A.yurt((7, 0, -7), 1.0, -0.3)
        u = (yr - y0) / (y1 - y0)
        cx = lerp(-8, -8 + 16 * u, ease(min(1, p * 1.3)))
        cam = Camera((float(cx) + 1.0, 3.6, 15.0 - 3.0 * ease(p)), (float(cx), 2.6, 0), 46)
        labels = [(str(y), pt, 1.0, big) for y, pt, big in anchors]
        return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)
    p = ease(ctx["p"])
    ms = A.fortress((0, 0, -6), 1.0) + A.mountains(seed=33) + A.grass_tufts(seed=34, n=40, area=(-18, 18, 0, 14))
    for i in range(5):
        ms += A.horseman(T + i * 0.31, (-4.8 + i * 2.4, 0, 9.0 - (T - ctx["t0"]) * 1.2 + (i % 2) * 1.2), heading=-math.pi / 2,
                         gallop=0.9, s=0.85, robe=[A.RED, A.BLUE_D, A.RED_D, A.BROWN, A.BLUE_D][i], flag=(i % 2 == 0))
    eye = lerp((12.0, 2.5, 25.0), (8.0, 10.0, 23.0), p)
    cam = Camera(eye, (0, 2.5, -2), 46)
    labels = [(sh["label"], np.array([0, 7.2, -6]), min(1, ctx["p"] * 3), False)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"map_area": map_area, "cliff_mosque": cliff_mosque, "fortress_year": fortress_year})


# ------------------------------------------------------------------ episode 6 additions (Албан)
def camel_legend(ctx):
    """k=0: white camel walks across the steppe at dusk (tracking dolly); k=1: it kneels before a domed
    mausoleum (crane up + push-in). Label from shot['label'] (k=0) / shot['label2'] (k=1)."""
    sh, T = ctx["shot"], ctx["t"]
    p = ease(ctx["p"])
    if sh.get("mode", "walk") == "walk":
        ms = A.mountains(seed=61, base_h=17) + A.hills(seed=62) + A.grass_tufts(seed=63, n=60, area=(-20, 30, -12, 8))
        x = -5 + T * 1.25
        ms += A.camel(T, (x, 0, -1), heading=0.0, walk=1.0, s=0.9, color=tuple(sh.get("camel", (244, 238, 224))))
        cam = Camera(lerp((x - 7.0, 2.2, 13.5), (x + 5.0, 2.8, 12.0), p), (x + 0.8, 2.6, -1), 44)
        labels = [(sh["label"], np.array([x + 0.8, 5.6, -1]), _fade(T, 0.3, 2), True)]
        return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)
    kn = ease(min(1, max(0, (T - 0.6) / 1.6)))
    ms = A.mausoleum((0, 0, -6), 1.0) + A.mountains(seed=64, base_h=20) + A.grass_tufts(seed=65, n=40, area=(-16, 16, -2, 12))
    ms += A.camel(T, (-2.6, 0, -0.2), heading=0.25, kneel=kn, walk=0.0, s=0.75, color=tuple(sh.get("camel", (244, 238, 224))))
    eye = lerp((9.0, 1.4, 18.0), (5.0, 6.0, 14.5), p)
    cam = Camera(eye, lerp((0, 2.6, -3), (-0.5, 4.0, -4), p), 46)
    labels = [(sh["label"], np.array([0, 9.2, -6]), _fade(T, word_time(ctx, sh.get("needle", ""), 0.4) - 0.2, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"camel_legend": camel_legend})


# ------------------------------------------------------------ episode 8 additions (Керей)
def timeline_caravan(ctx):
    """k=0: timeline over shot['years'] grows to shot['year'] (dolly along it);
    k=1: a caravan (riders + camels) moves toward the mountains, crane up + track. Label: shot['label']."""
    sh, T = ctx["shot"], ctx["t"]
    if ctx["k"] == 0:
        return fortress_year(ctx)
    p = ease(ctx["p"])
    t1 = T - ctx["t0"]
    ms = A.mountains(seed=81, base_h=24) + A.hills(seed=82) + A.grass_tufts(seed=83, n=60, area=(-20, 30, -14, 8))
    x0 = -6 + t1 * 1.0
    for i in range(4):
        ms += A.horseman(T * 0.8 + i * 0.29, (x0 + i * 2.6, 0, -3 - (i % 2) * 1.6), heading=-0.35, gallop=0.35, s=0.85,
                         robe=[A.RED, A.BLUE_D, A.BROWN, A.RED_D][i], flag=(i == 0))
    for i in range(2):
        ms += A.camel(T + i * 0.5, (x0 - 1.5 - i * 2.8, 0, -4.5 - i * 0.8), heading=-0.35, walk=1.0, s=0.7)
    cam = Camera(lerp((x0 - 6.0, 1.6, 9.0), (x0 - 2.0, 5.5, 12.0), p), (x0 + 2.0, 2.4, -6), 44)
    labels = [(sh["label"], np.array([x0 + 3.0, 6.5, -8]), min(1, ctx["p"] * 3), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"timeline_caravan": timeline_caravan})


# ------------------------------------------------------------ episode 9 additions (Жалайыр)
INTERIOR = Look(sky_top=(40, 30, 40), sky_bot=(120, 80, 60), ground_near=(90, 60, 40), ground_far=(110, 75, 50),
                fog=(110, 75, 55), fog_start=20, fog_end=90, light=(-0.5, 0.8, 0.5), key=(1.0, 0.85, 0.65), fill=(0.4, 0.35, 0.45), sun=(0.0, 0.05, -1))


def chronicle(ctx):
    """Manuscript (жылнама) on a table inside a yurt-coloured dusk: k=0 crane down + push-in onto the open pages,
    k=1 slow orbit; the clan emblem rises above the book when shot['tamga_at'] is spoken. Label: shot['label']."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.chronicle_book(T, (0, 0, 0), 1.0) + A.yurt((-9, 0, -12), 1.4, 0.3) + A.yurt((8, 0, -15), 1.2, -0.2)
    ms += A.mountains(seed=91, base_h=16) + A.grass_tufts(seed=92, n=30, area=(-14, 14, -6, 8))
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        eye = lerp((1.5, 9.0, 11.0), (0.6, 4.6, 6.2), p)
        cam = Camera(eye, lerp((0, 1.6, 0), (0, 2.0, -0.2), p), 46)
    else:
        cam = Camera(orbit((0, 2.0, 0), lerp(6.4, 7.6, p), float(lerp(0.05, 0.6, p)), lerp(2.6, 3.4, p)), (0, 2.6, 0), 46)
    labels = []
    if sh.get("label"):
        labels.append((sh["label"], np.array([0, 4.6, -0.6]), _fade(T, word_time(ctx, sh.get("label_at", ""), 0.3) - 0.2, 2), True))
    if sh.get("tamga_at") and ctx["ep"].get("tamga"):
        g = _fade(T, word_time(ctx, sh["tamga_at"], 99) - 0.3, 2.0)
        if g > 0:
            ms += A.emblem(T, 0.6 * (1 - g) ** 2, base=(0, 2.4 + 1.3 * g, -0.3), tamga=ctx["ep"]["tamga"], s=0.45 * (0.3 + 0.7 * g))
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def mausoleum_crane(ctx):
    """Domed mausoleum in the foothills: k=0 crane up from the grass, k=1 slow orbit. Label: shot['label'] at shot['needle']."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.mausoleum((0, 0, -6), 1.0) + A.mountains(seed=94, base_h=20) + A.hills(seed=95) + A.grass_tufts(seed=96, n=45, area=(-16, 16, -2, 12))
    ms += A.banner(T, (-5.5, 0, -2.0), 0.55)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        eye = lerp((8.0, 0.9, 16.0), (5.0, 6.5, 14.0), p)
        cam = Camera(eye, lerp((0, 2.2, -4), (0, 4.0, -6), p), 46)
    else:
        cam = Camera(orbit((0, 3.5, -6), lerp(18.0, 16.0, p), float(lerp(0.35, -0.25, p)), 3.0), (0, 4.2, -6), 46)
    labels = [(sh["label"], np.array([0, 9.4, -6]), _fade(T, word_time(ctx, sh.get("needle", ""), 0.4) - 0.2, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"chronicle": chronicle, "mausoleum_crane": mausoleum_crane})


# ------------------------------------------------------------------ episode 10 additions (Шекті)
def fortress_siege(ctx):
    """A ring of riders circles a steppe fortress (siege, no violence shown).
    k=0: crane down from a high wide view; k=1: low orbit with riders passing the lens.
    Label shot['label'] appears at shot['label_at']."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.fortress((0, 0, 0), 0.9) + A.mountains(seed=91, base_h=14) + A.grass_tufts(seed=92, n=50, area=(-22, 22, -22, 22))
    ms += A.yurt((-15, 0, -12), 1.0, 0.3) + A.yurt((14, 0, -14), 1.0, -0.2)
    n = 9
    for i in range(n):
        ang = T * 0.16 + 2 * math.pi * i / n
        r = 10.5 + 1.2 * (i % 2)
        pos = (math.sin(ang) * r, 0, math.cos(ang) * r)
        ms += A.horseman(T + i * 0.27, pos, heading=ang + math.pi / 2, gallop=0.7, s=0.85,
                         robe=[A.RED, A.BLUE_D, A.RED_D, A.BROWN][i % 4], flag=(i % 3 == 0))
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        eye = orbit((0, 0, 0), lerp(34.0, 24.0, p), float(lerp(0.7, 0.35, p)), lerp(22.0, 6.0, p))
        cam = Camera(eye, (0, lerp(0.0, 2.2, p), 0), 46)
    else:
        eye = orbit((0, 0, 0), lerp(23.0, 20.0, p), float(lerp(0.35, -0.35, p)), lerp(6.5, 5.0, p))
        cam = Camera(eye, (0, 2.4, 0), 46)
    t_l = word_time(ctx, sh["label_at"], 0) - 0.2 if sh.get("label_at") else 0
    labels = [(sh["label"], np.array([0, 7.4, 0]), _fade(T, t_l, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"fortress_siege": fortress_siege})


# ------------------------------------------------------------ episode 12 additions (Қаңлы)
def cart_legend(ctx):
    """Legend of the name «қаңлы» = cart.  mode 'one' (default): a single high-wheeled cart rolls across the steppe,
    camera tracks alongside low (dolly) then pushes in on the turning wheel;  mode 'caravan': a line of carts and riders
    crosses at dusk, crane up from the grass to a high wide view.  Label: shot['label'] at shot['label_at']."""
    sh, T = ctx["shot"], ctx["t"]
    p = ease(ctx["p"])
    ms = A.mountains(seed=121, base_h=16) + A.hills(seed=122) + A.grass_tufts(seed=123, n=70, area=(-24, 40, -16, 9))
    t_l = word_time(ctx, sh["label_at"], 0.3) - 0.2 if sh.get("label_at") else 0.3
    if sh.get("mode", "one") == "one":
        x = -4.0 + T * 1.3
        ms += A.cart(T * 1.3, (x, 0, 0), speed=1.0, robe=A.BLUE_D)
        if ctx["k"] == 0:   # wide 3/4 front view, dolly round to the side
            cam = Camera(lerp((x + 13.0, 3.2, 12.0), (x + 7.0, 2.6, 15.5), p), (x + 2.2, 2.0, 0), 44)
        else:               # push in on the turning wheel
            cam = Camera(lerp((x + 7.0, 2.6, 15.5), (x + 1.2, 2.0, 7.5), p), lerp((x + 2.2, 2.0, 0), (x + 0.2, 1.6, 1.0), p), 44)
        labels = [(sh["label"], np.array([x + 2.0, 5.4, 0]), _fade(T, t_l, 2), True)]
        return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)
    x0 = -8.0 + T * 1.1
    for i in range(3):
        ms += A.cart(T * 1.1 + i * 0.7, (x0 - i * 8.5, 0, -2.0 - i * 2.2), heading=-0.12, speed=1.0, s=0.85,
                     robe=[A.RED, A.BLUE_D, A.BROWN][i])
    ms += A.horseman(T + 0.4, (x0 + 8.0, 0, 0.5), heading=-0.12, gallop=0.35, s=0.85, robe=A.RED_D, flag=True)
    eye = lerp((x0 + 12.0, 1.2, 9.0), (x0 + 9.0, 11.0, 17.0), p)     # crane up from the grass ahead of the caravan
    cam = Camera(eye, lerp((x0 - 1.0, 2.0, -2.0), (x0 - 7.0, 1.0, -4.0), p), 46)
    labels = [(sh["label"], np.array([x0 - 4.0, 6.5, -3.0]), _fade(T, t_l, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"cart_legend": cart_legend})


# ------------------------------------------------------------ episode 16 additions (Тама)
def banner_charge(ctx):
    """A host of riders follows a standard-bearer across the steppe (no violence shown).
    k=0: low tracking shot beside the standard-bearer, dolly from front 3/4 to side;
    k=1: crane up and back to reveal the whole host.  Label: shot['label'] at shot['label_at'];
    optional shot['label2'] at shot['label2_at'] above the host."""
    sh, T = ctx["shot"], ctx["t"]
    x = -10.0 + T * 3.2
    ms = A.mountains(seed=161, base_h=19) + A.hills(seed=162) + A.grass_tufts(seed=163, n=90, area=(-26, 46, -18, 9))
    ms += A.horseman(T, (x, 0, 0), heading=0.0, gallop=1.0, s=1.1, robe=A.RED)
    # the great banner, carried upright by the leader
    b = 0.09 * math.sin(4 * math.pi * 1.8 * T)
    top = np.array([x - 0.15, 5.9 + b, 0.45])
    ms.append(A.rod((x + 0.35, 2.2 + b, 0.45), tuple(top), 0.07, A.BROWN_D, n=6))
    ms.append(A.rod(tuple(top), tuple(top + np.array([0, 0.45, 0])), 0.14, A.GOLD, n=6, r1=0.0))
    ms += A.banner_cloth(T, top + np.array([0, -0.08, 0]), w=2.3, h=1.25, color=A.BLUE_D, dirx=-1)
    robes = [A.BLUE_D, A.RED_D, A.BROWN, A.RED]
    for i in range(8):
        row, side = i // 2 + 1, -1 if i % 2 else 1
        ms += A.horseman(T + i * 0.29, (x - 2.2 - row * 2.1, 0, side * (0.9 + row * 1.0) - 1.2), heading=0.0, gallop=1.0,
                         s=0.9, robe=robes[i % 4], flag=(i % 3 == 0))
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera(lerp((x + 11.0, 1.2, 8.5), (x + 4.0, 1.8, 13.0), p), (x - 1.0, 3.2, 0), 46)
    else:
        cam = Camera(lerp((x + 4.0, 1.8, 13.0), (x + 9.0, 8.5, 17.5), p), lerp((x - 1.0, 3.2, 0), (x - 3.5, 2.2, -1), p), 46)
    labels = [(sh["label"], np.array([x - 0.8, 7.3, 0.4]), _fade(T, word_time(ctx, sh.get("label_at", ""), 0.4) - 0.2, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"banner_charge": banner_charge})


# ------------------------------------------------------------ episode 17 additions (Уақ)
def ring_break(ctx):
    """Legend: a khan's banner stands inside a closed ring of riders; after the third call (a golden wave on the
    ground for each call, from shot['call_at']) one rider gallops out and the ring opens (no violence shown).
    k=0: crane down + orbit over the closed ring; k=1: tracking shot of the rider leaving through the gap.
    Label shot['label'] over the khan's banner, shot['label2'] over the rider at shot['break_at']."""
    sh, T = ctx["shot"], ctx["t"]
    tb = word_time(ctx, sh["break_at"], ctx["dur"] * 0.6) - 0.15
    tc = word_time(ctx, sh["call_at"], 1.5)
    g = max(0.0, T - tb)
    ms = A.mountains(seed=171, base_h=18) + A.grass_tufts(seed=172, n=60, area=(-24, 24, -24, 24))
    ms += A.banner(T, (0, 0, 0), 0.8, color=A.RED)
    for i, (x, z) in enumerate(((-2.2, -1.6), (-2.4, 1.4), (0.6, -2.4))):
        ms += A.horseman(T * 0.4 + i, (x, 0, z), heading=0.3 * i, gallop=0.1, s=0.8, robe=[A.BLUE_D, A.BROWN, A.RED_D][i])
    for j in range(3):     # three calls
        u = (T - tc - 0.6 * j) / 1.3
        if 0 < u < 1:
            r = 1.5 + 8.5 * u
            w = 0.28 * (1 - u) + 0.04
            V, F = [], []
            for q in range(49):
                a = 2 * math.pi * q / 48
                V += [(r * math.cos(a), 0.06, r * math.sin(a)), ((r + w) * math.cos(a), 0.06, (r + w) * math.sin(a))]
            for q in range(48):
                F += [(2 * q, 2 * q + 1, 2 * q + 3), (2 * q, 2 * q + 3, 2 * q + 2)]
            ms.append(Mesh(V, F, (255, 214, 96), shade="flat", outline=False, double=True, layer=1))
    n = 12
    op = ease(min(1.0, g / 1.4))
    for i in range(n):     # the ring; the gap opens around angle 0 (+x)
        a = 2 * math.pi * (i + 0.5) / n
        if a > math.pi:
            a -= 2 * math.pi
        a += math.copysign(0.62 * op * max(0.0, 1 - abs(a) / 2.2), a)
        r = 10.0 + 0.5 * (i % 2)
        ms += A.horseman(T * 0.5 + i * 0.27, (math.cos(a) * r, 0, -math.sin(a) * r), heading=a + math.pi, gallop=0.15, s=0.85,
                         coat=(84, 78, 80), robe=[(92, 86, 96), (70, 74, 84)][i % 2])
    bx = 1.8 + (0.0 if g <= 0 else 5.2 * g * min(1.0, 0.45 + g * 0.6))
    ms += A.horseman(T, (bx, 0, 0.6), heading=0.0, gallop=1.0 if g > 0 else 0.1, s=1.05, robe=A.BLUE_D, flag=True)
    p = ease(ctx["p"])
    if g <= 0:
        q = ease(min(1.0, T / max(tb, 1e-6)))
        eye = orbit((0, 0, 0), lerp(30.0, 19.0, q), float(lerp(0.9, 0.45, q)), lerp(17.0, 7.5, q))
        cam = Camera(eye, (0, 1.8, 0), 46)
    else:                  # continuous move from the orbit into a tracking shot
        q = ease(min(1.0, g / 1.6))
        e0 = orbit((0, 0, 0), 19.0, 0.45, 7.5)
        eye = lerp(e0, (bx + 9.5, 2.0, 9.5), q)
        cam = Camera(eye, lerp((0, 1.8, 0), (bx - 0.5, 2.6, 0), q), 46)
    labels = [(sh["label"], np.array([0.6, 6.6, 0]), _fade(T, word_time(ctx, sh.get("label_at", ""), 0.4) - 0.2, 2) * (1 - min(1, g * 2)), False)]
    if g > 0:
        labels.append((sh["label2"], np.array([bx, 6.0, 0.6]), min(1, g * 2.5), True))
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def monument_orbit(ctx):
    """Generic bronze equestrian monument on a city square at dusk: low crane up + orbit. Label: shot['label'] at shot['needle']."""
    sh, T = ctx["shot"], ctx["t"]
    p = ease(ctx["t"] / max(ctx["dur"], 1e-6))
    ms = A.monument_rider((0, 0, 0), 1.0, 0.0) + A.mountains(seed=175, z0=-80, base_h=7)
    ms.append(cylinder(9.0, 9.0, 0.12, (196, 178, 158), n=40, layer=0, outline=False))
    for a in range(8):
        an = math.pi * (a + 0.5) / 4
        if math.sin(an) > 0.5:      # keep the view from the camera side clear
            continue
        ms += A.banner(T + a, (math.cos(an) * 8.2, 0, math.sin(an) * 8.2), 0.42, color=A.SKY if a % 2 else A.GOLD_D)
    eye = orbit((0, 4.0, 0), lerp(19.0, 16.0, p), float(lerp(0.75, -0.3, p)), lerp(-2.6, 1.5, p))
    cam = Camera(eye, (0, 4.6, 0), 46)
    labels = [(sh["label"], np.array([0, 2.3, 1.1]), _fade(T, word_time(ctx, sh.get("needle", ""), 0.4) - 0.2, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"ring_break": ring_break, "monument_orbit": monument_orbit})


# ------------------------------------------------------------ episode 18 additions (Суан)
def trench_pass(ctx):
    """A mountain pass closed by a dug trench and rampart, defenders with banners behind it (no violence shown).
    k=0: crane down from above the pass to the trench; k=1: low dolly along the rampart, then up to the batyr.
    Label shot['label'] at label_at, shot['label2'] over the leading rider at label2_at."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.mountains(seed=181, base_h=20) + A.grass_tufts(seed=182, n=40, area=(-9, 9, 2, 14)) + A.trench(9.5, 0.0)
    for x, z, r, h, ro in ((-15, -2, 6.5, 13, 0.2), (-19, -12, 8, 17, 0.9), (15.5, -3, 6.5, 12, 0.5), (20, -13, 8, 18, 0.1)):
        ms += A._rock(x, z, r, h, ro)
    for i in range(7):
        ms += A.horseman(T * 0.5 + i * 0.4, (-7.2 + i * 2.4, 0, -5.4 - (i % 2) * 1.8), heading=-math.pi / 2 + 0.25 * (i % 3 - 1), gallop=0.12, s=0.9,
                         robe=[A.RED, A.BLUE_D, A.BROWN, A.RED_D][i % 4], flag=(i in (1, 5)))
    t2 = word_time(ctx, sh["label2_at"], 99) - 0.3
    ms += A.banner(T, (2.2, 0, -3.4), 0.75, color=A.BLUE_D)
    ms += A.horseman(T, (0, 0, -3.6), heading=-math.pi / 2 + 0.5, gallop=0.12, s=1.15, robe=A.RED)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera(lerp((5.0, 15.0, 21.0), (2.5, 4.5, 12.5), p), lerp((0, 1.0, -4), (0, 1.6, -2.5), p), 48)
    else:
        cam = Camera(lerp((-5.5, 2.4, 10.0), (2.6, 2.6, 7.0), p), lerp((-1.5, 1.8, -3), (0.5, 2.8, -3.6), p), 46)
    labels = [(sh["label"], np.array([0, 5.6, -7.0]), _fade(T, word_time(ctx, sh["label_at"], 0.5) - 0.2, 2) * (1 - _fade(T, t2 - 0.4, 3)), False),
              (sh["label2"], np.array([0, 5.1, -3.6]), _fade(T, t2, 2.5), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def letter_scroll(ctx):
    """A royal charter unrolls in the steppe (k=0: push-in with crane down), k=1: slow orbit. Label at label_at."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.scroll(ease(min(1.0, 0.05 + T / 1.8)), (0, 0.6, 0)) + A.mountains(seed=185, base_h=15) + A.grass_tufts(seed=186, n=40, area=(-12, 12, -10, 5))
    ms += A.yurt((-8, 0, -10), 1.2, 0.3) + A.yurt((8.5, 0, -12), 1.2, -0.3)
    for i, x in enumerate((-4.6, 4.6)):
        ms += A.banner(T + i, (x, 0, -2.0), 0.7, color=[A.BLUE_D, A.RED][i])
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera(lerp((-3.5, 8.5, 18.0), (0.6, 4.2, 12.5), p), (0, 4.0, 0), 46)
    else:
        cam = Camera(orbit((0, 4.0, 0), lerp(12.5, 14.0, p), float(lerp(0.05, 0.6, p)), lerp(0.2, 2.2, p)), (0, 4.0, 0), 46)
    labels = [(sh["label"], np.array([0, 3.1, 0.4]), _fade(T, word_time(ctx, sh["label_at"], 1) - 0.2, 2.5), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


def easel_orbit(ctx):
    """A painter's easel with a landscape canvas in the foothills: crane down + orbit, then push-in to the canvas."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.easel((0, 0, 0), 1.0) + A.mountains(seed=191, z0=-50, base_h=20) + A.hills(seed=192) + A.grass_tufts(seed=193, n=60, area=(-14, 14, -12, 6))
    ms += A.yurt((-7.5, 0, -9), 1.2, 0.4) + A.horseman(T * 0.5, (7 - T * 0.25, 0, -10), heading=math.pi, gallop=0.3, s=0.9, robe=A.BLUE_D)
    q = ease(T / max(ctx["dur"], 1e-6))
    cam = Camera(orbit((0, 3.0, 0), lerp(15.5, 10.5, q), float(lerp(-0.75, 0.25, q)), lerp(4.0, 0.6, q)), (0, lerp(2.8, 3.3, q), 0), 46)
    labels = [(sh["label"], np.array([0, 5.9, 0]), _fade(T, word_time(ctx, sh["label_at"], 1) - 0.2, 2.5), True)]
    return dict(meshes=ms, cam=cam, look=DAY, labels=labels)


SCENES.update({"trench_pass": trench_pass, "letter_scroll": letter_scroll, "easel_orbit": easel_orbit})


# ------------------------------------------------------------ episode 19 additions (Байбақты)
def hill_memorial(ctx):
    """Memorial on a hill above the steppe: k=0 low crane up from the grass to reveal the hill; k=1 slow orbit around the
    rotunda with a slight push-in. Label: shot['label'] at shot['label_at']."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.memorial_rotunda((0, 0, 0), 1.0) + A.mountains(seed=197, z0=-90, base_h=9) + A.hills(seed=198, z0=-45)
    ms += A.grass_tufts(seed=199, n=90, area=(-30, 30, -10, 22))
    ms += A.banner(T, (-9.5, 0, 9.0), 0.5, color=A.SKY) + A.banner(T + 1.3, (9.5, 0, 9.0), 0.5, color=A.GOLD_D)
    ms += A.horseman(T * 0.6, (-16 + T * 0.9, 0, 15), heading=0.0, gallop=0.3, s=1.0, robe=A.RED)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera(lerp((6.0, 1.0, 34.0), (10.0, 9.0, 27.0), p), lerp((0, 5.0, 0), (0, 6.5, 0), p), 46)
    else:
        cam = Camera(orbit((0, 6.5, 0), lerp(28.0, 22.0, p), float(lerp(0.35, -0.45, p)), lerp(9.0, 6.0, p)), (0, 7.0, 0), 46)
    labels = [(sh["label"], np.array([0, 14.0, 0]), _fade(T, word_time(ctx, sh.get("label_at", ""), 0.5) - 0.2, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"hill_memorial": hill_memorial})


# ------------------------------------------------------------ episode 20 additions (Тобықты)
def mosque_crane(ctx):
    """Generic steppe-town mosque among wooded hills (Karkaraly-like setting, not a replica): k=0 crane up from the
    grass with a push-in towards the portal, k=1 slow orbit revealing the minaret. Label shot['label'] at label_at."""
    sh, T = ctx["shot"], ctx["t"]
    ms = A.mosque((0, 0, -4), 1.0) + A.mountains(seed=201, z0=-60, base_h=14) + A.hills(seed=202, z0=-30)
    ms += A.grass_tufts(seed=203, n=60, area=(-18, 18, -2, 16))
    ms += A.yurt((-11, 0, 2), 1.1, 0.4) + A.horseman(T * 0.6, (12 - T * 0.8, 0, 6), heading=math.pi, gallop=0.25, s=0.9, robe=A.BLUE_D)
    p = ease(ctx["p"])
    if ctx["k"] == 0:
        cam = Camera(lerp((7.0, 0.8, 22.0), (4.5, 5.5, 17.0), p), lerp((0, 3.0, -4), (0, 6.0, -4), p), 46)
    else:
        cam = Camera(orbit((0, 6.0, -4), lerp(19.0, 16.5, p), float(lerp(0.3, -0.35, p)), 2.5), (0, 6.8, -4), 46)
    labels = [(sh["label"], np.array([0, 16.0, -4]), _fade(T, word_time(ctx, sh.get("label_at", ""), 0.4) - 0.2, 2), True)]
    return dict(meshes=ms, cam=cam, look=GOLDEN, labels=labels)


SCENES.update({"mosque_crane": mosque_crane})
