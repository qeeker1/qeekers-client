"""Trend-Emotes 2025/2026: eigene Bewegungen im Stil der Kurzvideo-Trends.

Eine Pose wird über Ziele im Raum beschrieben, die Winkel rechnet pose() aus (Einheit Pixel, x = links vom Spieler, z = vorne):
  hL/hR  Richtung der Hand ab Schulter (dx, dy, dz) oder P3(x, y, z) = Punkt, auf den die Hand zeigt (Hals = 0)
  L/R    Fußpunkt am Boden (x, z); die Figur sinkt so weit, dass der tiefere Fuß immer aufsteht
  kL/kR  statt Fußpunkt feste Winkel (Knie hoch, Tritt)
  b      Körper [vor/zurück, drehen, kippen]; Hüfte, Arme und Beine gehen mit
  x, z   Verschiebung der Figur, j Sprunghöhe, turn/lean/tilt Drehung der ganzen Figur
"""
import math
import numpy as np

D = math.pi / 180


class P3(tuple):
    def __new__(cls, x, y, z): return super().__new__(cls, (x, y, z))


def Rm(r):
    a, b, c = (v * D for v in r)
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def aim(d, prev):
    """Richtung -> Winkel [x, 0, z]; von zwei Lösungen die, die näher an der vorigen Pose liegt."""
    d = np.array(d, float); d /= np.linalg.norm(d)
    a = -math.degrees(math.asin(max(-1, min(1, d[2]))))
    c = prev[2] if math.hypot(d[0], d[1]) < 0.12 else math.degrees(math.atan2(d[0], -d[1]))
    best = None
    for A, C in ((a, c), (-180 - a, c + 180), (180 - a, c + 180)):
        for k in (-360, 0, 360):
            e = abs(A - prev[0]) + abs(C + k - prev[2]) + (60 if abs(C + k) > 200 or A < -215 or A > 95 else 0)
            if best is None or e < best[0]: best = (e, [A, 0, C + k])
    return best[1]


def pose(prev, b=(0, 0, 0), x=0, z=0, L=(2.2, 0), R=(-2.2, 0), hL=(0.12, -1, 0.05), hR=(-0.12, -1, 0.05), hd=(0, 0, 0), j=0, turn=0, lean=0, tilt=0, kL=None, kR=None, y=None):
    M = Rm(b); out = {"head": list(hd), "body": list(b)}
    low = []
    for key, hip, foot, k in (("legL", (1.9, -12, 0), L, kL), ("legR", (-1.9, -12, 0), R, kR)):
        h = M @ np.array(hip)
        if k is not None: out[key] = list(k); low.append((h + Rm(k) @ np.array([0, -12, 0]))[1]); continue
        dx, dz = foot[0] - x - h[0], foot[1] - z - h[2]
        n = math.hypot(dx, dz)
        if n > 9.5: dx, dz = dx * 9.5 / n, dz * 9.5 / n      # weiter reicht kein Bein
        dy = -math.sqrt(144 - dx * dx - dz * dz)
        out[key] = [-math.degrees(math.asin(dz / 12)), 0, math.degrees(math.atan2(dx, -dy))]
        low.append(h[1] + dy)
    for key, sh, h in (("armL", (5, -2, 0), hL), ("armR", (-5, -2, 0), hR)):
        d = np.array(h, float) - M @ np.array(sh) if isinstance(h, P3) else np.array(h, float)
        out[key] = aim(d, prev.get(key, [0, 0, 0]))
    out["y"] = round((-24 - min(low) if y is None else y) + j, 3)
    for n, v in (("x", x), ("z", z), ("turn", turn), ("lean", lean), ("tilt", tilt)):
        if v: out[n] = round(v, 3)
    return out


def flip(s):
    """Spiegelt eine Beschreibung links <-> rechts."""
    s = dict(s); o = {}
    m = lambda v: None if v is None else type(v)(-v[0], v[1], v[2]) if isinstance(v, P3) else (-v[0], *v[1:])
    for a, b in (("hL", "hR"), ("L", "R")):
        for p, q in ((a, b), (b, a)):
            if p in s: o[q] = m(s[p])
    for a, b in (("kL", "kR"), ("kR", "kL")):
        if s.get(a) is not None: o[b] = (s[a][0], -s[a][1], -s[a][2])
    for k in ("b", "hd"):
        if k in s: o[k] = (s[k][0], -s[k][1], -s[k][2])
    for k in ("x", "turn", "tilt"):
        if k in s: o[k] = -s[k]
    for k in ("z", "j", "lean", "y"):
        if k in s: o[k] = s[k]
    return o


