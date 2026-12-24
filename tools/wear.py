"""Neue Kategorien: Mützen, Kristallhörner, Bandanas, Schuhe, Anzüge, Schilde, Overlays, Auren (Textur-Modelle).
Knochen: head (x -4..4, y 0..8, z -4..4), body (x -4..4, y 0..-12, z -2..2), armL/armR + legL/legR (x -2..2, y 0..-12, z -2..2)."""
import math
import numpy as np
from qtex import Tex, Model, shades, rgb, mix, erode, dilate, face_flat, face_tex, nb
from wingart import capsule_mask, lerp

WHITE = (255, 255, 255, 255)
CLEAR = (0, 0, 0, 0)


def osc(axis, amp, speed, phase=0, **kw):
    """kw: shape ("flap" | "noise"), move (stärker beim Laufen), moveSpeed (schneller beim Laufen)."""
    d = {"axis": axis, "amp": round(float(amp), 2), "speed": round(float(speed), 3), "phase": round(float(phase), 3)}
    d.update({k: (round(float(v), 3) if not isinstance(v, str) else v) for k, v in kw.items()})
    return d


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
    # Spitze gibt leicht nach, der Bommel schwingt verzögert hinterher und weht beim Laufen nach hinten
    top = m.group((0, 5.0, 0), parent=root, osc=[osc("z", 2.5, 0.7, 0, shape="noise", move=1.5), osc("x", 2, 0.55, 1, shape="noise", move=1.5)],
                  moveRot=[-6, 0, 0])
    m.cube(top, (-3.2, 0, -3.2), (6.4, 1.2, 6.4), knit_faces(sh, [], 2))
    pomg = m.group((0, 1.0, 0), parent=top, osc=[osc("z", 7, 0.7, -0.9, shape="noise", move=1.8, moveSpeed=0.6),
                                                 osc("x", 6, 0.55, 0.1, shape="noise", move=1.8, moveSpeed=0.6)], moveRot=[-14, 0, 0])
    m.cube(pomg, (-1.6, 0, -1.6), (3.2, 3.0, 3.2), flat(pom, noise=0.35, seed=4))
    if flaps:
        for sx in (1, -1):
            fg = m.group((sx * 4.7, 0.4, 0), parent=root, moveRot=[10, 0, sx * 4],
                         osc=[osc("z", sx * 3, 0.6, sx, shape="noise", move=1.5), osc("x", 3, 0.5, sx + 1, shape="noise", move=2)])
            m.cube(fg, ((-0.3 if sx > 0 else -0.6), -4.2, -1.8), (0.9, 4.4, 3.6), knit_faces(bands[0][2], [], 8))
            # Kordel + Quaste: zwei Glieder, jedes mit mehr Verzug (wie ein Pendel)
            tg = m.group((sx * 0.1, -4.2, 0), parent=fg, moveRot=[22, 0, 0],
                         osc=[osc("z", sx * 9, 0.75, sx - 0.8, shape="noise", move=1.6, moveSpeed=0.5), osc("x", 8, 0.6, sx, shape="noise", move=2)])
            m.cube(tg, (-0.4, -1.6, -0.4), (0.8, 1.6, 0.8), flat(pom, noise=0.3))
            tg2 = m.group((0, -1.6, 0), parent=tg, moveRot=[14, 0, 0],
                          osc=[osc("z", sx * 12, 0.75, sx - 1.7, shape="noise", move=1.6, moveSpeed=0.5), osc("x", 10, 0.6, sx - 0.9, shape="noise", move=2)])
            m.cube(tg2, (-0.4, -1.4, -0.4), (0.8, 1.4, 0.8), flat(pom, noise=0.3))
            m.cube(tg2, (-0.9, -3.0, -0.9), (1.8, 1.8, 1.8), flat(pom, noise=0.35))
    return root


