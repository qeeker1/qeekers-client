"""Kopf-Cosmetics (Textur-Modelle). Kopf: x -4..4, y 0..8, z -4..4 (vorne z+)."""
import math
import numpy as np
from qtex import Tex, Model, shades, rgb, mix, erode, dilate, face_flat
from wingart import capsule_mask, lerp

WHITE = (255, 255, 255, 255)


def osc(axis, amp, speed, phase=0, **kw):
    """kw: shape ("flap" | "noise"), move (stärker beim Laufen), moveSpeed (schneller beim Laufen)."""
    d = {"axis": axis, "amp": amp, "speed": speed, "phase": phase}
    d.update(kw)
    return d


def lighten(sh, k):
    return [mix(c, WHITE, k) for c in sh]


def flat(sh, **kw):
    return face_flat(sh, **kw)


def painter(fn, sh=None, other=None):
    """Seiten-Dict: Vorderseite eigener Maler, Rest flach."""
    o = other or flat(sh)
    return {s: (fn if s == "f" else o) for s in "fblrtd"}


def gem(t, cx, cy, r, sh, glow=True):
    m = t.poly([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)])
    t.bevel(m, sh, outline=True, glow=glow)
    if r >= 1.8:
        t.put(t.rect(int(cx - r * 0.45), int(cy - r * 0.45), 1, 1) & m, WHITE, glow=glow)
    return m


def circle_face(sh, r_frac=1.0, ring=None, noise=0.1, inner=None):
    """Runde Oberseite (Krempe): außerhalb des Kreises transparent."""
    def paint(w, h, side):
        t = Tex(w, h)
        m = t.ellipse(w / 2, h / 2, w / 2 * r_frac, h / 2 * r_frac)
        t.bevel(m, sh, outline=True, noise=noise, light=(-1, -1) if side == "t" else (1, 1))
        if inner is not None:
            t.put(t.ellipse(w / 2, h / 2, inner[0], inner[1]), (0, 0, 0, 0))
        return t
    return paint


# =====================================================================
def royal_crown(m, gold, gemA, gemB, glow=True):
    root = m.group((0, 7.8, 0))
    r, h = 4.7, 5.5
    pw, ph = int(r * 2 * m.density), int(h * m.density)
    t = Tex(pw, ph)
    band_h = 5
    band = t.rect(0, ph - band_h, pw, band_h)
    spk = t.mask(); balls = t.mask()
    n = 3
    for i in range(n + 1):
        cx = i * pw / n
        tall = 3.5 if i % 3 else 0
        spk |= t.poly([(cx - 3.2, ph - band_h + 1), (cx, 3.5 + tall), (cx + 3.2, ph - band_h + 1)])
        balls |= t.ellipse(cx, 2.6 + tall, 1.8, 1.8)
    for i in range(n):
        cx = (i + 0.5) * pw / n
        spk |= t.poly([(cx - 2.2, ph - band_h + 1), (cx, ph - band_h - 4), (cx + 2.2, ph - band_h + 1)])
    t.bevel(spk, gold, outline=True, grad=2)
    t.bevel(balls, lighten(gold, 0.15), outline=True)
    t.bevel(band, gold, outline=True, grad=0)
    t.put(t.rect(0, ph - band_h, pw, 1), gold[-1])
    t.put(t.rect(0, ph - 1, pw, 1), gold[1])
    for i in range(n):
        cx = (i + 0.5) * pw / n
        if i == 1: gem(t, cx - 0.5, ph - 2.6, 2.2, gemA, glow)
        else: t.put(t.rect(int(cx) - 1, ph - 3, 2, 2), gemB[4], glow=glow)
    for k in range(4):
        g = m.group((0, 0, 0), parent=root, rot=[0, 90 * k, 0])
        g2 = m.group((0, 0, r - 0.3), parent=g, rot=[-6, 0, 0])
        m.sprite(g2, t, (-r, h, 0), 1 / m.density, 0.7)
    # Samtkissen innen
    m.cube(root, (-r + 0.6, 0.2, -r + 0.6), (2 * r - 1.2, 2.2, 2 * r - 1.2), flat(shades("#9c1530")), sides="t")
    return root


