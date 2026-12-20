"""Flügel im sauberen Pixel-Stil: flache Federreihen, Schattenlinie unter jeder Feder, eine Außenkontur."""
import math
import numpy as np
from qtex import Tex, mix, erode, dilate, nb
from wingart import capsule_mask, lerp, bez

WHITE = (255, 255, 255, 255)


def _feather_layer(t, union, m, col, shadow, light=None, glow=False):
    """Feder flach füllen; untere/äußere Kante als Schattenlinie, obere Kante leicht heller."""
    t.c[m] = col
    t.e[m] = glow
    bottom = m & ~nb(m, 0, 1)                 # Pixel ohne Feder darunter
    left = m & ~nb(m, -1, 0)
    t.c[bottom | (left & ~nb(m, -1, 1))] = shadow
    if light is not None:
        top = m & ~nb(m, 0, -1) & ~bottom
        t.c[top] = light
    union |= m
    return union


def angel2(pal, tip=None, glow_tip=False, w=46, h=40):
    """pal: 7 Töne dunkel->hell (Index 0 Kontur). Rechte Seite: Wurzel rechts oben."""
    t = Tex(w, h)
    U = t.mask()
    arm = [(w - 1, 11), (w - 14, 4), (w - 28, 1.5), (w - 40, 4)]
    # Handschwingen (lang, nach außen gefächert)
    prim = [(1, 16), (1.5, 24), (4, 31), (9, 36), (15, 38.5)]
    for i, tp in enumerate(prim):
        r = lerp(arm[3], arm[2], 0.1 + i * 0.2)
        r = (r[0] + 1, r[1] + 3)
        m = capsule_mask(t, r, tp, 5.2, 4.4, round_tip=0.45)
        U = _feather_layer(t, U, m, pal[3], pal[1], pal[4])
        if tip is not None:
            yy, xx = np.mgrid[0:h, 0:w]
            d = np.hypot(xx + .5 - tp[0], yy + .5 - tp[1])
            tm = m & (d < 5.0)
            t.c[tm] = tip[4]; t.e[tm] = glow_tip
            t.c[m & (d < 2.6)] = tip[5]
            t.c[tm & ~nb(m, 0, 1)] = tip[2]
    # Armschwingen
    sec = [(21, 38.5), (27, 37), (33, 34.5), (39, 31), (w - 3, 27)]
    for i, tp in enumerate(sec):
        r = lerp(arm[2], arm[0], 0.05 + i * 0.2)
        r = (r[0], r[1] + 4)
        m = capsule_mask(t, r, tp, 6.2, 5.6, round_tip=0.5)
        U = _feather_layer(t, U, m, pal[3], pal[1], pal[4])
        if tip is not None:
            yy, xx = np.mgrid[0:h, 0:w]
            d = np.hypot(xx + .5 - tp[0], yy + .5 - tp[1])
            tm = m & (d < 4.0)
            t.c[tm] = tip[4]; t.e[tm] = glow_tip
            t.c[tm & ~nb(m, 0, 1)] = tip[2]
    # Große Deckfedern
    for i in range(7):
        s = i / 6
        r = lerp(arm[3], arm[0], 0.04 + s * 0.94)
        r = (r[0] + 0.5, r[1] + 1.5)
        ln = 12 - abs(s - 0.35) * 7
        m = capsule_mask(t, r, (r[0] - 2.5, r[1] + ln), 6.4, 6.0, round_tip=0.6)
        U = _feather_layer(t, U, m, pal[4], pal[2], pal[5])
    # Kleine Deckfedern
    for i in range(8):
        s = i / 7
        r = lerp(arm[3], arm[0], s)
        m = capsule_mask(t, (r[0], r[1] - 0.5), (r[0] - 1.5, r[1] + 5.5), 5.6, 5.2, round_tip=0.6)
        U = _feather_layer(t, U, m, pal[5], pal[3], pal[6])
    # Vorderkante (Knochen)
    for a, b in zip(arm, arm[1:]):
        m = capsule_mask(t, a, b, 3.6, 3.2, round_tip=0.0)
        t.c[m] = pal[6]; t.e[m] = False
        U |= m
    # Löcher schließen, dann eine Außenkontur
    closed = erode(dilate(U))
    holes = closed & ~U
    t.c[holes] = pal[4]; t.e[holes] = False
    U = closed
    border = U & ~erode(U)
    t.c[border] = pal[0]
    t.e[border] = False
    return t


