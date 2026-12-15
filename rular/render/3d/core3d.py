"""Tiny toon (cel-shaded) 3D renderer: numpy + PIL, no GPU / Blender needed.

Z-buffer triangle rasteriser (zraster.c via gcc/ctypes; painter's algorithm if gcc is missing) with:
  * perspective camera (look-at), back-face culling, near-plane rejection
  * 3-band cel shading + warm key light + cool fill, depth fog
  * ink outlines from an object-id buffer (silhouettes between parts)
  * procedural sky/ground split at the true horizon
Used for the «Қазақтың рулары» series (rular/BIBLE.md, style: stylized toon 3D).
"""
import ctypes, math, os, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


# ---------------------------------------------------------------- geometry
class Mesh:
    def __init__(self, V, F, color, shade="toon", outline=True, layer=1, double=False, alpha=None):
        self.V = np.asarray(V, np.float64)
        self.F = np.asarray(F, np.int64)
        c = np.asarray(color, np.float64)
        self.C = np.tile(c, (len(self.F), 1)) if c.ndim == 1 else c
        self.shade, self.outline, self.layer, self.double = shade, outline, layer, double

    def copy(self):
        m = Mesh(self.V.copy(), self.F.copy(), self.C.copy(), self.shade, self.outline, self.layer, self.double)
        return m

    # transforms return self for chaining
    def scale(self, s):
        self.V = self.V * np.asarray(s, np.float64); return self

    def move(self, d):
        self.V = self.V + np.asarray(d, np.float64); return self

    def rot(self, axis, ang, center=(0, 0, 0)):
        c, s = math.cos(ang), math.sin(ang)
        R = {"x": [[1, 0, 0], [0, c, -s], [0, s, c]],
             "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
             "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]
        ctr = np.asarray(center, np.float64)
        self.V = (self.V - ctr) @ np.asarray(R).T + ctr; return self


def merge(meshes):
    """Merge into one mesh (one outline id) keeping per-face colours."""
    V, F, C, off = [], [], [], 0
    for m in meshes:
        V.append(m.V); F.append(m.F + off); C.append(m.C); off += len(m.V)
    m0 = meshes[0]
    out = Mesh(np.vstack(V), np.vstack(F), np.vstack(C), m0.shade, m0.outline, m0.layer, m0.double)
    return out


def box(sx, sy, sz, color, **kw):
    x, y, z = sx / 2, sy / 2, sz / 2
    V = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    F = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (2, 3, 7), (2, 7, 6), (1, 2, 6), (1, 6, 5), (0, 4, 7), (0, 7, 3)]
    return Mesh(V, F, color, **kw)


def cylinder(r0, r1, h, color, n=16, caps=True, **kw):
    """Along +y from 0..h; r0 bottom radius, r1 top radius (cone if r1=0)."""
    V, F = [], []
    for i in range(n):
        a = 2 * math.pi * i / n
        V.append((r0 * math.cos(a), 0, r0 * math.sin(a)))
        V.append((r1 * math.cos(a), h, r1 * math.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        F += [(2 * i, 2 * i + 1, 2 * j + 1), (2 * i, 2 * j + 1, 2 * j)]
    if caps:
        b = len(V); V.append((0, 0, 0)); t = len(V); V.append((0, h, 0))
        for i in range(n):
            j = (i + 1) % n
            F.append((b, 2 * i, 2 * j))
            if r1 > 0:
                F.append((t, 2 * j + 1, 2 * i + 1))
    m = Mesh(V, F, color, **kw)
    _fix_winding(m, center=(0, h / 2, 0))
    return m


def sphere(r, color, nu=14, nv=9, **kw):
    V, F = [], []
    for j in range(nv + 1):
        th = math.pi * j / nv
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            V.append((r * math.sin(th) * math.cos(ph), r * math.cos(th), r * math.sin(th) * math.sin(ph)))
    for j in range(nv):
        for i in range(nu):
            a, b = j * nu + i, j * nu + (i + 1) % nu
            c, d = a + nu, b + nu
            if j > 0:
                F.append((a, b, d))
            if j < nv - 1:
                F.append((a, d, c))
    m = Mesh(V, F, color, **kw)
    _fix_winding(m)
    return m


def _fix_winding(m, center=(0, 0, 0)):
    """Make all faces point away from `center` (works for convex-ish solids)."""
    P = m.V[m.F]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    out = P.mean(1) - np.asarray(center)
    flip = (n * out).sum(1) < 0
    m.F[flip] = m.F[flip][:, ::-1]


def triangulate(poly):
    """Ear clipping for a simple 2D polygon (list of (x,y)). Returns index triples."""
    pts = [tuple(p) for p in poly]
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    idx = list(range(n)) if area > 0 else list(range(n))[::-1]
    tris, guard = [], 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        found = False
        for k in range(len(idx)):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            a, b, c = pts[i0], pts[i1], pts[i2]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-12:
                continue
            ok = True
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                if _in_tri(pts[j], a, b, c):
                    ok = False; break
            if ok:
                tris.append((i0, i1, i2)); idx.pop(k); found = True; break
        if not found:
            break
    if len(idx) == 3:
        tris.append(tuple(idx))
    return tris


def _in_tri(p, a, b, c):
    def s(p1, p2, p3):
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])
    d1, d2, d3 = s(p, a, b), s(p, b, c), s(p, c, a)
    return not (((d1 < 0) or (d2 < 0) or (d3 < 0)) and ((d1 > 0) or (d2 > 0) or (d3 > 0)))


