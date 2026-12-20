"""Rücken, Gesicht, Hand, Begleiter, Effekte (Textur-Modelle)."""
import json, math, os
import numpy as np
from qtex import Tex, Model, shades, rgb, mix, erode, dilate, face_flat, nb
from wingart import capsule_mask, lerp, bez

WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)
HERE = os.path.dirname(os.path.abspath(__file__))


def osc(axis, amp, speed, phase=0, **kw):
    """kw: shape ("flap"/"noise"), move (Amplitude beim Laufen), moveSpeed (Tempo beim Laufen)."""
    d = {"axis": axis, "amp": amp, "speed": speed, "phase": phase}
    d.update({k: v for k, v in kw.items() if v is not None})
    return d


def noise(axis, amp, speed, phase=0, **kw):
    return osc(axis, amp, speed, phase, shape="noise", **kw)


def flat(sh, **kw):
    return face_flat(sh, **kw)


def lighten(sh, k):
    return [mix(c, WHITE, k) for c in sh]


def solid(t):
    return np.ones((t.h, t.w), bool)


def from_ascii(rows, pal):
    h, w = len(rows), max(len(r) for r in rows)
    t = Tex(w, h)
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch in pal:
                col = pal[ch]
                glow = False
                if isinstance(col, tuple) and len(col) == 2 and isinstance(col[1], bool):
                    col, glow = col
                t.c[y, x] = col if len(col) == 4 else tuple(col) + (255,)
                t.e[y, x] = glow
    return t


def logo_tex(n, ring=WHITE, bolt=(255, 210, 40, 255), glow=True):
    grid = json.load(open(os.path.join(HERE, "logo_grid40.json")))
    t = Tex(n, n)
    for y in range(n):
        for x in range(n):
            votes = {}
            for yy in range(int(y * 40 / n), int((y + 1) * 40 / n)):
                for xx in range(int(x * 40 / n), int((x + 1) * 40 / n)):
                    ch = grid[yy][xx]
                    if ch != ".": votes[ch] = votes.get(ch, 0) + 1
            if votes:
                ch, cnt = max(votes.items(), key=lambda kv: kv[1])
                if cnt > (40 / n) ** 2 * 0.3:
                    t.c[y, x] = ring if ch == "#" else bolt
                    t.e[y, x] = glow and ch != "#"
    return t


# =====================================================================
# Rücken
# =====================================================================
def tail(m, fur, tip, segs=7, glow_tip=False, fluffy=True):
    # Wurzel: organisches Wedeln, beim Laufen stärker und angehoben
    root = m.group((0, -10.8, -1.8), rot=[-40, 0, 0], osc=[noise("y", 8, 0.9, move=0.5, moveSpeed=0.8), noise("x", 3, 0.6, 1.3, move=0.8)],
                   moveRot=[10, 0, 0])
    par = root; prev = 0
    sizes = [(2.4, 2.2), (3.4, 3.0), (4.4, 3.4), (4.8, 3.4), (4.4, 3.2), (3.4, 2.8), (2.2, 2.2)][:segs]
    for i, (w, ln) in enumerate(sizes):
        # jedes Glied folgt dem vorigen verzögert (Welle läuft zur Spitze)
        g = m.group((0, 0, -prev * 0.85), parent=par, rot=[(10 + i * 4) if i else 0, 0, 0],
                    osc=[noise("y", 3 + i * 0.8, 0.9, -0.75 * (i + 1), move=0.3, moveSpeed=0.8),
                         noise("x", 1.5 + i * 0.6, 0.6, 1.3 - 0.6 * (i + 1), move=0.8)] if i else None,
                    moveRot=[-7, 0, 0] if i else None)
        col = tip if i >= len(sizes) - 2 else fur
        m.cube(g, (-w / 2, -w / 2, -ln), (w, w, ln), flat(col, noise=0.35 if fluffy else 0.12, seed=i, glow=glow_tip and col is tip))
        par = g; prev = ln
    return root


def dragon_tail(m, scale, spike, tipc, glow=True):
    root = m.group((0, -10.8, -2.0), rot=[-28, 0, 0], osc=[noise("y", 10, 0.7, move=1.2, moveSpeed=0.7), noise("x", 3, 0.5, 2.0, move=1.0)],
                   moveRot=[16, 0, 0])
    par = root; prev = 0
    sizes = [(3.4, 3.2), (3.0, 3.2), (2.6, 3.2), (2.2, 3.0), (1.8, 3.0), (1.4, 2.8), (1.0, 2.6)]
    for i, (w, ln) in enumerate(sizes):
        g = m.group((0, 0, -prev), parent=par, rot=[7 if i else 0, 0, 0],
                    osc=[noise("y", 4 + i * 1.6, 0.7, -0.7 * (i + 1), move=1.2, moveSpeed=0.7),
                         noise("x", 1.2 + i * 0.5, 0.5, 2.0 - 0.6 * (i + 1), move=0.8)] if i else None)
        m.cube(g, (-w / 2, -w / 2, -ln), (w, w, ln), flat(scale, noise=0.2, seed=i))
        m.cube(g, (-0.3, w / 2 - 0.2, -ln * 0.7), (0.6, 0.9 + w * 0.25, ln * 0.4), flat(spike, glow=glow), rot=[-25, 0, 0])
        par = g; prev = ln
    tipg = m.group((0, 0, -prev), parent=par)
    t = Tex(12, 12)
    sp = t.poly([(6, 0), (12, 6), (6, 12), (0, 6)]) & ~t.poly([(6, 9), (9, 12), (3, 12)])
    t.bevel(sp, tipc, outline=True, glow=glow)
    g2 = m.group((0, 0, -2.4), parent=tipg, rot=[90, 0, 0])
    m.sprite(g2, t, (-3, 3, 0), 0.5, 0.6)
    return root


def katana_tex(blade, sheath, wrap, guard):
    rows = []
    L = 44
    t = Tex(8, L)
    # Griff
    t.bevel(t.rect(3, 0, 3, 10), wrap, outline=True)
    for y in range(1, 10, 2): t.put(t.rect(3, y, 3, 1), wrap[5])
    t.bevel(t.rect(1, 10, 7, 2), guard, outline=True)
    # Scheide
    sh = t.poly([(3, 12), (6, 12), (6, L - 3), (4.5, L), (3, L - 3)])
    t.bevel(sh, sheath, outline=True, grad=2)
    for y in (16, 26, 36): t.put(t.rect(3, y, 3, 1), guard[4])
    return t


