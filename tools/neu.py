"""Eigene Qeekers-Entwürfe: Helme, Kopfhörer, Rucksäcke, Masken, Weihnachten, Party.
Koordinaten wie in banger.py (Hals = 0, Kopf y 0..8, Körper y 0..-12, Rücken z = -2, vorne z+)."""
import math
import numpy as np
from qtex import Tex, shades, mix, erode, dilate, nb
from hats import flat, circle_face, gem
from items import osc, noise, solid, flame_tex
import items as IT

W = (255, 255, 255, 255)
S = shades


def glow(col):
    return flat([tuple(col[:3]) + (255,)] * 7, glow=True, border=False, noise=0, grad=0)


def metal(sh, rivets=True, trim=None):
    """Metallplatte: Verlauf, helle Kante, Nieten, optional Zierstreifen unten."""
    def paint(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(solid(t), sh, outline=False, noise=0.08, grad=2, seed=ord(s))
        if trim is not None and s in "fblr":
            t.c[-2:, :] = trim[3]; t.c[-2, :] = trim[5]
        if rivets and s in "fblr" and pw > 6 and ph > 6:
            for x in range(2, pw - 1, 5):
                t.c[ph - 4, x] = sh[6]; t.c[ph - 3, x] = sh[1]
        return t
    return paint


# ---------------------------------------------------------------- Kopf
def knight(m, sh, trim, plume, eye=None):
    g = m.group((0, 0, 0), pulse=2.0 if eye else None)
    def front(pw, ph, s):
        t = metal(sh, False)(pw, ph, s)
        c = pw // 2
        t.c[5:7, 2:pw - 2] = (12, 10, 16, 255)                       # Sehschlitz
        if eye:
            for x in (c - 5, c + 2): t.put(t.rect(x, 5, 3, 2), eye, glow=True)
        t.bevel(t.rect(c - 1, 0, 2, ph), trim, outline=False)        # Mittelsteg
        t.bevel(t.rect(0, 3, pw, 2), trim, outline=False)
        for y in range(9, ph - 2, 2):                                # Luftschlitze
            for x in range(3, c - 2, 2): t.c[y, x] = t.c[y, pw - 1 - x] = (18, 16, 24, 255)
        return t
    mt = metal(sh, True, trim)
    m.cube(g, (-4.6, -0.4, -4.6), (9.2, 9.0, 9.2), {"f": front, "b": mt, "l": mt, "r": mt, "t": metal(sh, False), "d": None})
    v = m.group((0, 4.6, 0), parent=g, osc=[noise("x", 1.5, 0.4)])   # Visier steht spitz vor
    m.cube(v, (-3.3, -4.6, 4.5), (6.6, 3.4, 1.0), metal(sh, False, trim))
    m.cube(v, (-1.6, -4.4, 5.4), (3.2, 2.8, 0.8), metal(sh, False))
    m.cube(g, (-0.7, 8.5, -4.2), (1.4, 1.0, 8.4), flat(trim))        # Kamm
    # Federbusch: fünf Federn, die nacheinander nachschwingen
    par = m.group((0, 9.2, -1.0), parent=g)
    for k in range(5):
        t = Tex(12, 18)
        f = t.poly([(3, 18), (1, 11), (2, 4), (6, 0), (10, 2), (11, 7), (8, 13), (6, 18)])
        t.bevel(f, plume, outline=True, grad=2, noise=0.25, seed=k)
        t.put(t.line([(4, 17), (6, 3)], 1) & erode(f), plume[6])
        q = m.group((0, 0, 2.4 - k * 1.7), parent=par, rot=[-16 - k * 13, 90, 0],
                    osc=[noise("z", 5 + k, 0.8, -k * 0.5, move=2)], moveRot=[-10, 0, 0])
        m.sprite(q, t, (-3, 8.4 - k * 0.5, 0), 0.5, 0.7)
    return g


def kabuto(m, lac, gold, cord):
    g = m.group((0, 0, 0))
    def dome(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), lac, outline=False, grad=2, noise=0.05)
        for x in range(1, pw, 4): t.c[:, x] = lac[5]; t.c[::3, x] = gold[5]
        t.c[-2:, :] = gold[3]; t.c[-2, :] = gold[6]
        return t
    m.cube(g, (-4.6, 5.0, -4.6), (9.2, 3.8, 9.2), dome, sides="fblrt")
    m.cube(g, (-3.4, 8.8, -3.4), (6.8, 1.0, 6.8), dome, sides="fblrt")
    m.cube(g, (-0.8, 9.7, -0.8), (1.6, 0.8, 1.6), flat(gold))
    m.cube(g, (-4.9, 4.9, 4.4), (9.8, 0.6, 2.0), flat(lac), rot=[14, 0, 0])
    def lame(pw, ph, s):                                             # Schnürplatten
        t = Tex(pw, ph); t.bevel(solid(t), lac, outline=False, grad=1)
        t.c[0, :] = gold[4]
        for x in range(1, pw - 1, 3): t.c[1:-1, x] = cord[4]
        return t
    for side in (1, -1):
        for k in range(3):
            a = m.group((side * (4.6 + k * 0.7), 5.2 - k * 1.7, -0.6), parent=g, rot=[0, 0, side * (16 + k * 9)], osc=[noise("z", 1.5, 0.7, k, move=2.5)])
            m.cube(a, (-0.3, -2.0, -4.0), (0.6, 2.1, 7.6 - k * 0.6), lame)
    for k in range(3):
        a = m.group((0, 5.2 - k * 1.7, -4.7 - k * 0.7), parent=g, rot=[16 + k * 9, 0, 0], osc=[noise("x", 1.5, 0.7, k, move=2.5)])
        m.cube(a, (-4.8 - k * 0.4, -2.0, -0.3), (9.6 + k * 0.8, 2.1, 0.6), lame)
    t = Tex(34, 24)                                                  # goldene Mondsichel
    moon = t.ellipse(17, 6, 16, 17) & ~t.ellipse(17, 1, 12.5, 15.5) & t.rect(0, 0, 34, 24)
    t.bevel(moon, gold, outline=True, grad=2)
    c = m.group((0, 7.0, 5.0), parent=g, rot=[-12, 0, 0])
    m.sprite(c, t, (-6.8, 8.2, 0), 0.4, 0.7)
    r = Tex(9, 9); gem(r, 4.5, 4.5, 4, cord, True)
    m.sprite(c, r, (-1.35, 1.6, 0.6), 0.3, 0.5)
    return g