def crystal_horns(m, sh):
    root = m.group((0, 7.2, 0))
    for sx in (1, -1):
        base = m.group((sx * 2.4, 0.4, 0.8), parent=root, rot=[-14, 0, -sx * 18])
        m.cube(base, (-1.3, -0.6, -1.3), (2.6, 1.4, 2.6), flat(shades("#2a2a30"), noise=0.2))
        par, prev = base, 0.6
        for i, (w, ln) in enumerate([(2.0, 2.2), (1.6, 2.0), (1.1, 1.8)]):
            g = m.group((0, prev, 0), parent=par, rot=[-6, 0, -sx * 6], pulse=0.9 + i * 0.35)
            m.cube(g, (-w / 2, 0, -w / 2), (w, ln, w), flat(sh, glow=i > 0, noise=0.1, seed=i))
            par, prev = g, ln
        tip = m.group((0, prev, 0), parent=par, pulse=2.6 + (0.4 if sx > 0 else 0))
        m.cube(tip, (-0.35, 0, -0.35), (0.7, 1.1, 0.7), flat(shades("#ffffff", light=0.3), glow=True))
    return root


def snow_halo(m, col):
    float_g = m.group((0, 11.5, 0), bob={"amp": 0.45, "speed": 0.8},
                      osc=[osc("x", 6, 0.35, 0, shape="noise"), osc("z", 5, 0.3, 1.7, shape="noise")], moveRot=[-10, 0, 0])
    root = m.group((0, 0, 0), parent=float_g, pulse=1.3, spin=24)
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
        g = m.group((0, -1.4, 2.6), parent=root, rot=[8, 0, 0], moveRot=[-12, 0, 0],
                    osc=[osc("x", 4, 0.6, 0, shape="noise", move=1.5, moveSpeed=0.8), osc("z", 3, 0.45, 1, shape="noise", move=1.2)])
        m.sprite(g, tri, (-3.5, 0, 0), 0.5, 0.4)
        return root
    knot = m.group((0, 1.0, -4.6), parent=root)
    m.cube(knot, (-0.8, -0.8, -0.8), (1.6, 1.6, 1.0), flat(cloth))
    for sx in (1, -1):
        # Stoffenden: drei Glieder, jedes schwingt etwas später (Welle), beim Laufen flattern sie nach hinten
        par = m.group((sx * 0.4, -0.3, -0.6), parent=knot, rot=[18, 0, sx * 20], moveRot=[35, 0, sx * 8],
                      osc=[osc("x", 6, 0.7, sx, shape="noise", move=2.2, moveSpeed=1.2), osc("z", sx * 4, 0.55, sx + 1, shape="noise", move=1.5)])
        for j, ln in enumerate((1.9, 1.7, 1.5)):
            g = par if j == 0 else m.group((0, -prev, 0), parent=par, moveRot=[12, 0, 0],
                                           osc=[osc("x", 7 + j * 3, 0.7, sx - j * 0.8, shape="noise", move=2.2, moveSpeed=1.2),
                                                osc("z", sx * (4 + j * 2), 0.55, sx + 1 - j * 0.8, shape="noise", move=1.5)])
            m.cube(g, (-0.6 + j * 0.05, -ln, -0.25), (1.2 - j * 0.1, ln, 0.5), face, sides="fblrd" if j == 2 else "fblr")
            par, prev = g, ln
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
    g = m.group((2.7, -6.5, 0), bone="armL", rot=[0, 90, 0],
                osc=[osc("x", 2.5, 0.6, 0, shape="noise", move=1.5), osc("z", 1.5, 0.5, 1.3, shape="noise", move=1.5)])
    m.sprite(g, tex, (-4.5, 5.5, 0), 0.5, 1.0)
    return g


# =====================================================================
# Overlays (durchsichtige Hülle über dem ganzen Körper)
# =====================================================================
ALL = [("head", (-4, 0, -4), (8, 8, 8)), ("body", (-4, -12, -2), (8, 12, 4)), ("armL", (-2, -12, -2), (4, 12, 4)),
       ("armR", (-2, -12, -2), (4, 12, 4)), ("legL", (-2, -12, -2), (4, 12, 4)), ("legR", (-2, -12, -2), (4, 12, 4))]