def demon2(mem, bone, claw, vein=None, w=46, h=42):
    t = Tex(w, h)
    root, elbow, wrist = (w - 1, 10), (w - 14, 3), (w - 27, 4.5)
    tips = [(1, 6), (2.5, 23), (9, 35), (21, 40.5), (w - 7, 31)]
    poly = [root, elbow, wrist, tips[0]]
    for a, b in zip(tips, tips[1:]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ctrl = lerp(mid, wrist, 0.32)
        for k in range(1, 9):
            poly.append(bez(a, ctrl, b, k / 9))
        poly.append(b)
    poly += [(w - 1, 21)]
    skin = t.poly(poly)
    # Haut: Verlauf von der Wurzel (dunkel) nach außen (heller), in 3 Stufen
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - wrist[0], yy - wrist[1])
    t.c[skin] = mem[3]
    t.c[skin & (d > 22)] = mem[4]
    t.c[skin & (d < 10)] = mem[2]
    # Falten: Schatten neben jedem Finger
    for i, tp in enumerate(tips):
        st = wrist if i < 4 else elbow
        sh = t.line([(st[0] + 1, st[1] + 1), (tp[0] + 1, tp[1] - 0.5)], 2) & skin
        t.c[sh] = mem[2]
    if vein is not None:
        for i in range(4):
            a = lerp(wrist, tips[i], 0.2); b = lerp(tips[i], tips[i + 1], 0.45)
            v = t.line([a, lerp(a, b, 0.85)], 1) & erode(skin)
            t.c[v] = vein; t.e[v] = True
    U = skin.copy()
    for i, tp in enumerate(tips):
        st = wrist if i < 4 else elbow
        f = capsule_mask(t, st, tp, 2.6, 1.6, round_tip=0.15)
        t.c[f] = bone[4]; t.c[f & ~nb(f, 0, 1)] = bone[2]
        U |= f
    for a, b, wd in [(root, elbow, 4.6), (elbow, wrist, 4.0)]:
        m = capsule_mask(t, a, b, wd, wd * 0.9, round_tip=0.0)
        t.c[m] = bone[4]; t.c[m & ~nb(m, 0, 1)] = bone[2]; t.c[m & ~nb(m, 0, -1)] = bone[5]
        U |= m
    for cx, cy, dx in [(wrist[0] - 1, wrist[1] - 3, -1), (elbow[0], elbow[1] - 2.5, 1)]:
        c = t.poly([(cx + 2, cy + 3.5), (cx - 2 * dx, cy - 1), (cx - 0.5, cy + 4)])
        t.c[c] = claw[5]; U |= c
    border = U & ~erode(U)
    t.c[border] = mem[0]
    t.e[border] = False
    return t


def butterfly2(base, accent, edge, w=30, h=24, lower=False):
    t = Tex(w, h)
    if not lower:
        m = t.poly([(w, 6), (w - 3, 1), (w - 12, 0), (5, 1), (0, 6), (1, 14), (6, 20), (14, 23), (w - 6, 18), (w, 13)])
    else:
        m = t.poly([(w, 2), (w - 10, 0), (4, 4), (0, 10), (3, 18), (10, h), (18, h - 2), (w - 4, 14), (w, 8)])
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.hypot(xx - w, yy - (6 if not lower else 3))
    t.c[m] = base[4]
    t.c[m & (d < w * 0.45)] = base[3]
    t.c[m & (d < w * 0.25)] = base[2]
    # breiter dunkler Rand mit hellen Punkten
    inner = erode(erode(erode(m)))
    rim = m & ~inner
    t.c[rim] = edge[2]
    pts = np.argwhere(rim & erode(m) & ~erode(erode(m)))
    for k, (y, x) in enumerate(pts):
        if (x * 7 + y * 13) % 9 == 0: t.c[y, x] = WHITE
    # Adern
    for k in range(4):
        a = math.pi * (0.8 + k * 0.13)
        v = t.line([(w - 1, 6 if not lower else 3), (w + math.cos(a) * w, (6 if not lower else 3) + math.sin(a) * w * 0.9)], 1) & inner
        t.c[v] = edge[3]
    cx, cy = (w * 0.38, h * 0.42) if not lower else (w * 0.42, h * 0.55)
    t.c[t.ellipse(cx, cy, 2.6, 2.6) & inner] = edge[2]
    e = t.ellipse(cx, cy, 1.7, 1.7) & inner
    t.c[e] = accent[5]; t.e[e] = True
    t.c[m & ~erode(m)] = edge[0]
    return t