def m(base, **kw): return {**base, **kw}


def seqs():
    """id -> (Name, Seltenheit, Preis, bpm, Schläge, Posen, Gesamtdrehung am Ende)"""
    T = {}
    # ---------- 2025 ----------
    # Sechs-Sieben: beide Hände wiegen ab, immer abwechselnd, dann doppelt so schnell
    u = dict(hL=(.35, .62, 1), hR=(-.35, -.42, 1), b=(-2, 6, 7), hd=(-4, 8, -9), L=(3.6, .5), R=(-3.6, -.5), x=-.7)
    d = flip(u); mid = dict(hL=(.3, .1, 1), hR=(-.3, .1, 1), L=(3.6, 0), R=(-3.6, 0), hd=(5, 0, 0))
    sh = dict(hL=(1, .1, .55), hR=(-1, .1, .55), b=(-7, 0, 0), hd=(-12, 0, 10), L=(4.5, 1), R=(-4.5, 1), j=.8)
    T["six-seven"] = ("Sechs-Sieben", "Legendär", 600, 116, 8, [u, u, d, d, u, u, d, d, u, d, u, d, mid, sh, m(sh, hd=(-12, 0, -10)), mid], 0)

    # Rattentanz: Beine kreuzen und springen auf, Arme schwingen gegen, am Ende einmal rum
    cr = dict(L=(-3.2, 2.2), R=(3.2, -2.2), hL=(-.65, -.75, .6), hR=(.65, -.75, .6), b=(6, 10, 0), hd=(6, -8, 4), j=.2)
    op = dict(L=(7, 0), R=(-7, 0), hL=(1, -.35, .1), hR=(-1, -.35, .1), b=(-4, 0, 0), hd=(-6, 0, 0), j=1.2)
    cr2 = flip(cr)
    T["criss-cross"] = ("Rattentanz", "Legendär", 600, 132, 16,
        [cr, op, cr2, op, cr, op, cr2, op, cr, op, cr2, op, m(cr, hL=(.2, 1, .1), hR=(-.2, 1, .1)), m(op, hL=(.8, .8, 0), hR=(-.8, .8, 0)), m(cr2, hL=(.2, 1, .1), hR=(-.2, 1, .1)), m(op, hL=(.8, .8, 0), hR=(-.8, .8, 0)),
         cr, op, cr2, op, cr, op, cr2, op, m(cr, turn=20), m(op, turn=90), m(cr2, turn=160), m(op, turn=230), m(cr, turn=300), m(op, turn=350), m(cr2, turn=360), m(op, turn=360)], 360)

    # Samba-Whisk: weiter Schritt zur Seite, anderer Fuß tippt hinten, Arme schwingen durch
    s0 = dict(x=0, L=(3, 0), R=(-3, 0), b=(3, 0, 0), hL=(.7, -.5, .6), hR=(-.7, -.5, .6))
    s1 = dict(x=5, L=(8.5, 0), R=(-1, 1), b=(2, -16, -9), hL=(1, .15, .25), hR=(.45, -.1, 1), hd=(-4, 16, 5), j=.7)
    s2 = dict(x=6.5, L=(8.5, 0), R=(9.5, -5), b=(5, -24, -13), hL=(1, .35, -.1), hR=(.7, .05, .9), hd=(-6, 26, 8))
    s3 = dict(x=5, L=(8, 1), R=(5, -2), b=(2, -10, 9), hL=(1, 0, .2), hR=(0, -.3, 1), hd=(-2, 12, -4), j=.4)
    f = [flip(q) for q in (s1, s2, s3)]
    sp = [dict(x=0, turn=t, L=(2.5, .5), R=(-2.5, -.5), b=(-3, 0, 0), hL=(.5, 1, .1), hR=(-.9, -.1, .3), hd=(-8, 0, 0), j=.5) for t in (60, 150, 250, 330)]
    T["samba-whisk"] = ("Samba-Whisk", "Mythisch", 850, 108, 16, [s0, s1, s2, s3, s0, *f, s0, s1, s2, s3, s0, *f, s0, s1, m(s2, hL=(.3, 1, .1)), s3, s0, f[0], m(f[1], hR=(-.3, 1, .1)), f[2], s0, *sp, m(s0, turn=360), m(s0, turn=360, j=.8), m(s0, turn=360)], 360)

    # Jumpstyle: vor, zurück, tippen, drehen – die Beine schießen hoch, Oberkörper bleibt locker
    k1 = dict(kR=(-68, 0, -4), L=(1.5, 0), b=(-10, 8, 0), hL=(.5, -.6, .6), hR=(-.6, -.75, -.4), hd=(6, -6, 0), j=1.6)
    kg = dict(L=(2, 1), R=(-2, -1), b=(3, 0, 0), hL=(.4, -.9, .2), hR=(-.4, -.9, .2), hd=(4, 0, 0))
    k2 = dict(kR=(52, 0, -6), L=(1.5, 0), b=(16, -8, 0), hL=(.6, -.7, -.4), hR=(-.5, -.5, .8), hd=(-10, 4, 0), j=1.6)
    k3 = dict(kL=(-35, 0, 42), R=(-1, 0), b=(0, -10, -10), hL=(.9, -.3, .2), hR=(-.9, -.4, 0), hd=(0, 8, 6), j=1.8)
    q = [k1, kg, k1, kg, k2, kg, k3, kg]
    T["jumpstyle"] = ("Jumpstyle", "Episch", 450, 150, 16, q + [flip(v) for v in q] + [m(v, turn=t) for v, t in zip(q, (30, 80, 120, 170, 210, 260, 300, 350))] + [m(flip(v), turn=360) for v in q], 360)

    # Hüft-Groove: große Hüftkreise, Hand am Kopf, dann Arme über Kopf kreuzen
    def hip(t, r=13): return (7 * math.cos(t), 0, r * math.sin(t))
    H = []
    for i in range(16):
        t = i / 8 * 2 * math.pi
        s = 1 if i < 8 else -1
        a = dict(b=hip(t), x=1.6 * math.sin(t), L=(3.8, 0), R=(-3.8, 0), hd=(-4, 6, -9 * math.sin(t)), hR=P3(-6.5, 5, 2), hL=(.9, -.7 + .3 * math.sin(t), .35))
        H.append(a if s > 0 else flip(a))
    up = [dict(b=hip(i / 4 * 2 * math.pi, 15), x=2 * math.sin(i / 4 * 2 * math.pi), L=(4, 0), R=(-4, 0), hL=(-.25 if i % 2 else .45, 1, .15), hR=(.25 if i % 2 else -.45, 1, .15), hd=(-12, 0, 10 * math.cos(i * math.pi / 2))) for i in range(12)]
    dn = [dict(b=(20, 0, 0), L=(5, 2), R=(-5, 2), hL=(.3, -.9, .8), hR=(-.3, -.9, .8), hd=(18, 0, 0)), dict(b=(26, 12, 0), L=(6, 2), R=(-6, 2), hL=(.5, -1, .5), hR=(-.2, -1, .7), hd=(10, 0, 12)), dict(b=(4, 0, 8), L=(4, 0), R=(-4, 0), hL=(1, -.1, .2), hR=(-1, -.1, .2), hd=(-14, 0, -8)), dict(b=(-9, 0, 0), L=(4, 1), R=(-4, 1), hL=(1, .5, .1), hR=(-1, .5, .1), hd=(-18, 0, 0))]
    T["hip-groove"] = ("Hüft-Groove", "Legendär", 600, 100, 16, H + up + dn, 0)

    # ---------- 2026 ----------
    # Strandparty: Hände hoch und winken, Sprung, Schwimmzüge, einmal drehen
    w1 = dict(x=-2.5, b=(0, 0, 10), L=(3.5, 0), R=(-5, 0), hL=(-.35, 1, .1), hR=(-.95, .75, .1), hd=(-10, 0, 10), j=.6)
    w2 = flip(w1); wm = dict(L=(3.8, 0), R=(-3.8, 0), hL=(.35, 1, .15), hR=(-.35, 1, .15), b=(4, 0, 0), hd=(2, 0, 0))
    jp = dict(kL=(-25, 0, 22), kR=(-25, 0, -22), hL=(.7, 1, 0), hR=(-.7, 1, 0), b=(-8, 0, 0), hd=(-16, 0, 0), j=5.5)
    cu = dict(L=(5, 3), R=(-5, 3), hL=(.5, -.7, -.6), hR=(-.5, -.7, -.6), b=(22, 0, 0), hd=(-6, 0, 0))
    c1 = dict(L=(3, -1.5), R=(-3, 1.5), b=(15, 14, 0), hL=(.2, .5, 1), hR=(-.5, -.4, -.9), hd=(-8, -10, 0))
    c1b = dict(L=(3, 0), R=(-3, 0), b=(15, 0, 0), hL=(.3, -.6, .8), hR=(-.4, 1, .2), hd=(-8, 0, 0))
    sw = [c1, c1b, flip(c1), flip(c1b)]
    T["beach-party"] = ("Strandparty", "Mythisch", 850, 126, 16, [w1, wm, w2, wm, w1, wm, w2, wm, w1, wm, w2, wm, cu, jp, cu, jp, *sw, *sw, *[m(wm, turn=t, j=.7) for t in (45, 135, 225, 315)], m(cu, turn=360), m(jp, turn=360), m(cu, turn=360), m(wm, turn=360)], 360)

    # Pssst: Finger an den Mund, schleichen, Finger wedelt „nein“, Schultern
    p1 = dict(hR=P3(-.5, 2.5, 7), hL=(.35, -.9, -.2), b=(6, 14, 4), hd=(6, -14, 6), L=(3, 2.5), R=(-3, -2), x=.8)
    p2 = m(p1, b=(10, 20, 4), hd=(10, -22, 10), x=1.6)
    wg = lambda s: dict(hR=(-.35 + .35 * s, .55, .9), hL=P3(6.5, -11, 1), b=(-3, 0, 5 * s), hd=(-3, 14 * s, 0), L=(4, 0), R=(-4, 0), x=-s)
    st = lambda s: m(dict(b=(14, 0, 0), hL=(.45, -.4, .85), hR=(-.45, -.4, .85), hd=(-8, 20, 0), kR=(-46, 0, 0), L=(1.5, 0)) if s > 0 else flip(dict(b=(14, 0, 0), hL=(.45, -.4, .85), hR=(-.45, -.4, .85), hd=(-8, 20, 0), kR=(-46, 0, 0), L=(1.5, 0))))
    g0 = dict(b=(16, 0, 0), hL=(.45, -.55, .8), hR=(-.45, -.55, .8), hd=(-6, 0, 0), L=(2.4, 2.5), R=(-2.4, -2.5))
    T["shush"] = ("Pssst!", "Episch", 450, 104, 16, [p1, p2, p1, p2, flip(p1), flip(p2), flip(p1), flip(p2), wg(1), wg(-1), wg(1), wg(-1), wg(1), wg(-1), sh, m(sh, hd=(-12, 0, -10)), st(1), g0, st(-1), g0, st(1), g0, st(-1), g0,
        m(p1, hL=P3(.5, 2.5, 7), b=(4, 0, 0), hd=(4, 0, 0)), m(p2, hL=P3(.5, 2.5, 7), b=(12, 0, 0), hd=(12, 0, 0), x=0), dict(hL=(1, .3, .4), hR=(-1, .3, .4), b=(-8, 0, 0), hd=(-12, 0, 0), j=1.6), dict(hL=(1, -.2, .3), hR=(-1, -.2, .3), hd=(0, 0, 0)), p1, p2, p1, p2], 0)

    # Zen: schwebt im Schneidersitz, Hände auf den Knien, atmet ruhig
    Z = []
    for i in range(16):
        t = i / 8 * math.pi
        arms = dict(hL=P3(8, -10.5, 8), hR=P3(-8, -10.5, 8)) if i < 9 or i > 14 else dict(hL=(.75, .75, .1), hR=(-.75, .75, .1)) if i in (9, 14) else dict(hL=P3(.4, 9.5, 1), hR=P3(-.4, 9.5, 1))
        Z.append(dict(kL=(-84, 0, 0 + 34), kR=(-80, 0, -34), y=-6 + 1.8 * math.sin(t), b=(3 + 2 * math.sin(t), 0, 0), hd=(9 + 4 * math.sin(t), 0, 0), turn=i * 22.5, **arms))
    T["zen"] = ("Zen-Jubel", "Mythisch", 850, 84, 16, Z, 360)

    # Geister-Gleiten: schwebt schräg von Seite zu Seite, Arme hängen vor
    G = []
    for i in range(16):
        t = i / 8 * math.pi; c, s = math.cos(t), math.sin(t)
        G.append(dict(x=9 * s, tilt=-13 * c, b=(10, 0, 5 * c), kL=(24 + 8 * s, 0, 3), kR=(18 - 8 * s, 0, -3), y=1.8 + .9 * math.cos(2 * t), hL=(.2, .05 + .25 * math.sin(2 * t), 1), hR=(-.2, .05 - .25 * math.sin(2 * t), 1), hd=(8, 16 * c, 14 * s), turn=0 if i < 9 else (i - 8) * 45))
    T["ghost-glide"] = ("Geister-Gleiten", "Mythisch", 850, 96, 16, G, 360)

    # Smooth Flow: Welle läuft durch den Körper, Arme ziehen weich nach
    F = []
    for i in range(32):
        t = i / 8 * 2 * math.pi; s, c = math.sin(t), math.cos(t); g = 1 if i < 16 else -1
        a = dict(b=(9 * math.sin(t - .6), 14 * math.sin(t / 2), 7 * s), x=2.6 * math.sin(t / 2), L=(4, 1.2 * c), R=(-4, -1.2 * c), hd=(-8 * math.sin(t - 1.4), 12 * math.sin(t / 2), -7 * s),
                 hL=(.7 + .3 * c, .15 + .6 * math.sin(t / 2), .7 - .3 * c), hR=(-.55 + .25 * c, -.45 + .35 * math.sin(t / 2 + 1.2), .8))
        F.append(a if g > 0 else flip(a))
    T["smooth-flow"] = ("Smooth Flow", "Legendär", 600, 94, 16, F, 0)

    # Kopfnicker: Arme verschränkt, Kopf nickt, dann lässig zeigen
    n1 = dict(hL=P3(-3, -5.5, 5.5), hR=P3(3, -6.5, 6), b=(-5, 0, 3), hd=(20, 0, 0), L=(4, 1), R=(-4, -1)); n0 = m(n1, b=(-9, 0, -1), hd=(-9, 0, 5))
    pt = dict(hR=(-.1, .12, 1), hL=P3(6, -11, 1), b=(-6, 18, -6), hd=(10, -8, 8), L=(5, 1), R=(-4, -1), x=-1); pt0 = m(pt, b=(-9, 24, -6), hd=(-6, -14, 8))
    T["head-nod"] = ("Kopfnicker", "Selten", 300, 88, 8, [n1, n0, n1, n0, n1, n0, n1, n0, pt, pt0, pt, pt0, flip(pt), flip(pt0), flip(pt), flip(pt0)], 0)

    # Einsamer Pinguin: watschelt im Kreis davon, bleibt stehen, schaut zurück
    N = []
    for i in range(32):
        walk = i < 24
        w = 1 if i % 2 else -1; k = min(i, 24) / 24; t = k * 2 * math.pi
        a = dict(hL=(.75, -.75, -.1), hR=(-.75, -.75, -.1), x=9 * math.sin(t), z=9 - 9 * math.cos(t) - 9, turn=90 + 360 * k)
        if walk: a |= dict(tilt=9 * w, b=(5, 0, 3 * w), hd=(3, 0, -6 * w), kL=(-20 * w, 0, 5), kR=(20 * w, 0, -5))
        else:
            h = [(6, 0, 0), (6, 0, 0), (0, 55, 4), (0, 62, 6), (0, 60, 5), (14, 10, 0), (20, 0, 0), (10, 0, 0)][i - 24]
            a |= dict(hd=h, b=(4 if i < 29 else 9, 0, 0), L=(2.2, 0), R=(-2.2, 0))
        a["turn"] -= 90
        N.append(a)
    T["lone-penguin"] = ("Einsamer Pinguin", "Legendär", 600, 100, 16, N, 360)

    # Laufsteg: Hand in die Hüfte, große Schritte, Pose, Drehung
    a1 = dict(x=-1.5, L=(1.2, 5), R=(-1.8, -4), b=(-4, 12, 9), hL=P3(8.5, -10, 0), hR=(-.35, -.8, .6), hd=(-6, -10, -6)); a2 = dict(x=1.5, L=(1.8, -4), R=(-1.2, 5), b=(-4, -12, -9), hL=P3(8.5, -10, 0), hR=(-.45, -.8, -.55), hd=(-6, 10, 6))
    ps = dict(L=(5.5, 1.5), R=(-2.5, -1), b=(-7, -14, -12), hR=P3(-6.5, 6, 0), hL=P3(8.5, -10, 0), hd=(-10, 16, 12), x=1)
    T["catwalk"] = ("Laufsteg", "Episch", 450, 120, 16, [a1, a2] * 4 + [ps, m(ps, hd=(-6, 24, 8)), ps, m(ps, hd=(-6, -10, 8))] + [flip(ps), m(flip(ps), hd=(-6, -24, -8)), flip(ps), m(flip(ps), hd=(-6, 10, -8))] + [m(v, turn=t) for v, t in zip([a1, a2] * 4, (30, 80, 130, 180, 230, 280, 330, 360))] + [m(ps, turn=360), m(ps, turn=360, hR=(-.2, 1, .1), j=.6), m(flip(ps), turn=360), m(flip(ps), turn=360, hL=(.2, 1, .1), j=.6), m(sh, turn=360), m(sh, turn=360, hd=(-12, 0, -10)), m(mid, turn=360), m(mid, turn=360)], 360)

    # Headspin: auf dem Kopf drehen, Beine auf und zu
    S = []
    for i in range(16):
        o = i % 4
        S.append(dict(lean=180, turn=i * 90, y=4.2, kL=(0, 0, (12, 48, 62, 40)[o]), kR=(0, 0, -(12, 48, 62, 40)[o]), hL=(1, .45, .5), hR=(-1, .45, .5), tilt=3 * math.sin(i * math.pi / 2)))
    T["headspin"] = ("Headspin", "Mythisch", 850, 128, 16, S, 1440)
    return T