def witch_hat(m, cloth, band, buckle):
    root = m.group((0, 7.6, 0), rot=[-6, 0, 0])
    m.cube(root, (-7, 0, -7), (14, 0.8, 14), {"t": circle_face(cloth), "d": circle_face(cloth), "f": None, "b": None, "l": None, "r": None}, alpha=True)
    sizes = [(8.6, 3.2), (6.6, 3.0), (4.6, 3.0), (2.8, 3.0), (1.4, 2.6)]
    parent = root; y = 0.8
    for i, (w, h) in enumerate(sizes):
        g = m.group((0, y if i == 0 else sizes[i - 1][1], 0), parent=parent,
                    rot=[0 if i < 2 else -14 - i * 4, 0, 0], osc=[osc("z", 3 + i, 0.6, -i * 0.6, shape="noise", move=1.5)] if i >= 2 else None)
        def front(pw, ph, s, i=i):
            t = Tex(pw, ph)
            t.bevel(np.ones((ph, pw), bool), cloth, outline=False, noise=0.15, seed=i, grad=1)
            if i == 0:
                t.put(t.rect(0, ph - 3, pw, 3), band[3]); t.put(t.rect(0, ph - 3, pw, 1), band[5])
                bx = pw // 2
                bm = t.rect(bx - 2, ph - 4, 5, 5) & ~t.rect(bx - 1, ph - 3, 3, 3)
                t.bevel(bm, buckle, outline=True)
            return t
        def side(pw, ph, s, i=i):
            t = Tex(pw, ph)
            t.bevel(np.ones((ph, pw), bool), cloth, base=2 if s != "t" else 4, outline=False, noise=0.15, seed=i + 9, grad=1)
            if i == 0 and s in "blr":
                t.put(t.rect(0, ph - 3, pw, 3), band[3]); t.put(t.rect(0, ph - 3, pw, 1), band[5])
            return t
        m.cube(g, (-w / 2, 0, -w / 2), (w, h, w), {"f": front, "b": side, "l": side, "r": side, "t": side, "d": None})
        parent = g
    return root