def headphones(m, body, light):
    g = m.group((0, 0, 0), osc=[osc("x", 1.4, 4.0, 0)])               # nickt leicht im Takt
    m.cube(g, (-5.2, 8.3, -1.1), (10.4, 1.0, 2.2), flat(body))
    m.cube(g, (-3.6, 7.8, -0.9), (7.2, 0.6, 1.8), flat(S("#2a2a32")))
    m.cube(g, (-4.4, 9.25, -0.25), (8.8, 0.15, 0.5), glow(light[4]))
    for sx in (1, -1):
        m.cube(g, (sx * 4.7 - 0.5, 5.6, -0.8), (1.0, 3.2, 1.6), flat(body))
        m.cube(g, (4.1 if sx > 0 else -5.2, 1.6, -2.3), (1.1, 4.8, 4.6), flat(S("#24242b"), noise=0.25))
        m.cube(g, (5.1 if sx > 0 else -6.3, 1.9, -2.0), (1.2, 4.2, 4.0), flat(body))
        n = 20; t = Tex(n, n)
        t.bevel(t.ellipse(10, 10, 9.8, 9.8), body, outline=True)
        t.glow(t.ellipse(10, 10, 8.6, 8.6) & ~t.ellipse(10, 10, 6.6, 6.6), light[4])
        t.put(t.poly([(11, 3), (6, 11), (9.5, 11), (8, 17), (14, 8.5), (10.5, 8.5)]), light[6], glow=True)
        q = m.group((sx * 6.35, 4.0, 0), parent=g, rot=[0, 90 * sx, 0], pulse=4.0)
        m.sprite(q, t, (-2, 2, 0), 0.2, 0.2)
    for sx in (1, -1):                                               # Equalizer-Balken laufen außen am Bügel hoch
        for k in range(4):
            b = m.group((sx * 5.35, 7.0 + k * 0.62, 0), parent=g, pulse=2.0 + k * 0.7)
            w = [1.5, 1.2, 0.9, 0.6][k]
            m.cube(b, (-0.1, -0.2, -w / 2), (0.2, 0.4, w), glow(mix(light[3], light[6], k / 4)))
        mic = m.group((sx * 5.6, 2.2, 1.2), parent=g) if sx > 0 else None
        if mic is not None:
            m.cube(mic, (-0.25, -0.25, 0), (0.5, 0.5, 3.6), flat(S("#2a2a32"))); m.cube(mic, (-2.0, -0.35, 3.4), (2.3, 0.7, 0.7), flat(S("#2a2a32"))); m.cube(mic, (-2.4, -0.4, 3.35), (0.5, 0.8, 0.8), glow(light[4]))
    return g


def bunny_ears(m, fur, inner):
    root = m.group((0, 7.8, 0.2))
    for sx in (1, -1):
        seg = m.group((sx * 2.0, 0, 0), parent=root, rot=[-8, 0, -sx * 9], osc=[noise("z", 5, 0.6, sx), noise("x", 4, 0.5, sx, move=3)], moveRot=[-22, 0, 0])
        def paint(pw, ph, s):
            t = Tex(pw, ph); t.bevel(solid(t), fur, outline=False, noise=0.3, grad=1)
            if s == "f": t.bevel(t.rect(1, 0, pw - 2, ph), inner, outline=False, noise=0.1)
            return t
        m.cube(seg, (-1.3, 0, -0.6), (2.6, 4.6, 1.2), paint)
        up = m.group((0, 4.6, 0), parent=seg, rot=[0 if sx > 0 else 38, 0, 0], osc=[noise("x", 7, 0.8, 1 + sx, move=4)], moveRot=[-16, 0, 0])
        m.cube(up, (-1.3, 0, -0.6), (2.6, 3.0, 1.2), paint)
        m.cube(up, (-0.9, 3.0, -0.5), (1.8, 1.0, 1.0), flat(fur, noise=0.3))
    return root


def antlers(m, wood, lights):
    root = m.group((0, 7.6, 0))
    rows = ["....BB......BB..", "....BL..BB..BL..", ".BB.BL..BL..BL..", ".BL.BL..BL.BBL..", ".BL.BBL.BL.BL...", ".BBL.BL.BLBBL...", "..BL.BLBBBBL....",
            "..BBLBBBBLL.....", "...BBBBLL.......", "....BBBL........", "....BBL.........", "....BBL.........", "....BBL.........", "....BBL........."]
    t = Tex(16, 14)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch != ".": t.c[y, x] = wood[3] if ch == "B" else wood[5]
    t.outline_outside(wood[0]) if False else None
    bulbs = [(4, 0), (8, 1), (12, 0), (1, 3), (6, 6), (11, 5)]
    for sx in (1, -1):
        tt = Tex(16, 14); tt.c = t.c.copy() if sx > 0 else t.c[:, ::-1].copy()
        g = m.group((sx * 2.2, 0, 0), parent=root, rot=[-8, sx * -14, -sx * 6], osc=[noise("z", 1.5, 0.5, sx, move=2)])
        px = 0.55
        m.sprite(g, tt, (-5 * px if sx > 0 else -11 * px, 14 * px, 0), px, 0.9)
        for k, (bx, by) in enumerate(bulbs):
            x = (bx + 1 - 5) * px * sx
            b = m.group((x, (14 - by) * px - 0.2, 0.75), parent=g, pulse=round(1.6 + (k * 3 % 5) * 0.55, 2), osc=[noise("z", 14, 1.2, k, move=6)])
            m.cube(b, (-0.45, -1.1, -0.45), (0.9, 1.1, 0.9), glow(lights[k % len(lights)]))
            m.cube(b, (-0.25, 0, -0.25), (0.5, 0.35, 0.5), flat(S("#3a7a3a")))
    return root