def build():
    """-> Liste (id, Name, Seltenheit, Preis, bpm, Schläge, Frames)"""
    out = []
    for id_, (name, rar, price, bpm, beats, seq, total) in seqs().items():
        prev, fr = {}, []
        for r in range(2):               # zweiter Durchgang: Arme schließen sauber an das Ende an
            fr = []
            for s in seq: prev = pose(prev, **s); fr.append(prev)
        n, T = len(fr), beats * 60 / bpm
        frames = [{"t": round(i * T / n, 4), **f} for i, f in enumerate(fr)]
        frames.append({**frames[0], "t": round(T, 4), "turn": frames[0].get("turn", 0) + total})
        for k in ("armL", "armR"):       # letzte Pose = erste, aber ohne volle Umdrehung im Arm
            a, b = frames[-2][k], frames[-1][k]
            frames[-1][k] = [b[0], 0, b[2]]
        out.append((id_, name, rar, price, bpm, beats, frames))
    return out


def salto():
    """Rückwärtssalto, einmalig: ausholen, abspringen, einmal rum, landen, Jubel."""
    S = [(0, {}), (.28, dict(L=(3.5, 3.5), R=(-3.5, 3.5), b=(30, 0, 0), hL=(.3, -.6, -.9), hR=(-.3, -.6, -.9), hd=(-10, 0, 0))),
         (.5, dict(kL=(0, 0, 3), kR=(0, 0, -3), hL=(.2, 1, .2), hR=(-.2, 1, .2), hd=(-18, 0, 0), y=6, lean=-20)),
         (.68, dict(kL=(-95, 0, 6), kR=(-95, 0, -6), b=(16, 0, 0), hL=(.2, -.35, 1), hR=(-.2, -.35, 1), hd=(20, 0, 0), y=17, lean=-130)),
         (.86, dict(kL=(-95, 0, 6), kR=(-95, 0, -6), b=(16, 0, 0), hL=(.2, -.35, 1), hR=(-.2, -.35, 1), hd=(20, 0, 0), y=17, lean=-250)),
         (1.04, dict(kL=(-20, 0, 5), kR=(-20, 0, -5), hL=(.8, .2, .4), hR=(-.8, .2, .4), hd=(10, 0, 0), y=6, lean=-345)),
         (1.18, dict(L=(4, 4), R=(-4, 4), b=(32, 0, 0), hL=(.8, -.2, .7), hR=(-.8, -.2, .7), hd=(-14, 0, 0), lean=-360)),
         (1.5, dict(L=(3.5, 0), R=(-3.5, 0), b=(-8, 0, 0), hL=(.7, 1, 0), hR=(-.7, 1, 0), hd=(-14, 0, 0), lean=-360)),
         (2.1, dict(L=(3.5, 0), R=(-3.5, 0), b=(-6, 0, 3), hL=(.6, 1, .1), hR=(-.8, 1, 0), hd=(-12, 0, 6), lean=-360)), (2.5, dict(lean=-360))]
    prev, out = {}, []
    for t, s in S: prev = pose(prev, **s); out.append({"t": t, **prev})
    return out
