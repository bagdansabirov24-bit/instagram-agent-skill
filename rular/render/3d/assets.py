"""Reusable toon 3D assets for «Қазақтың рулары»: emblem, yurt, horseman, banner,
shezhire tree, Kazakhstan map, mountains, fortress, balbal, reeds, timeline."""
import math
import numpy as np
from core3d import Mesh, box, cylinder, sphere, extrude, merge, grid_plane

# warm steppe palette (bible): ochre, sky blue, deep red, gold
OCHRE = (205, 150, 70)
GOLD = (236, 184, 64)
GOLD_D = (190, 130, 40)
RED = (160, 34, 38)
RED_D = (110, 22, 28)
SKY = (90, 160, 215)
BLUE_D = (28, 62, 112)
CREAM = (246, 232, 204)
WHITE = (250, 250, 246)
BROWN = (120, 72, 40)
BROWN_D = (78, 46, 28)
DARK = (44, 34, 30)
GREEN = (120, 140, 70)
STONE = (150, 146, 136)
CLAY = (196, 150, 98)
WATER = (70, 140, 196)


def orient(m, p0, p1):
    """Mesh built along +y (length 1 unit = full). Scale to |p1-p0| and align."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    if L < 1e-9:
        m.V = m.V * 0 + p0; return m
    m.V = m.V * np.array([1, L, 1])
    y = np.array([0, 1.0, 0]); t = d / L
    v = np.cross(y, t); s = np.linalg.norm(v); c = np.dot(y, t)
    if s < 1e-9:
        R = np.eye(3) if c > 0 else np.diag([1, -1, -1])
    else:
        vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        R = np.eye(3) + vx + vx @ vx * ((1 - c) / s ** 2)
    m.V = m.V @ R.T + p0
    return m


def rod(p0, p1, r, color, n=8, r1=None, **kw):
    return orient(cylinder(r, r if r1 is None else r1, 1.0, color, n=n, **kw), p0, p1)


# ------------------------------------------------------------ emblem (neutral)
def curl_poly(cx, cy, a, sgn=1, turns=1.35, th=0.16, n=28):
    """Thick spiral (ram-horn / қошқар мүйіз-like curl) as a closed polygon in 2D."""
    cen = []
    for i in range(n):
        u = i / (n - 1)
        ang = sgn * (u * turns * 2 * math.pi)
        r = a * (1 - 0.72 * u)
        cen.append((cx + sgn * r * math.cos(ang), cy + r * math.sin(ang)))
    cen = np.array(cen)
    outer, inner = [], []
    for i in range(n):
        p = cen[i]
        q = cen[min(i + 1, n - 1)] - cen[max(i - 1, 0)]
        q = q / (np.linalg.norm(q) + 1e-9)
        nn = np.array([-q[1], q[0]])
        w = th * (1 - 0.6 * i / (n - 1))
        outer.append(p + nn * w); inner.append(p - nn * w)
    return [tuple(p) for p in outer] + [tuple(p) for p in inner[::-1]]


def emblem(t=0.0, spin=0.0, base=(0, 0, 0), tamga=None, s=1.0):
    """Medallion: gold rim, deep-blue field. tamga=None -> neutral ornament (four curls + rhombus);
    tamga="circle" -> the clan's confirmed round tamga (дөңгелек) as a raised gold ring.
    Lies in the XY plane facing +z."""
    if tamga == "comb":
        # Табын: негізгі таңбасы — тарақ (el.kz, kk.wiki). Exact drawing not found in sources ->
        # generic comb: a horizontal back bar with five teeth pointing down, raised in gold.
        parts = [cylinder(2.2, 2.2, 0.35, GOLD, n=40).rot("x", math.pi / 2),
                 cylinder(1.85, 1.85, 0.42, BLUE_D, n=40).rot("x", math.pi / 2).move((0, 0, 0.01))]
        parts[1].layer = 2
        bar = extrude([(-1.05, -0.55), (-1.05, -0.2), (1.05, -0.2), (1.05, -0.55)], 0.22, GOLD, GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42))
        bar.layer = 3; parts.append(bar)
        for i in range(5):
            x = -0.84 + 0.42 * i
            tooth = extrude([(x - 0.1, -0.22), (x - 0.07, 0.95), (x + 0.07, 0.95), (x + 0.1, -0.22)], 0.22, GOLD, GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42))
            tooth.layer = 3; parts.append(tooth)
        out = []
        for p in parts:
            p.scale(s); p.rot("y", spin); p.move(base); out.append(p)
        return out
    if tamga == "cross":
        # Керей: таңбасы — айқыш / «Х әрпіне ұқсас» (Kaziev et al. 2023; stud.kz «Керейлер (Керейт)»).
        # Exact proportions not given in sources -> generic saltire of two raised gold bars.
        parts = [cylinder(2.2, 2.2, 0.35, GOLD, n=40).rot("x", math.pi / 2),
                 cylinder(1.85, 1.85, 0.42, BLUE_D, n=40).rot("x", math.pi / 2).move((0, 0, 0.01))]
        parts[1].layer = 2
        for k, ang in enumerate((math.pi / 4, -math.pi / 4)):
            L, w = 1.25, 0.2
            ca, sa = math.cos(ang), math.sin(ang)
            pts = [(-L, -w), (L, -w), (L, w), (-L, w)]
            pts = [(x * ca - y * sa, x * sa + y * ca) for x, y in pts]
            bar = extrude(pts, 0.24 + 0.08 * k, GOLD, GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42))
            bar.layer = 3 + k; parts.append(bar)   # second bar sits on top (no z-fighting)
        out = []
        for p in parts:
            p.scale(s); p.rot("y", spin); p.move(base); out.append(p)
        return out
    if tamga == "bosaga":
        # Қоңырат: таңбасы — «босаға» (есік жақтауы), «П» тәрізді (kaz.nur.kz; sputnik.kz; ketpe.com; e-history.kz).
        # Exact proportions not given -> generic П: two raised gold posts + a lintel on top.
        parts = [cylinder(2.2, 2.2, 0.35, GOLD, n=40).rot("x", math.pi / 2),
                 cylinder(1.85, 1.85, 0.42, BLUE_D, n=40).rot("x", math.pi / 2).move((0, 0, 0.01))]
        parts[1].layer = 2
        # local 2D coords: +y is down after the x-rotation used for the other tamgas -> lintel at negative y
        for k, pts in enumerate([[(-0.95, -0.95), (0.95, -0.95), (0.95, -0.6), (-0.95, -0.6)],
                                  [(-0.95, -0.6), (-0.62, -0.6), (-0.62, 1.0), (-0.95, 1.0)],
                                  [(0.62, -0.6), (0.95, -0.6), (0.95, 1.0), (0.62, 1.0)]]):
            m = extrude(pts, 0.24, GOLD, GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42))
            m.layer = 3; parts.append(m)
        out = []
        for p in parts:
            p.scale(s); p.rot("y", spin); p.move(base); out.append(p)
        return out
    if tamga == "ai_tumar":
        # Шапырашты: таңбалары — «ай» мен «тұмар» (e-history.kz; sputnik.kz; kaz.nur.kz).
        # Exact drawing not given in sources -> generic: a raised gold crescent (ай) and a small
        # triangular amulet (тұмар) beside it.
        parts = [cylinder(2.2, 2.2, 0.35, GOLD, n=40).rot("x", math.pi / 2),
                 cylinder(1.85, 1.85, 0.42, BLUE_D, n=40).rot("x", math.pi / 2).move((0, 0, 0.01))]
        parts[1].layer = 2
        cres = []
        N = 24
        for i in range(N + 1):   # outer arc, opening to the right
            a = math.pi * 0.28 + (2 * math.pi - 0.56 * math.pi) * i / N
            cres.append((-0.25 + 1.05 * math.cos(a), 1.05 * math.sin(a)))
        for i in range(N, -1, -1):   # inner arc (offset circle)
            a = math.pi * 0.36 + (2 * math.pi - 0.72 * math.pi) * i / N
            cres.append((0.05 + 0.82 * math.cos(a), 0.82 * math.sin(a)))
        m = extrude(cres, 0.24, GOLD, GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42)); m.layer = 3; parts.append(m)
        tri = [(0.55, 0.42), (1.25, 0.42), (0.9, -0.28)]   # +y is down after rotation -> apex up
        m = extrude(tri, 0.24, GOLD, GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42)); m.layer = 3; parts.append(m)
        out = []
        for p in parts:
            p.scale(s); p.rot("y", spin); p.move(base); out.append(p)
        return out
    if tamga == "qos_alip":
        # Тама: негізгі таңбасы — «қос әліп» / «көсеу» (el.kz — Гродеков, Мейер; e-history.kz — Тарпанова: «ІІ – қос әліп»).
        # Exact proportions not given -> generic: two parallel raised gold bars.
        parts = [cylinder(2.2, 2.2, 0.35, GOLD, n=40).rot("x", math.pi / 2),
                 cylinder(1.85, 1.85, 0.42, BLUE_D, n=40).rot("x", math.pi / 2).move((0, 0, 0.01))]
        parts[1].layer = 2
        for x in (-0.48, 0.48):
            m = extrude([(x - 0.19, -1.12), (x + 0.19, -1.12), (x + 0.19, 1.12), (x - 0.19, 1.12)], 0.24, GOLD, GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42))
            m.layer = 3; parts.append(m)
        out = []
        for p in parts:
            p.scale(s); p.rot("y", spin); p.move(base); out.append(p)
        return out
    if tamga == "circle":
        parts = [cylinder(2.2, 2.2, 0.35, GOLD, n=40).rot("x", math.pi / 2),
                 cylinder(1.85, 1.85, 0.42, BLUE_D, n=40).rot("x", math.pi / 2).move((0, 0, 0.01))]
        parts[1].layer = 2
        N, R = 28, 1.05
        for i in range(N):
            a0, a1 = 2 * math.pi * i / N, 2 * math.pi * (i + 1.08) / N
            m = rod((R * math.cos(a0), R * math.sin(a0), 0.5), (R * math.cos(a1), R * math.sin(a1), 0.5), 0.26, GOLD, n=8)
            m.layer = 3
            parts.append(m)
        out = []
        for p in parts:
            p.scale(s); p.rot("y", spin); p.move(base); out.append(p)
        return out
    parts = []
    rim = cylinder(2.2, 2.2, 0.35, GOLD, n=40).rot("x", math.pi / 2)
    parts.append(rim)
    field = cylinder(1.85, 1.85, 0.42, BLUE_D, n=40).rot("x", math.pi / 2).move((0, 0, 0.01))
    parts.append(field)
    orn = []
    for k in range(8):
        ang = k * math.pi / 4
        big = k % 2 == 0
        L0, L1, wd = (0.45, 1.6, 0.26) if big else (0.5, 1.15, 0.18)
        leaf = []
        for i in range(13):
            u = i / 12
            r = L0 + (L1 - L0) * u
            w = wd * math.sin(u * math.pi)
            leaf.append((r, w))
        leaf += [(r, -w) for r, w in leaf[-2:0:-1]]
        ca, sa = math.cos(ang), math.sin(ang)
        pp = [(r * ca - w * sa, r * sa + w * ca) for r, w in leaf]
        m = extrude([(x, -y) for x, y in pp], 0.16, GOLD if big else (240, 210, 120), GOLD_D).rot("x", math.pi / 2).move((0, 0, 0.42))
        orn.append(m)
    ring2 = cylinder(1.72, 1.72, 0.47, GOLD_D, n=40, caps=False).rot("x", math.pi / 2)
    orn.append(ring2)
    rh = extrude([(0, -0.5), (0.5, 0), (0, 0.5), (-0.5, 0)], 0.2, RED, RED_D).rot("x", math.pi / 2).move((0, 0, 0.42))
    parts += orn + [rh]
    field.layer = 2
    for m in orn + [rh]:
        m.layer = 3
    out = []
    for p in parts:
        p.scale(s)
        p.rot("y", spin)
        p.move(base)
        out.append(p)
    return out


# ------------------------------------------------------------ yurt
def yurt(pos=(0, 0, 0), s=1.0, rot=0.0):
    parts = []
    wall = cylinder(2.0, 2.0, 1.3, CREAM, n=20, caps=False)
    band = cylinder(2.03, 2.03, 0.22, RED, n=20, caps=False).move((0, 1.0, 0))
    roof = cylinder(2.08, 0.45, 1.05, WHITE, n=20, caps=False).move((0, 1.3, 0))
    ring = cylinder(0.5, 0.5, 0.12, BROWN, n=14).move((0, 2.33, 0))
    rb = cylinder(2.1, 2.1, 0.12, RED_D, n=20, caps=False).move((0, 1.3, 0))
    door = box(0.75, 1.05, 0.1, RED).move((0, 0.53, 2.0))
    doorf = box(0.95, 1.2, 0.06, GOLD_D).move((0, 0.6, 1.98))
    parts = [wall, band, roof, rb, ring, doorf, door]
    for p in parts:
        p.scale(s).rot("y", rot).move(pos)
    return parts


# ------------------------------------------------------------ horseman (generic, not a portrait)
def horseman(t=0.0, pos=(0, 0, 0), heading=0.0, gallop=1.0, s=1.0, coat=BROWN, robe=RED, flag=False):
    ph = t * 2 * math.pi * 1.8 * gallop
    bob = 0.08 * math.sin(2 * ph) * gallop
    P = []
    body = sphere(1.0, coat, 14, 8).scale((1.2, 0.62, 0.55)).move((0, 1.55 + bob, 0))
    P.append(body)
    neck = rod((0.95, 1.7 + bob, 0), (1.45, 2.45 + bob, 0), 0.26, coat, n=8, r1=0.2)
    head = box(0.75, 0.32, 0.3, coat).rot("z", -0.5).move((1.7, 2.45 + bob, 0))
    ears = [cylinder(0.07, 0.0, 0.24, coat, n=6).move((1.5, 2.68 + bob, z)) for z in (-0.1, 0.1)]
    mane = box(0.12, 0.7, 0.12, BROWN_D).rot("z", -0.6).move((1.12, 2.25 + bob, 0))
    tail = rod((-1.2, 1.7 + bob, 0), (-1.7, 1.0 + bob + 0.1 * math.sin(ph), 0), 0.12, BROWN_D, n=6, r1=0.04)
    P += [neck, head, mane, tail] + ears
    for i, (lx, lz, off) in enumerate([(0.75, 0.25, 0), (0.75, -0.25, 0.5), (-0.75, 0.25, 0.25), (-0.75, -0.25, 0.75)]):
        a = 0.42 * math.sin(ph + off * 2 * math.pi) * gallop
        hip = np.array([lx, 1.25 + bob, lz * 0.8])
        knee = hip + np.array([math.sin(a) * 0.58, -math.cos(a) * 0.58, 0])
        b = a + (0.5 * max(0, math.sin(ph + off * 2 * math.pi + 1.2)) * gallop) * (1 if lx < 0 else -1)
        hoof = knee + np.array([math.sin(b) * 0.55, -math.cos(b) * 0.55, 0])
        P.append(rod(hip, knee, 0.2, coat, n=6, r1=0.12))
        P.append(rod(knee, hoof, 0.1, BROWN_D, n=6, r1=0.09))
        P.append(box(0.22, 0.12, 0.2, DARK).move(hoof))
    saddle = box(0.7, 0.18, 0.75, RED_D).move((0.1, 2.08 + bob, 0))
    torso = cylinder(0.32, 0.26, 0.95, robe, n=10).move((0.05, 2.15 + bob, 0)).rot("z", -0.08, (0.05, 2.15 + bob, 0))
    belt = cylinder(0.33, 0.33, 0.1, GOLD, n=10).move((0.05, 2.45 + bob, 0))
    headm = sphere(0.24, (222, 170, 128), 10, 7).move((0.08, 3.3 + bob, 0))
    hat = cylinder(0.27, 0.12, 0.38, DARK, n=10).move((0.08, 3.42 + bob, 0))
    hatb = cylinder(0.3, 0.3, 0.12, (150, 110, 70), n=10).move((0.08, 3.4 + bob, 0))
    legR = rod((0.1, 2.2 + bob, 0.3), (0.35, 1.55 + bob, 0.45), 0.12, robe, n=6)
    legL = rod((0.1, 2.2 + bob, -0.3), (0.35, 1.55 + bob, -0.45), 0.12, robe, n=6)
    bootR = box(0.35, 0.18, 0.18, DARK).move((0.42, 1.5 + bob, 0.47))
    bootL = box(0.35, 0.18, 0.18, DARK).move((0.42, 1.5 + bob, -0.47))
    arm = rod((0.1, 2.95 + bob, 0.3), (0.7, 2.5 + bob, 0.35), 0.1, robe, n=6)
    P += [saddle, torso, belt, headm, hat, hatb, legR, legL, bootR, bootL, arm]
    if flag:
        pole0 = np.array([-0.1, 2.3 + bob, -0.38]); pole1 = pole0 + np.array([-0.15, 2.4, 0])
        P.append(rod(pole0, pole1, 0.05, BROWN_D, n=6))
        P.append(rod(pole1, pole1 + np.array([0, 0.3, 0]), 0.09, GOLD, n=6, r1=0.0))
        P += banner_cloth(t, pole1 + np.array([0, -0.05, 0]), w=1.2, h=0.6, color=RED, dirx=-1)
    for p in P:
        p.scale(s).rot("y", heading).move(pos)
    return P


def banner_cloth(t, top, w=2.0, h=1.0, color=RED, nx=10, ny=5, dirx=1, amp=0.18):
    top = np.asarray(top, float)
    V, F, C = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x = dirx * u * w
            y = -v * h
            z = amp * u * math.sin(u * 5.0 - t * 6.0) + 0.05 * math.sin(t * 3 + v * 3) * u
            V.append(top + np.array([x, y, z]))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; b = a + 1; c = a + nx + 1; d = c + 1
            F += [(a, b, d), (a, d, c)]
            edge = j == 0 or j == ny - 1 or i == nx - 1
            col = GOLD if edge else color
            C += [col, col]
    return [Mesh(V, F, np.array(C, float), double=True)]


def banner(t, pos=(0, 0, 0), s=1.0, color=RED, h=6.0):
    pos = np.asarray(pos, float)
    P = [rod(pos, pos + np.array([0, h, 0]) * s, 0.09 * s, BROWN_D, n=8),
         rod(pos + np.array([0, h, 0]) * s, pos + np.array([0, h + 0.6, 0]) * s, 0.18 * s, GOLD, n=8, r1=0.0),
         sphere(0.16 * s, GOLD, 8, 6).move(pos + np.array([0, h, 0]) * s)]
    # horse-hair tassel (шашақ)
    P.append(rod(pos + np.array([0, h - 0.05, 0]) * s, pos + np.array([0.05, h - 0.75, 0]) * s, 0.14 * s, DARK, n=6, r1=0.03 * s))
    P += banner_cloth(t, pos + np.array([0.1, h - 0.3, 0]) * s, w=2.6 * s, h=1.5 * s, color=color, amp=0.3 * s)
    return P


# ------------------------------------------------------------ landscape
def mountains(seed=1, z0=-60, spread=120, n=9, base_h=14, layer=0):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        x = -spread / 2 + spread * (i + rng.uniform(0.1, 0.9)) / n
        h = base_h * rng.uniform(0.6, 1.3); r = h * rng.uniform(1.1, 1.6)
        z = z0 - rng.uniform(0, 25)
        col = (128 + rng.integers(-10, 10), 112 + rng.integers(-10, 10), 140 + rng.integers(-10, 10))
        m = cylinder(r, 0.0, h, col, n=7, caps=False, layer=layer, outline=False).rot("y", rng.uniform(0, 1)).move((x, -0.5, z))
        cap = cylinder(r * 0.28, 0.0, h * 0.28, WHITE, n=7, caps=False, layer=layer, outline=False).move((x, h * 0.72 - 0.5 + 0.02, z))
        cap.rot("y", 0.2, (x, 0, z))
        out += [m, cap]
    return out


def hills(seed=3, z0=-30, n=6, layer=0, color=(186, 150, 90)):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        x = rng.uniform(-60, 60); z = z0 - rng.uniform(0, 20)
        r = rng.uniform(8, 16)
        out.append(sphere(r, color, 12, 6, layer=layer, outline=False).scale((1.6, 0.25, 1)).move((x, -0.5, z)))
    return out


def grass_tufts(seed=5, n=40, area=(-15, 15, -15, 8), color=(168, 150, 70)):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        x = rng.uniform(area[0], area[1]); z = rng.uniform(area[2], area[3])
        h = rng.uniform(0.25, 0.6)
        out.append(cylinder(0.18, 0.0, h, color, n=4, caps=False, outline=False).move((x, 0, z)))
    return out


def reeds(seed=7, xs=(-20, 20), z=2.0, n=60, color=(150, 140, 70)):
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        x = rng.uniform(*xs); zz = z + rng.uniform(-0.6, 0.6)
        h = rng.uniform(1.0, 2.0)
        out.append(cylinder(0.06, 0.0, h, color, n=3, caps=False, outline=False).rot("z", rng.uniform(-0.15, 0.15)).move((x, 0, zz)))
        if rng.random() < 0.5:
            out.append(sphere(0.09, BROWN, 5, 4, outline=False).scale((1, 2.2, 1)).move((x, h * 0.9, zz)))
    return out


def river(xs=(-80, 80), z=4.0, w=3.0):
    return [Mesh([(xs[0], 0.02, z - w / 2), (xs[1], 0.02, z - w / 2), (xs[1], 0.02, z + w / 2), (xs[0], 0.02, z + w / 2)],
                 [(0, 2, 1), (0, 3, 2)], WATER, shade="flat", outline=False, layer=0)]


def balbal(pos=(0, 0, 0), s=1.0, rot=0.0):
    P = [box(0.8, 1.6, 0.5, STONE).move((0, 0.8, 0)),
         sphere(0.42, STONE, 10, 7).scale((1, 1.15, 0.85)).move((0, 1.95, 0)),
         box(0.6, 0.12, 0.1, (120, 116, 108)).move((0, 1.1, 0.26)),
         box(0.12, 0.6, 0.1, (120, 116, 108)).rot("z", 0.4).move((0.2, 1.05, 0.26))]
    for p in P:
        p.scale(s).rot("y", rot).move(pos)
    return P


def fortress(pos=(0, 0, 0), s=1.0):
    P = []
    L = 10.0; hw = 2.6
    for k, (cx, cz, sx, sz) in enumerate([(0, L / 2, L, 0.8), (0, -L / 2, L, 0.8), (L / 2, 0, 0.8, L), (-L / 2, 0, 0.8, L)]):
        if k == 0:  # front wall with gate
            P.append(box(L / 2 - 1.0, hw, 0.8, CLAY).move((-(L / 4 + 0.5), hw / 2, cz)))
            P.append(box(L / 2 - 1.0, hw, 0.8, CLAY).move(((L / 4 + 0.5), hw / 2, cz)))
            P.append(box(2.0, 0.8, 0.9, CLAY).move((0, hw - 0.4, cz)))
            P.append(box(1.6, 1.8, 0.2, BROWN_D).move((0, 0.9, cz + 0.3)))
        else:
            P.append(box(sx, hw, sz, CLAY).move((cx, hw / 2, cz)))
        # crenellations
        nn = 7
        for i in range(nn):
            u = -L / 2 + L * (i + 0.5) / nn
            bx, bz = (u, cz) if sz < 1 else (cx, u)
            P.append(box(0.5, 0.45, 0.85, (184, 138, 88)).move((bx, hw + 0.22, bz)))
    for cx in (-L / 2, L / 2):
        for cz in (-L / 2, L / 2):
            P.append(cylinder(1.1, 0.9, 3.6, (186, 140, 90), n=12).move((cx, 0, cz)))
            P.append(cylinder(1.15, 1.15, 0.35, (170, 124, 78), n=12).move((cx, 3.6, cz)))
    keep = cylinder(1.6, 1.3, 5.0, (176, 132, 84), n=12)
    dome = sphere(1.35, (90, 150, 170), 12, 6).scale((1, 0.8, 1)).move((0, 5.0, 0))
    P += [keep, dome]
    for p in P:
        p.scale(s).move(pos)
    return P


def timeline(years, marks, pos=(0, 0, 0), length=16.0, hl=None, t=1.0):
    """Horizontal bar along x with tick boxes; returns meshes + label anchor points."""
    pos = np.asarray(pos, float)
    P = [box(length * t, 0.25, 0.25, (60, 48, 40)).move(pos + np.array([-length / 2 + length * t / 2, 0, 0]))]
    anchors = []
    y0, y1 = years
    for y in marks:
        u = (y - y0) / (y1 - y0)
        if u > t:
            continue
        x = -length / 2 + length * u
        big = (y == hl)
        P.append(box(0.18 if not big else 0.5, 0.9 if not big else 1.6, 0.3, GOLD if big else CREAM).move(pos + np.array([x, 0.35 if not big else 0.7, 0])))
        anchors.append((y, pos + np.array([x, 1.9 if big else 1.2, 0]), big))
    return P, anchors


# ------------------------------------------------------------ shezhire tree
class TreeNode:
    def __init__(self, name, pos, parent=None, appear=0.0, color=GOLD, r=0.45, hl=False):
        self.name, self.pos, self.parent, self.appear = name, np.asarray(pos, float), parent, appear
        self.color, self.r, self.hl = color, r, hl


def tree_meshes(nodes, p):
    """p: global growth time; each node grows during [appear, appear+0.6]."""
    out = []
    for n in nodes:
        g = min(max((p - n.appear) / 0.6, 0), 1)
        if g <= 0:
            continue
        g2 = g * g * (3 - 2 * g)
        if n.parent is not None:
            a = n.parent.pos; b = a + (n.pos - a) * g2
            out.append(rod(a, b, 0.16 if not n.hl else 0.22, BROWN if not n.hl else GOLD_D, n=8))
        if g > 0.5:
            k = min(1, (g - 0.5) / 0.5)
            pop = k * (1 + 0.25 * math.sin(k * math.pi))
            col = RED if n.hl else n.color
            out.append(sphere(n.r * pop * (1.3 if n.hl else 1), col, 12, 8).move(n.pos))
    return out


# ------------------------------------------------------------ Kazakhstan map
# Simplified border outline (lon, lat), hand-digitised approximation (stylised, not for navigation).
KZ = [(46.6, 48.6), (47.2, 49.2), (46.9, 49.9), (48.0, 50.6), (48.8, 50.9), (50.8, 51.6), (52.3, 51.7), (54.6, 51.0),
      (55.7, 50.6), (57.0, 51.1), (58.6, 50.9), (59.5, 50.6), (60.9, 50.8), (61.5, 51.5), (60.4, 52.2), (61.0, 52.9),
      (62.1, 53.1), (61.3, 53.9), (63.2, 54.2), (65.2, 54.6), (67.6, 54.9), (69.2, 55.4), (71.0, 55.1), (71.2, 54.2),
      (73.5, 54.0), (74.4, 53.5), (76.5, 54.2), (77.9, 53.3), (80.0, 51.3), (81.5, 51.0), (83.2, 51.0), (85.0, 49.9),
      (86.8, 49.8), (87.3, 49.1), (86.0, 48.5), (85.6, 47.1), (83.0, 47.2), (82.3, 45.5), (79.9, 44.9), (80.3, 43.9),
      (80.2, 42.2), (78.6, 42.9), (76.0, 42.9), (74.3, 43.2), (73.5, 42.5), (71.2, 42.2), (70.4, 41.2), (69.1, 41.4),
      (68.0, 40.7), (66.6, 41.2), (66.1, 42.9), (64.9, 43.7), (62.0, 43.5), (58.5, 45.6), (56.0, 45.0), (56.0, 41.3),
      (55.4, 41.3), (54.2, 42.3), (52.9, 41.9), (52.5, 42.8), (51.3, 43.2), (50.3, 44.4), (51.2, 45.3), (53.1, 45.3),
      (53.2, 46.6), (51.2, 47.1), (49.3, 46.5), (48.6, 47.0), (48.0, 47.8)]
ARAL = [(58.4, 45.5), (59.2, 46.4), (60.4, 46.8), (61.6, 46.3), (61.8, 45.2), (61.0, 44.2), (59.9, 43.7), (58.9, 44.0)]
CASPIAN = [(46.6, 48.6), (48.0, 47.8), (48.6, 47.0), (49.3, 46.5), (51.2, 47.1), (53.2, 46.6), (53.1, 45.3), (51.2, 45.3),
           (50.3, 44.4), (51.3, 43.2), (52.5, 42.8), (52.9, 41.9), (53.5, 40.0), (50.0, 39.5), (48.0, 42.0), (46.5, 44.5), (45.5, 46.5)]
SYR = [(68.0, 41.3), (68.2, 42.3), (68.3, 43.3), (67.2, 43.9), (65.5, 44.85), (64.7, 45.1), (64.1, 45.5), (63.0, 45.6),
       (62.1, 45.76), (61.3, 46.0)]
PLACES = {"Қазалы": (62.1, 45.76), "Ырғыз": (61.25, 48.6), "Ақтөбе": (57.2, 50.3), "Қармақшы": (64.1, 45.5)}
# Approximate river courses / lakes (stylised; lon, lat)
RIVERS = {
    "Сырдария": SYR,
    "Ертіс": [(84.6, 47.9), (83.6, 49.0), (82.6, 49.95), (81.2, 50.4), (80.25, 50.4), (78.9, 51.3), (77.8, 51.9), (76.95, 52.3), (75.9, 53.0), (75.2, 53.6), (74.6, 54.0)],
    "Есіл": [(73.4, 50.9), (72.3, 51.1), (71.43, 51.17), (70.0, 51.5), (68.3, 51.4), (66.9, 51.0), (66.3, 51.4), (66.9, 52.4), (67.8, 53.5), (68.7, 54.4), (69.15, 54.87)],
    "Нұра": [(74.2, 49.4), (73.5, 49.7), (72.95, 50.05), (72.0, 50.2), (71.0, 50.4), (70.0, 50.4), (69.2, 50.4)],
    "Торғай": [(65.6, 50.0), (64.8, 49.7), (64.0, 49.3), (63.3, 48.8), (62.7, 48.3), (62.3, 48.0)],
}
RIVERS.update({
    "Шу": [(76.2, 42.55), (75.3, 42.85), (74.5, 43.05), (73.8, 43.6), (72.6, 44.2), (71.3, 44.6), (70.0, 44.9), (68.8, 45.1)],
    "Талас": [(72.2, 42.45), (71.4, 42.9), (70.9, 43.3), (70.4, 43.8), (70.0, 44.3)],
    "Іле": [(80.2, 44.0), (78.6, 43.85), (77.1, 43.9), (76.0, 44.5), (75.2, 45.3), (74.4, 45.9)],
})
# Zhetysu + Shu–Talas (approximate historic area of the Dulat, stylised — not a precise border)
ZHETYSU_AREA = [(67.9, 42.7), (68.7, 41.6), (69.8, 42.0), (71.0, 42.4), (72.8, 42.7), (74.5, 43.0), (76.5, 43.0), (78.5, 43.0),
                (80.1, 42.4), (80.2, 44.0), (79.6, 45.0), (78.0, 45.5), (76.0, 46.0), (74.5, 45.7), (72.5, 45.2), (70.5, 45.0), (68.6, 44.5), (67.7, 43.6)]
BALKHASH = [(73.6, 46.5), (74.6, 46.85), (75.8, 46.75), (77.2, 46.45), (78.6, 46.75), (79.3, 46.5), (78.6, 46.2), (77.0, 46.1), (75.6, 46.4), (74.4, 46.25), (73.8, 46.0)]
SARYARKA = [(63.2, 49.6), (64.6, 52.2), (66.6, 53.9), (69.3, 54.9), (71.0, 54.6), (73.6, 53.8), (76.3, 53.6), (78.8, 51.6), (81.8, 50.3), (81.2, 48.6), (78.5, 47.2), (76.0, 47.1), (73.4, 46.9), (70.0, 47.6), (66.0, 48.3), (64.0, 48.6)]
SYR_AREA = [(60.8, 46.2), (61.0, 47.6), (61.6, 49.2), (63.0, 49.4), (64.2, 48.3), (65.3, 46.4), (65.6, 45.0), (64.3, 44.9), (62.6, 45.3), (61.4, 45.7)]
K = 0.5


def ll(lon, lat):
    return ((lon - 67.0) * math.cos(math.radians(48)) * K / 0.67 * 0.67, -(lat - 48.0) * K)


def lls(pts):
    return [ll(*p) for p in pts]


def kz_map(t=0.0, highlight=0.0, area=None, rivers=("Сырдария",), lakes=(), river_glow=0.0, area_color=None):
    P = []
    P.append(extrude(lls(KZ), 0.35, (222, 182, 110), (150, 104, 56)))
    P.append(extrude(lls(ARAL), 0.38, WATER, WATER))
    P[-1].shade = "flat"; P[-1].layer = 2
    P.append(Mesh([], np.zeros((0, 3), int), WATER))
    casp = extrude(lls(CASPIAN), 0.02, (70, 130, 186), (70, 130, 186), outline=False)
    casp.shade = "flat"; casp.layer = 0
    P.append(casp)
    for lk in lakes:
        m = extrude(lls(lk), 0.38, WATER, WATER); m.shade = "flat"; m.layer = 2
        P.append(m)
    # river ribbons
    for rv in rivers:
      pts = [np.array([x, 0.37 + 0.07 * (highlight > 0), z]) for x, z in lls(RIVERS[rv])]
      for a, b in zip(pts[:-1], pts[1:]):
        d = b - a; nrm = np.array([-d[2], 0, d[0]]); nrm /= np.linalg.norm(nrm) + 1e-9
        w = 0.07 + 0.04 * river_glow
        V = [a - nrm * w, b - nrm * w, b + nrm * w, a + nrm * w]
        P.append(Mesh(V, [(0, 1, 2), (0, 2, 3)], tuple(int(c + (k - c) * river_glow) for c, k in zip((60, 130, 200), (120, 200, 255))), shade="flat", outline=False, double=True, layer=3))
    if highlight > 0:
        # lower Syr Darya / Kazaly / Irgiz area glow (approximate historic area, not a precise border)
        area = SYR_AREA if area is None else area
        h = 0.36 + 0.06 * highlight
        m = extrude(lls(area), h - 0.35, area_color or (246, 176, 70) if area is not SYR_AREA else (250, 214, 120), (226, 150, 60), outline=False).move((0, 0.35, 0))
        m.shade = "flat"; m.layer = 2
        P.append(m)
    return [p for p in P if len(p.F)]


def pin(pos, rise=1.0, color=RED):
    x, z = pos
    h = 0.9 * rise
    return [cylinder(0.07, 0.07, h, DARK, n=6, layer=4).move((x, 0.38, z)),
            sphere(0.2 * rise + 0.01, color, 10, 7, layer=4).move((x, 0.38 + h, z))]


# ------------------------------------------------------------ episode 4 (Адай) additions
# Mangystau + western Ustyurt (approximate historic area of the Adai, stylised — not a precise border)
MANGYSTAU_AREA = [(50.5, 44.5), (51.3, 45.25), (53.0, 45.3), (54.6, 45.5), (56.0, 45.05), (56.0, 41.4), (55.4, 41.35),
                  (54.2, 42.35), (52.9, 41.95), (52.55, 42.8), (51.4, 43.25)]
CHALK = (236, 228, 212)
CHALK_D = (196, 184, 164)


def chalk_cliff(pos=(0, 0, 0), s=1.0, doors=3, seed=3):
    """Ustyurt-style white chalk escarpment with carved arched doorways (underground mosque)."""
    rng = np.random.default_rng(seed)
    P = []
    L = 16.0
    for i in range(8):
        x = -L / 2 + L * (i + 0.5) / 8
        h = 4.6 + rng.uniform(-0.5, 0.6)
        P.append(box(L / 8 + 0.25, h, 4.0 + rng.uniform(-0.4, 0.4), CHALK if i % 2 else (230, 220, 202)).move((x, h / 2, -2.0 + rng.uniform(-0.3, 0.3))))
        P.append(box(L / 8 + 0.3, 0.35, 4.3, CHALK_D).move((x, h + 0.1, -2.0)))
    # strata lines
    for y in (1.4, 2.8):
        m = box(L + 0.2, 0.12, 0.1, (210, 196, 172)).move((0, y, 0.05 + 0.0))
        m.outline = False
        P.append(m)
    for j in range(doors):
        x = -2.6 * (doors - 1) / 2 + 2.6 * j
        w, hd = (1.3, 2.2) if j == doors // 2 else (0.9, 1.6)
        P.append(box(w, hd, 0.3, (40, 32, 30), layer=2).move((x, hd / 2, 0.05)))
        arch = cylinder(w / 2, w / 2, 0.3, (40, 32, 30), n=12, layer=2).rot("x", math.pi / 2).move((x, hd, 0.2))
        P.append(arch)
    for p in P:
        p.scale(s).move(pos)
    return P


# ------------------------------------------------------------ episode 5 (Найман) additions
# East Kazakhstan + Abai region: Irtysh, Tarbagatai, Ayagoz, Alakol (approximate historic area of the Naiman, stylised — not a precise border)
EAST_AREA = [(76.6, 49.4), (77.6, 50.9), (79.0, 51.6), (80.0, 51.3), (81.5, 51.0), (83.2, 51.0), (85.0, 49.9), (86.8, 49.8),
             (87.3, 49.1), (86.0, 48.5), (85.6, 47.1), (83.0, 47.2), (82.3, 45.5), (81.0, 45.6), (79.6, 46.3), (78.2, 47.0), (77.0, 48.0)]


# ------------------------------------------------------------ episode 6 (Албан) additions
# South-east Zhetysu: east of Almaty along the Ile up to the Chinese border — Kegen, Karkara, Narynkol
# (approximate historic area of the Alban, stylised — not a precise border)
ALBAN_AREA = [(76.9, 43.25), (77.6, 43.85), (78.6, 44.15), (79.6, 44.3), (80.1, 44.1), (80.2, 43.2), (80.15, 42.45),
              (79.4, 42.8), (78.6, 43.0), (77.8, 43.05), (77.0, 43.1)]


def camel(t=0.0, pos=(0, 0, 0), heading=0.0, kneel=0.0, walk=1.0, s=1.0, color=(244, 238, 224)):
    """Generic white camel (бура). kneel 0..1 folds the legs and lowers the body."""
    dark = (196, 184, 160)
    ph = t * 2 * math.pi * 0.9 * walk * (1 - kneel)
    drop = 1.55 * kneel
    by = 2.6 - drop + 0.05 * math.sin(2 * ph) * (1 - kneel)
    P = [sphere(1.0, color, 14, 8).scale((1.45, 0.7, 0.62)).move((0, by, 0)),
         sphere(0.55, color, 10, 7).scale((1.0, 0.85, 0.9)).move((-0.55, by + 0.62, 0)),
         sphere(0.5, color, 10, 7).scale((1.0, 0.85, 0.9)).move((0.5, by + 0.6, 0))]
    neck0 = np.array([1.25, by + 0.15, 0]); neck1 = np.array([2.05, by + 0.2 - 0.25 * kneel, 0]); neck2 = np.array([2.35, by + 1.25 - 0.35 * kneel, 0])
    P += [rod(neck0, neck1, 0.3, color, n=8, r1=0.24), rod(neck1, neck2, 0.24, color, n=8, r1=0.2),
          box(0.75, 0.32, 0.32, color).move(neck2 + np.array([0.25, 0.05, 0])),
          box(0.12, 0.12, 0.34, DARK).move(neck2 + np.array([0.3, 0.16, 0])),
          rod((-1.4, by + 0.1, 0), (-1.55, by - 0.7, 0), 0.08, dark, n=6, r1=0.03)]
    for lx, lz, off in [(0.95, 0.3, 0), (0.95, -0.3, 0.5), (-0.95, 0.3, 0.5), (-0.95, -0.3, 0)]:
        a = 0.35 * math.sin(ph + off * 2 * math.pi) * walk * (1 - kneel)
        hip = np.array([lx, by - 0.35, lz])
        if kneel > 0.01:
            fold = kneel
            knee = hip + np.array([math.sin(a) * 1.1 * (1 - fold) + 0.55 * fold, -1.1 * (1 - fold) - 0.25 * fold, 0])
            hoof = knee + np.array([-0.95 * fold + math.sin(a) * (1 - fold), -1.0 * (1 - fold) - 0.05 * fold, 0])
        else:
            knee = hip + np.array([math.sin(a) * 1.1, -math.cos(a) * 1.1, 0])
            hoof = knee + np.array([math.sin(a * 0.6) * 1.0, -math.cos(a * 0.6) * 1.0, 0])
        P += [rod(hip, knee, 0.2, color, n=6, r1=0.13), rod(knee, hoof, 0.12, dark, n=6, r1=0.1),
              box(0.32, 0.1, 0.28, dark).move(hoof)]
    for p in P:
        p.scale(s).rot("y", heading).move(pos)
    return P


def mausoleum(pos=(0, 0, 0), s=1.0):
    """Generic domed mausoleum (кесене): stepped base, drum, dome with crescent finial, portal."""
    P = [box(7.0, 0.5, 7.0, (220, 212, 196)).move((0, 0.25, 0)),
         box(5.6, 3.2, 5.6, (236, 230, 218)).move((0, 2.1, 0)),
         box(2.2, 4.4, 0.6, (226, 218, 202)).move((0, 2.7, 3.0)),
         box(1.2, 2.4, 0.2, (60, 96, 140)).move((0, 1.7, 3.32)),
         cylinder(2.5, 2.4, 1.2, (230, 222, 206), n=20).move((0, 3.7, 0)),
         sphere(2.4, (70, 140, 180), 18, 9).scale((1, 0.95, 1)).move((0, 4.9, 0)),
         rod((0, 7.1, 0), (0, 8.2, 0), 0.07, GOLD, n=6),
         sphere(0.18, GOLD, 8, 6).move((0, 8.25, 0))]
    for cx in (-2.8, 2.8):
        P.append(cylinder(0.32, 0.28, 3.8, (226, 218, 202), n=10).move((cx, 0.5, 2.85)))
        P.append(sphere(0.34, (70, 140, 180), 8, 6).move((cx, 4.35, 2.85)))
    for p in P:
        p.scale(s).move(pos)
    return P


# ------------------------------------------------------------ episode 7 (Табын) additions
RIVERS.update({
    "Елек": [(58.3, 49.2), (57.6, 49.6), (57.35, 49.95), (57.17, 50.28), (56.6, 50.65), (55.8, 51.0), (55.0, 51.2), (54.0, 51.4), (53.4, 51.5)],
    "Жайық": [(58.6, 51.2), (57.4, 51.4), (56.2, 51.75), (55.1, 51.8), (53.4, 51.5), (52.3, 51.35), (51.4, 51.2), (51.6, 50.3), (51.3, 49.3), (51.6, 48.3), (51.9, 47.2)],
})
# Western Kazakhstan: Aktobe region along the Elek (approximate historic area of the Tabyn, stylised — not a precise border)
TABYN_AREA = [(54.6, 50.9), (56.5, 51.0), (58.0, 50.9), (59.5, 50.5), (61.0, 50.2), (61.5, 49.0), (61.0, 47.5),
              (59.5, 46.4), (57.5, 46.6), (56.0, 47.2), (54.8, 48.3), (54.3, 49.6)]


# ------------------------------------------------------------ episode 8 (Керей) additions
RIVERS.update({
    "Тобыл": [(60.9, 51.1), (61.6, 51.8), (62.4, 52.4), (63.0, 52.8), (63.6, 53.2), (64.2, 53.7), (64.8, 54.2), (65.3, 54.6)],
})
# North Kazakhstan: Esil–Tobyl–Irtysh steppe (approximate historic area of the Kerey, stylised — not a precise border)
NORTH_AREA = [(62.3, 52.2), (63.2, 53.6), (64.8, 54.4), (66.6, 54.6), (68.6, 55.2), (70.6, 55.1), (72.3, 54.2), (74.5, 53.6),
              (76.4, 53.3), (77.3, 52.6), (75.6, 52.2), (73.4, 52.3), (71.0, 52.0), (68.5, 51.9), (66.3, 51.6), (64.0, 51.5)]
# Upper Irtysh, Zaisan, Saur, Tarbagatai, Altai foothills (approximate area of the Abak Kerey, stylised — extends past the border)
KEREY_EAST_AREA = [(81.2, 50.0), (82.8, 50.6), (84.4, 50.4), (86.0, 49.9), (87.3, 49.2), (89.0, 49.0), (90.2, 48.3),
                   (89.6, 47.2), (88.0, 46.9), (86.2, 46.8), (84.0, 46.7), (82.5, 47.2), (81.4, 48.2)]
ZAISAN = [(83.3, 48.0), (83.8, 48.15), (84.5, 48.1), (84.9, 47.9), (84.5, 47.65), (83.8, 47.6), (83.4, 47.75)]


# ------------------------------------------------------------ episode 9 (Жалайыр) additions
RIVERS.update({
    "Қаратал": [(79.3, 44.75), (78.8, 44.85), (78.4, 45.0), (77.97, 45.25), (77.6, 45.6), (77.3, 46.0), (77.0, 46.3)],
    "Көксу": [(79.6, 44.55), (79.0, 44.65), (78.25, 44.88), (78.0, 45.15)],
})
# South-east Zhetysu: Ile–Karatal–Koksu toward Balkhash (approximate area of the Zhalair, stylised — not a precise border)
JALAIR_AREA = [(76.3, 44.2), (77.5, 44.0), (78.6, 44.2), (79.8, 44.4), (80.4, 45.0), (80.0, 45.6), (79.0, 46.1),
               (78.6, 46.4), (77.2, 46.2), (76.0, 46.2), (75.4, 45.6), (75.6, 44.8)]


def chronicle_book(t=0.0, pos=(0, 0, 0), s=1.0, open_=1.0):
    """Open manuscript book (жылнама) on a low wooden table, with a candle and an ink pot.
    open_: 0 = closed, 1 = fully open. Text lines are thin dark strips on cream pages."""
    P = [box(6.0, 0.35, 3.8, BROWN).move((0, 1.6, 0))]
    for x in (-2.6, 2.6):
        for z in (-1.5, 1.5):
            P.append(box(0.3, 1.45, 0.3, BROWN_D).move((x, 0.72, z)))
    ang = (1 - open_) * 1.45
    y0 = 1.8
    for side in (-1, 1):
        cov = box(1.9, 0.06, 2.6, RED_D).move((side * 0.95, 0, 0)).rot("z", -side * (ang + 0.08), (0, 0, 0)).move((0, y0, 0))
        page = box(1.78, 0.12, 2.45, CREAM).move((side * 0.92, 0.08, 0)).rot("z", -side * (ang + 0.08), (0, 0, 0)).move((0, y0, 0))
        P += [cov, page]
        if open_ > 0.6:
            for j in range(7):
                ln = box(1.3 - 0.25 * (j == 6), 0.02, 0.07, (70, 50, 40), outline=False)
                ln.move((side * 0.95, 0.15, -0.95 + j * 0.3)).rot("z", -side * 0.08, (0, 0, 0)).move((0, y0, 0))
                ln.layer = 3
                P.append(ln)
    P.append(cylinder(0.08, 0.08, 1.0, CREAM, n=8).move((2.2, 1.78, -1.0)))
    fl = sphere(0.12 + 0.02 * math.sin(t * 13), (255, 200, 90), 8, 6).scale((1, 1.8, 1)).move((2.2, 2.95, -1.0))
    fl.shade = "flat"; P.append(fl)
    P.append(cylinder(0.22, 0.18, 0.35, DARK, n=10).move((-2.3, 1.78, -1.1)))
    P.append(rod((-2.3, 2.0, -1.1), (-1.8, 2.9, -1.3), 0.03, CREAM, n=5))
    for p in P:
        p.scale(s).move(pos)
    return P


# ------------------------------------------------------------ episode 10 (Шекті)
# Lower Syr Darya, Aral shore, Irgiz, Shalkar and Aktobe (approximate historic area of the Shekti,
# stylised — not a precise border)
SHEKTI_AREA = [(56.6, 50.6), (58.0, 50.9), (59.6, 50.2), (61.0, 49.4), (62.4, 49.0), (63.6, 48.1), (64.6, 46.8),
               (65.0, 45.5), (63.6, 45.0), (62.3, 45.3), (62.1, 46.6), (60.6, 47.1), (59.2, 46.8), (58.3, 47.4),
               (57.6, 48.6), (56.8, 49.6)]


# ------------------------------------------------------------------ episode 11 (Қыпшақ)
# Torgai–Tobyl basin, today's Kostanay region (approximate historic core of the Middle-zhuz Kipchaks; stylised, not a border)
KYPSHAK_AREA = [(61.0, 54.0), (62.6, 54.3), (64.8, 54.0), (65.6, 52.8), (66.6, 51.4), (67.0, 50.0), (65.8, 49.0),
                (64.0, 48.6), (62.4, 49.0), (61.2, 50.2), (60.8, 51.6), (61.2, 52.8)]


# ------------------------------------------------------------ episode 12 additions (Қаңлы)
# Middle Syr Darya – Karatau – Talas – Tashkent oasis (approximate historic area of the Kangly, stylised)
KANGLY_AREA = [(66.2, 44.4), (67.5, 44.9), (69.0, 45.0), (70.2, 44.6), (71.3, 43.6), (72.3, 42.8), (71.0, 42.3),
               (70.0, 41.5), (69.3, 41.0), (68.6, 40.9), (67.8, 41.6), (67.0, 42.8)]
# today: Turkistan region + Zhetysu (stylised)
KANGLY_TODAY_AREA = [(66.3, 44.4), (66.8, 43.2), (68.0, 42.2), (68.7, 41.0), (69.7, 41.9), (70.9, 42.3), (72.8, 42.7),
                     (74.5, 43.0), (76.5, 43.0), (78.5, 43.0), (80.1, 42.4), (80.2, 44.0), (79.6, 45.0), (78.0, 45.5),
                     (76.0, 46.0), (74.5, 45.7), (72.5, 45.2), (70.5, 45.0), (68.6, 45.3), (67.5, 45.0)]
WOOD = (150, 96, 52)
WOOD_D = (98, 60, 32)


def cart_wheel(center, r=1.45, spin=0.0, n_rim=18, spokes=8, side=1):
    """Tall spoked wooden wheel (қаңлы арба) in the x-y plane at z=center.z."""
    c = np.asarray(center, float)
    P = []
    pts = [c + np.array([math.cos(spin + 2 * math.pi * i / n_rim) * r, math.sin(spin + 2 * math.pi * i / n_rim) * r, 0])
           for i in range(n_rim + 1)]
    for a, b in zip(pts[:-1], pts[1:]):
        P.append(rod(a, b, 0.11, WOOD_D, n=6))
    for i in range(spokes):
        ang = spin + 2 * math.pi * i / spokes
        P.append(rod(c, c + np.array([math.cos(ang) * r * 0.96, math.sin(ang) * r * 0.96, 0]), 0.05, WOOD, n=5))
    P.append(cylinder(0.24, 0.24, 0.5, WOOD_D, n=10).rot("x", math.pi / 2 * side).move(c))
    return P


def cart(t=0.0, pos=(0, 0, 0), heading=0.0, speed=1.0, s=1.0, load=True, horse=True, robe=RED):
    """Two-wheeled high cart pulled by a horse with a rider. Moves along +x when heading=0; wheels roll with
    distance travelled (t*speed)."""
    r = 1.45
    spin = -(t * speed) / r
    P = []
    for z, sd in ((1.05, 1), (-1.05, -1)):
        P += cart_wheel((0, r, z), r, spin, side=sd)
    P.append(rod((0, r, -1.3), (0, r, 1.3), 0.08, WOOD_D, n=6))                   # axle
    P.append(box(2.8, 0.18, 1.9, WOOD).move((0.1, r + 0.35, 0)))                  # bed
    for z in (0.95, -0.95):                                                       # side rails
        P.append(box(2.8, 0.45, 0.1, WOOD_D).move((0.1, r + 0.65, z)))
    for z in (0.45, -0.45):                                                       # shafts to the horse
        P.append(rod((1.4, r + 0.3, z), (3.6, r - 0.15, z * 0.7), 0.07, WOOD_D, n=6))
    if load:
        P.append(sphere(0.62, CREAM, 10, 7).scale((1.25, 0.7, 1.0)).move((-0.4, r + 0.85, 0.2)))
        P.append(sphere(0.5, (196, 160, 110), 10, 7).scale((1.1, 0.75, 1.0)).move((0.6, r + 0.8, -0.25)))
        P.append(box(0.7, 0.5, 0.6, RED_D).move((0.75, r + 0.7, 0.35)))
    if horse:
        P += horseman(t * 0.55 * speed, (4.9, 0, 0), heading=0.0, gallop=0.35, s=0.95, robe=robe)
    for p in P:
        p.scale(s).rot("y", heading).move(pos)
    return P


# ------------------------------------------------------------ episode 13 (Беріш) additions
# Volga (Еділ) lower course west of the Kazakh border, ending at the stylised Caspian shore
RIVERS.update({
    "Еділ": [(44.4, 50.6), (45.0, 49.9), (45.6, 49.3), (46.1, 48.9), (46.6, 48.6)],
})
# Volga–Ural interfluve north of the Caspian = Bukey (Inner) Horde lands (approximate, stylised — not a precise border)
BERISH_AREA = [(46.7, 48.7), (47.2, 49.3), (47.0, 49.9), (48.2, 50.5), (49.5, 50.8), (50.8, 51.15), (51.4, 51.1),
               (51.6, 50.3), (51.3, 49.3), (51.6, 48.3), (51.9, 47.2), (50.6, 46.95), (49.4, 46.6), (48.6, 47.0), (48.0, 47.8)]


# ------------------------------------------------------------ episode 14 additions (Қоңырат)
# Karatau – middle Syr Darya – lower Chu (approximate 19th-c. area of the Kazakh Qongyrat, stylised — not a border)
KONYRAT_AREA = [(66.3, 44.6), (67.4, 45.3), (68.8, 45.4), (70.0, 44.9), (70.9, 44.0), (70.8, 43.0), (70.2, 42.3),
                (69.3, 41.9), (68.4, 41.6), (67.8, 42.2), (67.3, 43.3)]
# today: Turkistan region (stylised outline)
TURKISTAN_AREA = [(66.6, 44.4), (67.6, 45.4), (68.8, 45.9), (69.9, 45.6), (70.6, 44.6), (70.9, 43.4), (70.6, 42.4),
                  (69.9, 41.7), (69.0, 40.9), (68.2, 40.7), (67.9, 41.3), (68.1, 42.2), (67.4, 43.3)]


# ------------------------------------------------------------ episode 15 additions (Шапырашты)
# Northern foothills of the Ile Alatau from Kastek to Turgen, up to the Ile
# (approximate 19th-c. area of the Shapyrashty per Aristov/Tynyshbaev, stylised — not a precise border)
SHAPYRASHTY_AREA = [(75.5, 43.08), (76.2, 43.0), (77.0, 43.02), (77.6, 43.08), (78.15, 43.25), (78.2, 43.7), (77.6, 43.9),
                    (77.0, 44.0), (76.4, 44.15), (75.8, 43.95), (75.35, 43.55)]


# ------------------------------------------------------------ episode 16 additions (Тама)
# Elek – upper/middle Zhaiyq basin (Aktobe and Oral uyezds; approximate 19th-c. area of the Tama, stylised — not a border)
TAMA_AREA = [(50.2, 49.6), (50.6, 51.0), (52.0, 51.4), (53.6, 51.3), (55.0, 50.9), (56.5, 51.0), (58.0, 50.9), (59.3, 50.5),
             (59.6, 49.4), (58.4, 48.5), (56.4, 48.4), (54.2, 48.9), (52.2, 49.1)]


# ------------------------------------------------------------ episode 17 (Уақ) additions
# Irtysh banks from Semey down to Pavlodar (Andreev 1785: the Uak volost between the Irtysh outposts) — stylised
UAK_AREA = [(81.4, 50.9), (81.0, 49.9), (79.6, 49.9), (78.2, 50.5), (76.9, 51.2), (75.7, 52.0), (75.2, 52.9), (76.0, 53.5),
            (77.4, 53.2), (78.6, 52.2), (79.8, 51.4)]
# Today: Pavlodar, North and East Kazakhstan (stylised band, not a precise border)
UAK_TODAY_AREA = [(66.6, 54.3), (68.2, 54.9), (70.4, 55.0), (72.4, 54.0), (74.4, 53.3), (76.4, 53.9), (77.9, 53.1), (79.8, 51.3),
                  (81.5, 50.9), (83.2, 50.8), (84.6, 49.8), (83.4, 48.9), (81.4, 49.1), (79.4, 49.7), (77.4, 50.5), (75.4, 51.6),
                  (72.8, 52.6), (70.0, 53.3), (67.4, 53.4)]

BRONZE = (150, 104, 58)
GRANITE = (128, 118, 116)


def monument_rider(pos=(0, 0, 0), s=1.0, rot=0.0):
    """Generic equestrian monument: one-tone bronze rider with a banner on a stepped granite plinth (not a copy of a real statue)."""
    out = []
    for (w, h, d), y in (((6.4, 0.4, 4.4), 0.2), ((5.4, 0.4, 3.4), 0.6), ((4.2, 2.6, 2.1), 2.1), ((4.6, 0.3, 2.5), 3.55)):
        out.append(box(w, h, d, GRANITE).move((0, y, 0)))
    rider = horseman(0.12, (0, 3.7, 0), heading=0.0, gallop=0.35, s=1.15, flag=True)
    for m in rider:
        m.C[:] = BRONZE
    out += rider
    for m in out:
        m.scale(s); m.rot("y", rot); m.move(pos)
    return out


# ------------------------------------------------------------ episode 18 additions (Суан)
# Right bank of the Ili, Khorgos, foothills of the Dzungarian Alatau (stylised — not a precise border)
SUAN_AREA = [(78.5, 43.98), (79.3, 44.02), (80.15, 43.98), (80.15, 44.35), (80.0, 44.72), (79.3, 44.8), (78.5, 44.6), (78.2, 44.25)]


def _rock(x, z, r, h, rot=0.0, col=(150, 120, 104)):
    m = cylinder(r, r * 0.12, h, col, n=7, caps=True).rot("y", rot).move((x, -0.3, z))
    m2 = cylinder(r * 0.62, r * 0.1, h * 0.62, tuple(int(c * 0.9) for c in col), n=6, caps=True).rot("y", rot + 0.7).move((x + r * 0.75, -0.3, z + r * 0.35))
    return [m, m2]


def trench(half=9.0, z=0.0):
    """A dug trench (dark strip) across a pass with an earthen rampart of mounds behind it and wooden stakes."""
    V = [(-half, 0.05, z - 0.8), (half, 0.05, z - 0.8), (half, 0.05, z + 0.8), (-half, 0.05, z + 0.8)]
    out = [Mesh(V, [(0, 1, 2), (0, 2, 3)], (62, 42, 32), shade="flat", outline=False, double=True, layer=1)]
    rng = np.random.default_rng(18)
    n = int(half * 2 / 1.1)
    for i in range(n):
        x = -half + 1.1 * (i + 0.5)
        out.append(sphere(0.95, (170, 124, 78), 10, 6).scale((1.0, rng.uniform(0.85, 1.1), 0.8)).move((x, 0.05, z - 1.7)))
        if i % 2 == 0:
            out.append(rod((x, 0.5, z - 1.3), (x + 0.1, 1.9, z - 0.5), 0.09, BROWN_D, n=6, r1=0.02))
    return out


def easel(pos=(0, 0, 0), s=1.0):
    """Painter's easel with an original landscape canvas (sky, sun, mountains, steppe, yurt); faces +z."""
    out = [rod((-1.5, 0, 0.5), (-0.5, 5.2, -0.15), 0.1, BROWN_D, n=6), rod((1.5, 0, 0.5), (0.5, 5.2, -0.15), 0.1, BROWN_D, n=6),
           rod((0, 0, -1.9), (0, 5.0, -0.2), 0.1, BROWN_D, n=6), box(4.2, 0.18, 0.5, BROWN).move((0, 1.62, 0.3)),
           box(4.3, 3.1, 0.14, BROWN_D).move((0, 3.25, 0.2))]
    def flat(poly, col, z):
        out.append(extrude(poly, 0.02, col, col, outline=False).rot("x", math.pi / 2).move((0, 3.25, z)))
        out[-1].shade = "flat"
    W, H = 1.98, 1.4      # local y is down
    flat([(-W, -H), (W, -H), (W, H), (-W, H)], (132, 186, 214), 0.30)
    flat([(1.1 + 0.3 * math.cos(a * math.pi / 8), -0.8 + 0.3 * math.sin(a * math.pi / 8)) for a in range(16)], (255, 214, 110), 0.33)
    flat([(-W, 0.3), (-1.3, -0.65), (-0.7, -0.05), (-0.1, -0.9), (0.6, 0.0), (1.1, -0.35), (W, 0.3)], (112, 116, 168), 0.36)
    flat([(-0.32, -0.6), (-0.1, -0.9), (0.14, -0.6), (-0.06, -0.5)], (245, 245, 250), 0.39)
    flat([(-W, 0.25), (W, 0.25), (W, H), (-W, H)], (214, 170, 84), 0.39)
    flat([(-W, 0.8), (-0.4, 0.62), (W, 0.95), (W, H), (-W, H)], (150, 160, 82), 0.42)
    flat([(-1.2, 0.7), (-1.2, 0.35), (-0.75, 0.02), (-0.3, 0.35), (-0.3, 0.7)], (250, 244, 230), 0.45)
    flat([(-0.87, 0.7), (-0.87, 0.4), (-0.63, 0.4), (-0.63, 0.7)], RED, 0.48)
    for m in out:
        m.scale(s).move(pos)
    return out


