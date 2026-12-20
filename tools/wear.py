"""Neue Kategorien: Mützen, Kristallhörner, Bandanas, Schuhe, Anzüge, Schilde, Overlays, Auren (Textur-Modelle).
Knochen: head (x -4..4, y 0..8, z -4..4), body (x -4..4, y 0..-12, z -2..2), armL/armR + legL/legR (x -2..2, y 0..-12, z -2..2)."""
import math
import numpy as np
from qtex import Tex, Model, shades, rgb, mix, erode, dilate, face_flat, nb
from wingart import capsule_mask, lerp

WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)


def osc(axis, amp, speed, phase=0):
    return {"axis": axis, "amp": amp, "speed": speed, "phase": phase}


def flat(sh, **kw):
    return face_flat(sh, **kw)


def C(h, a=255):
    return rgb(h) + (a,)


# =====================================================================
# Strick-Muster
# =====================================================================
MOTIF_DIAMOND = ["..X..", ".X.X.", "X...X", ".X.X.", "..X.."]
MOTIF_FLAKE = ["X.X.X", ".XXX.", "XX.XX", ".XXX.", "X.X.X"]
MOTIF_CHECK = ["XX..", "XX..", "..XX", "..XX"]
MOTIF_TREE = ["..X..", ".XXX.", "XXXXX", "..X.."]


def knit(pw, ph, base, bands, seed=0, y_offset=0):
    """Strickfläche: V-Maschen + Musterbänder. bands: Liste (y0, höhe, Farbe, Motiv|None, Motivfarbe)."""
    t = Tex(pw, ph)
    b = np.array(base, np.uint8)
    t.c[:] = b[3]
    yy, xx = np.mgrid[0:ph, 0:pw]
    t.c[((xx + yy) % 2 == 0)] = b[4]          # Maschen-Struktur
    t.c[((xx % 2 == 0) & (yy % 3 == 2))] = b[2]
    for (y0, h, col, motif, mcol) in bands:
        y0 -= y_offset
        if y0 + h <= 0 or y0 >= ph: continue
        rows = slice(max(0, y0), min(ph, y0 + h))
        band = np.zeros((ph, pw), bool); band[rows, :] = True
        c = np.array(col, np.uint8)
        t.c[band] = c[3]; t.c[band & ((xx + yy) % 2 == 0)] = c[4]
        if motif:
            mh, mw = len(motif), len(motif[0])
            oy = y0 + (h - mh) // 2
            for y in range(ph):
                for x in range(pw):
                    my, mx = y - oy, x % (mw + 1)
                    if 0 <= my < mh and mx < mw and motif[my][mx] == "X":
                        t.c[y, x] = mcol
    return t


def knit_faces(base, bands, height_px):
    """Seiten-Maler, bei dem die Bänder auf allen Seiten auf gleicher Höhe liegen."""
    def paint(pw, ph, s):
        if s in "td":
            t = Tex(pw, ph); t.c[:] = np.array(base, np.uint8)[3 if s == "t" else 2]
            yy, xx = np.mgrid[0:ph, 0:pw]; t.c[(xx + yy) % 2 == 0] = np.array(base, np.uint8)[4 if s == "t" else 3]
            return t
        return knit(pw, ph, base, bands)
    return paint


# =====================================================================
# Hüte
# =====================================================================
def beanie(m, base, bands, pom, flaps=False):
    root = m.group((0, 4.6, 0))
    sh = base
    m.cube(root, (-4.6, 1.6, -4.6), (9.2, 3.4, 9.2), knit_faces(sh, bands, 7))
    m.cube(root, (-4.9, 0.0, -4.9), (9.8, 1.9, 9.8), knit_faces(bands[0][2], [], 4))
    top = m.group((0, 5.0, 0), parent=root, osc=[osc("z", 4, 1.2), osc("x", 3, 0.9, 1)])
    m.cube(top, (-3.2, 0, -3.2), (6.4, 1.2, 6.4), knit_faces(sh, [], 2))
    m.cube(top, (-1.6, 1.0, -1.6), (3.2, 3.0, 3.2), flat(pom, noise=0.35, seed=4))
    if flaps:
        for sx in (1, -1):
            fg = m.group((sx * 4.7, 0.4, 0), parent=root, osc=[osc("z", sx * 4, 1.1, sx)])
            m.cube(fg, ((-0.3 if sx > 0 else -0.6), -4.2, -1.8), (0.9, 4.4, 3.6), knit_faces(bands[0][2], [], 8))
            tg = m.group((sx * 0.1, -4.2, 0), parent=fg, osc=[osc("z", sx * 12, 1.3, sx)])
            m.cube(tg, (-0.4, -3.0, -0.4), (0.8, 3.0, 0.8), flat(pom, noise=0.3))
            m.cube(tg, (-0.9, -4.6, -0.9), (1.8, 1.8, 1.8), flat(pom, noise=0.35))
    return root