def katana_back(m, *cols):
    # wippt beim Laufen leicht am Rücken mit
    g = m.group((0, -9.6, -2.6), rot=[0, 0, 40], osc=[noise("z", 0.6, 0.6, move=4, moveSpeed=3), osc("x", 0.3, 5, move=6)])
    t = katana_tex(*cols)
    m.sprite(g, t, (-2, 12, 0), 0.55, 0.8)
    return g


def flame_tex(core, mid, outer, w=10, h=14):
    t = Tex(w, h)
    o = t.poly([(w / 2, 0), (w * 0.85, h * 0.45), (w - 0.5, h * 0.75), (w / 2, h), (0.5, h * 0.75), (w * 0.15, h * 0.45)])
    t.put(o, outer, glow=True)
    mm = t.poly([(w / 2, h * 0.2), (w * 0.75, h * 0.55), (w * 0.72, h * 0.85), (w / 2, h - 1), (w * 0.28, h * 0.85), (w * 0.25, h * 0.55)])
    t.put(mm, mid, glow=True)
    c = t.ellipse(w / 2, h * 0.72, w * 0.16, h * 0.18)
    t.put(c, core, glow=True)
    return t


def jetpack(m, metal, stripe, flame):
    root = m.group((0, -2.0, -2.0))
    def tank(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(solid(t), metal, outline=False, noise=0.08, grad=2, base=3 if s in "fb" else 2)
        t.bevel(t.rect(0, ph // 2 - 1, pw, 3), stripe, outline=False)
        t.put(t.rect(0, 1, pw, 1), metal[-1])
        return t
    for x in (-3.8, 0.6):
        m.cube(root, (x, -8.5, -4.6), (3.2, 9.0, 3.2), {s: tank for s in "fblrtd"})
        m.cube(root, (x + 0.5, -10.0, -4.1), (2.2, 1.5, 2.2), flat(shades("#3a3d46")))
    m.cube(root, (-1.0, -7.0, -3.0), (2.0, 6.0, 1.2), flat(stripe))
    for x in (-2.2, 2.2):
        # Flammen flackern unruhig, beim Laufen wilder und nach hinten gezogen
        fg = m.group((x, -10.2, -3.0), parent=root, osc=[noise("x", 7, 6.0, x, move=1.2, moveSpeed=0.5), noise("z", 5, 7.5, 1.0 + x, move=1.0)],
                     moveRot=[-25, 0, 0], pulse=9.0)
        ft = flame_tex(*flame)
        ft.c = ft.c[::-1].copy(); ft.e = ft.e[::-1].copy()
        for k in range(2):
            g = m.group((0, 0, 0), parent=fg, rot=[0, 90 * k, 0])
            m.sprite(g, ft, (-2.5, 0, 0), 0.5, 0, edges=False)
    return root


def backpack(m, body, accent):
    root = m.group((0, -3.0, -2.0))
    def back(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(solid(t), body, outline=False, noise=0.12, grad=1)
        lg = logo_tex(min(pw, ph) - 4)
        x0, y0 = (pw - lg.w) // 2, (ph - lg.h) // 2 + 1
        a = lg.alpha()
        t.c[y0:y0 + lg.h, x0:x0 + lg.w][a] = lg.c[a]
        t.e[y0:y0 + lg.h, x0:x0 + lg.w][a] = lg.e[a]
        t.put(t.rect(0, 0, pw, 2), accent[4])
        return t
    m.cube(root, (-3.4, -7.5, -5.4), (6.8, 7.6, 3.4), {"b": back, "f": flat(body), "l": flat(body), "r": flat(body), "t": flat(accent), "d": flat(body)})
    m.cube(root, (-2.6, -7.3, -5.9), (5.2, 1.6, 0.5), flat(shades("#2a2a30"), noise=0.1))
    for x in (-3.0, 2.0):
        m.cube(root, (x, -6.5, -2.2), (1.0, 7.0, 0.4), flat(shades("#2a2a30")))
    return root


# =====================================================================
# Gesicht
# =====================================================================
def shades_face(m, frame, lens, shine=WHITE, gold=False):
    g = m.group((0, 0, 0))
    rows = [
        "LLLLLLLLLLLLLLLL",
        "L.ssBBBLLsBBBB.L",
        "..sBBBBLLsBBBB..",
        "..BBBBB..BBBBB..",
        "...BBB....BBB...",
    ]
    t = from_ascii(rows, {"L": frame, "B": lens, "s": shine})
    t2 = Tex(t.w * 2, t.h * 2)
    t2.c = np.repeat(np.repeat(t.c, 2, 0), 2, 1); t2.e = np.repeat(np.repeat(t.e, 2, 0), 2, 1)
    m.sprite(g, t, (-4.0, 5.6, 4.45), 0.5, 0.5)
    for side in (1, -1):
        m.cube(g, ((3.95 if side > 0 else -4.45), 5.0, 0.6), (0.5, 0.6, 3.9), flat(shades("#%02x%02x%02x" % frame[:3])))
    return g


def visor(m, body, light):
    g = m.group((0, 0, 0), pulse=2.4)
    def front(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(solid(t), body, outline=True)
        band = t.rect(2, 1, pw - 4, ph - 2)
        yy, xx = np.mgrid[0:ph, 0:pw]
        t.c[band] = light[3]
        t.e[band] = True
        sc = band & (xx % 4 == 0)
        t.c[sc] = light[5]
        t.put(t.rect(2, 1, pw - 4, 1), light[6], glow=True)
        return t
    def side(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), body, outline=True)
        t.put(t.rect(1, ph // 2, pw - 2, 1), light[4], glow=True)
        return t
    m.cube(g, (-4.6, 3.6, -4.6), (9.2, 2.6, 9.2), {"f": front, "l": side, "r": side, "b": side, "t": None, "d": None})
    return g


def gentleman(m):
    g = m.group((0, 0, 0))
    must = from_ascii([
        "..MMMM....MMMM..",
        ".MMMMMM..MMMMMM.",
        "MMM..MMMMMM..MMM",
        "MM............MM",
    ], {"M": (58, 36, 24, 255)})
    m.sprite(g, must, (-4.0, 2.4, 4.4), 0.5, 0.5)
    mono = Tex(9, 9)
    ring = mono.ellipse(4.5, 4.5, 4.3, 4.3) & ~mono.ellipse(4.5, 4.5, 3.1, 3.1)
    mono.bevel(ring, shades("#f0c14b", light=0.6), outline=False)
    glass = mono.ellipse(4.5, 4.5, 3.1, 3.1)
    mono.put(glass, (200, 230, 255, 110))
    mono.put(mono.rect(3, 2, 1, 2) & glass, (255, 255, 255, 200))
    m.sprite(g, mono, (-3.4, 5.9, 4.45), 0.5, 0.4)
    chain = m.group((-1.4, 3.6, 4.5), parent=g, rot=[0, 0, -15])
    m.cube(chain, (-0.15, -3.0, -0.1), (0.3, 3.0, 0.2), flat(shades("#f0c14b")))
    return g


def ninja_mask(m, cloth, trim):
    g = m.group((0, 0, 0))
    def f(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), cloth, outline=False, noise=0.15, grad=1)
        t.put(t.rect(0, 0, pw, 1), trim[4]); return t
    m.cube(g, (-4.4, -0.2, -4.4), (8.8, 3.6, 8.8), {"f": f, "l": f, "r": f, "b": f, "t": None, "d": flat(cloth)})
    knot = m.group((0, 2.0, -4.6), parent=g, osc=[noise("x", 8, 1.2, move=2.0, moveSpeed=1.0)], moveRot=[-30, 0, 0])
    for side in (1, -1):
        tg = m.group((side * 0.4, 0, -0.4), parent=knot, osc=[noise("z", side * 10, 1.4, side, move=1.5)])
        m.cube(tg, (-0.4, -3.5, -0.2), (0.8, 3.5, 0.3), flat(trim), rot=[0, 0, side * 14])
    return g


def clown_nose(m):
    g = m.group((0, 2.6, 4.2), bob={"amp": 0.15, "speed": 2.0})
    m.cube(g, (-1.0, 0, 0), (2.0, 2.0, 1.6), flat(shades("#ff2b3a", light=0.5), noise=0.05))
    return g


# =====================================================================
# Hand (rechter Arm: x -2..2, y 0..-12, Hand bei y -10..-12, vorne z+)
# =====================================================================
def held(m, tex, px=0.5, grip=3, tilt=50, bone="armR"):
    """Bild wird wie ein Minecraft-Item gehalten: Seitenansicht, Spitze nach vorne oben."""
    # leichtes Nachschwingen in der Hand, beim Laufen stärker
    g = m.group((0, -10.6, 0.4), bone=bone, rot=[tilt, 0, 0], osc=[noise("x", 2.5, 0.7, move=2.5, moveSpeed=2.0), noise("z", 1.5, 0.5, 1.7)])
    g2 = m.group((0, 0, 0), parent=g, rot=[0, 90, 0])
    m.sprite(g2, tex, (-tex.w * px / 2, (tex.h - grip) * px, 0), px, 0.7)
    return g


def sword_tex(blade, edge, guard, grip, pommel, L=26, glow=False, wide=3):
    t = Tex(9, L)
    cx = 4
    bl = t.poly([(cx - wide / 2 - 0.5, 7), (cx + wide / 2 + 0.5, 7), (cx + wide / 2 + 0.5, L - 4), (cx, L - 0.5), (cx - wide / 2 - 0.5, L - 4)])
    t.bevel(bl, blade, outline=True, glow=glow, grad=0)
    t.put(t.line([(cx, 8), (cx, L - 3)], 1) & erode(bl), edge[-1], glow=glow)
    t.bevel(t.rect(0, 5, 9, 2), guard, outline=True)
    t.bevel(t.rect(3, 1, 3, 4), grip, outline=True)
    for y in (2, 4): t.put(t.rect(3, y, 3, 1), grip[1])
    t.bevel(t.rect(3, 0, 3, 1), pommel, outline=False)
    t.c = t.c[::-1].copy(); t.e = t.e[::-1].copy()   # Spitze oben
    return t


def wand_tex(wood, star):
    t = Tex(9, 22)
    t.bevel(t.rect(3, 7, 3, 15), wood, outline=True, grad=0)
    for y in (10, 14, 18): t.put(t.rect(3, y, 3, 1), wood[5])
    st = t.poly([(4.5, 0), (5.7, 3), (9, 3.4), (6.4, 5.4), (7.3, 8.6), (4.5, 6.8), (1.7, 8.6), (2.6, 5.4), (0, 3.4), (3.3, 3)])
    t.bevel(st, star, outline=True, glow=True)
    return t


def lollipop_tex(a, b):
    t = Tex(12, 24)
    t.bevel(t.rect(5, 11, 2, 13), shades("#f4f4f8", light=0.5), outline=True)
    yy, xx = np.mgrid[0:12, 0:12]
    disc = t.ellipse(6, 6, 6, 6)
    ang = np.arctan2(yy[..., None].squeeze() + .5 - 6, xx + .5 - 6) if False else None
    sub = Tex(12, 12)
    d = sub.ellipse(6, 6, 6, 6)
    r = np.hypot(xx + .5 - 6, yy + .5 - 6); th = np.arctan2(yy + .5 - 6, xx + .5 - 6)
    sw = ((th + r * 0.9) % (math.pi / 2)) < math.pi / 4
    sub.bevel(d & sw, a, outline=False); sub.bevel(d & ~sw, b, outline=False)
    o = d & ~erode(d); sub.put(o, a[1])
    sub.put(sub.rect(3, 3, 2, 1) & d, WHITE)
    t.c[0:12] = np.where(sub.c[..., 3:4] > 0, sub.c, t.c[0:12])
    return t


def hammer_tex(head, handle, glow_c):
    t = Tex(14, 22)
    t.bevel(t.rect(6, 6, 2, 16), handle, outline=True)
    for y in (12, 16, 20): t.put(t.rect(6, y, 2, 1), handle[1])
    hm = t.rect(0, 0, 14, 7)
    t.bevel(hm, head, outline=True, grad=1)
    bolt = t.poly([(8, 1), (5, 4), (7, 4), (5.5, 6.5), (9.5, 2.8), (7.5, 2.8)])
    t.put(bolt & erode(hm), glow_c, glow=True)
    return t


# =====================================================================
# Begleiter (am Körper, schweben neben der Schulter)
# =====================================================================
BUDDY = (13.0, -2.0, -2.5)


def eyes_face(base, eye=(24, 22, 30, 255), blush=(255, 150, 170, 255), shine=True, mouth=None, eye_y=0.38, gap=0.22,
              ew=2, eh=3, glow_eyes=False, muzzle=None, nose=None):
    """Niedliches Gesicht: große Augen mit Glanzpunkt, Bäckchen, optional Schnauze/Nase."""
    def paint(pw, ph, s):
        t = Tex(pw, ph)
        t.bevel(solid(t), base, outline=False, noise=0.06, grad=1, rim=False, inner_shadow=False)
        t.put(t.rect(0, ph - 1, pw, 1), base[2])
        if muzzle is not None:
            mw, mh = int(pw * 0.5), int(ph * 0.3)
            t.put(t.rect((pw - mw) // 2, ph - mh - 1, mw, mh), muzzle)
        ey = int(round(ph * eye_y))
        for sx in (-1, 1):
            cx = pw / 2 + sx * pw * gap
            ex = int(round(cx - ew / 2))
            t.put(t.rect(ex, ey, ew, eh), eye, glow=glow_eyes)
            if shine: t.put(t.rect(ex + (ew - 1 if sx > 0 else 0), ey, 1, 1), WHITE, glow=glow_eyes)
            if blush is not None:
                bx = ex - 1 if sx < 0 else ex + ew - 1
                t.put(t.rect(bx, ey + eh + 1, 2, 1), blush)
        if nose is not None:
            t.put(t.rect(pw // 2 - 1, ey + eh, 2, 1), nose)
        if mouth is not None:
            my = ey + eh + 2
            t.put(t.rect(pw // 2 - 2, my, 1, 1), mouth); t.put(t.rect(pw // 2 + 1, my, 1, 1), mouth)
            t.put(t.rect(pw // 2 - 1, my + 1, 2, 1), mouth)
        return t
    return paint


def furry(sh):
    return flat(sh, noise=0.12)


def box6(front, other, top=None, bottom=None):
    return {"f": front, "b": other, "l": other, "r": other, "t": top or other, "d": bottom or other}


PLACE = "pet"   # "pet" = sitzt auf der Schulter, "buddy" = läuft hinter dir her, "float" = schwebt


def buddy_root(m, bob=1.2, speed=1.0, osc_z=5, scale=1.5, ground=3.6, flying=False):
    """Platzierung + Grundbewegung je nach Ort:
    pet   – sitzt auf der linken Schulter, atmet, schaut sich um, hält sich beim Laufen fest (wippt mit)
    buddy – steht hinter dir auf dem Boden; beim Laufen wippt der Körper im Schritttakt (Beine in den Tier-Funktionen)
    flying – schwebt mit unruhigem Gleiten und neigt sich beim Laufen nach vorne"""
    if PLACE == "pet":
        s = 0.72
        if flying:
            return m.group((8.2, 4.4, -0.8), rot=[0, -10, 0], scale=s, bob={"amp": 0.7, "speed": 1.1},
                           osc=[noise("z", 5, 0.5), noise("y", 12, 0.3, 1.0), noise("x", 3, 0.6, 2.0, move=2.0)], moveRot=[10, 0, 0])
        return m.group((6.0, 0.2 + ground * s, -0.4), rot=[0, -10, 0], scale=s, bob={"amp": 0.08, "speed": 1.3},
                       osc=[noise("y", 6, 0.25), osc("x", 1.2, 1.3), osc("z", 1, 5.0, move=4)])
    if PLACE == "buddy":
        s = 1.35
        if flying:
            return m.group((11.0, -11.0, -13.0), rot=[0, 8, 0], scale=s, bob={"amp": bob, "speed": speed},
                           osc=[noise("z", 6, 0.5), noise("y", 10, 0.3, 1.0), noise("x", 3, 0.6, 2.0)], moveRot=[16, 0, 0])
        # Rumpf-Wippen im Schritttakt (doppelte Beinfrequenz), nur beim Laufen deutlich
        return m.group((11.0, -24 + ground * s, -13.0), rot=[0, 8, 0], scale=s, bob={"amp": 0.08, "speed": 1.2},
                       osc=[osc("x", 0.4, 10, 0, move=6, moveSpeed=0.4), osc("z", 0.4, 5, 0, move=5, moveSpeed=0.4)], moveRot=[6, 0, 0])
    return m.group(BUDDY, rot=[0, -22, 0], scale=scale, bob={"amp": bob, "speed": speed},
                   osc=[osc("z", osc_z, speed * 0.8), osc("y", 8, speed * 0.5)])


def look(m, parent, pivot, amp_y=22, amp_x=7, seed=0.0):
    """Kopf schaut sich organisch um."""
    return m.group(pivot, parent=parent, osc=[noise("y", amp_y, 0.32, seed), noise("x", amp_x, 0.45, seed + 2.1), noise("z", 3, 0.4, seed + 4.0)])


def leg(m, parent, pivot, size, paint, phase, sit_rot=None):
    """Bein mit Drehpunkt an der Hüfte: Buddy läuft (gegenphasig), Pet sitzt."""
    w, h, d = size
    if PLACE == "pet":
        g = m.group(pivot, parent=parent, rot=sit_rot or [0, 0, 0])
    elif PLACE == "buddy":
        g = m.group(pivot, parent=parent, osc=[osc("x", 3, 5, phase, move=10, moveSpeed=0.4)])
    else:
        g = m.group(pivot, parent=parent, osc=[osc("x", 8, 1.2, phase)])
    m.cube(g, (-w / 2, -h, -d / 2), (w, h, d), paint)
    return g


def tail_chain(m, parent, pivot, sizes, paint_fn, base_rot=(-30, 0, 0), amp=10, speed=1.0, lift=18):
    """Organischer Schweif: Welle läuft mit Verzug zur Spitze, beim Laufen stärker und angehoben."""
    par = m.group(pivot, parent=parent, rot=list(base_rot), osc=[noise("y", amp, speed, move=1.0, moveSpeed=0.6), noise("x", amp * 0.25, speed * 0.7, 1.1)],
                  moveRot=[lift, 0, 0])
    prev = 0
    groups = []
    for i, (w, ln) in enumerate(sizes):
        g = m.group((0, 0, -prev), parent=par, rot=[8 if i else 0, 0, 0],
                    osc=[noise("y", amp * 0.6 + i * 2, speed, -0.8 * (i + 1), move=1.0, moveSpeed=0.6),
                         noise("x", 2 + i, speed * 0.7, 1.1 - 0.7 * (i + 1))] if i else None)
        m.cube(g, (-w / 2, -w / 2, -ln), (w, w, ln), paint_fn(i))
        groups.append(g)
        par = g; prev = ln
    return groups


def mini_dragon(m, body, belly, wing_m, wing_b, eye=(255, 210, 40, 255)):
    root = buddy_root(m, 1.4, 1.1, flying=True)
    m.cube(root, (-1.8, -2.4, -3.2), (3.6, 3.4, 4.2), box6(furry(body), furry(body), bottom=flat(belly)))
    m.cube(root, (-1.3, -2.45, -1.6), (2.6, 2.6, 2.6), {"f": flat(belly), "b": None, "l": None, "r": None, "t": None, "d": None})
    head = look(m, root, (0, 0.6, 0.6), 20, 8, 0.3)
    m.cube(head, (-2.6, 0, -2.2), (5.2, 4.6, 4.6), box6(eyes_face(body, eye=(24, 18, 20, 255), blush=(255, 120, 140, 255)), furry(body)))
    m.cube(head, (-1.6, 0.3, 2.4), (3.2, 1.8, 1.4), box6(eyes_face(belly, eye=(60, 20, 20, 255), eye_y=0.2, gap=0.25, ew=1, eh=1, shine=False, blush=None), flat(body), bottom=flat(belly)))
    for sx in (1, -1):
        hg = m.group((sx * 1.5, 4.6, -1.2), parent=head, rot=[-30, 0, -sx * 12])
        m.cube(hg, (-0.5, 0, -0.5), (1.0, 1.8, 1.0), flat(shades("#f0e6d6")))
        m.cube(hg, (-0.3, 1.8, -0.3), (0.6, 1.0, 0.6), flat(shades("#d8ccb8")))
    # Flügel mit Knochen
    wt = Tex(18, 14)
    sk = wt.poly([(18, 2), (10, 0), (1, 1), (3, 7), (6, 5.5), (8, 11), (11, 8), (14, 13.5), (18, 9)])
    wt.put(sk, wing_m[4]); wt.put(sk & ~erode(erode(sk)), wing_m[5])
    for tp in [(3, 7), (8, 11), (14, 13.5)]:
        wt.put(wt.line([(17, 1), tp], 1) & sk, wing_b[2])
    wt.put(wt.line([(17, 1), (1, 1)], 2), wing_b[3])
    wt.put(sk & ~erode(sk), wing_b[1])
    for sx in (1, -1):
        tt = wt if sx == 1 else Tex(18, 14)
        if sx == -1: tt.c = wt.c[:, ::-1].copy()
        # Flügelschlag: schneller Abschlag, langsamer Aufschlag; Handteil schwingt verzögert nach
        g = m.group((-sx * 1.2, 0.8, -1.2), parent=root, rot=[0, sx * 25, -sx * 10],
                    osc=[osc("z", -sx * 34, 2.6, 0, shape="flap", move=0.3, moveSpeed=0.5), osc("y", sx * 6, 2.6, 0.8, shape="flap")])
        m.sprite(g, tt, ((-9 if sx == 1 else 0), 1.6, 0), 0.5, 0.4)
    # kleine Beine baumeln im Flug
    for sx in (1, -1):
        for zz, ph in ((0.6, 0), (-2.4, 1.6)):
            lg = m.group((sx * 1.0, -2.2, zz), parent=root, osc=[noise("x", 10, 0.8, ph + sx)], rot=[20, 0, 0])
            m.cube(lg, (-0.45, -1.2, -0.45), (0.9, 1.2, 0.9), flat(belly))
    gs = tail_chain(m, root, (0, -1.2, -3.2), [(1.6, 2.0), (1.3, 2.0), (1.0, 2.0), (0.7, 2.0)], lambda i: flat(body), base_rot=(8, 0, 0), amp=14, speed=0.9, lift=-10)
    m.cube(gs[-1], (-0.9, -0.2, -3.2), (1.8, 0.4, 1.4), flat(wing_m))
    return root


def ghost(m, body, cheek, op=220):
    root = buddy_root(m, 1.6, 0.9, flying=True)
    def front(pw, ph, s):
        t = eyes_face(body, blush=cheek, eye_y=0.3, gap=0.2, eh=4, mouth=(40, 30, 50, 255))(pw, ph, s)
        yy, xx = np.mgrid[0:ph, 0:pw]
        t.c[(yy >= ph - 2) & ((xx // 2) % 2 == 0)] = CLEAR
        t.c[..., 3] = np.where(t.c[..., 3] > 0, op, 0)
        return t
    def side(pw, ph, s):
        t = flat(body, noise=0.05)(pw, ph, s)
        yy, xx = np.mgrid[0:ph, 0:pw]
        t.c[(yy >= ph - 2) & ((xx // 2) % 2 == 1)] = CLEAR
        t.c[..., 3] = np.where(t.c[..., 3] > 0, op, 0)
        return t
    body_g = m.group((0, 0, 0), parent=root, osc=[noise("z", 5, 0.6), noise("x", 4, 0.5, 1.4)])
    m.cube(body_g, (-3.0, -3.4, -3.0), (6.0, 6.8, 6.0), {"f": front, "b": side, "l": side, "r": side, "t": side, "d": None}, alpha=True)
    for sx in (1, -1):
        g = m.group((sx * 3.0, -1.0, 0.5), parent=body_g, osc=[noise("z", sx * 24, 1.1, sx * 1.3), noise("x", 14, 0.8, sx * 2.0, move=1.5)])
        m.cube(g, ((0 if sx > 0 else -1.4), -0.7, -0.7), (1.4, 1.4, 1.4), side, alpha=True)
    return root


def bee(m):
    root = buddy_root(m, 1.0, 1.6, osc_z=8, flying=True)
    Y, B = shades("#ffc21a", light=0.5), shades("#2a2420")
    def stripes(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), Y, outline=False, noise=0.08, grad=1, rim=False, inner_shadow=False)
        yy, xx = np.mgrid[0:ph, 0:pw]
        pos = xx if s in "lr" else yy
        n = pw if s in "lr" else ph
        band = ((pos * 3 // max(1, n)) == 1) | ((pos * 6 // max(1, n)) == 5)
        if s == "r": band = band[:, ::-1]
        t.c[band] = B[3]
        return t
    face = eyes_face(Y, eye=(24, 20, 26, 255), eye_y=0.3, gap=0.22, eh=3, mouth=(60, 30, 20, 255))
    bd = m.group((0, 0, 0), parent=root, osc=[noise("x", 4, 0.7), noise("z", 4, 0.9, 1.0)])
    m.cube(bd, (-2.6, -2.4, -3.6), (5.2, 4.8, 6.4), {"f": face, "b": flat(B), "l": stripes, "r": stripes, "t": stripes, "d": stripes})
    stg = m.group((0, -0.2, -3.6), parent=bd, osc=[noise("x", 10, 1.3)])
    m.cube(stg, (-0.4, -0.4, -1.0), (0.8, 0.8, 1.0), flat(B))
    for sx in (1, -1):
        an = m.group((sx * 1.2, 2.4, 2.0), parent=bd, rot=[-25, 0, sx * 15], osc=[noise("x", 12, 1.5, sx), noise("z", sx * 8, 1.2, sx * 2)])
        m.cube(an, (-0.25, 0, -0.25), (0.5, 1.8, 0.5), flat(B))
        wt = Tex(10, 12)
        wm = wt.ellipse(5, 6, 5, 6)
        wt.put(wm, (225, 242, 255, 150)); wt.put(wm & ~erode(wm), (255, 255, 255, 230))
        wt.put(wt.line([(5, 11), (5, 2)], 1) & wm, (200, 225, 245, 200))
        g = m.group((sx * 0.9, 2.4, -0.8), parent=bd, rot=[0, 0, -sx * 20], osc=[osc("z", -sx * 34, 11.0, 0, shape="flap", moveSpeed=0.3)])
        m.sprite(g, wt, ((0 if sx > 0 else -5), 6, 0), 0.5, 0, edges=False)
    return root


def slime(m, inner, outer):
    root = buddy_root(m, 1.8, 1.4, osc_z=3, ground=3.6)
    # Hüpfen: hoch/runter mit leichtem Nach-vorne-Kippen beim Absprung (Squash-Gefühl)
    hop = m.group((0, -3.6, 0), parent=root, bob={"amp": 0.9 if PLACE == "buddy" else 0.35, "speed": 2.2 if PLACE == "buddy" else 1.6},
                  osc=[osc("x", 4, 2.2, 0.8, move=1.5), noise("z", 3, 0.6)])
    root = m.group((0, 3.6, 0), parent=hop, osc=[noise("y", 8, 0.3)])
    m.cube(root, (-1.8, -2.6, -1.8), (3.6, 3.6, 3.6), box6(eyes_face(inner, eye=(16, 40, 16, 255), eye_y=0.2, gap=0.24, ew=2, eh=2, mouth=(16, 40, 16, 255), blush=None), flat(inner)))
    def gel(pw, ph, s):
        t = flat(outer, noise=0.04)(pw, ph, s)
        t.c[..., 3] = 150
        t.put(t.rect(1, 1, 3, 1), (255, 255, 255, 210)); t.put(t.rect(1, 2, 1, 2), (255, 255, 255, 210))
        return t
    m.cube(root, (-3.2, -3.6, -3.2), (6.4, 6.4, 6.4), gel, alpha=True)
    return root


def axolotl(m, body, gill):
    root = buddy_root(m, 1.1, 1.0, ground=2.4)
    # Körper schlängelt sich beim Laufen leicht
    bd = m.group((0, 0, 0), parent=root, osc=[osc("y", 2, 5, 0, move=4, moveSpeed=0.4)])
    m.cube(bd, (-1.8, -1.6, -3.6), (3.6, 2.6, 5.0), box6(flat(body), flat(body), bottom=flat(lighten(body, 0.2))))
    head = look(m, bd, (0, 0, 1.2), 16, 6, 0.7)
    m.cube(head, (-2.6, -1.8, 0), (5.2, 3.6, 3.6), box6(eyes_face(body, eye=(20, 20, 26, 255), eye_y=0.25, gap=0.3, ew=2, eh=2, mouth=shades("#c2407a")[2]), flat(body)))
    for sx in (1, -1):
        for j, (y, rz) in enumerate([(1.6, 40), (0.4, 8), (-0.8, -25)]):
            g = m.group((sx * 2.6, y, 1.4), parent=head, rot=[0, 0, sx * rz], osc=[noise("z", sx * 12, 1.3, j * 1.7 + sx), noise("y", 6, 0.9, j)])
            m.cube(g, ((0 if sx > 0 else -2.0), -0.35, -0.35), (2.0, 0.7, 0.7), flat(gill))
            m.cube(g, ((1.4 if sx > 0 else -2.0), 0.35, -0.35), (0.6, 0.6, 0.7), flat(lighten(gill, 0.2)))
        # Beine paddeln diagonal gegenphasig
        leg(m, bd, (sx * 1.6, -1.6, 0.9), (1.0, 0.8, 1.0), flat(body), 0 if sx > 0 else math.pi, sit_rot=[0, 0, sx * 30])
        leg(m, bd, (sx * 1.6, -1.6, -2.5), (1.0, 0.8, 1.0), flat(body), math.pi if sx > 0 else 0, sit_rot=[0, 0, sx * 30])
    tl = m.group((0, -0.4, -3.6), parent=bd, osc=[noise("y", 22, 1.0, move=0.8, moveSpeed=0.6)])
    m.cube(tl, (-0.3, -1.2, -3.4), (0.6, 2.6, 3.4), flat(body))
    return root


def fox(m, fur, light, dark):
    root = buddy_root(m, 1.0, 1.0, ground=4.2)
    m.cube(root, (-1.8, -2.6, -3.4), (3.6, 3.0, 4.6), box6(furry(fur), furry(fur), bottom=flat(light)))
    m.cube(root, (-1.2, -2.0, 0.9), (2.4, 2.2, 0.6), flat(light))   # helle Brust
    head = look(m, root, (0, 0.2, 0.8), 24, 8, 0.0)
    m.cube(head, (-2.6, -0.2, -2.0), (5.2, 4.2, 4.2), box6(eyes_face(fur, eye=(26, 20, 20, 255), muzzle=light[4], nose=dark[1], eye_y=0.32, gap=0.24), furry(fur)))
    m.cube(head, (-1.2, 0.0, 2.2), (2.4, 1.4, 1.2), box6(flat(light), flat(light), top=flat(light)))
    m.cube(head, (-0.4, 0.9, 3.3), (0.8, 0.6, 0.3), flat(dark))
    for sx in (1, -1):
        # Ohren zucken unruhig, jedes für sich
        eg = m.group((sx * 1.6, 4.0, -0.4), parent=head, rot=[0, 0, -sx * 8], osc=[noise("z", sx * 7, 1.9, sx * 2.3), noise("x", 6, 1.4, sx)])
        m.cube(eg, (-0.8, 0, -0.4), (1.6, 1.8, 0.8), flat(fur))
        m.cube(eg, (-0.4, 1.8, -0.3), (0.8, 0.8, 0.6), flat(dark))
    # Trab: diagonale Beinpaare gegenphasig; Pet sitzt (Hinterbeine angewinkelt)
    for sx in (1, -1):
        leg(m, root, (sx * 1.1, -2.4, 0.6), (1.0, 1.8, 1.0), flat(dark), 0 if sx > 0 else math.pi, sit_rot=[0, 0, 0])
        leg(m, root, (sx * 1.1, -2.4, -2.6), (1.0, 1.8, 1.0), flat(dark), math.pi if sx > 0 else 0, sit_rot=[-80, 0, 0])
    gs = tail_chain(m, root, (0, -1.0, -3.4), [(2.2, 1.8), (2.4, 1.8), (2.0, 1.6), (1.6, 1.4)],
                    lambda i: furry(light) if i == 3 else furry(fur), base_rot=(-30, 0, 0), amp=14, speed=1.0, lift=24)
    return root


def cat(m, fur, light, eye=(110, 220, 90, 255)):
    root = buddy_root(m, 0.9, 1.0, ground=4.0)
    m.cube(root, (-1.6, -2.6, -3.4), (3.2, 2.8, 4.6), box6(furry(fur), furry(fur), bottom=flat(light)))
    head = look(m, root, (0, 0.0, 0.8), 26, 9, 1.7)
    m.cube(head, (-2.4, -0.2, -1.8), (4.8, 4.0, 3.8), box6(eyes_face(fur, eye=eye, glow_eyes=False, nose=(255, 140, 170, 255), muzzle=light[4], eye_y=0.3, gap=0.24), furry(fur)))
    for sx in (1, -1):
        eg = m.group((sx * 1.5, 3.8, 0.4), parent=head, osc=[noise("z", sx * 9, 2.1, sx * 1.5), noise("y", sx * 6, 1.5, sx)])
        m.cube(eg, (-0.7, 0, -0.4), (1.4, 1.4, 0.8), flat(fur))
        m.cube(eg, (-0.4, 0.2, 0.41), (0.8, 0.8, 0.01), {"f": flat(shades("#ff9ec0")), "b": None, "l": None, "r": None, "t": None, "d": None})
    for sx in (1, -1):
        leg(m, root, (sx * 0.9, -2.4, 0.8), (0.9, 1.6, 0.9), flat(light), 0 if sx > 0 else math.pi, sit_rot=[0, 0, 0])
        leg(m, root, (sx * 0.9, -2.4, -2.4), (0.9, 1.6, 0.9), flat(light), math.pi if sx > 0 else 0, sit_rot=[-80, 0, 0])
    # Katzenschweif: hoch aufgestellt, Spitze kringelt sich
    tail_chain(m, root, (0, -0.6, -3.4), [(1.0, 2.0), (1.0, 2.0), (0.9, 2.0), (0.8, 1.6)],
               lambda i: flat(light) if i == 3 else flat(fur), base_rot=(-55, 0, 0), amp=10, speed=0.7, lift=-10)
    return root


def drone(m, body, light, rotor):
    root = buddy_root(m, 1.0, 1.2, osc_z=4, flying=True)
    root = m.group((0, 0, 0), parent=root, osc=[noise("x", 6, 0.7), noise("z", 6, 0.8, 1.5)])   # Stabilisierung gegen Wind
    def face(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), body, outline=True)
        ring = t.ellipse(pw / 2, ph / 2, pw * 0.32, ph * 0.32)
        t.put(ring, (16, 16, 20, 255))
        t.put(t.ellipse(pw / 2, ph / 2, pw * 0.18, ph * 0.18), light[4], glow=True)
        t.put(t.rect(int(pw / 2) - 1, int(ph / 2) - 1, 1, 1), WHITE, glow=True)
        return t
    m.cube(root, (-2.2, -1.6, -2.2), (4.4, 3.2, 4.4), {"f": face, "b": flat(body), "l": flat(body), "r": flat(body), "t": flat(body), "d": flat(light, glow=True)})
    for k, (dx, dz) in enumerate([(1, 1), (-1, 1), (1, -1), (-1, -1)]):
        arm = m.group((dx * 2.2, 0.6, dz * 2.2), parent=root, rot=[0, 45 * (1 if dx * dz > 0 else -1), 0])
        m.cube(arm, (-0.4, -0.3, -0.4), (0.8, 0.6, 0.8), flat(body))
        rot = m.group((0, 0.5, 0), parent=arm, spin=1440 * (1 if k % 2 else -1), osc=[noise("x", 3, 3, k)])
        m.cube(rot, (-1.8, 0, -0.3), (3.6, 0.2, 0.6), flat(rotor))
        m.cube(rot, (-0.3, 0, -1.8), (0.6, 0.2, 3.6), flat(rotor))
    return root


def mini_qeeker(m, skin_c=None):
    """Kleiner Würfel-qeeker: weißer Kopf mit Smiley (wie sein Skin)."""
    root = buddy_root(m, 1.2, 1.0, ground=4.9)
    Wt = shades("#f4f4f8", light=0.5)
    def face(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), Wt, outline=False, noise=0.05)
        e = (18, 18, 22, 255)
        t.put(t.rect(int(pw * 0.28), int(ph * 0.3), 2, 2), e)
        t.put(t.rect(int(pw * 0.62), int(ph * 0.3), 2, 2), e)
        for x, y in [(0.25, 0.6), (0.33, 0.68), (0.42, 0.72), (0.5, 0.72), (0.58, 0.72), (0.66, 0.68), (0.73, 0.6)]:
            t.put(t.rect(int(pw * x), int(ph * y), 1, 1), e)
        return t
    hd = look(m, root, (0, -0.5, 0), 18, 7, 2.5)
    m.cube(hd, (-2.5, 0, -2.5), (5, 5, 5), {"f": face, "b": flat(Wt), "l": flat(Wt), "r": flat(Wt), "t": flat(Wt), "d": flat(Wt)})
    dark = shades("#1c1c22")
    m.cube(root, (-1.6, -3.5, -1.0), (3.2, 3.0, 2.0), flat(dark))
    lg = logo_tex(6)
    g = m.group((0, 0, 0), parent=root)
    m.sprite(g, lg, (-0.75, -1.2, 1.05), 0.25, 0.1, edges=False)
    # Beine (gegenphasig) und Arme (gegen die Beine) wie ein kleiner Spieler
    for sx in (1, -1):
        leg(m, root, (sx * 0.8, -3.5, 0), (1.4, 1.4, 1.4), flat(shades("#26262c")), 0 if sx > 0 else math.pi, sit_rot=[-90, 0, 0])
        if PLACE == "buddy":
            ag = m.group((sx * 2.0, -0.7, 0), parent=root, osc=[osc("x", 3, 5, math.pi if sx > 0 else 0, move=8, moveSpeed=0.4), noise("z", sx * 3, 0.5)])
        else:
            ag = m.group((sx * 2.0, -0.7, 0), parent=root, osc=[noise("z", sx * 6, 0.6, sx), noise("x", 8, 0.5, sx * 2)])
        m.cube(ag, (-0.6, -2.4, -0.6), (1.2, 2.4, 1.2), flat(Wt))
    return root


# =====================================================================
# Effekte
# =====================================================================
def rune_circle(m, col, col2, R=13.0, n=None):
    """Leuchtender Runenkreis unter den Füßen (dreht sich)."""
    root = m.group((0, -23.7, 0), pulse=1.2, bob={"amp": 0.12, "speed": 0.8})
    sp = m.group((0, 0, 0), parent=root, spin=24, osc=[noise("x", 1.2, 0.3), noise("z", 1.2, 0.35, 1.5)])
    fl = m.group((0, 0, 0), parent=sp, rot=[-90, 0, 0])
    N = n or 64
    t = Tex(N, N)
    c = N / 2
    yy, xx = np.mgrid[0:N, 0:N]
    r = np.hypot(xx + .5 - c, yy + .5 - c); th = np.arctan2(yy + .5 - c, xx + .5 - c)
    a1 = (r > c - 2) & (r <= c - 0.5)
    a2 = (r > c - 7) & (r <= c - 6)
    a3 = (r > c * 0.42) & (r <= c * 0.42 + 1)
    t.put(a1 | a2 | a3, col, glow=True)
    # Runen zwischen den Ringen
    rng = np.random.RandomState(7)
    for k in range(12):
        ang = k / 12 * 2 * math.pi
        rx, ry = c + math.cos(ang) * (c - 4), c + math.sin(ang) * (c - 4)
        pat = rng.rand(3, 3) > 0.45
        for i in range(3):
            for j in range(3):
                if pat[j, i]: t.put(t.rect(int(rx - 1 + i), int(ry - 1 + j), 1, 1), col2, glow=True)
    # Stern (Hexagramm)
    pts = [(c + math.cos(k * math.pi / 3 - math.pi / 2) * (c - 7), c + math.sin(k * math.pi / 3 - math.pi / 2) * (c - 7)) for k in range(6)]
    for tri in (pts[0::2], pts[1::2]):
        for a, b in zip(tri, tri[1:] + tri[:1]):
            t.put(t.line([a, b], 1), col2, glow=True)
    t.c[..., 3] = np.where(t.c[..., 3] > 0, 235, 0)
    px = R * 2 / N
    m.sprite(fl, t, (-R, R, 0), px, 0, edges=False)
    return root


def crystal_tex(sh):
    t = Tex(8, 16)
    m_ = t.poly([(4, 0), (8, 5), (6, 16), (2, 16), (0, 5)])
    t.bevel(m_, sh, outline=True, glow=True)
    t.put(t.line([(4, 1), (4, 14)], 1) & m_, sh[-1], glow=True)
    return t


def orbit_crystals(m, sh, n=3, r=10, y=-5.0):
    root = m.group((0, y, 0), spin=50, pulse=1.6)
    t = crystal_tex(sh)
    for k in range(n):
        g = m.group((0, 0, 0), parent=root, rot=[0, 360 / n * k, 0])
        g2 = m.group((r, 0, 0), parent=g, bob={"amp": 1.2, "speed": 1.4 + k * 0.2}, spin=-140,
                     osc=[noise("x", 12, 0.5, k * 2.1), noise("z", 10, 0.4, k * 1.3)])
        for j in range(2):
            g3 = m.group((0, 0, 0), parent=g2, rot=[0, 90 * j, 0])
            m.sprite(g3, t, (-2, 4, 0), 0.5, 0.6)
    return root


def orbit_swords(m, tex, n=4, r=9, y=-3.0):
    root = m.group((0, y, 0), spin=-40)
    for k in range(n):
        g = m.group((0, 0, 0), parent=root, rot=[0, 360 / n * k, 0])
        g2 = m.group((0, 0, r), parent=g, rot=[180, 90, 0], bob={"amp": 0.8, "speed": 1.2 + k * 0.15},
                     osc=[noise("x", 6, 0.5, k * 1.7), noise("z", 5, 0.45, k * 2.3)])
        m.sprite(g2, tex, (-tex.w * 0.25, tex.h * 0.25, 0), 0.5, 0.6)
    return root


def floating_logo(m, y=13.5):
    root = m.group((0, y, 0), bone="head", bob={"amp": 0.6, "speed": 1.0}, spin=60, pulse=1.5, osc=[noise("x", 8, 0.4), noise("z", 8, 0.35, 1.9)])
    t = logo_tex(20)
    m.sprite(root, t, (-5, 5, 0), 0.5, 1.0)
    return root