def extrude(poly, h, color, side_color=None, **kw):
    """Extrude 2D polygon in the XZ plane (x, z) up along +y by h."""
    poly = [(float(x), float(z)) for x, z in poly]
    n = len(poly)
    tris = triangulate(poly)
    V = [(x, 0, z) for x, z in poly] + [(x, h, z) for x, z in poly]
    F, C = [], []
    sc = side_color if side_color is not None else color
    for a, b, c in tris:
        F.append((n + a, n + c, n + b)); C.append(color)  # top (normal +y)
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j), (i, n + j, n + i)]; C += [sc, sc]
    m = Mesh(V, F, np.array(C, np.float64), **kw)
    # orient: top faces up, sides outward
    P = m.V[m.F]
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    top = np.arange(len(F)) < len(tris)
    flip_top = top & (nrm[:, 1] < 0)
    m.F[flip_top] = m.F[flip_top][:, ::-1]
    cx, cz = np.mean([p[0] for p in poly]), np.mean([p[1] for p in poly])
    # sides: compare with edge outward normal of the polygon (orientation aware)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    for fi in range(len(tris), len(F)):
        e = (fi - len(tris)) // 2
        i, j = e, (e + 1) % n
        ex, ez = poly[j][0] - poly[i][0], poly[j][1] - poly[i][1]
        out = np.array([ez, 0, -ex]) if area > 0 else np.array([-ez, 0, ex])
        if np.dot(nrm[fi], out) < 0 and not flip_top[fi]:
            m.F[fi] = m.F[fi][::-1]
    return m