def flame_crown(m, base, cols):
    root = m.group((0, 7.9, 0))
    def band(pw, ph, s):
        t = metal(base, False)(pw, ph, s)
        for x in range(2, pw - 1, 5): t.put(t.rect(x, 1, 2, ph - 2), cols[1], glow=True)
        return t
    for k in range(4):
        r = m.group((0, 0, 0), parent=root, rot=[0, 90 * k, 0])
        m.cube(r, (-4.7, 0, 4.0), (9.4, 1.6, 0.7), band)
    for k in range(10):
        a = k / 10 * 2 * math.pi
        big = k % 2 == 0
        f = m.group((math.sin(a) * 4.2, 1.2, math.cos(a) * 4.2), parent=root, rot=[0, round(math.degrees(a), 1), 0], pulse=round(5 + k % 3, 1),
                    osc=[noise("x", 7, 3.0 + k % 4 * 0.6, k, move=1.2), noise("z", 9, 3.6 + k % 3 * 0.5, k * 2)], bob={"amp": 0.25, "speed": round(4 + k % 3, 1)}, moveRot=[-14, 0, 0])
        t = flame_tex(*cols, w=9, h=16)
        s = 0.36 if big else 0.25
        m.sprite(f, t, (-4.5 * s, 16 * s - 0.4, 0), s, 0, edges=False)
    return root


def santa(m, cloth, fur):
    root = m.group((0, 6.4, 0), rot=[-5, 0, 0])
    m.cube(root, (-4.9, 0, -4.9), (9.8, 2.3, 9.8), flat(fur, noise=0.55, border=False))
    par, y = root, 2.2
    for i, (w, h, bend) in enumerate([(8.4, 3.0, 0), (6.6, 2.8, 10), (4.8, 2.8, 30), (3.2, 3.0, 42), (2.0, 2.6, 30)]):
        q = m.group((0, y, 0), parent=par, rot=[-bend * 0.25, 0, -bend], osc=[noise("z", 1 + i * 1.6, 0.8, -i * 0.5, move=2)] if i else None)
        m.cube(q, (-w / 2, -0.3, -w / 2), (w, h + 0.3, w), flat(cloth, noise=0.18, seed=i))
        par, y = q, h
    b = m.group((0, y, 0), parent=par, osc=[noise("z", 14, 1.3, 0, move=8)])
    for a in ((3.4, 2.4, 2.4), (2.4, 3.4, 2.4), (2.4, 2.4, 3.4), (2.9, 2.9, 2.9)):
        m.cube(b, (-a[0] / 2, 1.2 - a[1] / 2, -a[2] / 2), a, flat(fur, noise=0.6, border=False))
    return root


# ---------------------------------------------------------------- Gesicht
def oni(m, sh, eye, horn):
    g = m.group((0, 0, 0), osc=[noise("x", 0.8, 0.4)], pulse=2.2)
    n = 20; t = Tex(n, n)
    face = t.poly([(1, 2), (19, 2), (20, 11), (17, 18), (13, 20), (7, 20), (3, 18), (0, 11)])
    t.bevel(face, sh, outline=True, grad=3, noise=0.1)
    dark = (14, 8, 12, 255)
    for sx in (0, 1):
        X = (lambda x: x) if sx == 0 else (lambda x: n - x)
        t.put(t.poly([(X(3), 6), (X(8.5), 9), (X(8), 11), (X(3.4), 9.6)]), dark)
        t.put(t.poly([(X(4.4), 7.6), (X(7.6), 9.4), (X(7), 10.4), (X(4.6), 9)]), eye, glow=True)
        t.put(t.line([(X(2.5), 4), (X(8.4), 7.4)], 2) & face, sh[1])                 # Brauen
        t.put(t.line([(X(3), 12), (X(6), 14)], 1), sh[5])
    t.bevel(t.poly([(8.2, 9), (11.8, 9), (13, 13), (7, 13)]), sh, base=4, outline=False)
    t.put(t.rect(8, 12, 1, 1) | t.rect(11, 12, 1, 1), dark)
    t.put(t.poly([(4, 14.5), (16, 14.5), (15, 18.5), (5, 18.5)]), dark)
    for x in range(5, 15, 2): t.put(t.rect(x, 15, 1, 1) | t.rect(x + 1, 17, 1, 1), horn[5])
    m.sprite(g, t, (-4.4, 8.3, 4.75), 0.44, 0.8)
    for sx in (1, -1):
        m.cube(g, (sx * 2.5 - 0.35, 1.6, 5.1), (0.7, 1.9, 0.6), flat(horn), rot=[-8, 0, sx * 8])          # Hauer
        h = m.group((sx * 2.4, 7.8, 4.6), parent=g, rot=[28, 0, -sx * 24])
        m.cube(h, (-0.8, 0, -0.8), (1.6, 1.8, 1.6), flat(horn))
        h2 = m.group((0, 1.7, 0), parent=h, rot=[-22, 0, sx * 14])
        m.cube(h2, (-0.5, 0, -0.5), (1.0, 1.7, 1.0), flat(horn, base=4))
        m.cube(g, (4.05 if sx > 0 else -4.35, 4.6, -4.2), (0.3, 0.8, 8.8), flat(S("#c81e3a")))            # Band
    m.cube(g, (-4.3, 4.6, -4.4), (8.6, 0.8, 0.3), flat(S("#c81e3a")))
    for sx in (1, -1):
        r = m.group((sx * 0.5, 4.8, -4.5), parent=g, rot=[14, 0, sx * 16], osc=[noise("z", 6, 0.9, sx, move=6), noise("x", 5, 0.8, 0, move=6)], moveRot=[30, 0, 0])
        m.cube(r, (-0.4, -4.4, -0.1), (0.8, 4.4, 0.2), flat(S("#c81e3a")))
    return g


