"""Gemalte Flügel-Silhouetten (ganze Flügel), werden am Gelenk geteilt."""
import math
import numpy as np
from qtex import Tex, shades, mix, erode, dilate, nb


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def bez(p0, p1, p2, t):
    return lerp(lerp(p0, p1, t), lerp(p1, p2, t), t)


def capsule_mask(t, p0, p1, w0, w1, n=20, round_tip=0.28):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    left, right = [], []
    for i in range(n + 1):
        s = i / n
        wid = w0 + (w1 - w0) * s
        if s > 1 - round_tip:
            k = (s - (1 - round_tip)) / round_tip
            wid *= math.sqrt(max(0.0, 1 - k * k)) * 0.85 + 0.15
        cx, cy = x0 + dx * s, y0 + dy * s
        left.append((cx + nx * wid / 2, cy + ny * wid / 2))
        right.append((cx - nx * wid / 2, cy - ny * wid / 2))
    return t.poly(left + right[::-1])


def paint_feather(t, m, sh, tip=None, tip_frac=0.0, p0=None, p1=None, glow=False, shaft=None, seed=0, soft=True):
    """Feder mit weicher Trennlinie (nicht ganz schwarz), Licht von oben links, Schaft-Linie."""
    t.bevel(m, sh, outline="soft" if soft else True, light=(-1, -1), grad=1.5, seed=seed)
    if p0 is not None and shaft is not None:
        sl = t.line([p0, lerp(p0, p1, 0.75)], 1) & erode(m)
        t.c[sl] = shaft
    if tip is not None and tip_frac > 0 and p0 is not None:
        (x0, y0), (x1, y1) = p0, p1
        L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
        yy, xx = np.mgrid[0:t.h, 0:t.w]
        proj = ((xx + .5 - x0) * (x1 - x0) + (yy + .5 - y0) * (y1 - y0)) / L2
        tm = m & (proj > 1 - tip_frac)
        t.bevel(tm, tip, outline=False, light=(-1, -1), glow=glow, seed=seed + 5, grad=0)
        edge = tm & ~erode(m)
        t.c[edge] = tip[1]
        if glow: t.e[edge] = True


def angel(main, tip=None, glow=False, w=48, h=40, shaft=None, seed=0):
    """Engelsflügel (rechte Seite): Wurzel rechts oben, Spitze links unten."""
    t = Tex(w, h)
    sh = main
    lite = [mix(c, (255, 255, 255, 255), 0.12) for c in sh]
    arm = [(w - 1, 12), (w - 15, 4.5), (w - 30, 2), (w - 41, 4.5)]
    # Handschwingen: lang, fächern nach außen
    prim_tips = [(0.5, 15), (0.5, 23), (2.5, 30), (6.5, 35), (11.5, 38), (17, 39)]
    for i, tp in enumerate(prim_tips):
        s = i / (len(prim_tips) - 1)
        root = lerp(arm[3], arm[2], 0.15 + s * 0.85)
        root = (root[0] + 1, root[1] + 2.5)
        m = capsule_mask(t, root, tp, 4.6, 3.4, round_tip=0.35)
        paint_feather(t, m, sh, tip, 0.2, root, tp, glow, shaft, seed + i, soft=False)
    # Armschwingen (leicht versetzt)
    n = 7
    for i in range(n):
        s = i / (n - 1)
        root = lerp(arm[2], arm[0], 0.05 + s * 0.9)
        root = (root[0] - 1, root[1] + 4)
        tp = (22 + s * 22 - 1.5, h - 1.5 - s * 11 + (1 if i % 2 else -0.5))
        m = capsule_mask(t, root, tp, 5.0, 4.2, round_tip=0.4)
        paint_feather(t, m, sh, tip, 0.14, root, tp, glow, shaft, seed + 10 + i, soft=False)
    # Große Deckfedern
    n = 8
    for i in range(n):
        s = i / (n - 1)
        root = lerp(arm[3], arm[0], 0.05 + s * 0.95)
        root = (root[0] + 0.5, root[1] + 2)
        ln = 11 - abs(s - 0.35) * 6
        tp = (root[0] - 2.5, root[1] + ln)
        m = capsule_mask(t, root, tp, 5.0, 4.6, round_tip=0.5)
        paint_feather(t, m, lite, p0=root, p1=tp, seed=seed + 30 + i, soft=False)
    # Kleine Deckfedern
    n = 10
    for i in range(n):
        s = i / (n - 1)
        root = lerp(arm[3], arm[0], s)
        tp = (root[0] - 2, root[1] + 5.5)
        m = capsule_mask(t, root, tp, 4.4, 4.0, round_tip=0.55)
        paint_feather(t, m, [mix(c, (255, 255, 255, 255), 0.22) for c in sh], seed=seed + 50 + i, soft=False)
    # Vorderkante
    for a, b in zip(arm, arm[1:]):
        m = capsule_mask(t, a, b, 3.6, 3.2, round_tip=0.0)
        t.bevel(m, [mix(c, (255, 255, 255, 255), 0.3) for c in sh], outline="soft", grad=0)
    return t