def crystal_horns(m, sh):
    root = m.group((0, 7.2, 0), pulse=1.4)
    for sx in (1, -1):
        base = m.group((sx * 2.4, 0.4, 0.8), parent=root, rot=[-14, 0, -sx * 18])
        m.cube(base, (-1.3, -0.6, -1.3), (2.6, 1.4, 2.6), flat(shades("#2a2a30"), noise=0.2))
        par, prev = base, 0.6
        for i, (w, ln) in enumerate([(2.0, 2.2), (1.6, 2.0), (1.1, 1.8)]):
            g = m.group((0, prev, 0), parent=par, rot=[-6, 0, -sx * 6])
            m.cube(g, (-w / 2, 0, -w / 2), (w, ln, w), flat(sh, glow=i > 0, noise=0.1, seed=i))
            par, prev = g, ln
        tip = m.group((0, prev, 0), parent=par)
        m.cube(tip, (-0.35, 0, -0.35), (0.7, 1.1, 0.7), flat(shades("#ffffff", light=0.3), glow=True))
    return root


def snow_halo(m, col):
    root = m.group((0, 11.5, 0), bob={"amp": 0.4, "speed": 1.0}, pulse=1.6, spin=30)
    for k in range(4):
        g = m.group((0, 0, 0), parent=root, rot=[0, 90 * k, 0])
        def side(pw, ph, s):
            t = Tex(pw, ph); t.c[:] = col[3]; t.e[:] = True
            yy, xx = np.mgrid[0:ph, 0:pw]
            t.c[(xx % 3 == 0) & (yy == 1)] = col[6]
            t.c[0, :] = col[5]; t.c[-1, :] = col[1]
            return t
        m.cube(g, (-4.6, 0, 4.0), (9.2, 1.2, 0.9), side, sides="fbtd")
    return root