def gas_mask(m, rubber, lens):
    g = m.group((0, 0, 0), pulse=1.6)
    m.cube(g, (-4.3, 0.2, 3.4), (8.6, 7.2, 1.4), flat(rubber, noise=0.15))
    for sx in (1, -1):
        t = Tex(14, 14)
        t.bevel(t.ellipse(7, 7, 7, 7), S("#8a8f9c"), outline=True)
        i = t.ellipse(7, 7, 4.9, 4.9); t.bevel(i, lens, outline=False, grad=2, glow=True)
        t.put(t.line([(4, 7), (7, 4)], 1) & i, W, glow=True)
        q = m.group((sx * 2.15, 4.7, 4.9), parent=g, rot=[0, sx * 8, 0]); m.sprite(q, t, (-1.9, 1.9, 0.2), 0.27, 0.5)
        f = m.group((sx * 2.6, 1.2, 4.8), parent=g, rot=[12, sx * 38, 0])
        m.cube(f, (-1.3, -1.3, 0), (2.6, 2.6, 2.4), metal(S("#4a4e58"), False))
        m.cube(f, (-1.5, -1.5, 1.4), (3.0, 3.0, 0.6), flat(S("#6d727e")))
        m.cube(f, (-0.8, -0.8, 2.35), (1.6, 1.6, 0.15), glow(lens[3]))
        m.cube(g, (4.05 if sx > 0 else -4.4, 3.2, -4.3), (0.35, 1.0, 8.2), flat(rubber))
    m.cube(g, (-1.0, 0.8, 4.7), (2.0, 1.8, 1.0), flat(S("#2a2c33")))
    m.cube(g, (-4.4, 3.2, -4.5), (8.8, 1.0, 0.35), flat(rubber))
    return g