def glint(m, col, alpha=70, edge_alpha=190, stripe=True):
    for i, (bone, frm, size) in enumerate(ALL):
        g = m.group((0, 0, 0), bone=bone, pulse=1.0 + i * 0.13)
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
        g = m.group((0, 0, 0), bone=bone, pulse=1.8 + i * 0.27)
        def face(pw, ph, s, i=i):
            t = Tex(pw, ph)
            t.c[:] = (*col[:3], 28)
            r = np.random.RandomState(i * 7 + ord(s))
            for _ in range(max(1, pw * ph // 40)):
                x, y = r.randint(1, max(2, pw - 1)), r.randint(1, max(2, ph - 1))
                for dx, dy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
                    if 0 <= x + dx < pw and 0 <= y + dy < ph:
                        t.c[y + dy, x + dx] = (255, 255, 255, 215); t.e[y + dy, x + dx] = (dx, dy) == (0, 0)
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


def _pal(col):
    """Aus einer Farbe: Umriss, dunkel, Grund, hell, weiß."""
    col = tuple(col[:3]) + (255,)
    return {"O": mix(col, (10, 8, 14, 255), 0.62), "D": mix(col, (10, 8, 14, 255), 0.28), "B": col,
            "L": mix(col, WHITE, 0.45), "W": WHITE}


def _tpl(rows, pal, glow=True, outline_glow=False):
    p = {k: (v, glow if k != "O" else outline_glow) for k, v in pal.items()}
    return spr(rows, p)


def obj_snowflake(col):
    pal = {"O": (110, 170, 230, 255), "D": (150, 205, 245, 255), "B": (200, 235, 255, 255), "L": (235, 250, 255, 255), "W": WHITE}
    return _tpl([".....W.....",
                 "..W..L..W..",
                 "...L.B.L...",
                 "....LBL....",
                 ".L..BBB..L.",
                 "WLBBBWBBBLW",
                 ".L..BBB..L.",
                 "....LBL....",
                 "...L.B.L...",
                 "..W..L..W..",
                 ".....W....."], pal, glow=True, outline_glow=True)


def obj_heart(col):
    return _tpl([".OOO.OOO.",
                 "OLLBOBBBO",
                 "OLWBBBBDO",
                 "OBBBBBBDO",
                 ".OBBBBDO.",
                 "..OBBDO..",
                 "...ODO...",
                 "....O...."], _pal(col))


def obj_star(col):
    return _tpl(["....O....",
                 "...OLO...",
                 "...OLO...",
                 "OOOLWBOOO",
                 "OLLWWBBDO",
                 ".OBBBBDO.",
                 ".OBBOBDO.",
                 "OBDO.ODBO",
                 "OOO...OOO"], _pal(col))


def obj_moon(col):
    return _tpl(["...OOOO..",
                 "..OLLO...",
                 ".OLBO....",
                 ".OBBO....",
                 ".OBBO....",
                 ".OBBBO...",
                 "..OBBDOOO",
                 "...OBDDO.",
                 "....OOO.."], _pal(col))


def obj_note(col):
    return _tpl(["...OOOO",
                 "...OBLO",
                 "...OBOO",
                 "...OB..",
                 "...OB..",
                 ".OOOB..",
                 "OLLBBO.",
                 "OLBBDO.",
                 ".OOOO.."], _pal(col))


def obj_bolt(col):
    return _tpl(["...OOOO",
                 "..OLBO.",
                 "..OLO..",
                 ".OLBO..",
                 "OLWBOOO",
                 "OOOBBDO",
                 "..OBDO.",
                 "..OBO..",
                 ".OBO...",
                 ".OO...."], _pal(col))


def obj_leaf(a, b):
    pa = _pal(a)
    pal = {"O": (pa["O"], False), "A": (tuple(a[:3]) + (255,), False), "L": (pa["L"], False), "Y": (tuple(b[:3]) + (255,), False)}
    return spr(["......OOO",
                "....OOLAO",
                "..OOLAYAO",
                ".OLAAYAAO",
                "OLAAYAAO.",
                "OAAYAAO..",
                "OAYOOO...",
                "Y........"], pal)


def obj_petal(a, b):
    pa = _pal(a)
    pal = {"O": (pa["O"], False), "A": (tuple(a[:3]) + (255,), False), "Y": (pa["D"], False), "W": ((255, 240, 150, 255), True),
           "L": (tuple(b[:3]) + (255,), False)}
    return spr(["..O.O..",
                ".OLOLO.",
                "OALYLAO",
                ".OYWYO.",
                "OALYLAO",
                ".OAOAO.",
                "..O.O.."], pal)


def obj_gem(a, b):
    pa = _pal(a)
    pal = {"O": (pa["O"], False), "D": (pa["D"], True), "B": (tuple(a[:3]) + (255,), True), "L": (tuple(b[:3]) + (255,), True), "W": (WHITE, True)}
    return spr([".OOOOOO.",
                "OLWLBBDO",
                "OOOOOOOO",
                "OLBBBBDO",
                ".OLBBDO.",
                "..OLDO..",
                "...OO..."], pal)


def obj_bill(a, b):
    pa = _pal(a)
    pal = {"O": (pa["O"], False), "A": (tuple(a[:3]) + (255,), False), "Y": (tuple(b[:3]) + (255,), False), "W": (pa["L"], False)}
    return spr(["OOOOOOOOOOOOO",
                "OAAAAAAAAAAAO",
                "OAYYAAOAAYYAO",
                "OAYAAOWOAAYAO",
                "OAYYAAOAAYYAO",
                "OAAAAAAAAAAAO",
                "OOOOOOOOOOOOO"], pal)


def obj_rune(col):
    pa = _pal(col)
    pal = {"O": (pa["D"], True), "B": (pa["L"], True), "W": (WHITE, True)}
    return spr(["OOOOOOO",
                "OBBBOBO",
                "OBOOOBO",
                "OBBWBBO",
                "OBOOOBO",
                "OBOBBBO",
                "OOOOOOO"], pal)


def obj_sparkle(col):
    pa = _pal(col)
    pal = {"B": (pa["L"], True), "W": (WHITE, True), "D": (tuple(col[:3]) + (255,), True)}
    return spr(["..D..", "..B..", "DBWBD", "..B..", "..D.."], pal)


def obj_pearl(col):
    """Runde Perle mit Glanzpunkt."""
    return _tpl(["..OOOO..",
                 ".OLLBBO.",
                 "OLWLBBDO",
                 "OLLBBBDO",
                 "OBBBBDDO",
                 "OBBBDDDO",
                 ".ODDDDO.",
                 "..OOOO.."], _pal(col))


def obj_chip(col):
    pa = _pal(col)
    pal = {"O": (pa["O"], False), "B": (pa["B"], False), "D": (pa["D"], False), "W": (WHITE, False), "L": (pa["L"], False)}
    return spr(["...OOOO...",
                "..OWBBWO..",
                ".OBBDDBBO.",
                "OWBDLLDBWO",
                "OBDLWLLDBO",
                "OBDLLLLDBO",
                "OWBDLLDBWO",
                ".OBBDDBBO.",
                "..OWBBWO..",
                "...OOOO..."], pal)


def obj_orb(col):
    return _tpl(["...OOO...",
                 ".OOLLLOO.",
                 ".OLWWLBO.",
                 "OLWWLBBDO",
                 "OLLLBBBDO",
                 "OBBBBBDDO",
                 ".OBBBDDO.",
                 ".OODDDOO.",
                 "...OOO..."], _pal(col))


def obj_rod(col):
    pa = _pal(col)
    pal = {"O": (pa["O"], True), "B": (pa["B"], True), "L": (pa["L"], True), "W": (WHITE, True), "D": (pa["D"], True)}
    return spr(["OOO",
                "OWO",
                "LBD",
                "OOO",
                "LBD",
                "LWD",
                "OOO",
                "LBD",
                "LBD",
                "OOO",
                "LWD",
                "LBD",
                "OOO"], pal)


def obj_wing(col, edge):
    pa = _pal(col)
    pal = {"O": (tuple(edge[:3]) + (255,), True), "B": (tuple(col[:3]) + (255,), True), "L": (pa["L"], True), "W": (WHITE, True), "D": (pa["D"], True)}
    return spr(["OOOO...",
                "OLWBOO.",
                "OLBBBBO",
                "OBBDBBO",
                ".OBBDO.",
                ".OBBO..",
                "OBBDO..",
                "OBDO...",
                ".OO...."], pal)


def butterfly_pair(m, parent, col, edge, speed=5.5, phase=0.0):
    """Echter Flügelschlag: schneller Abschlag, langsamer Aufschlag."""
    w = obj_wing(col, edge)
    m.cube(parent, (-0.2, -1.8, -0.2), (0.4, 3.0, 0.4), flat([tuple(edge[:3]) + (255,)] * 7))
    for sx in (1, -1):
        tt = w if sx == 1 else Tex(w.w, w.h)
        if sx == -1: tt.c = w.c[:, ::-1].copy(); tt.e = w.e[:, ::-1].copy()
        g = m.group((0, 0, 0), parent=parent, rot=[0, sx * -20, 0], osc=[osc("y", sx * 55, speed, phase, shape="flap")])
        m.sprite(g, tt, ((-w.w * 0.5 if sx == 1 else 0), 2.0, 0), 0.5, 0, edges=False)


FALLING = ("flake", "leaf", "petal", "bill")   # rieseln von oben herab
RISING = ("heart", "note")                      # steigen sanft auf


OBJ = {}   # Art -> Bau-Funktion(m, gruppe, farbe, nummer), wird von meister.py gefüllt


def aura(m, kind, cols, n=6, r=(9, 12), ys=(-20, 2), spin=40, size=0.75, sparkle=None, tumble=True, seed=1):
    """Schwebende Objekte um den Spieler – je nach Art fallend, steigend oder auf wackelnden Bahnen fliegend."""
    rng = np.random.RandomState(seed)
    root = m.group((0, 0, 0))
    field = m.group((0, 0, 0), parent=root, spin=spin * 0.18 if kind in FALLING + RISING else 0)

    # größer, näher am Körper, vom Kopf bis zu den Knien verteilt, nicht zu viele
    if r[1] > 10: r = (7.5, 10.0)
    if tuple(ys) == (-20, 2): ys = (-17, 5)
    firefly = kind == "cube" and size < 0.4
    if not firefly: n = min(n + 2, 7 if kind in ("heart", "bolt", "star", "gem", "cube") else 10)   # aufwendige Teile: weniger davon (FPS)

    def cross(g, t, px, planes=2, thick=0.0):
        for j in range(planes):
            g2 = m.group((0, 0, 0), parent=g, rot=[0, 180 / planes * j, 0])
            m.sprite(g2, t, (-t.w * px / 2, t.h * px / 2, 0), px, thick, edges=thick > 0)

    def content(g1, k, c):
        if firefly and "firefly" in OBJ: return OBJ["firefly"](m, g1, c, k)
        if not firefly and kind in OBJ: return OBJ[kind](m, g1, c, k)      # richtig modellierte Teile aus meister.py
        if firefly:
            col = c[3]
            m.cube(g1, (-0.35, -0.35, -0.35), (0.7, 0.7, 0.7), flat([col] * 7, glow=True))
            m.cube(g1, (-0.8, -0.8, -0.8), (1.6, 1.6, 1.6), {s_: (lambda pw, ph, s__, col=col: _glowface(pw, ph, col)) for s_ in "fblrtd"}, alpha=True)
        elif kind == "cube":
            cross(g1, obj_pearl(c[3]), 0.55, planes=3)
        elif kind == "rod":
            rt = obj_rod(c[4])
            m.cube(g1, (-0.6, -3.6, -0.6), (1.2, 7.2, 1.2), {s_: (face_tex(rt) if s_ in "fblr" else flat(c, glow=True)) for s_ in "fblrtd"})
        elif kind == "chip":
            g2 = m.group((0, 0, 0), parent=g1)
            t = obj_chip(c[3])
            m.sprite(g2, t, (-t.w * 0.26, t.h * 0.26, 0), 0.52, 0.9)
        elif kind == "butterfly":
            butterfly_pair(m, g1, c[4], c[1], speed=rng.uniform(4.5, 6.5), phase=rng.uniform(0, 6))
        elif kind == "orb":
            # leuchtender Kern + weicher Schein + Schweif aus kleiner werdenden Kugeln
            def core(pw, ph, s_, c=c):
                t = Tex(pw, ph); t.c[:] = c[4]; t.e[:] = True
                t.c[1:-1, 1:-1] = c[6]
                t.c[2:-2, 2:-2] = (255, 255, 255, 255)
                return t
            for a_, b_, c_ in ((1.6, 1.0, 1.0), (1.0, 1.6, 1.0), (1.0, 1.0, 1.6)): m.cube(g1, (-a_, -b_, -c_), (2 * a_, 2 * b_, 2 * c_), core)
            N_ = 26; gl = Tex(N_, N_); yy, xx = np.mgrid[0:N_, 0:N_]; rr = np.hypot(xx - N_ / 2 + .5, yy - N_ / 2 + .5) / (N_ / 2)
            gl.c[:] = c[4]; gl.c[..., 3] = (np.clip(1 - rr, 0, 1) ** 1.4 * 190).astype(np.uint8); gl.e[:] = gl.c[..., 3] > 12; gl.c[~gl.e] = CLEAR
            cross(g1, gl, 0.3, planes=3)
            for j, (dz, sz) in enumerate([(3.0, 2.0), (5.2, 1.5), (7.0, 1.0), (8.4, 0.6)]):
                m.cube(g1, (-sz / 2, -sz / 2, dz - sz / 2), (sz, sz, sz), flat([c[min(6, 5 - j // 2)]] * 7, glow=True, noise=0))
        else:
            t = c
            px = {"flake": 0.55, "bill": 0.55, "petal": 0.6, "leaf": 0.68, "rune": 0.62}.get(kind, 0.66)
            if kind in ("flake", "gem", "star"):
                cross(g1, t, px, planes=2)
            else:
                g2 = m.group((0, 0, 0), parent=g1)
                m.sprite(g2, t, (-t.w * px / 2, t.h * px / 2, 0), px, 0.4)

    for k in range(n):
        c = cols[k % len(cols)]
        ang = 360 / n * k + rng.uniform(-20, 20)
        rad = rng.uniform(*r)
        if kind in FALLING or kind in RISING:
            # Fallen/Steigen mit Wiederholung, dazu seitliches Pendeln (Taumeln) und Drehen
            span = (ys[1] - ys[0]) + 10
            rising = kind in RISING
            sp = rng.uniform(1.6, 2.6) if rising else {"flake": rng.uniform(2.0, 3.2), "leaf": rng.uniform(2.4, 3.4),
                                                       "petal": rng.uniform(2.6, 3.6), "bill": rng.uniform(3.0, 4.2)}[kind]
            g0 = m.group((0, (ys[0] - 4) if rising else (ys[1] + 6), 0), parent=field, rot=[0, ang, 0])
            gf = m.group((rad, 0, 0), parent=g0, fall={"dist": round(float(span), 2), "speed": round(float(-sp if rising else sp), 2),
                                                       "phase": round(float(rng.uniform(0, 1)), 3)})
            # Pendel: Drehpunkt schwingt, das Objekt hängt 1,8 daneben → seitliches Hin-und-her-Gleiten
            gp = m.group((0, 0, 0), parent=gf, osc=[osc("y", rng.uniform(35, 70), rng.uniform(0.35, 0.6), rng.uniform(0, 6), shape="noise")])
            flutter = {"flake": [osc("z", 20, 0.4, k, shape="noise")],
                       "leaf": [osc("x", 70, 0.9, k, shape="noise"), osc("z", 45, 0.7, k + 1, shape="noise")],
                       "petal": [osc("x", 60, 1.1, k, shape="noise"), osc("z", 50, 0.8, k + 2, shape="noise")],
                       "bill": [osc("x", 75, 1.6, k, shape="noise"), osc("z", 30, 1.2, k + 1, shape="noise")],
                       "heart": [osc("z", 14, 0.7, k, shape="noise")],
                       "note": [osc("z", 18, 0.9, k, shape="noise")]}[kind]
            g1 = m.group((1.8, 0, 0), parent=gp, osc=flutter, spin=float(rng.choice([-1, 1]) * (60 if kind == "flake" else 0)),
                         pulse=rng.uniform(1.5, 3) if kind in ("flake", "heart", "note") else None)
            content(g1, k, c)
            continue
        # Fliegen: Bahn kippt und wackelt organisch, Höhe schwankt, eigene Drehung
        y = ys[0] + (ys[1] - ys[0]) * ((k * 0.618 + rng.uniform(-0.08, 0.08)) % 1)
        direction = -1 if (kind == "orb" and k % 2) else 1
        sp = spin * rng.uniform(0.6, 1.25) * direction
        g0 = m.group((0, y, 0), parent=field, rot=[0, ang, 0], spin=sp)
        tilt = m.group((0, 0, 0), parent=g0, osc=[osc("x", rng.uniform(8, 16), rng.uniform(0.25, 0.45), rng.uniform(0, 6), shape="noise"),
                                                     osc("z", rng.uniform(6, 14), rng.uniform(0.2, 0.4), rng.uniform(0, 6), shape="noise")])
        # Radius schwankt über ein kleines Pendel
        gr = m.group((rad, 0, 0), parent=tilt, bob={"amp": rng.uniform(0.6, 1.4), "speed": rng.uniform(0.5, 0.9)},
                     osc=[osc("y", rng.uniform(15, 30), rng.uniform(0.3, 0.5), rng.uniform(0, 6), shape="noise")])
        selfmove = {
            "cube": [osc("x", 40, 0.35, k, shape="noise"), osc("z", 30, 0.3, k + 2, shape="noise")],
            "chip": [osc("x", 160, 0.4, k, shape="noise"), osc("z", 40, 0.5, k + 1, shape="noise")],
            "rod": [osc("z", 10, 0.5, k, shape="noise")],
            "butterfly": [osc("z", 18, 0.9, k, shape="noise"), osc("x", 10, 0.7, k + 1, shape="noise")],
            "orb": [],
            "star": [osc("z", 25, 0.6, k, shape="noise")],
            "gem": [osc("x", 20, 0.5, k, shape="noise")],
            "bolt": [osc("z", 12, 1.6, k, shape="noise")],
            "rune": [],
        }.get(kind, [osc("z", 15, 0.6, k, shape="noise")] if tumble else [])
        selfspin = {"cube": 50, "chip": 0, "rod": 70, "star": 80, "gem": 90, "rune": 0, "orb": 0, "butterfly": 0}.get(kind, 0)
        pulse = {"bolt": rng.uniform(5, 8), "rune": rng.uniform(1.2, 2.0), "orb": rng.uniform(2.5, 3.5), "star": rng.uniform(2, 3.5),
                 "gem": rng.uniform(1.5, 2.5)}.get(kind, rng.uniform(1.2, 2.0))
        g1 = m.group((0, 0, 0), parent=gr, osc=selfmove, spin=selfspin * float(rng.choice([-1, 1])), pulse=pulse)
        if kind == "butterfly":
            # Körper schaut in Flugrichtung und neigt sich in die Kurve
            g1b = m.group((0, 0, 0), parent=g1, rot=[0, 0, -12 * direction], scale=1.35)
            content(g1b, k, c)
        else:
            content(g1, k, c)
    if sparkle is not None:
        # wenige, schöne Funkel-Sterne, die langsam aufsteigen und blinken
        st = obj_sparkle(tuple(sparkle[:3]) + (255,))
        for k in range(6):
            g0 = m.group((0, rng.uniform(-20, 2), 0), parent=root, rot=[0, rng.uniform(0, 360), 0], spin=spin * rng.uniform(0.15, 0.4))
            gf = m.group((rng.uniform(6, 10), 0, 0), parent=g0, fall={"dist": 10.0, "speed": round(float(-rng.uniform(0.8, 1.4)), 2),
                                                                     "phase": round(float(rng.uniform(0, 1)), 3)},
                         pulse=rng.uniform(3, 6), spin=float(rng.choice([-90, 90])))
            cross(gf, st, 0.36, planes=2)
    return root


def _glowface(pw, ph, col):
    t = Tex(pw, ph); t.c[:] = (*col[:3], 60); t.e[:] = True
    yy, xx = np.mgrid[0:ph, 0:pw]
    t.c[((xx - pw / 2 + .5) ** 2 + (yy - ph / 2 + .5) ** 2) > (pw / 2) ** 2] = CLEAR
    return t


def _halo(pw, ph, c):
    t = Tex(pw, ph); t.c[:] = (*c[4][:3], 70); t.e[:] = True
    return t