def scroll(open_=1.0, pos=(0, 0, 0), s=1.0):
    """Royal charter: a parchment unrolling downward between two rods, lines of writing, red wax seal on a ribbon. Faces +z."""
    h = 0.4 + 4.6 * open_
    out = [cylinder(0.2, 0.2, 4.6, BROWN_D, n=10).rot("z", math.pi / 2).move((2.3, 6.0, 0)),
           cylinder(0.2, 0.2, 4.6, BROWN_D, n=10).rot("z", math.pi / 2).move((2.3, 6.0 - h, 0.05))]
    for y in (6.0, 6.0 - h):
        for x in (-2.4, 2.4):
            out.append(sphere(0.28, GOLD, 10, 7).move((x, y, 0.02)))
    out.append(box(4.0, h, 0.06, (246, 228, 186)).move((0, 6.0 - h / 2, 0)))
    rng = np.random.default_rng(5)
    for i in range(8):
        y = 5.3 - 0.42 * i
        if 6.0 - y > h - 0.4:
            break
        w = 1.4 if i == 0 else rng.uniform(2.7, 3.3)
        x = 0.0 if i == 0 else -1.65 + w / 2
        out.append(box(w, 0.16 if i == 0 else 0.1, 0.04, RED_D if i == 0 else (96, 72, 54), outline=False).move((x, y, 0.06)))
    if open_ > 0.92:
        g = min(1.0, (open_ - 0.92) / 0.08)
        out.append(cylinder(0.62 * g, 0.62 * g, 0.16, RED, n=18).rot("x", math.pi / 2).move((1.2, 1.75, 0.08)))
        out.append(cylinder(0.4 * g, 0.4 * g, 0.2, RED_D, n=18).rot("x", math.pi / 2).move((1.2, 1.75, 0.1)))
    for m in out:
        m.scale(s).move(pos)
    return out