def top_hat(m, cloth, band, accent=None):
    root = m.group((0, 7.7, 0), rot=[-4, 0, 0])
    m.cube(root, (-6, 0, -6), (12, 0.8, 12), {"t": circle_face(cloth, noise=0.05), "d": circle_face(cloth, noise=0.05),
                                              "f": None, "b": None, "l": None, "r": None}, alpha=True)
    def side(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(np.ones((ph, pw), bool), cloth, outline=False, noise=0.08, seed=3, grad=2, base=3 if s in "fb" else 2)
        t.bevel(t.rect(0, ph - 5, pw, 3), band, outline=False)
        t.put(t.rect(0, ph - 5, pw, 1), band[-1])
        if accent is not None and s == "f":
            from hats import gem as _g
        return t
    def top(pw, ph, s):
        t = Tex(pw, ph); t.bevel(np.ones((ph, pw), bool), cloth, base=4, outline=True, noise=0.05); return t
    m.cube(root, (-3.9, 0.8, -3.9), (7.8, 7.5, 7.8), {"f": side, "b": side, "l": side, "r": side, "t": top, "d": None})
    if accent is not None:
        g = m.group((0, 0, 0), parent=root)
        t = Tex(8, 8)
        gem(t, 4, 4, 3.5, accent, True)
        m.sprite(g, t, (-2, 3.6, 3.95), 0.5, 0.4)
    return root


def _hex(c):
    return "#%02x%02x%02x" % tuple(c[:3])


def ears(m, fur, inner, tip=None, h=5.5, w=4.2, fox=False):
    """Große Tierohren: weiche Form, Fell-Rand mit Büscheln, Innenohr mit Verlauf und Flaum."""
    root = m.group((0, 7.6, 0))
    D = 4                                   # feinere Textur als das Modell
    W = w * (1.25 if not fox else 1.2)
    H = h * (1.12 if not fox else 1.38)
    pw, ph = int(W * D), int(H * D)
    t = Tex(pw, ph)
    yy, xx = np.mgrid[0:ph, 0:pw].astype(float)
    v = yy / (ph - 1)                       # 0 oben .. 1 unten
    cx = pw * (0.56 if not fox else 0.52)   # Spitze leicht nach außen
    # Halbbreite wächst nach unten mit Bauch (konvexe Seiten)
    half = (pw / 2) * (v ** (0.62 if not fox else 0.78)) * (1 + 0.10 * np.sin(v * np.pi))
    centre = cx + (pw / 2 - cx) * v
    outer = (np.abs(xx + 0.5 - centre) <= half + 0.3) & (yy >= 1)
    # Fell-Büschel am Rand
    rs = np.random.RandomState(7)
    tuft = dilate(outer) & ~outer & (rs.rand(ph, pw) < 0.35) & (v > 0.25) & (v < 0.92)
    outer = outer | tuft
    t.bevel(outer, fur, outline=True, grad=2, noise=0.12, seed=3)
    # Fell-Strähnen (hellere Striche) außen
    strand = outer & erode(outer) & (((xx + yy * 0.5).astype(int) % 5) == 0) & (rs.rand(ph, pw) < 0.55)
    t.put(strand, fur[5])
    # Innenohr: kleinere, nach unten versetzte Kopie
    ih = half * 0.58
    inn = (np.abs(xx + 0.5 - centre) <= ih) & (v > (0.2 if not fox else 0.3)) & (v < 0.97)
    inn &= erode(erode(outer))
    t.bevel(inn, inner, outline="soft", grad=2, light=(1, -1))
    deep = (np.abs(xx + 0.5 - centre) <= ih * 0.45) & (v > 0.45) & inn
    t.put(deep, inner[2])
    # Flaum unten im Innenohr
    fluff = inn & (v > 0.72) & (rs.rand(ph, pw) < 0.45)
    t.put(fluff, (inner[6] if fox else mix(inner[6], (255, 255, 255, 255), 0.5)))
    if tip is not None:
        tm = outer & (v < 0.36 - 0.05 * np.sin(xx * 1.3))
        t.bevel(tm, tip, outline=False, noise=0.15, seed=5)
        t.put(tm & ~erode(outer), tip[0])
    for side in (1, -1):
        tt = t if side == 1 else Tex(pw, ph)
        if side == -1: tt.c = t.c[:, ::-1].copy(); tt.e = t.e[:, ::-1].copy()
        g = m.group((side * 2.5, 0, 0.3), parent=root, rot=[-10, 0, -side * 10],
                    osc=[osc("z", side * 6, 1.1, 0 if side == 1 else 2.3, shape="noise"),
                         osc("x", 5, 0.7, 1 + side, shape="noise", move=1.5)],
                    moveRot=[16, 0, side * 5])
        m.sprite(g, tt, (-W / 2, H, 0), 1 / D, 0.8)
    return root


def propeller_cap(m, a, b, c, bill):
    root = m.group((0, 5.0, 0))
    def quad(pw, ph, s):
        t = Tex(pw, ph)
        cols = [a, b, c, b]
        for i in range(4):
            x0 = i * pw // 4
            t.bevel(t.rect(x0, 0, pw // 4 + 1, ph), cols[i], outline=False, noise=0.1, seed=i, grad=1)
        t.put(t.rect(0, ph - 1, pw, 1), a[1])
        return t
    def top(pw, ph, s):
        t = Tex(pw, ph)
        yy, xx = np.mgrid[0:ph, 0:pw]
        cols = [a, b, c, b]
        q = ((xx >= pw / 2).astype(int) + 2 * (yy >= ph / 2).astype(int))
        for i in range(4):
            t.bevel((q == i), cols[i], outline=False, noise=0.1, seed=i)
        return t
    m.cube(root, (-4.25, 0, -4.25), (8.5, 3.6, 8.5), {"f": quad, "b": quad, "l": quad, "r": quad, "t": top, "d": None})
    m.cube(root, (-4.2, 0, 3.6), (8.4, 0.7, 4.6), flat(bill, noise=0.1), sides="fblrtd")
    stem = m.group((0, 3.6, 0), parent=root)
    m.cube(stem, (-0.5, 0, -0.5), (1, 2.0, 1), flat(shades("#d9d9e0")))
    m.cube(stem, (-0.9, 2.0, -0.9), (1.8, 0.9, 1.8), flat(c))
    prop = m.group((0, 2.5, 0), parent=stem, spin=900)
    for k in range(2):
        g = m.group((0, 0, 0), parent=prop, rot=[0, 90 * k, 0])
        for sgn, col in ((1, a), (-1, b)):
            m.cube(g, (0.6 if sgn > 0 else -6.6, 0.15, -0.9), (6, 0.35, 1.8), flat(col, noise=0.05), rot=[sgn * 12, 0, 0])
    return root


def halo(m, ring, y=11.5, r=4.4, spin=40):
    root = m.group((0, y, 0), bob={"amp": 0.45, "speed": 0.8}, pulse=1.3,
                   osc=[osc("x", 7, 0.35, 0, shape="noise"), osc("z", 6, 0.3, 1.9, shape="noise")], moveRot=[-10, 0, 0])
    rot_g = m.group((0, 0, 0), parent=root, spin=spin * 0.7)
    flat_g = m.group((0, 0, 0), parent=rot_g, rot=[90, 0, 0])
    D = 5
    n = int(r * 2 * D) + 2
    t = Tex(n, n)
    o = t.ellipse(n / 2, n / 2, n / 2 - 0.3, n / 2 - 0.3)
    i = t.ellipse(n / 2, n / 2, n / 2 - 1.15 * D, n / 2 - 1.15 * D)
    ringm = o & ~i
    yy, xx = np.mgrid[0:n, 0:n]
    ang = np.arctan2(yy - n / 2, xx - n / 2)
    rad = np.hypot(yy - n / 2 + 0.5, xx - n / 2 + 0.5)
    rmid = (n / 2 - 0.3 + n / 2 - 1.15 * D) / 2
    k = len(ring)
    # runder Querschnitt: Mitte hell, Ränder dunkler, Licht von oben links
    idx = np.clip(np.round(k // 2 + 1.6 - np.abs(rad - rmid) * 0.9 - 0.8 * np.sin(ang + 0.8)), 1, k - 1).astype(int)
    pal = np.array(ring, np.uint8)
    t.c[ringm] = pal[idx[ringm]]
    t.put(ringm & ~erode(ringm), ring[len(ring) // 2])
    hl = ringm & (np.abs(rad - rmid) < 0.8) & (np.cos(ang + 2.3) > 0.55)
    t.put(hl, ring[-1], glow=True)
    t.put(ringm & (np.abs(rad - rmid) < 0.6) & (np.cos(ang * 5) > 0.985), WHITE, glow=True)
    t.e[ringm & (idx >= k - 2)] = True
    m.sprite(flat_g, t, (-n / 2 / D, n / 2 / D, 0), 1 / D, 0.9)
    return root


def viking(m, metal, horn, trim):
    root = m.group((0, 0, 0))
    def dome(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(np.ones((ph, pw), bool), metal, outline=False, noise=0.12, seed=4, grad=2)
        t.bevel(t.rect(0, ph - 3, pw, 3), trim, outline=False)
        for x in range(2, pw, 4):
            t.put(t.rect(x, ph - 2, 1, 1), trim[-1])
        if s in "fblr":
            t.bevel(t.rect(pw // 2 - 1, 0, 3, ph - 3), trim, outline=False)
        return t
    def top(pw, ph, s):
        t = Tex(pw, ph); t.bevel(np.ones((ph, pw), bool), metal, base=4, outline=False, noise=0.1)
        t.bevel(t.rect(pw // 2 - 1, 0, 3, ph) | t.rect(0, ph // 2 - 1, pw, 3), trim, outline=False)
        return t
    m.cube(root, (-4.6, 5.2, -4.6), (9.2, 3.3, 9.2), {"f": dome, "b": dome, "l": dome, "r": dome, "t": top, "d": None})
    m.cube(root, (-3.6, 8.5, -3.6), (7.2, 1.2, 7.2), {"t": top, "f": dome, "b": dome, "l": dome, "r": dome, "d": None})
    m.cube(root, (-0.7, 2.6, 4.4), (1.4, 3.0, 0.6), flat(trim))
    for side in (1, -1):
        h0 = m.group((side * 4.4, 6.8, 0), parent=root, rot=[0, 0, side * 8])
        segs = [(1.9, 2.6), (1.6, 2.4), (1.3, 2.2), (1.0, 2.0), (0.7, 1.8)]
        par = h0; prev = 0
        for i, (w, ln) in enumerate(segs):
            g = m.group((side * prev, 0, 0), parent=par, rot=[0, 0, side * (8 if i == 0 else 22)])
            col = horn if i < 3 else lighten(horn, 0.25)
            m.cube(g, ((0 if side > 0 else -ln), -w / 2, -w / 2), (ln, w, w), flat(col, noise=0.12, seed=i))
            par = g; prev = ln
    return root


def santa(m, red, fur):
    root = m.group((0, 7.4, 0))
    m.cube(root, (-4.8, 0, -4.8), (9.6, 2.2, 9.6), flat(fur, noise=0.35, seed=1))
    sizes = [(8.4, 2.6), (6.6, 2.6), (4.8, 2.6), (3.2, 2.4), (2.0, 2.2)]
    par = root; prev_h = 2.2
    for i, (w, h) in enumerate(sizes):
        g = m.group((0, prev_h, 0), parent=par, rot=[-4 if i < 2 else -22, 0, 0 if i < 2 else 10],
                    osc=[osc("z", 3 + i * 1.5, 0.7, -i * 0.5, shape="noise", move=1.5)] if i >= 1 else None)
        m.cube(g, (-w / 2, 0, -w / 2), (w, h, w), flat(red, noise=0.15, seed=i + 3))
        par = g; prev_h = h
    pom = m.group((0, prev_h, 0), parent=par)
    m.cube(pom, (-1.6, -0.4, -1.6), (3.2, 3.2, 3.2), flat(fur, noise=0.4, seed=9))
    return root


def horns(m, horn, tipc, glow=True):
    """Geschwungene Hörner aus vielen Gliedern: dunkel an der Basis, leuchtend an der Spitze, nach hinten-oben gebogen."""
    root = m.group((0, 7.7, 0), pulse=1.6)
    n = 8
    for side in (1, -1):
        base = m.group((side * 2.3, 0, 0.9), parent=root, rot=[-6, 0, -side * 30])
        m.cube(base, (-1.45, -0.35, -1.45), (2.9, 0.6, 2.9), face_flat(shades(_hex(horn[1])), noise=0.1, seed=2))
        par, prev = base, 0.2
        for i in range(n):
            k = i / (n - 1)
            wd = 2.4 * (1 - k) + 0.5 * k
            ln = 1.25 - 0.06 * i
            col = mix(horn[2], tipc[4], k ** 1.5)
            sh = shades(_hex(col))
            rx = [-2, -4, -7, -10, -12, -12, -8, 0][i]
            rz = side * [1, 2, 3, 5, 6, 6, 5, 3][i]
            g = m.group((0, prev, 0), parent=par, rot=[rx, 0, rz])
            m.cube(g, (-wd / 2, 0, -wd / 2), (wd, ln + 0.12, wd),
                   face_flat(sh, noise=0.08, seed=i, glow=glow and i >= n - 2, grad=1))
            if 0 < i < n - 2 and i % 2 == 1:   # Rillen
                rw = wd + 0.18
                m.cube(g, (-rw / 2, 0.05, -rw / 2), (rw, 0.28, rw), face_flat(shades(_hex(mix(col, (0, 0, 0, 255), 0.35))), noise=0, border=False))
            par, prev = g, ln
    return root


def headphones(m, body, pad, light):
    root = m.group((0, 0, 0), pulse=2.0)
    m.cube(root, (-4.6, 8.4, -1.0), (9.2, 1.1, 2.0), flat(body))
    for side in (1, -1):
        m.cube(root, ((4.3 if side > 0 else -5.4), 4.0, -1.0), (1.1, 4.6, 2.0), flat(body))
        def cup(pw, ph, s):
            t = Tex(pw, ph)
            t.bevel(np.ones((ph, pw), bool), body, outline=True, noise=0.05)
            ring = t.ellipse(pw / 2, ph / 2, pw / 2 - 1.5, ph / 2 - 1.5) & ~t.ellipse(pw / 2, ph / 2, pw / 2 - 3, ph / 2 - 3)
            t.put(ring, light[4], glow=True)
            t.put(t.ellipse(pw / 2, ph / 2, 1.5, 1.5), light[5], glow=True)
            return t
        sd = "l" if side > 0 else "r"
        m.cube(root, ((4.1 if side > 0 else -6.2), 0.8, -2.6), (2.1, 4.4, 5.2),
               {s: (cup if s == sd else flat(body)) for s in "fblrtd"})
    return root


# ---------- Himmel: Wolke und Planet über dem Kopf ----------
def _puff(sh, seed):
    """Weiche Wolkenfläche: oben hell, unten im Schatten, leicht gefleckt."""
    def paint(pw, ph, s):
        t = Tex(pw, ph)
        rng = np.random.RandomState(seed * 7 + sum(map(ord, s)))
        for y in range(ph):
            for x in range(pw):
                k = {"t": 1.0, "d": 4.4}.get(s, 1.4 + 2.8 * y / max(1, ph - 1)) + rng.uniform(-0.45, 0.45)
                k = int(np.clip(round(k), 0, len(sh) - 1))
                t.c[y, x] = sh[len(sh) - 1 - k]
        return t
    return paint


def cloud(m, sh, kind=None, y=12.8):
    root = m.group((0, y, 0), bob={"amp": 0.55, "speed": 0.9}, moveRot=[-8, 0, 0],
                   osc=[osc("y", 9, 0.25, 0, shape="noise"), osc("z", 3, 0.4, 1.3, shape="noise")])
    # Ballen verschieden groß, jeder atmet für sich – dadurch wabert die Wolke
    for i, (x, dy, z, w, h, d) in enumerate([(0, 0, 0, 7, 3.5, 5), (-4, -0.4, 0.4, 4.5, 2.5, 4), (4, -0.5, -0.3, 4.5, 2.5, 4),
                                             (-1.2, 1.9, 0.2, 4.5, 2.5, 4), (2, 1.5, -0.6, 3, 2, 3), (0.6, -0.4, 2.6, 5, 2.5, 2.5)]):
        g = m.group((x, dy, z), parent=root, bob={"amp": 0.16, "speed": 1.0 + i * 0.13})
        m.cube(g, (-w / 2, -h / 2, -d / 2), (w, h, d), _puff(sh, i + 1))
    if kind == "rain":
        for i in range(8):
            a = m.group((-4.2 + (i % 4) * 2.8, -1.5, -1.2 if i < 4 else 1.4), parent=root,
                        fall={"dist": 5.0, "speed": 7.0, "phase": round((i * 0.37) % 1, 2)})
            m.cube(a, (-0.25, -0.75, -0.25), (0.5, 1.5, 0.5), _solid((120, 200, 255, 255)))
    if kind in ("bolt", "star"):
        import wear as WR
        tex = WR.obj_bolt((255, 210, 40, 255)) if kind == "bolt" else WR.obj_star((255, 226, 122, 255))
        for i, (x, z) in enumerate([(-3.4, -2.2), (3.2, -2.4), (0.4, 3.2)]):
            g = m.group((x, -2.2, z), parent=root, bob={"amp": 0.3, "speed": 1.6 + i * 0.3}, pulse=3.2 + i,
                        osc=[osc("z", 12, 1.3, i, shape="noise"), osc("y", 30, 0.6, i, shape="noise")])
            m.sprite(g, tex, (-tex.w * 0.19, 0.4, 0), 0.38, 0.4)


def _solid(col):
    def paint(pw, ph, s):
        t = Tex(pw, ph); t.c[:] = col; t.e[:] = True
        return t
    return paint


def planet(m, body, ring, y=13.0):
    root = m.group((0, y, 0), bob={"amp": 0.5, "speed": 0.8}, moveRot=[-8, 0, 0], osc=[osc("z", 5, 0.35, 0, shape="noise")])
    ball = m.group((0, 0, 0), parent=root, rot=[0, 0, 18], spin=22)
    n = len(body)
    def bands(pw, ph, s):
        t = Tex(pw, ph)
        for yy in range(ph):
            for xx in range(pw):
                k = [4, 3, 5, 2, 4, 3, 1, 4, 5, 3, 2, 4][int(yy + (1 if (xx * 3 + yy) % 7 == 0 else 0)) % 12]
                t.c[yy, xx] = body[min(n - 1, k)]
        return t
    r = 2.6                                    # drei gekreuzte Quader ergeben eine runde Kugel
    for a, b, c in ((r, r * .62, r * .62), (r * .62, r, r * .62), (r * .62, r * .62, r), (r * .86, r * .86, r * .62), (r * .86, r * .62, r * .86), (r * .62, r * .86, r * .86)):
        m.cube(ball, (-a, -b, -c), (2 * a, 2 * b, 2 * c), bands)
    tilt = m.group((0, 0, 0), parent=root, rot=[14, 0, 18])
    rg = m.group((0, 0, 0), parent=m.group((0, 0, 0), parent=tilt, spin=-30), rot=[90, 0, 0])
    N = 56
    t = Tex(N, N)
    yy, xx = np.mgrid[0:N, 0:N]
    rad = np.hypot(xx - N / 2 + .5, yy - N / 2 + .5) / (N / 2)
    for lo, hi, k in ((.62, .70, 2), (.70, .80, 5), (.84, .93, 4), (.93, 1.0, 1)):
        q = (rad >= lo) & (rad < hi); t.c[q] = ring[min(len(ring) - 1, k)]; t.e[q] = True
    px = 11.6 / N
    m.sprite(rg, t, (-5.8, 5.8, 0), px, 0, edges=False)