def grid_plane(w, d, nx, nz, color, height_fn=None, color_fn=None, **kw):
    xs = np.linspace(-w / 2, w / 2, nx + 1); zs = np.linspace(-d / 2, d / 2, nz + 1)
    V = []
    for z in zs:
        for x in xs:
            V.append((x, height_fn(x, z) if height_fn else 0.0, z))
    F, C = [], []
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i; b = a + 1; c = a + nx + 1; d_ = c + 1
            F += [(a, c, b), (b, c, d_)]
            col = color_fn((xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2) if color_fn else color
            C += [col, col]
    m = Mesh(V, F, np.array(C, np.float64), **kw)
    P = m.V[m.F]
    nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    fl = nrm[:, 1] < 0
    m.F[fl] = m.F[fl][:, ::-1]
    return m


# ---------------------------------------------------------------- camera
class Camera:
    def __init__(self, eye, target, fov=40, up=(0, 1, 0)):
        self.eye = np.asarray(eye, np.float64); self.target = np.asarray(target, np.float64)
        self.fov = fov; self.up = np.asarray(up, np.float64)

    def basis(self):
        f = self.target - self.eye; f /= np.linalg.norm(f)
        r = np.cross(f, self.up); r /= np.linalg.norm(r)
        u = np.cross(r, f)
        return r, u, f

    def project(self, P, W, H):
        r, u, f = self.basis()
        d = np.asarray(P, np.float64) - self.eye
        x, y, z = d @ r, d @ u, d @ f
        fl = (H / 2) / math.tan(math.radians(self.fov) / 2)
        zz = np.maximum(z, 1e-6)
        return np.stack([W / 2 + fl * x / zz, H / 2 - fl * y / zz], -1), z


def lerp(a, b, t):
    return np.asarray(a, np.float64) + (np.asarray(b, np.float64) - np.asarray(a, np.float64)) * t


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- renderer
class Look:
    def __init__(self, sky_top=(70, 130, 190), sky_bot=(238, 200, 150), ground_near=(176, 132, 72),
                 ground_far=(214, 178, 118), fog=(232, 196, 150), fog_start=25, fog_end=140,
                 light=(-0.5, 0.8, 0.35), key=(1.0, 0.95, 0.85), fill=(0.55, 0.62, 0.8), ink=(38, 26, 20),
                 sun=None, ink_px=2):
        self.__dict__.update(locals()); del self.__dict__["self"]


def background(cam, look, W, H):
    # horizon: project a point far ahead on the horizontal plane at eye height
    r, u, f = cam.basis()
    fh = np.array([f[0], 0, f[2]]); fh /= np.linalg.norm(fh) + 1e-9
    (pt,), _ = cam.project([cam.eye + fh * 1e5], W, H)
    hy = float(pt[1])
    y = np.arange(H, dtype=np.float64)[:, None]
    img = np.zeros((H, W, 3))
    ts = np.clip(y / max(hy, 1), 0, 1)
    sky = np.array(look.sky_top) * (1 - ts) + np.array(look.sky_bot) * ts
    tg = np.clip((y - hy) / max(H - hy, 1), 0, 1) ** 0.6
    gnd = np.array(look.ground_far) * (1 - tg) + np.array(look.ground_near) * tg
    img[:] = np.where(y < hy, sky, gnd)[:, None, :].repeat(1, 1)
    img = np.broadcast_to(np.where((y < hy)[..., None], sky[:, None, :], gnd[:, None, :]), (H, W, 3)).copy()
    if look.sun is not None:
        (sp,), sz = cam.project([cam.eye + np.asarray(look.sun, np.float64) * 1e4], W, H)
        if sz[0] > 0:
            yy, xx = np.mgrid[0:H, 0:W]
            d = np.hypot(xx - sp[0], yy - sp[1]) / (W * 0.08)
            glow = np.exp(-d * d * 0.6)[..., None]
            img = img * (1 - glow * 0.85) + np.array([255, 236, 190]) * glow * 0.85
            disc = (d < 0.38)[..., None]
            img = np.where(disc & (yy < hy)[..., None], np.array([255, 246, 220]), img)
    return img, hy


LAYER_BIAS = 0.004   # higher layers win when (nearly) coplanar: decals, doors, map areas


def _load_raster():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zraster.c")
    lib = os.path.join(tempfile.gettempdir(), f"zraster_{int(os.path.getmtime(src))}_{os.getuid()}.so")
    try:
        if not os.path.exists(lib):
            tmp = f"{lib}.{os.getpid()}"
            subprocess.run(["gcc", "-O3", "-ffast-math", "-shared", "-fPIC", src, "-o", tmp, "-lm"], check=True)
            os.replace(tmp, lib)
        return ctypes.CDLL(lib).raster
    except (OSError, subprocess.CalledProcessError):
        return None


_RASTER = _load_raster()


def _zraster(tris, bgarr, RW, RH):
    """tris: list of (pts (n,3,2), z (n,3), col (n,3), id, layer) per mesh -> (img, ids)."""
    img = np.ascontiguousarray(bgarr.astype(np.uint8)); ids = np.zeros((RH, RW), np.int32); zb = np.zeros((RH, RW), np.float32)
    if tris:
        pts = np.ascontiguousarray(np.concatenate([a[0] for a in tris]), np.float64)
        iz = np.ascontiguousarray(np.concatenate([(1 + LAYER_BIAS * a[4]) / a[1] for a in tris]), np.float64)
        col = np.ascontiguousarray(np.concatenate([a[2] for a in tris]).astype(np.uint8))
        mid = np.concatenate([np.full(len(a[0]), a[3], np.int32) for a in tris])
        pv = lambda a: a.ctypes.data_as(ctypes.c_void_p)
        _RASTER(len(pts), pv(pts), pv(iz), pv(col), pv(mid), RW, RH, pv(img), pv(ids), pv(zb))
    return img, ids


def render(meshes, cam, look, W, H, ss=1.5, bg=None):
    """Returns PIL RGB image of size (W,H). Renders at W*ss then downsamples."""
    RW, RH = int(W * ss), int(H * ss)
    if bg is None:
        bgarr, _ = background(cam, look, RW, RH)
    else:
        bgarr = bg
    img = Image.fromarray(bgarr.astype(np.uint8))
    idimg = Image.new("I", (RW, RH), 0)
    dr, di = ImageDraw.Draw(img), ImageDraw.Draw(idimg)
    L = np.asarray(look.light, np.float64); L /= np.linalg.norm(L)
    key, fill = np.asarray(look.key), np.asarray(look.fill)
    fog = np.asarray(look.fog, np.float64)
    allf, tris = [], []  # (layer, depth, pts, color, id)
    for mid, m in enumerate(meshes, start=1):
        if len(m.F) == 0:
            continue
        P = m.V[m.F]  # (n,3,3)
        nrm = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        nl = np.linalg.norm(nrm, axis=1) + 1e-12
        nrm /= nl[:, None]
        ctr = P.mean(1)
        view = cam.eye - ctr
        facing = (nrm * view).sum(1) > 0
        if m.double:
            nrm = np.where(facing[:, None], nrm, -nrm); facing[:] = True
        scr, z = cam.project(P.reshape(-1, 3), RW, RH)
        scr = scr.reshape(-1, 3, 2); z = z.reshape(-1, 3)
        ok = facing & (z.min(1) > 0.05)
        if not ok.any():
            continue
        C = m.C[ok]
        if m.shade == "toon":
            d = (nrm[ok] @ L)
            band = np.where(d > 0.55, 1.0, np.where(d > 0.1, 0.8, 0.6))
            dn = np.clip(-(nrm[ok] @ L), 0, 1)
            light = band[:, None] * key[None] + (0.12 + 0.18 * dn)[:, None] * fill[None]
            col = C * np.clip(light, 0, 1.25)
        else:
            col = C.copy()
        depth = z[ok].mean(1)
        fz = np.clip((depth - look.fog_start) / (look.fog_end - look.fog_start), 0, 1)[:, None] * 0.85
        col = col * (1 - fz) + fog[None] * fz
        col = np.clip(col, 0, 255).astype(np.int64)
        pts = scr[ok]
        if _RASTER is not None:
            tris.append((pts, z[ok], col, mid if m.outline else 0, m.layer))
            continue
        for k in range(len(pts)):
            allf.append((m.layer, -depth[k], pts[k], col[k], mid if m.outline else 0))
    allf.sort(key=lambda a: (a[0], a[1]))
    for layer, nd, pts, col, mid in allf:
        poly = [(float(p[0]), float(p[1])) for p in pts]
        c = (int(col[0]), int(col[1]), int(col[2]))
        dr.polygon(poly, fill=c, outline=c)
        di.polygon(poly, fill=mid)
    if _RASTER is not None:
        img, ida = _zraster(tris, bgarr, RW, RH)
    else:
        ida = np.asarray(idimg)
    out = np.asarray(img).astype(np.float64)
    e = np.zeros(ida.shape, bool)
    e[:, 1:] |= (ida[:, 1:] != ida[:, :-1]) & ((ida[:, 1:] > 0) | (ida[:, :-1] > 0))
    e[1:, :] |= (ida[1:, :] != ida[:-1, :]) & ((ida[1:, :] > 0) | (ida[:-1, :] > 0))
    eim = Image.fromarray((e * 255).astype(np.uint8))
    if look.ink_px > 1:
        eim = eim.filter(ImageFilter.MaxFilter(3 if look.ink_px < 4 else 5))
    ea = (np.asarray(eim).astype(np.float64) / 255)[..., None] * 0.9
    out = out * (1 - ea) + np.asarray(look.ink, np.float64) * ea
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    if ss != 1:
        res = res.resize((W, H), Image.LANCZOS)
    return res


_VIG = {}


def grade(img, t, seed=0, grain=6.0, vignette=0.35, warm=1.0, glow=None):
    """Film grain, vignette and soft bloom ("volumetric" feel)."""
    a = np.asarray(img).astype(np.float64)
    H, W = a.shape[:2]
    bl = np.asarray(img.resize((W // 8, H // 8), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR)).astype(np.float64)
    a = a + np.clip(bl - 150, 0, None) * 0.35
    key = (W, H, vignette)
    if key not in _VIG:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2))
        _VIG[key] = ((1 - vignette * np.clip(r - 0.55, 0, 1) ** 1.5)[..., None], yy, xx)
    vg, yy, xx = _VIG[key]
    a *= vg
    if glow is not None:
        gx, gy, gr, gc, ga = glow
        d = np.hypot(xx - gx, yy - gy) / gr
        a += (np.exp(-d * d) * ga)[..., None] * np.asarray(gc, np.float64)[None, None]
    rng = np.random.default_rng(int(t * 1000) + seed)
    a += rng.normal(0, grain, (H, W, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