def demon(mem, bone, claw, vein=None, w=46, h=42, seed=0, translucent=None):
    """Drachen-/Dämonenflügel (rechte Seite)."""
    t = Tex(w, h)
    root, elbow, wrist = (w - 1, 9), (w - 14, 2.5), (w - 27, 4.5)
    tips = [(1, 5), (2.5, 23), (9, 35), (21, 40.5), (w - 7, 31)]
    poly = [root, elbow, wrist, tips[0]]
    for a, b in zip(tips, tips[1:]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ctrl = lerp(mid, wrist, 0.3)
        for k in range(1, 8):
            poly.append(bez(a, ctrl, b, k / 8))
        poly.append(b)
    poly += [(w - 1, 20)]
    skin = t.poly(poly)
    t.bevel(skin, mem, outline=True, grad=3, noise=0.08, seed=seed)
    d = np.zeros((h, w))
    yy, xx = np.mgrid[0:h, 0:w]
    # Haut dunkler nahe der Finger (Falten)
    for i, tp in enumerate(tips):
        st = wrist if i < 4 else elbow
        near = t.line([st, tp], 3) & skin & ~t.line([st, tp], 1)
        t.c[near & erode(skin), :3] = (t.c[near & erode(skin), :3] * 0.82).astype(np.uint8)
    if translucent is not None:
        inner = skin & erode(erode(skin))
        t.c[inner, 3] = translucent
    if vein is not None:
        for i, tp in enumerate(tips[:-1]):
            a = lerp(wrist, tips[i], 0.25); b2 = lerp(tips[i], tips[i + 1], 0.5)
            v = t.line([a, lerp(a, b2, 0.8)], 1) & erode(skin)
            t.c[v] = vein; t.e[v] = True
    for i, tp in enumerate(tips):
        st = wrist if i < 4 else elbow
        f = capsule_mask(t, st, tp, 2.8, 1.5, round_tip=0.15)
        t.bevel(f, bone, outline=True, grad=0)
    for a, b, wd in [(root, elbow, 4.6), (elbow, wrist, 4.0)]:
        m = capsule_mask(t, a, b, wd, wd * 0.9, round_tip=0.0)
        t.bevel(m, bone, outline=True, grad=0)
    for cx, cy, dx in [(wrist[0] - 1, wrist[1] - 3, -1), (elbow[0], elbow[1] - 2.5, 1)]:
        c = t.poly([(cx + 2, cy + 3.5), (cx - 2 * dx, cy - 1), (cx - 0.5, cy + 4)])
        t.bevel(c, claw, outline=True, grad=0)
    return t


def split(t, x, overlap=1):
    """Teilt einen Flügel am Gelenk: innen (x >= x) und außen (x < x+overlap)."""
    a = Tex(t.w - x, t.h); a.c = t.c[:, x:].copy(); a.e = t.e[:, x:].copy()
    b = Tex(x + overlap, t.h); b.c = t.c[:, :x + overlap].copy(); b.e = t.e[:, :x + overlap].copy()
    return a, b


def butterfly(base, accent, edge, w=30, h=24, lower=False, seed=0):
    """Schmetterlingsflügel (rechte Seite, Wurzel rechts). lower=True: Hinterflügel."""
    t = Tex(w, h)
    if not lower:
        m = t.poly([(w, 6), (w - 3, 1), (w - 12, 0), (5, 1), (0, 6), (1, 14), (6, 20), (14, 23), (w - 6, 18), (w, 13)])
    else:
        m = t.poly([(w, 2), (w - 10, 0), (4, 4), (0, 10), (3, 18), (10, h), (18, h - 2), (w - 4, 14), (w, 8)])
    t.bevel(m, base, outline=True, grad=2, seed=seed)
    yy, xx = np.mgrid[0:h, 0:w]
    # Farbverlauf zum Rand
    rim = m & ~erode(erode(erode(m)))
    t.bevel(rim & erode(m), edge, outline=False, seed=seed + 3)
    # weiße Punkte am Rand
    rng = np.random.RandomState(seed + 9)
    pts = np.argwhere(rim & erode(m))
    for y, x in pts[rng.rand(len(pts)) < 0.12]:
        t.put(t.rect(x, y, 1, 1), (255, 255, 255, 255))
    # Augenfleck
    cx, cy = (w * 0.42, h * 0.45) if not lower else (w * 0.45, h * 0.55)
    t.put(t.ellipse(cx, cy, 3.2, 3.2) & m, edge[1])
    t.put(t.ellipse(cx, cy, 2.2, 2.2) & m, accent[4], glow=True)
    t.put(t.ellipse(cx, cy, 1.0, 1.0) & m, (255, 255, 255, 255), glow=True)
    # Adern
    for k in range(5):
        a = math.pi * (0.75 + k * 0.12) if not lower else math.pi * (0.85 + k * 0.1)
        x1, y1 = w + math.cos(a) * w * 1.2, (6 if not lower else 4) + math.sin(a) * h * 0.2 + (k - 2) * 3.2
        v = t.line([(w - 1, 6 if not lower else 4), (x1, y1 + k * 2)], 1) & erode(m)
        t.c[v] = edge[1]
    return t


def mech_blade(metal, light, L=36, wd=7, seed=0):
    t = Tex(wd, L)
    m = t.poly([(wd / 2, 0), (wd, 4), (wd, L - 6), (wd / 2, L), (0, L - 6), (0, 4)])
    t.bevel(m, metal, outline=True, grad=2, seed=seed)
    core = t.rect(wd // 2, 5, 1, L - 12) & m
    t.put(core, light[4], glow=True)
    for y in range(8, L - 6, 6):
        t.put(t.rect(1, y, wd - 2, 1) & erode(m), metal[1])
    t.put(t.rect(wd // 2 - 1, L - 7, 3, 2) & m, light[5], glow=True)
    return t


def crystal_shard(sh, L=26, wd=9):
    t = Tex(wd, L)
    m = t.poly([(wd / 2, 0), (wd, L * 0.3), (wd * 0.75, L), (wd * 0.25, L), (0, L * 0.3)])
    t.bevel(m, sh, outline=True, glow=True, grad=3)
    t.put(t.line([(wd / 2, 1), (wd / 2, L - 2)], 1) & m, sh[-1], glow=True)
    t.put(t.line([(wd / 2, 2), (1.5, L * 0.32)], 1) & erode(m), sh[-2], glow=True)
    return t


def fairy(base, sparkle, w=24, h=30, seed=0):
    t = Tex(w, h)
    up = t.ellipse(w * 0.5, h * 0.3, w * 0.5, h * 0.3)
    lo = t.ellipse(w * 0.62, h * 0.72, w * 0.36, h * 0.27)
    m = up | lo
    t.bevel(m, base, outline=False, grad=2, seed=seed)
    o = m & ~erode(m)
    t.put(o, base[-1])
    for k in range(5):
        v = t.line([(w - 1, h * 0.5), (k * 4 + 1, 2 + k * 6)], 1) & erode(m)
        t.c[v] = base[-1]
    t.c[m & erode(m), 3] = 200
    rng = np.random.RandomState(seed)
    pts = np.argwhere(erode(m))
    for y, x in pts[rng.rand(len(pts)) < 0.06]:
        t.put(t.rect(x, y, 1, 1), sparkle, glow=True)
    return t