# ------------------------------------------------------------ episode 19 additions (Байбақты)
# Middle and lower Zhaiyk (Ural) down to the Caspian (stylised — not a precise border)
BAIBAKTY_AREA = [(50.7, 51.45), (52.2, 51.5), (53.4, 51.05), (53.6, 50.0), (53.1, 48.8), (52.7, 47.6), (52.4, 46.95),
                 (51.4, 47.0), (50.9, 48.0), (50.7, 49.2), (50.5, 50.4)]
# West Kazakhstan Region (stylised outline)
WKO_AREA = [(46.6, 48.9), (47.3, 49.9), (48.6, 50.6), (50.0, 51.3), (51.4, 51.65), (53.0, 51.6), (54.6, 51.15), (55.0, 50.6),
            (54.5, 49.8), (53.6, 49.3), (52.6, 49.0), (51.4, 48.8), (49.4, 48.6), (47.5, 48.5)]
TURQUOISE = (64, 178, 176)


def memorial_rotunda(pos=(0, 0, 0), s=1.0):
    """Generic memorial on a hill: grassy mound, round white platform, ring of columns, yurt-shaped turquoise dome
    with a golden spire, and a memorial stone in front (stylised, not an exact copy of a real building)."""
    out = [cylinder(14.0, 6.5, 3.0, (168, 150, 82), n=28, outline=False).move((0, -0.2, 0)),
           cylinder(5.2, 5.2, 0.5, (236, 228, 214), n=28).move((0, 2.8, 0)),
           cylinder(4.6, 4.6, 0.3, (220, 210, 196), n=28).move((0, 3.3, 0))]
    for i in range(10):
        a = 2 * math.pi * i / 10
        out.append(cylinder(0.26, 0.26, 3.6, WHITE, n=8).move((3.9 * math.cos(a), 3.45, 3.9 * math.sin(a))))
    out.append(cylinder(4.5, 4.5, 0.45, (236, 228, 214), n=28).move((0, 7.05, 0)))
    out.append(cylinder(4.1, 1.3, 2.2, TURQUOISE, n=28).move((0, 7.5, 0)))        # yurt-like conical roof
    out.append(cylinder(1.3, 1.3, 0.35, GOLD, n=16).move((0, 9.7, 0)))            # шаңырақ ring
    out.append(rod((0, 10.0, 0), (0, 12.6, 0), 0.16, GOLD, n=8, r1=0.02))
    out.append(sphere(0.36, GOLD, 12, 8).move((0, 10.6, 0)))
    out.append(box(1.4, 2.2, 0.4, GRANITE).move((0, 4.55, 2.2)))                  # memorial stone
    out.append(box(0.9, 0.08, 0.05, GOLD, outline=False).move((0, 5.1, 2.42)))
    for m in out:
        m.scale(s).move(pos)
    return out