# ---------------------------------------------------------------- Rücken
def backpack(m, cloth, leather, roll, lamp):
    g = m.group((0, -1.0, -2.0), osc=[noise("x", 0.6, 0.5), osc("x", 0.2, 8, move=2.5)])
    def bag(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), cloth, outline=False, noise=0.2, grad=2)
        if s == "b":
            t.bevel(t.rect(2, ph // 2 + 1, pw - 4, ph // 2 - 2), cloth, base=4, outline="soft")
            for x in (3, pw - 5): t.bevel(t.rect(x, 0, 2, ph), leather, outline=False); t.c[ph // 2 - 1, x:x + 2] = (240, 200, 90, 255)
        return t
    m.cube(g, (-3.6, -9.6, -4.4), (7.2, 9.0, 4.3), bag)
    m.cube(g, (-3.8, -2.6, -4.7), (7.6, 2.4, 4.8), flat(leather, noise=0.15))
    for sx in (1, -1): m.cube(g, (3.6 if sx > 0 else -5.0, -8.8, -3.4), (1.4, 4.0, 2.6), flat(cloth, base=2, noise=0.2))
    def rl(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), roll, outline=False, noise=0.12)
        if s in "lr":
            for k in range(0, 3): t.put(t.ellipse(pw / 2, ph / 2, pw / 2 - k * 2, ph / 2 - k * 2) & ~t.ellipse(pw / 2, ph / 2, pw / 2 - k * 2 - 1, ph / 2 - k * 2 - 1), roll[1 if k % 2 == 0 else 5])
        return t
    m.cube(g, (-5.2, -0.2, -3.8), (10.4, 2.8, 2.8), rl)
    for x in (-2.8, 1.8): m.cube(g, (x, -0.4, -4.0), (1.0, 3.2, 3.2), flat(leather))
    for x in (-3.4, 2.2):
        m.cube(g, (x, -7.0, 4.15), (1.2, 8.2, 0.3), flat(leather)); m.cube(g, (x, 0.95, -0.2), (1.2, 0.3, 4.6), flat(leather))
    l = m.group((4.6, -0.4, -4.4), parent=g, osc=[noise("z", 5, 0.8, 0, move=10), noise("x", 5, 0.7, 1, move=10)], pulse=3.2)
    m.cube(l, (-0.15, -1.4, -0.15), (0.3, 1.4, 0.3), flat(S("#6d727e")))
    m.cube(l, (-1.0, -1.9, -1.0), (2.0, 0.5, 2.0), flat(S("#4a4e58")))
    m.cube(l, (-0.8, -3.9, -0.8), (1.6, 2.0, 1.6), glow(lamp)); m.cube(l, (-1.0, -4.4, -1.0), (2.0, 0.5, 2.0), flat(S("#4a4e58")))
    return g


def guitar(m, body, guard, accent, neon=False):
    t = Tex(20, 52)
    neck = t.rect(8, 8, 4, 26); t.bevel(neck, S("#6a4326"), outline=True)
    for y in range(11, 33, 3): t.put(t.rect(9, y, 2, 1), (225, 215, 195, 255))
    head = t.poly([(7, 9), (6, 1), (10, 0), (15, 3), (13, 9)]); t.bevel(head, body, outline=True)
    for y in (2, 4, 6): t.put(t.rect(5, y, 1, 1), (235, 235, 245, 255))
    b = t.poly([(0, 27), (3, 25), (7, 32), (13, 32), (17, 26), (20, 28), (17, 38), (20, 48), (16, 52), (10, 49), (4, 52), (0, 47), (3, 38)])
    t.bevel(b, body, outline=True, grad=2, glow=False)
    t.bevel(t.poly([(9, 33), (15, 34), (14, 45), (9, 46)]), guard, outline="soft")
    t.put(t.rect(7, 36, 6, 2) | t.rect(7, 41, 6, 2), (30, 30, 36, 255)); t.put(t.rect(7, 46, 6, 1), (220, 224, 235, 255))
    t.put(t.rect(9, 9, 1, 37), accent, glow=neon); t.put(t.rect(11, 9, 1, 37), accent, glow=neon)
    if neon:
        e = b & ~erode(b); t.put(e, accent, glow=True)
    g = m.group((0, -6.4, -2.8), rot=[0, 0, -34], osc=[noise("z", 0.8, 0.5, move=4, moveSpeed=3)], pulse=2.4 if neon else None)
    m.sprite(g, t, (-5.0, 14.4, -0.5), 0.5, 1.5)
    s = m.group((0, -5.8, 0), rot=[0, 0, -40])
    m.cube(s, (-0.6, -7.4, 2.15), (1.2, 14.6, 0.3), flat(S("#2a1a14")))
    return g


def balloons(m, cols, shape="round"):
    root = m.group((0, -4, -2.6))
    m.cube(root, (-0.8, -0.8, -0.6), (1.6, 1.6, 0.9), flat(S("#d9d9e0")))
    for k, (dx, dy, dz) in enumerate([(-5.4, 15, -3.2), (0.2, 18.5, -5.2), (5.6, 14.6, -2.8), (-2.2, 11.6, -7.0), (3.4, 11, -7.4)][:len(cols)]):
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        p = m.group((0, 0, -0.4), parent=root, rot=[round(-math.degrees(math.asin(-dz / L)), 1), 0, round(-math.degrees(math.atan2(dx, dy)), 1)],
                    osc=[noise("z", 5, 0.45, k * 1.7, move=3), noise("x", 4, 0.4, k * 2.3, move=3)], moveRot=[-20, 0, 0])
        m.cube(p, (-0.08, 0, -0.08), (0.16, L, 0.16), flat(S("#e8e8f0"), noise=0))
        q = m.group((0, L, 0), parent=p, osc=[noise("y", 25, 0.3, k)], bob={"amp": 0.3, "speed": round(0.8 + k * 0.13, 2)})
        sh = S(cols[k], light=0.6)
        if shape == "heart":
            t = Tex(16, 15); h = t.ellipse(4.6, 5, 4.6, 4.8) | t.ellipse(11.4, 5, 4.6, 4.8) | t.poly([(0.4, 7), (15.6, 7), (8, 15)])
            t.bevel(h, sh, outline=True, grad=2); t.put(t.rect(3, 2, 2, 1) | t.rect(2, 3, 1, 2), W)
            m.sprite(q, t, (-3.2, 6.2, 0), 0.4, 2.2)
        else:
            def skin(pw, ph, s, sh=sh):
                t = Tex(pw, ph); t.bevel(solid(t), sh, outline=False, grad=2, noise=0, rim=False, inner_shadow=False)
                if s in "fblr" and pw > 6: t.put(t.rect(2, 2, 2, 3), W)
                return t
            for a in ((5.0, 4.4, 3.4), (3.4, 4.4, 5.0), (4.4, 5.8, 3.4), (3.4, 5.8, 4.4), (4.4, 5.0, 4.4), (3.0, 6.6, 3.0)):
                m.cube(q, (-a[0] / 2, 3.4 - a[1] / 2, -a[2] / 2), a, skin)
            m.cube(q, (-0.6, -0.4, -0.6), (1.2, 0.7, 1.2), flat(sh))
    return root


def gift_sack(m, cloth, cord, gifts):
    g = m.group((0, -2.0, -2.2), osc=[noise("z", 1.0, 0.5, move=3), osc("x", 0.2, 8, move=2)])
    f = flat(cloth, noise=0.22, border=False)
    for a, y in (((9.0, 6.4, 5.4), -10.4), ((7.6, 8.4, 6.2), -11.0), ((7.4, 9.0, 4.6), -10.8), ((5.6, 2.2, 4.0), -2.4)):
        m.cube(g, (-a[0] / 2, y, -a[2] - 0.1 + (5.4 - a[2]) * -0.3), a, f)
    m.cube(g, (-3.0, -1.0, -4.9), (6.0, 0.8, 4.4), flat(cord))
    for sx in (1, -1): m.cube(g, (sx * 1.6 - 0.4, -4.0, -5.3), (0.8, 3.0, 0.4), flat(cord), rot=[0, 0, sx * 14])
    for k, (x, y, z, s) in enumerate([(-2.0, 0.6, -3.4, 3.2), (1.7, 1.0, -2.2, 2.8), (0.6, 0.4, -4.6, 2.6)]):
        c, rib = gifts[k]
        def box(pw, ph, side, c=c, rib=rib):
            t = Tex(pw, ph); t.bevel(solid(t), c, outline="soft", grad=1); a = pw // 2 - 1; t.c[:, a:a + 2] = rib[4]
            if side in "td": t.c[ph // 2 - 1:ph // 2 + 1, :] = rib[4]
            return t
        q = m.group((x, y, z), parent=g, rot=[k * 9 - 8, k * 25, -10 + k * 11], osc=[noise("z", 3, 0.7, k, move=5)])
        m.cube(q, (-s / 2, -0.6, -s / 2), (s, s, s), box)
        for sx in (1, -1): m.cube(q, (sx * 0.7 - 0.6, s - 0.6, -0.25), (1.2, 0.9, 0.5), flat(rib), rot=[0, 0, sx * 24])
    st = m.group((0, -5.8, 0), rot=[0, 0, 40]); m.cube(st, (-0.6, -7.4, 2.15), (1.2, 14.6, 0.3), flat(cord))
    return g


def boombox(m, body, light):
    g = m.group((0, -2.2, -2.1), osc=[osc("z", 1.6, 4.0), osc("x", 0.8, 8.0, 0.5)])
    def back(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), body, outline=True, noise=0.05)
        t.bevel(t.rect(pw // 2 - 3, 2, 6, 4), S("#1a1a20"), outline=False)
        for i, h in enumerate((2, 3, 1, 2)): t.put(t.rect(pw // 2 - 2 + i, 6 - h, 1, h), light[4], glow=True)
        for i in range(4): t.put(t.rect(pw // 2 - 3 + i * 2, ph - 4, 1, 1), light[5] if i % 2 else (255, 90, 90, 255), glow=True)
        return t
    m.cube(g, (-6.2, -7.4, -3.4), (12.4, 7.0, 3.3), {"b": back, **{s: flat(body, noise=0.05) for s in "fdlrt"}})
    for sx in (1, -1):
        t = Tex(18, 18)
        t.bevel(t.ellipse(9, 9, 9, 9), S("#8a8f9c", light=0.6), outline=True); t.bevel(t.ellipse(9, 9, 7, 7), S("#24242b"), outline=False)
        t.glow(t.ellipse(9, 9, 5.4, 5.4) & ~t.ellipse(9, 9, 4.2, 4.2), light[4]); t.bevel(t.ellipse(9, 9, 2.4, 2.4), S("#6d727e"), outline=False)
        q = m.group((sx * 3.9, -4.2, -3.7), parent=g, bob={"amp": 0.12, "speed": 8.0}, pulse=8.0)
        m.sprite(q, t, (-2.0, 2.0, 0), 0.222, 0.6)
        m.cube(g, (sx * 4.6 - 0.4, -0.4, -2.2), (0.8, 1.8, 0.8), flat(S("#6d727e")))
    m.cube(g, (-5.0, 1.2, -2.3), (10.0, 0.9, 1.0), flat(S("#2a2a32")))
    return g


# ---------------------------------------------------------------- Hand
def scythe_tex(shaft, blade, edge, gem_):
    t = Tex(30, 46)
    t.bevel(t.poly([(19, 4), (22, 4), (21, 25), (23, 46), (20, 46), (18, 25)]), shaft, outline=True)
    for y in (24, 27, 38, 41): t.put(t.rect(18, y, 4, 1), shaft[6])
    b = t.poly([(24, 1), (13, 0), (5, 4), (0, 13), (0, 19), (5, 12), (12, 8.5), (20, 9.5), (25, 7)])
    t.bevel(b, blade, outline=True, grad=2)
    t.put((b & ~nb(b, 0, 2) & ~t.rect(18, 0, 12, 46)), edge[4], glow=True)
    gem(t, 21, 5.5, 3, gem_, True)
    return t


def trident_tex(sh, orb):
    t = Tex(17, 44)
    t.bevel(t.rect(7, 12, 3, 32), sh, outline=True)
    f = t.poly([(8.5, 0), (11, 5), (10, 14), (7, 14), (6, 5)]) | t.poly([(1, 2), (4, 7), (4, 11), (13, 11), (13, 7), (16, 2), (16, 13), (13, 15), (4, 15), (1, 13)])
    t.bevel(f, sh, base=4, outline=True, grad=2)
    gem(t, 8.5, 15, 3, orb, True)
    for y in range(24, 42, 4): t.put(t.rect(7, y, 3, 1), orb[4], glow=True)
    return t


def cane_tex(a, b):
    t = Tex(16, 34)
    hook = (t.ellipse(8, 8, 8, 8) & ~t.ellipse(8, 8, 3.6, 3.6)) & ~(t.rect(0, 8, 8, 30))
    k = hook | t.rect(11, 7, 5, 27) | (t.rect(0, 7, 4, 5))
    t.bevel(k, a, outline=False, grad=0)
    yy, xx = np.mgrid[0:t.h, 0:t.w]
    s = k & (((xx + yy) // 3) % 2 == 0); t.bevel(s, b, outline=False, inner_shadow=False)
    t.put(k & ~erode(k) & ~nb(k, 1, 1), mix(b[1], (40, 0, 10, 255), 0.3))
    return t


def neon_blade_tex(grip, col):
    t = Tex(9, 44)
    t.glow(t.rect(2, 0, 5, 33) & ~(t.rect(2, 0, 1, 1) | t.rect(6, 0, 1, 1)), col[3]); t.glow(t.rect(3, 1, 3, 32), col[5]); t.glow(t.rect(4, 2, 1, 31), W)
    t.bevel(t.rect(1, 32, 7, 3), grip, outline=True); t.bevel(t.rect(2, 34, 5, 10), grip, outline=True)
    t.put(t.rect(4, 36, 1, 2), col[4], glow=True)
    return t


# ---------------------------------------------------------------- Füße, Effekte
def rocket_boots(m, body, stripe, flame):
    for k, bone in enumerate(("legL", "legR")):
        g = m.group((0, 0, 0), bone=bone)
        m.cube(g, (-2, -12, -2), (4, 5.6, 4), metal(body, True, stripe), inflate=0.45, sides="fblrt")
        m.cube(g, (-2, -12, 1.8), (4, 2.2, 1.6), metal(body, False), inflate=0.45, sides="flrt")
        m.cube(g, (-2.6, -12.8, -2.6), (5.2, 0.9, 6.4), flat(S("#22232a")))
        sx = 1 if bone == "legL" else -1
        x0 = 2.4 if sx > 0 else -4.0
        m.cube(g, (x0, -10.6, -1.4), (1.6, 4.4, 2.8), flat(stripe)); m.cube(g, (x0 + 0.2, -6.3, -1.0), (1.2, 0.9, 2.0), flat(body))
        m.cube(g, (x0 + 0.1, -11.4, -1.1), (1.4, 0.9, 2.2), flat(S("#2a2c33")))
        f = m.group((x0 + 0.8, -11.2, 0), parent=g, pulse=9.0, osc=[noise("x", 8, 6, k, move=2), noise("z", 6, 7, k + 1)], moveRot=[-25, 0, 0])
        t = flame_tex(*flame, w=9, h=15); t.c = t.c[::-1].copy(); t.e = t.e[::-1].copy()
        for j in range(2):
            q = m.group((0, 0, 0), parent=f, rot=[0, 90 * j + 45, 0]); m.sprite(q, t, (-1.35, 0, 0), 0.3, 0, edges=False)
    return m


def dance_floor(m, cols):
    root = m.group((0, -24.0, 0))
    m.cube(root, (-12.4, -0.35, -12.4), (24.8, 0.3, 24.8), flat(S("#16161c"), noise=0))
    for i in range(5):
        for j in range(5):
            c = cols[(i * 2 + j * 3) % len(cols)]
            def tile(pw, ph, s, c=c):
                t = Tex(pw, ph); sh = S(c, light=0.6); t.glow(solid(t), sh[3])
                if s == "t": t.put(erode(solid(t)), sh[4], glow=True); t.put(t.rect(2, 2, 3, 1) | t.rect(2, 3, 1, 2), sh[6], glow=True)
                return t
            q = m.group((-9.6 + i * 4.8, 0, -9.6 + j * 4.8), parent=root, pulse=round(1.4 + ((i * 7 + j * 5) % 9) * 0.35, 2), bob={"amp": 0.12, "speed": round(1 + (i + 2 * j) % 5 * 0.4, 1)})
            m.cube(q, (-2.2, -0.05, -2.2), (4.4, 0.35, 4.4), tile, density=3, sides="fblrt")
    return root


# ---------------------------------------------------------------- Begleiter
def snowman(m, scarf):
    snow = S("#f0f5ff", light=0.5)
    r = IT.buddy_root(m, ground=3.6)
    def ball(p, y, s):
        for a in ((s, s * .72, s * .72), (s * .72, s, s * .72), (s * .72, s * .72, s), (s * .88, s * .88, s * .88)):
            m.cube(p, (-a[0] / 2, y - a[1] / 2, -a[2] / 2), a, flat(snow, noise=0.12, border=False))
    ball(r, -1.6, 4.4)
    for y in (-2.3, -1.2): m.cube(r, (-0.25, y, 2.15), (0.5, 0.5, 0.2), flat(S("#22232a")))
    h = m.group((0, 0.6, 0), parent=r, osc=[noise("y", 16, 0.4), noise("z", 6, 0.5, 1)])
    m.cube(h, (-1.6, -0.3, -1.6), (3.2, 0.7, 3.2), flat(scarf)); m.cube(h, (0.6, -2.0, 1.4), (0.9, 2.0, 0.4), flat(scarf), rot=[-8, 0, 8])
    ball(h, 1.8, 3.2)
    for x in (-0.75, 0.4): m.cube(h, (x, 2.0, 1.5), (0.35, 0.45, 0.2), flat(S("#16161c")))
    m.cube(h, (-0.25, 1.5, 1.5), (0.5, 0.5, 1.5), flat(S("#ff8a1c")))
    m.cube(h, (-1.8, 3.1, -1.8), (3.6, 0.3, 3.6), flat(S("#22232a"))); m.cube(h, (-1.2, 3.3, -1.2), (2.4, 1.9, 2.4), flat(S("#22232a")))
    m.cube(h, (-1.25, 3.4, -1.25), (2.5, 0.5, 2.5), flat(scarf))
    for sx in (1, -1):
        a = m.group((sx * 1.9, -1.0, 0), parent=r, osc=[noise("z", 14, 1.1, sx)]); m.cube(a, (0 if sx > 0 else -2.2, -0.15, -0.15), (2.2, 0.3, 0.3), flat(S("#6a4326")), rot=[0, 0, sx * 28])
    return r


def penguin(m, coat, belly):
    r = IT.buddy_root(m, ground=3.6)
    b = m.group((0, -3.6, 0), parent=r, osc=[noise("z", 3, 0.7), osc("z", 0.3, 5, move=7, moveSpeed=0.4)])
    def front(pw, ph, s):
        t = flat(coat, noise=0.08)(pw, ph, s); t.bevel(t.ellipse(pw / 2, ph * .56, pw * .36, ph * .5), belly, outline=False); return t
    m.cube(b, (-1.9, 0.5, -1.6), (3.8, 4.0, 3.2), {"f": front, **{s: flat(coat, noise=0.08) for s in "blrtd"}})
    h = m.group((0, 4.4, 0), parent=b, osc=[noise("y", 18, 0.4), noise("z", 7, 0.5, 2)])
    def face(pw, ph, s):
        t = flat(coat, noise=0.05)(pw, ph, s)
        for x in (1, pw - 3): t.put(t.rect(x, 2, 2, 3), belly[4]); t.put(t.rect(x + (1 if x == 1 else 0), 2, 1, 2), (14, 14, 20, 255))
        return t
    m.cube(h, (-1.7, 0, -1.5), (3.4, 2.9, 3.0), {"f": face, **{s: flat(coat, noise=0.05) for s in "blrtd"}})
    m.cube(h, (-0.6, 0.7, 1.4), (1.2, 0.6, 1.0), flat(S("#ff9a2a")))
    for sx in (1, -1):
        a = m.group((sx * 1.9, 4.0, 0), parent=b, rot=[0, 0, sx * 14], osc=[noise("z", 12, 1.6, sx, move=10)]); m.cube(a, (-0.25, -2.8, -0.9), (0.5, 2.8, 1.8), flat(coat))
        m.cube(b, (sx * 1.0 - 0.7, 0, -0.6), (1.4, 0.5, 2.6), flat(S("#ff9a2a")))
    return r


# ---------------------------------------------------------------- Katalog
def add(mk, creature, head_pet, hats):
    L, E, N = "Legendär", "Episch", "Selten"
    au, qe, vo, fr, re = ["#2a1d05", "#f0c14b"], ["#101012", "#ffd228"], ["#0d0418", "#a05cff"], ["#06243d", "#5cc8ff"], ["#2a0508", "#ff4a4a"]
    mk("knight-helm", "Ritterhelm", "hat", L, ["#18181b", "#e8283c"], knight, S("#b4bac8", light=0.6), S("#d9a441"), S("#d8283c"))
    mk("gold-knight-helm", "Goldener Ritterhelm", "hat", L, au, knight, S("#f0c14b", light=0.6), S("#f4f4f8"), S("#2a74ff"), base="knight-helm")
    mk("void-knight-helm", "Schattenritter", "hat", L, vo, knight, S("#2c2738", light=0.4), S("#7b2fe0"), S("#a05cff", light=0.6), (225, 140, 255, 255), base="knight-helm")
    mk("kabuto", "Samuraihelm", "hat", L, re, kabuto, S("#8a1420"), S("#f0c14b", light=0.6), S("#f4e8d0"))
    mk("qeeker-kabuto", "qeeker Samuraihelm", "hat", L, qe, kabuto, S("#22222a"), S("#ffd228", light=0.6), S("#ffffff"), base="kabuto")
    mk("headphones", "Beat-Kopfhörer", "hat", E, ["#06243d", "#2ef2ff"], headphones, S("#34363f"), S("#2ef2ff", light=0.6))
    mk("pink-headphones", "Beat-Kopfhörer Pink", "hat", E, ["#3a0f24", "#ff6fd8"], headphones, S("#f4f4f8", light=0.5), S("#ff4fd8", light=0.6), base="headphones")
    mk("qeeker-headphones", "qeeker Kopfhörer", "hat", E, qe, headphones, S("#1c1c22"), S("#ffd228", light=0.6), base="headphones")
    mk("bunny-ears", "Hasenohren", "hat", N, ["#3a0f24", "#ffffff"], bunny_ears, S("#f4f1f4", light=0.5), S("#ffa9c4"))
    mk("dark-bunny-ears", "Schwarze Hasenohren", "hat", N, ["#18181b", "#8a8a98"], bunny_ears, S("#34343e"), S("#c77dff"), base="bunny-ears")
    mk("flame-crown", "Flammenkrone", "hat", L, ["#2a0705", "#ff6a1a"], flame_crown, S("#3a2420"), ((255, 250, 210, 255), (255, 190, 40, 255), (255, 90, 20, 255)))
    mk("soul-crown", "Seelenflammen-Krone", "hat", L, fr, flame_crown, S("#24384a"), ((240, 255, 255, 255), (120, 240, 255, 255), (30, 130, 255, 255)), base="flame-crown")
    mk("witch-hat", "Hexenhut", "hat", E, vo, hats.witch_hat, S("#3a2a5a"), S("#ff8a1c"), S("#ffd228"))
    mk("top-hat", "Zylinder", "hat", E, re, hats.top_hat, S("#26262e"), S("#c8283a"), S("#ff4a5c"))
    mk("santa-hat", "Weihnachtsmütze", "hat", E, ["#3a0a0e", "#ffffff"], santa, S("#d8203a"), S("#f4f5fa", dark=0.14, light=0.6, sat=0.9))
    mk("qeeker-santa-hat", "qeeker Weihnachtsmütze", "hat", E, qe, santa, S("#ffd228"), S("#f4f5fa", dark=0.14, light=0.6, sat=0.9), base="santa-hat")
    mk("light-antlers", "Lichter-Geweih", "hat", L, ["#2a1206", "#ffd86b"], antlers, S("#8a5a34"), [(255, 80, 80, 255), (255, 215, 70, 255), (90, 230, 120, 255), (90, 180, 255, 255)])
    mk("oni-mask", "Oni-Maske", "face", L, re, oni, S("#c81e2e"), (255, 220, 70, 255), S("#f4ead8"))
    mk("frost-oni-mask", "Frost-Oni", "face", L, fr, oni, S("#2a74cc"), (200, 255, 255, 255), S("#e8f8ff"), base="oni-mask")
    mk("gas-mask", "Gasmaske", "face", E, ["#0a2a10", "#9dff5a"], gas_mask, S("#3a4038"), S("#8aff4a"))
    mk("backpack", "Abenteuer-Rucksack", "back", E, ["#2a1206", "#d9a441"], backpack, S("#4a7a4a"), S("#8a5a34"), S("#c8583a"), (255, 214, 110, 255))
    mk("qeeker-backpack", "qeeker Rucksack", "back", E, qe, backpack, S("#2a2a32"), S("#ffd228"), S("#f0f0f4"), (255, 235, 140, 255), base="backpack")
    mk("guitar", "E-Gitarre", "back", E, re, guitar, S("#d8203a", light=0.6), S("#f4f0e4"), (225, 228, 238, 255))
    mk("neon-guitar", "Neon-Gitarre", "back", L, ["#06243d", "#2ef2ff"], guitar, S("#22232e"), S("#3a3d4a"), (60, 240, 255, 255), True, base="guitar")
    mk("balloons", "Luftballons", "back", E, ["#06243d", "#ff6a6a"], balloons, ["#ff4a5c", "#ffd228", "#3ea0ff", "#4ad06b", "#c77dff"])
    mk("heart-balloons", "Herzballons", "back", E, ["#3a0f24", "#ff6fa0"], balloons, ["#ff3a6a", "#ff8fbd", "#e01e4a"], "heart", base="balloons")
    mk("boombox", "Boombox", "back", L, ["#1a1030", "#ff4fd8"], boombox, S("#3a3d4a"), S("#ff4fd8", light=0.6))
    mk("gift-sack", "Geschenkesack", "back", L, ["#3a0a0e", "#ffd86b"], gift_sack, S("#b8623a"), S("#f0c14b"), [(S("#2a9a4a"), S("#ffd228")), (S("#d8203a"), S("#ffffff")), (S("#2a74ff"), S("#ffd228"))])
    mk("soul-scythe", "Seelensense", "hand", L, vo, IT.held, scythe_tex(S("#3a2a4a"), S("#8a86a4", light=0.6), S("#c77dff"), S("#c77dff")), px=0.55, grip=14, tilt=38)
    mk("gold-scythe", "Goldsense", "hand", L, au, IT.held, scythe_tex(S("#26262e"), S("#f0c14b", light=0.6), S("#fff1a8"), S("#e8283c")), px=0.55, grip=14, tilt=38, base="soul-scythe")
    mk("sea-trident", "Meeresdreizack", "hand", L, ["#03203d", "#2ee0c8"], IT.held, trident_tex(S("#2a9a9a", light=0.6), S("#5cf0ff")), px=0.55, grip=15, tilt=52)
    mk("candy-cane", "Zuckerstange", "hand", E, ["#3a0a0e", "#ffffff"], IT.held, cane_tex(S("#f8f8fc", light=0.3), S("#e0203a")), px=0.5, grip=6, tilt=40)
    mk("neon-blade", "Neonklinge", "hand", L, ["#06243d", "#46a4ff"], IT.held, neon_blade_tex(S("#9aa0ab"), S("#2a8bff", light=0.7)), px=0.5, grip=5, tilt=50)
    mk("red-neon-blade", "Rote Neonklinge", "hand", L, re, IT.held, neon_blade_tex(S("#3a3d46"), S("#ff2a3a", light=0.7)), px=0.5, grip=5, tilt=50, base="neon-blade")
    mk("shoe-rocket", "Raketenschuhe", "shoes", L, ["#14141a", "#ff8a1c"], rocket_boots, S("#c0c6d2", light=0.6), S("#e8283c"), ((255, 250, 210, 255), (255, 190, 40, 255), (255, 90, 20, 255)))
    mk("shoe-qeeker-rocket", "qeeker Raketenschuhe", "shoes", L, qe, rocket_boots, S("#2a2a32"), S("#ffd228"), ((255, 255, 255, 255), (255, 235, 130, 255), (255, 200, 40, 255)), base="shoe-rocket")
    mk("dance-floor", "Tanzfläche", "effect", L, ["#1a1030", "#ff3bd0"], dance_floor, ["#ff3b6b", "#ffb03b", "#3bff8a", "#3bc4ff", "#a03bff"])
    creature("snowman", "Mini-Schneemann", E, ["#06243d", "#ffffff"], snowman, S("#d8203a"))
    creature("penguin", "Pinguin", E, ["#06243d", "#ffb35c"], penguin, S("#2a3044"), S("#f4f6ff", light=0.4))
    head_pet("penguin", "Pinguin", E, ["#06243d", "#ffb35c"], penguin, S("#2a3044"), S("#f4f6ff", light=0.4))