# =====================================================================
# Bandanas
# =====================================================================
def bandana(m, cloth, dots, neck=False):
    root = m.group((0, 5.3 if not neck else 0.6, 0) if not neck else (0, 0, 0), bone="head" if not neck else "body")
    y0 = 0
    def face(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(np.ones((ph, pw), bool), cloth, outline=False, noise=0.12, rim=False, inner_shadow=False, grad=1)
        yy, xx = np.mgrid[0:ph, 0:pw]
        pat = ((xx + 2 * yy) % 6 == 0) & (yy % 2 == 0)
        t.c[pat] = dots
        t.c[0, :] = cloth[5]; t.c[-1, :] = cloth[1]
        return t
    if not neck:
        m.cube(root, (-4.45, 0, -4.45), (8.9, 2.0, 8.9), face, sides="fblrt")
    else:
        m.cube(root, (-4.5, -1.6, -2.5), (9.0, 2.2, 5.0), face, sides="fblr")
        tri = Tex(14, 10)
        tm = tri.poly([(0, 0), (14, 0), (7, 10)])
        tri.bevel(tm, cloth, outline=True, noise=0.1)
        tri.c[tm & ((np.add.outer(np.arange(10), np.arange(14)) % 4) == 0)] = dots
        g = m.group((0, -1.4, 2.6), parent=root, rot=[8, 0, 0], osc=[osc("x", 4, 1.2)])
        m.sprite(g, tri, (-3.5, 0, 0), 0.5, 0.4)
        return root
    knot = m.group((0, 1.0, -4.6), parent=root)
    m.cube(knot, (-0.8, -0.8, -0.8), (1.6, 1.6, 1.0), flat(cloth))
    for sx in (1, -1):
        g = m.group((sx * 0.4, -0.3, -0.6), parent=knot, rot=[20, 0, sx * 22], osc=[osc("x", 10, 1.5, sx), osc("z", sx * 6, 1.1)])
        m.cube(g, (-0.6, -3.6, -0.25), (1.2, 3.6, 0.5), face, sides="fblrd")
    return root


# =====================================================================
# Schuhe
# =====================================================================
def shoes(m, upper, sole, accent, lace=None, style="sneaker", fur=None):
    for bone in ("legL", "legR"):
        g = m.group((0, 0, 0), bone=bone)
        h = 3.6 if style == "sneaker" else 5.6
        def up(pw, ph, s, h=h):
            t = Tex(pw, ph)
            t.bevel(np.ones((ph, pw), bool), upper, outline=False, noise=0.08, rim=False, inner_shadow=False, grad=1)
            if style == "sneaker" and s in "lr":
                sw = t.poly([(1, ph - 3), (pw - 2, ph * 0.35), (pw - 1, ph * 0.55), (3, ph - 2)])
                t.c[sw] = accent[4]
            if style == "sneaker" and s == "f" and lace is not None:
                for y in range(1, ph - 2, 2): t.c[y, 2:pw - 2] = lace
            if style == "boot" and s in "fblr":
                for y in range(2, ph - 2, 3): t.c[y, :] = upper[2]
                t.c[ph // 3, :] = accent[4]
            t.c[-1, :] = upper[1]
            return t
        m.cube(g, (-2.0, -12.0, -2.0), (4.0, h, 4.0), up, inflate=0.35, sides="fblr")
        m.cube(g, (-2.0, -12.0, 1.6), (4.0, 1.8, 1.6), up, inflate=0.35, sides="flrt")
        m.cube(g, (-2.45, -12.6, -2.6), (4.9, 0.8, 5.7), flat(sole, noise=0.05))
        if fur is not None:
            m.cube(g, (-2.0, -12.0 + h - 1.0, -2.0), (4.0, 1.6, 4.0), flat(fur, noise=0.4), inflate=0.6, sides="fblrt")
    return m


# =====================================================================
# Anzüge
# =====================================================================
BONES = [("body", (-4, -12, -2), (8, 12, 4)), ("armL", (-2, -12, -2), (4, 12, 4)), ("armR", (-2, -12, -2), (4, 12, 4))]


def sweater(m, base, bands, cuff):
    for bone, frm, size in BONES:
        g = m.group((0, 0, 0), bone=bone)
        if bone == "body":
            m.cube(g, frm, size, knit_faces(base, bands, 24), inflate=0.32, sides="fblrt")
            m.cube(g, (-4, -12, -2), (8, 1.4, 4), knit_faces(cuff, [], 3), inflate=0.48, sides="fblr")
            m.cube(g, (-2.6, -0.8, -2), (5.2, 1.0, 4), knit_faces(cuff, [], 2), inflate=0.45, sides="fblrt")
        else:
            m.cube(g, (-2, -9.5, -2), (4, 9.5, 4), knit_faces(base, [(b[0], b[1], b[2], b[3], b[4]) for b in bands], 19), inflate=0.3, sides="fblrt")
            m.cube(g, (-2, -10.4, -2), (4, 1.2, 4), knit_faces(cuff, [], 2), inflate=0.42, sides="fblrd")
    return m


def neon_suit(m, cloth, light):
    for bone, frm, size in BONES + [("legL", (-2, -12, -2), (4, 12, 4)), ("legR", (-2, -12, -2), (4, 12, 4))]:
        g = m.group((0, 0, 0), bone=bone, pulse=2.0)
        def face(pw, ph, s, bone=bone):
            t = Tex(pw, ph)
            t.bevel(np.ones((ph, pw), bool), cloth, outline=False, noise=0.05, rim=False, inner_shadow=False, grad=1)
            if s in "lr":
                t.c[:, pw // 2] = light[4]; t.e[:, pw // 2] = True
            if bone == "body" and s == "f":
                t.c[:, pw // 2] = light[4]; t.e[:, pw // 2] = True
                t.c[0:6, pw // 2 - 2:pw // 2 + 3] = WHITE
                t.c[1:8, pw // 2] = light[4]
                t.c[ph // 2, :] = light[3]; t.e[ph // 2, :] = True
            if bone.startswith("arm") and s in "fb":
                t.c[ph - 4, :] = light[4]; t.e[ph - 4, :] = True
            return t
        m.cube(g, frm, size, face, inflate=0.3, sides="fblrt" if bone != "body" else "fblrt")
    return m


# =====================================================================
# Schilde (linker Arm, außen)
# =====================================================================
def shield_tex(face_sh, rim_sh, emblem="cross", emb_col=None, glow=False):
    w, h = 18, 22
    t = Tex(w, h)
    m = t.poly([(0, 0), (w, 0), (w, h * 0.55), (w / 2, h), (0, h * 0.55)])
    t.bevel(m, face_sh, outline=False, grad=3, rim=False, inner_shadow=False)
    rim = m & ~erode(erode(m))
    t.c[rim] = rim_sh[4]; t.c[m & ~erode(m)] = rim_sh[1]
    t.c[rim & ~nb(m, 0, -1)] = rim_sh[6]
    inner = erode(erode(erode(m)))
    ec = emb_col or rim_sh[5]
    if emblem == "cross":
        e = (t.rect(w / 2 - 1.5, 3, 3, h - 7) | t.rect(3, 6, w - 6, 3)) & inner
    elif emblem == "bolt":
        e = t.poly([(10, 3), (5, 11), (9, 11), (6, 19), (13, 9), (9, 9), (12, 3)]) & inner
    elif emblem == "flake":
        e = t.mask()
        for a in range(0, 180, 60):
            r = math.radians(a)
            e |= t.line([(w / 2 - math.cos(r) * 6, 9.5 - math.sin(r) * 6), (w / 2 + math.cos(r) * 6, 9.5 + math.sin(r) * 6)], 2)
        e &= inner
    elif emblem == "flame":
        e = t.poly([(9, 3), (13, 9), (12, 15), (9, 18), (6, 15), (5, 9), (8, 11)]) & inner
    else:  # Halbierung
        yy, xx = np.mgrid[0:h, 0:w]
        e = inner & (xx >= w / 2)
    t.c[e] = ec; t.e[e] = glow
    t.c[e & ~nb(e, 0, 1)] = mix(ec, (0, 0, 0, 255), 0.35)
    return t


def shield(m, tex):
    g = m.group((2.7, -6.5, 0), bone="armL", rot=[0, 90, 0], osc=[osc("x", 2, 1.0)])
    m.sprite(g, tex, (-4.5, 5.5, 0), 0.5, 1.0)
    return g


# =====================================================================
# Overlays (durchsichtige Hülle über dem ganzen Körper)
# =====================================================================
ALL = [("head", (-4, 0, -4), (8, 8, 8)), ("body", (-4, -12, -2), (8, 12, 4)), ("armL", (-2, -12, -2), (4, 12, 4)),
       ("armR", (-2, -12, -2), (4, 12, 4)), ("legL", (-2, -12, -2), (4, 12, 4)), ("legR", (-2, -12, -2), (4, 12, 4))]


def glint(m, col, alpha=70, edge_alpha=190, stripe=True):
    for i, (bone, frm, size) in enumerate(ALL):
        g = m.group((0, 0, 0), bone=bone, pulse=1.2)
        def face(pw, ph, s, i=i):
            t = Tex(pw, ph)
            t.c[:] = (*col[:3], alpha)
            yy, xx = np.mgrid[0:ph, 0:pw]
            if stripe:
                st = ((xx + yy + i * 5) % 14) < 2
                t.c[st] = (*mix(col, WHITE, 0.5)[:3], 150); t.e[st] = True
            o = np.zeros((ph, pw), bool); o[0, :] = o[-1, :] = o[:, 0] = o[:, -1] = True
            t.c[o] = (*col[:3], edge_alpha); t.e[o] = True
            return t
        m.cube(g, frm, size, face, inflate=0.55 if bone != "head" else 0.75, alpha=True)
    return m


def frost_overlay(m, col):
    rng = np.random.RandomState(5)
    for i, (bone, frm, size) in enumerate(ALL):
        g = m.group((0, 0, 0), bone=bone)
        def face(pw, ph, s, i=i):
            t = Tex(pw, ph)
            t.c[:] = (*col[:3], 28)
            r = np.random.RandomState(i * 7 + ord(s))
            for _ in range(max(1, pw * ph // 40)):
                x, y = r.randint(1, max(2, pw - 1)), r.randint(1, max(2, ph - 1))
                for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
                    if 0 <= x + dx < pw and 0 <= y + dy < ph: t.c[y + dy, x + dx] = (255, 255, 255, 215)
                if r.rand() < 0.5 and x + 2 < pw and y + 2 < ph:
                    t.c[y + 2, x + 2] = (*col[:3], 230); t.c[y - 2 if y > 1 else y, x - 2 if x > 1 else x] = (*col[:3], 230)
            yy = np.arange(ph)[:, None] * np.ones((1, pw))
            rim = ((yy < 2) | (yy > ph - 3)) & (r.rand(ph, pw) < 0.5)
            t.c[rim, 3] = np.maximum(t.c[rim, 3], 120)
            return t
        m.cube(g, frm, size, face, inflate=0.5 if bone != "head" else 0.7, alpha=True)
    return m


# =====================================================================
# Auren: schwebende Objekte um den Spieler + Glitzer
# =====================================================================
def spr(rows, pal):
    h, w = len(rows), len(rows[0])
    t = Tex(w, h)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                c, g = pal[ch]
                t.c[y, x] = c; t.e[y, x] = g
    return t


def obj_snowflake(col):
    return spr(["..X.X..", "X..X..X", ".X.X.X.", "XXXOXXX", ".X.X.X.", "X..X..X", "..X.X.."], {"X": (col, True), "O": (WHITE, True)})


def obj_heart(col):
    return spr([".XX.XX.", "XWXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."], {"X": (col, True), "W": (WHITE, True)})


def obj_star(col):
    return spr(["...X...", "...X...", "..XXX..", "XXXWXXX", "..XXX..", "...X...", "...X..."], {"X": (col, True), "W": (WHITE, True)})


def obj_note(col):
    return spr(["...XXX", "...X.X", "...X.X", "...X..", ".XXX..", "XXXX..", ".XX..."], {"X": (col, True)})


def obj_bolt(col):
    return spr(["...XX", "..XX.", ".XXX.", "XXXX.", "..XX.", ".XX..", ".X...", "X...."], {"X": (col, True)})


def obj_leaf(a, b):
    return spr(["....XX", "..XXYX", ".XXYXX", "XXYXX.", "XYXX..", "Y....."], {"X": (a, False), "Y": (b, False)})


def obj_petal(a, b):
    return spr([".XX.", "XYYX", "XYYX", ".XX.", "..X."], {"X": (a, False), "Y": (b, False)})


def obj_gem(a, b):
    return spr(["..X..", ".XYX.", "XYYYX", ".XYX.", "..X.."], {"X": (a, True), "Y": (b, True)})


def obj_bill(a, b):
    return spr(["XXXXXXXXX", "XYYYXYYYX", "XYXYYYXYX", "XYYYXYYYX", "XXXXXXXXX"], {"X": (a, False), "Y": (b, False)})


def obj_rune(col):
    return spr(["XXX.X", "X...X", "XXXXX", "X...X", "X.XXX"], {"X": (col, True)})


def butterfly_pair(m, parent, col, edge):
    w = spr(["XXX.", "XYYX", "XYYX", ".XX.", "XX.."], {"X": (edge, True), "Y": (col, True)})
    for sx in (1, -1):
        tt = w if sx == 1 else Tex(w.w, w.h)
        if sx == -1: tt.c = w.c[:, ::-1].copy(); tt.e = w.e[:, ::-1].copy()
        g = m.group((0, 0, 0), parent=parent, osc=[osc("y", sx * 50, 9.0)])
        m.sprite(g, tt, ((-2.0 if sx == 1 else 0), 1.25, 0), 0.5, 0, edges=False)


def aura(m, kind, cols, n=6, r=(9, 12), ys=(-20, 2), spin=40, size=0.75, sparkle=None, tumble=True, seed=1):
    rng = np.random.RandomState(seed)
    root = m.group((0, 0, 0), pulse=1.6)
    for k in range(n):
        ang = 360 / n * k + rng.uniform(-15, 15)
        y = ys[0] + (ys[1] - ys[0]) * ((k * 0.618) % 1)
        rad = rng.uniform(*r)
        sp = spin * rng.uniform(0.6, 1.3) * (1 if k % 2 == 0 or kind != "twins" else -1)
        g0 = m.group((0, y, 0), parent=root, rot=[0, ang, 0], spin=sp)
        g1 = m.group((rad, 0, 0), parent=g0, bob={"amp": rng.uniform(0.6, 1.6), "speed": rng.uniform(0.8, 1.6)},
                     osc=[osc("x", 160, rng.uniform(0.3, 0.7), k), osc("z", 40, 0.5, k)] if tumble else None)
        c = cols[k % len(cols)]
        if kind == "cube":
            s = 1.6 * size / 0.6
            m.cube(g1, (-s / 2, -s / 2, -s / 2), (s, s, s), flat(c, glow=True, noise=0.1, seed=k))
        elif kind == "rod":
            m.cube(g1, (-0.5, -3.0, -0.5), (1.0, 6.0, 1.0), flat(c, glow=True, noise=0.2, seed=k))
        elif kind == "chip":
            def chip(pw, ph, s, c=c):
                t = Tex(pw, ph); t.c[:] = c[4]
                yy, xx = np.mgrid[0:ph, 0:pw]
                if s in "td":
                    t.c[((xx + yy) % 3 == 0)] = WHITE
                    t.c[1:-1, 1:-1][erode(np.ones((ph - 2, pw - 2), bool))] = c[3]
                else:
                    t.c[(xx % 3 == 0)] = WHITE
                return t
            m.cube(g1, (-1.6, -0.3, -1.6), (3.2, 0.6, 3.2), chip)
        elif kind == "butterfly":
            butterfly_pair(m, g1, c[4], c[2])
        elif kind == "orb":
            m.cube(g1, (-0.9, -0.9, -0.9), (1.8, 1.8, 1.8), flat([mix(x, WHITE, 0.4) for x in c], glow=True))
            m.cube(g1, (-1.4, -1.4, -1.4), (2.8, 2.8, 2.8), {s: (lambda pw, ph, s_, c=c: _halo(pw, ph, c)) for s in "fblrtd"}, alpha=True)
        else:
            t = c if isinstance(c, Tex) else c
            for j in range(2 if kind in ("flake", "gem", "star") else 1):
                g2 = m.group((0, 0, 0), parent=g1, rot=[0, 90 * j, 0])
                m.sprite(g2, t, (-t.w * size / 2, t.h * size / 2, 0), size, 0.35 if kind not in ("flake",) else 0)
    if sparkle is not None:
        for k in range(10):
            g0 = m.group((0, rng.uniform(-22, 4), 0), parent=root, rot=[0, rng.uniform(0, 360), 0], spin=spin * rng.uniform(0.5, 1.5))
            g1 = m.group((rng.uniform(6, 13), 0, 0), parent=g0, bob={"amp": rng.uniform(1, 3), "speed": rng.uniform(0.6, 1.4)}, pulse=rng.uniform(2, 4))
            s = rng.choice([0.5, 0.7])
            m.cube(g1, (-s / 2, -s / 2, -s / 2), (s, s, s), flat([sparkle] * 7, glow=True, noise=0))
    return root


def _halo(pw, ph, c):
    t = Tex(pw, ph); t.c[:] = (*c[4][:3], 70); t.e[:] = True
    return t