# ------------------------------------------------------------ episode 20 (Тобықты) additions
# Shyngystau range and its foothills (Ащысу–Шаған), south-west of Semey — stylised, not a precise outline
SHYNGYSTAU_AREA = [(77.4, 49.0), (78.2, 49.55), (79.2, 49.75), (80.2, 49.6), (80.9, 49.2), (81.0, 48.6), (80.3, 48.2),
                   (79.2, 48.15), (78.2, 48.35), (77.5, 48.6)]
# Abai region (2022): stylised outline from Semey to the eastern shore of Balkhash, Alakol excluded
ABAI_REGION_AREA = [(77.3, 50.6), (78.6, 51.2), (80.0, 51.3), (81.3, 50.8), (81.9, 50.0), (82.4, 49.1), (82.7, 48.2),
                    (82.4, 47.3), (81.3, 46.7), (80.0, 46.55), (79.0, 46.8), (78.0, 47.3), (77.2, 48.2), (76.8, 49.3)]
WOOD = (150, 98, 58)
WOOD_D = (110, 70, 40)


def mosque(pos=(0, 0, 0), s=1.0):
    """Generic 19th-century steppe-town mosque (not a replica of a real building): rectangular hall with a
    hipped roof, an octagonal drum with a small dome over the entrance, and a slender minaret with a crescent."""
    P = [box(9.0, 0.5, 7.0, (206, 196, 178)).move((0, 0.25, 0)),
         box(8.0, 3.4, 6.0, (232, 222, 200)).move((0, 2.2, 0)),
         box(8.6, 0.35, 6.6, WOOD_D).move((0, 4.05, 0)),
         box(7.0, 0.9, 5.0, (60, 120, 110)).move((0, 4.6, 0)),
         box(5.0, 0.7, 3.0, (60, 120, 110)).move((0, 5.35, 0)),
         box(1.6, 2.4, 0.25, WOOD).move((0, 1.7, 3.05)),
         box(1.2, 2.0, 0.2, (60, 96, 140)).move((0, 1.55, 3.15))]
    for x in (-2.8, -1.4, 1.4, 2.8):                     # window row with wooden frames
        P.append(box(0.8, 1.3, 0.2, WOOD_D).move((x, 2.6, 3.02)))
        P.append(box(0.6, 1.1, 0.2, (250, 216, 140)).move((x, 2.6, 3.08)))
    # minaret rising from the roof ridge
    P += [cylinder(0.85, 0.85, 3.0, (232, 222, 200), n=8).move((0, 5.7, 0)),
          box(2.2, 0.25, 2.2, WOOD_D).move((0, 8.8, 0)),
          cylinder(0.6, 0.55, 2.2, (232, 222, 200), n=8).move((0, 8.9, 0)),
          cylinder(0.7, 0.05, 2.0, (60, 120, 110), n=8).move((0, 11.1, 0)),
          rod((0, 13.0, 0), (0, 13.9, 0), 0.06, GOLD, n=6),
          sphere(0.16, GOLD, 8, 6).move((0, 13.2, 0)),
          box(0.12, 0.55, 0.06, GOLD).move((0.12, 14.1, 0)),
          box(0.12, 0.55, 0.06, GOLD).move((-0.12, 14.1, 0))]
    for p in P:
        p.scale(s).move(pos)
    return P
