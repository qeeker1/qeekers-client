"""Neue 3D-Pixel-Cosmetics im Qeekers-Stil (wird von make_cosmetics.py eingebunden).

Knochen (bone) je Gruppe: head | body | armL | armR | legL | legR
  Kopf/Körper: Koordinaten wie in make_cosmetics.py
  Arme/Beine:  x -2..2, y 0 (oben) .. -12 (unten), z -2..2 (vorne = z+); armL/legL = linke Seite des Spielers (x+)
"""
import json, math, os
from pixel_cosmetics import (Canvas, outline, to_parts, shift, bat_wing, fairy_wing, butterfly_wing, feather_wing,
                             petal_wing, octagon, snowflake, round_shield, kite_shield, crystal_shield, gingerbread,
                             sword, candy_cane, box, shell, wrap, rng, from_rows, R3)

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO40 = json.load(open(os.path.join(HERE, "logo_grid40.json")))


def G(parts, pivot=(0, 0, 0), **kw):
    g = {"pivot": [R3(v) for v in pivot], "parts": parts}
    g.update({k: v for k, v in kw.items() if v is not None})
    return g


def osc(axis, amp, speed, phase=0):
    return {"axis": axis, "amp": amp, "speed": speed, "phase": phase}


def mirror_parts(parts):
    out = []
    for p in parts:
        q = dict(p)
        q["from"] = [R3(-(p["from"][0] + p["size"][0])), p["from"][1], p["from"][2]]
        if "rot" in p: q["rot"] = [p["rot"][0], -p["rot"][1], -p["rot"][2]]
        out.append(q)
    return out


def mirror_g(g, bone=None):
    q = dict(g)
    q["pivot"] = [-g["pivot"][0], g["pivot"][1], g["pivot"][2]]
    if "rot" in g: q["rot"] = [g["rot"][0], -g["rot"][1], -g["rot"][2]]
    if "osc" in g: q["osc"] = [dict(o, amp=-o["amp"]) if o["axis"] in ("y", "z") else o for o in g["osc"]]
    q["parts"] = mirror_parts(g["parts"])
    if bone: q["bone"] = bone
    return q


def logo_small(n):
    """Qeekers-Logo als n×n-Gitter (aus dem 40er-Raster verkleinert)."""
    cv = Canvas(n, n)
    for y in range(n):
        for x in range(n):
            votes = {}
            for yy in range(int(y * 40 / n), int((y + 1) * 40 / n)):
                for xx in range(int(x * 40 / n), int((x + 1) * 40 / n)):
                    ch = LOGO40[yy][xx]
                    if ch != ".": votes[ch] = votes.get(ch, 0) + 1
            area = (40 / n) ** 2
            if votes:
                ch, cnt = max(votes.items(), key=lambda kv: kv[1])
                if cnt > area * 0.3: cv.px[y][x] = "L" if ch == "#" else "Y"
    return cv


# =====================================================================
# Flügel
# =====================================================================
def sprite_wings(cv, pal, cell=0.72, root_row=5, pivot=(-0.8, -2.4, -2.7), yaw=-16, flap=20, speed=1.4, tilt=-8, pulse=None):
    cv = outline(cv, "o")
    parts = to_parts(cv.px, pal, cell, plane="xy", origin=(-cv.w * cell, (root_row + 1.5) * cell, 0))
    g = G(parts, pivot, rot=[0, yaw, tilt], osc=[osc("y", flap, speed), osc("z", 4, speed, 0.6)], pulse=pulse)
    return [g, mirror_g(g)]


def wing_pal(m, m2, b, o, extra=None, glow_b=True, membrane_opacity=None):
    p = {"m": {"color": m, "depth": 0.35, "opacity": membrane_opacity}, "m2": {"color": m2, "depth": 0.35, "opacity": membrane_opacity},
         "b": {"color": b, "depth": 0.85, "glow": glow_b}, "c": {"color": "#ffffff", "depth": 0.7},
         "o": {"color": o, "depth": 0.22}}
    if extra: p.update(extra)
    return p


DRAGON = {
    "frost":   wing_pal("#14284a", "#1f3f73", "#a8ecff", "#dff8ff"),
    "ember":   wing_pal("#3a0a0a", "#6e1212", "#ff8a3d", "#ffd0a0"),
    "void":    wing_pal("#12061f", "#2c0f52", "#c77dff", "#f1d6ff"),
    "thunder": wing_pal("#121318", "#22242d", "#ffd228", "#fff4b8"),
}
FAIRY = {
    "snow":    {"m": {"color": "#cfefff", "depth": 0.3, "opacity": 0.82}, "m2": {"color": "#f2fbff", "depth": 0.3, "opacity": 0.9},
                "v": {"color": "#7cc9ff", "depth": 0.5, "glow": True}, "d": {"color": "#ffffff", "depth": 0.55, "glow": True}, "o": {"color": "#ffffff", "depth": 0.2}},
    "rose":    {"m": {"color": "#ffc2d9", "depth": 0.3, "opacity": 0.85}, "m2": {"color": "#fff0f6", "depth": 0.3, "opacity": 0.9},
                "v": {"color": "#ff5c9a", "depth": 0.5, "glow": True}, "d": {"color": "#ffffff", "depth": 0.55, "glow": True}, "o": {"color": "#ffe3ee", "depth": 0.2}},
    "emerald": {"m": {"color": "#bff5d6", "depth": 0.3, "opacity": 0.85}, "m2": {"color": "#eafff3", "depth": 0.3, "opacity": 0.9},
                "v": {"color": "#21c46b", "depth": 0.5, "glow": True}, "d": {"color": "#ffffff", "depth": 0.55, "glow": True}, "o": {"color": "#e6fff0", "depth": 0.2}},
}
BUTTERFLY = {
    "azure":   {"m": {"color": "#1e6dff", "depth": 0.35}, "m2": {"color": "#46a4ff", "depth": 0.35}, "v": {"color": "#0a1a40", "depth": 0.55},
                "e": {"color": "#081226", "depth": 0.45}, "d": {"color": "#ffffff", "depth": 0.6, "glow": True}, "o": {"color": "#bfe6ff", "depth": 0.22}},
    "monarch": {"m": {"color": "#ff7a1a", "depth": 0.35}, "m2": {"color": "#ffa340", "depth": 0.35}, "v": {"color": "#1a0e06", "depth": 0.55},
                "e": {"color": "#120a04", "depth": 0.45}, "d": {"color": "#ffffff", "depth": 0.6}, "o": {"color": "#ffe0bf", "depth": 0.22}},
    "qeeker":  {"m": {"color": "#ffd228", "depth": 0.35, "glow": True}, "m2": {"color": "#ffe680", "depth": 0.35}, "v": {"color": "#101012", "depth": 0.55},
                "e": {"color": "#101012", "depth": 0.45}, "d": {"color": "#ffffff", "depth": 0.6, "glow": True}, "o": {"color": "#ffffff", "depth": 0.22}},
}
FEATHER = {
    "gold":   {"m": {"color": "#ffffff", "depth": 0.55}, "m2": {"color": "#ececf2", "depth": 0.55}, "f": {"color": "#ffffff", "depth": 0.45},
               "f2": {"color": "#f1f1f6", "depth": 0.45}, "t": {"color": "#ffd228", "depth": 0.5, "glow": True}, "v": {"color": "#e2e2ea", "depth": 0.5},
               "o": {"color": "#fff6cf", "depth": 0.22}},
    "shadow": {"m": {"color": "#2a2a32", "depth": 0.55}, "m2": {"color": "#1d1d24", "depth": 0.55}, "f": {"color": "#33333d", "depth": 0.45},
               "f2": {"color": "#26262e", "depth": 0.45}, "t": {"color": "#b06cff", "depth": 0.5, "glow": True}, "v": {"color": "#1a1a20", "depth": 0.5},
               "o": {"color": "#8a8a99", "depth": 0.22}},
}
PETAL = {
    "bloom":  {"m": {"color": "#ff4f86", "depth": 0.35}, "m2": {"color": "#ff8fb0", "depth": 0.35}, "v": {"color": "#a8103f", "depth": 0.55}, "o": {"color": "#ffd1e0", "depth": 0.22}},
    "autumn": {"m": {"color": "#e86a12", "depth": 0.35}, "m2": {"color": "#ffb02e", "depth": 0.35}, "v": {"color": "#7a2e06", "depth": 0.55}, "o": {"color": "#ffe2b8", "depth": 0.22}},
}


# =====================================================================
# Schilde (linker Arm, Außenseite)
# =====================================================================
def shield_on_arm(cv, pal, cell=0.72):
    cv = outline(cv, "o")
    parts = to_parts(cv.px, pal, cell, plane="yz", origin=(0, 0, 0), center=True, depth=0.6)
    # Bild liegt in z/y, Tiefe entlang x -> an die Außenseite des linken Arms schieben
    g = G(parts, pivot=(3.0, -6.0, 0.2), bone="armL")
    return [g]


def shield_pal(rim, field, extra=None, rim_glow=False):
    p = {"r": {"color": rim, "depth": 1.1, "glow": rim_glow}, "m": {"color": field, "depth": 0.7},
         "o": {"color": "#ffffff", "depth": 0.5}}
    if extra: p.update(extra)
    return p


def snow_shield():
    cv = octagon(15)
    snowflake(cv, 7.5, 7.5, 5.2, "w")
    cv.recolor(lambda x, y: (x + y) % 7 == 0, "m2", {"m"})
    return cv, shield_pal("#bfeaff", "#1a5fb4", {"w": {"color": "#e8fbff", "depth": 1.2, "glow": True, "dz": 0.1}, "m2": {"color": "#2a74cc", "depth": 0.7}})


def peppermint_shield():
    cv = round_shield(15, swirl=True)
    return cv, shield_pal("#ffffff", "#e8283c", {"s": {"color": "#ffffff", "depth": 0.95}, "o": {"color": "#ffd6dc", "depth": 0.5}})


def ginger_shield():
    cv = gingerbread()
    return cv, {"m": {"color": "#b8692e", "depth": 1.0}, "w": {"color": "#ffffff", "depth": 1.25}, "p": {"color": "#ff7b98", "depth": 1.15},
                "b": {"color": "#e8283c", "depth": 1.3, "glow": True}, "o": {"color": "#f6d7b0", "depth": 0.6}}


def qeeker_shield():
    cv = round_shield(15, swirl=False)
    lg = logo_small(11)
    for y in range(11):
        for x in range(11):
            if lg.px[y][x]: cv.px[y + 2][x + 2] = lg.px[y][x]
    return cv, shield_pal("#ffd228", "#111114", {"L": {"color": "#ffffff", "depth": 1.2}, "Y": {"color": "#ffd228", "depth": 1.3, "glow": True},
                                                  "o": {"color": "#fff1b0", "depth": 0.5}}, rim_glow=True)


def thunder_shield():
    cv = kite_shield(13, 16)
    for (x, y) in [(7, 2), (6, 3), (6, 4), (5, 5), (5, 6), (4, 7), (5, 7), (6, 7), (7, 7), (7, 8), (6, 9), (6, 10), (5, 11), (5, 12)]:
        cv.set(x, y, "y")
    return cv, shield_pal("#ffd228", "#1b1c24", {"y": {"color": "#ffe14d", "depth": 1.3, "glow": True}, "o": {"color": "#fff4b8", "depth": 0.5}}, rim_glow=True)


def gem_shield(c1, c2, hl, o):
    cv = crystal_shield(13, 16)
    return cv, {"m": {"color": c1, "depth": 1.0}, "m2": {"color": c2, "depth": 1.2}, "hl": {"color": hl, "depth": 1.1, "glow": True}, "o": {"color": o, "depth": 0.6}}


def sunflower_shield():
    cv = round_shield(15, swirl=False)
    c = 7.5
    cv.recolor(lambda x, y: math.hypot(x + 0.5 - c, y + 0.5 - c) < 3.2, "c", {"m"})
    cv.recolor(lambda x, y: math.hypot(x + 0.5 - c, y + 0.5 - c) >= 3.2 and (math.atan2(y + 0.5 - c, x + 0.5 - c) * 8 / math.pi) % 2 < 1.1, "p", {"m"})
    cv.recolor(lambda x, y: (x + y) % 2 == 0 and math.hypot(x + 0.5 - c, y + 0.5 - c) < 2.6, "c2", {"c"})
    return cv, shield_pal("#3f8f2a", "#ffc21a", {"c": {"color": "#5a3414", "depth": 1.2}, "c2": {"color": "#3a200c", "depth": 1.25},
                                                 "p": {"color": "#ffe14d", "depth": 0.95}, "o": {"color": "#e9ffd8", "depth": 0.5}})


# =====================================================================
# Hand-Items (rechte Hand)
# =====================================================================
def held(cv, pal, cell=0.7, tilt=-58):
    cv = outline(cv, "o")
    h = cv.h
    parts = to_parts(cv.px, pal, cell, plane="yz", origin=(0, 0, 0), depth=0.5)
    # Bild: Griff unten -> Griff an die Hand legen (Bildmitte in z, unteres Ende bei y = 0)
    parts = shift(parts, dz=-cv.w * cell / 2, dy=h * cell - 3.0)
    return [G(parts, pivot=(-0.3, -10.6, 0.2), rot=[tilt, 0, 0], bone="armR")]


def blade_pal(b, hl, g, h, o, glow=True):
    return {"b": {"color": b, "depth": 0.55, "glow": glow}, "hl": {"color": hl, "depth": 0.6, "glow": True}, "g": {"color": g, "depth": 0.9},
            "h": {"color": h, "depth": 0.7}, "o": {"color": o, "depth": 0.35}}


def gloves(c, cuff, palm=None):
    gs = []
    for bone in ("armL", "armR"):
        p = [shell(-2, -9.3, -2, 2, -12, 2, c, inflate=0.35), shell(-2, -8.2, -2, 2, -9.4, 2, cuff, inflate=0.6)]
        if palm: p.append(shell(-1.2, -10.2, 1.9, 1.2, -11.6, 2.0, palm, inflate=0.42))
        gs.append(G(p, bone=bone))
    return gs


# =====================================================================
# Kopf: Bandanas, Gesicht, Hüte
# =====================================================================
def bandana(base, pattern, tails=True, knot=None):
    """Stirnband um den Kopf (y 5..6.6) mit Muster; Knoten + Bänder hinten."""
    pal = {"a": base, "b": pattern if isinstance(pattern, (str, dict)) else pattern[0]}
    if not isinstance(pattern, (str, dict)): pal["c"] = pattern[1]

    def fn(side, x, y):
        if side == "front" and pal.get("c") and 5 <= x <= 10 and y in (1, 2): return "c"
        return "b" if (x + y * 2) % 5 == 0 else "a"
    parts = wrap(fn, 16, 3, 0.55, 4, 4, 6.75, 0.08, pal, thick=0.45)
    k = knot or (base if isinstance(base, str) else base["color"])
    tail = []
    if tails:
        tail = [box([-0.9, 5.0, -4.9], [1.8, 1.8, 0.8], k)]
        tg = [G([box([-0.5, -3.6, -0.3], [1.0, 3.6, 0.45], k, rot=[0, 0, 8])], pivot=(-0.6, 5.4, -5.0), rot=[-25, 0, 12], osc=[osc("x", 8, 1.6)]),
              G([box([-0.5, -3.0, -0.3], [1.0, 3.0, 0.45], k, rot=[0, 0, -8])], pivot=(0.6, 5.4, -5.0), rot=[-20, 0, -14], osc=[osc("x", 8, 1.6, 0.8)])]
        return [G(parts + tail)] + tg
    return [G(parts)]


def ski_goggles(lens1, lens2, frame="#f4f4f7", strap="#1b1b22"):
    strap_p = wrap(lambda s, x, y: None if s == "front" else "s", 16, 2, 0.6, 4, 4, 6.2, 0.05, {"s": strap}, thick=0.4)
    lens = []
    for i in range(6):
        t = i / 5
        col = "#" + "".join(f"{round(int(lens1[j:j + 2], 16) * (1 - t) + int(lens2[j:j + 2], 16) * t):02x}" for j in (1, 3, 5))
        lens.append(box([-3.5, 6.0 - (i + 1) * 0.42, 4.25], [7.0, 0.42, 0.75], col, glow=True if i < 2 else None))
    frame_p = [box([-3.9, 6.15, 4.15], [7.8, 0.45, 0.95], frame), box([-3.9, 3.3, 4.15], [7.8, 0.45, 0.95], frame),
               box([-3.9, 3.3, 4.15], [0.45, 3.3, 0.95], frame), box([3.45, 3.3, 4.15], [0.45, 3.3, 0.95], frame),
               box([-0.35, 3.3, 4.15], [0.7, 1.0, 1.0], frame), box([-2.8, 5.5, 4.95], [1.3, 0.35, 0.12], "#ffffff", glow=True)]
    return [G(strap_p + lens + frame_p)]


def pixel_shades():
    rows = ["oooooooooooooooo",
            "o.kkkkk..kkkkk.o",
            ".okkwkk..kkwkko.",
            "..okkk....okkk..",
            "...oo......oo..."]
    cv = from_rows(rows)
    parts = to_parts(cv.px, {"o": {"color": "#0b0b0e", "depth": 0.5}, "k": {"color": "#16161c", "depth": 0.55},
                             "w": {"color": "#ffffff", "depth": 0.6, "glow": True}}, 0.5, plane="xy", origin=(-4, 5.6, 4.35))
    arms = [box([4.0, 5.1, -1.0], [0.35, 0.45, 5.3], "#0b0b0e"), box([-4.35, 5.1, -1.0], [0.35, 0.45, 5.3], "#0b0b0e")]
    return [G(parts + arms)]


def frost_mask():
    r = rng(7)
    pal = {"a": {"color": "#bfeaff", "opacity": 0.88}, "b": {"color": "#ffffff", "glow": True}, "c": "#7fd0ff"}

    def fn(side, x, y):
        if side != "front" and not (side in ("left", "right") and (x >= 10 if side == "left" else x <= 5)): return None
        v = (x * 7 + y * 13) % 11
        return "b" if v == 0 else ("c" if v < 3 else "a")
    parts = wrap(fn, 16, 6, 0.5, 4, 4, 3.4, 0.06, pal, thick=0.42)
    return [G(parts)]


def visor(col="#ffd228"):
    parts = [box([-4.1, 4.0, 4.05], [8.2, 1.6, 0.6], "#101012"), box([-3.7, 4.35, 4.55], [7.4, 0.9, 0.25], col, glow=True),
             box([4.05, 4.0, -2], [0.5, 1.6, 6.6], "#101012"), box([-4.55, 4.0, -2], [0.5, 1.6, 6.6], "#101012"),
             box([4.4, 4.2, 1.2], [0.3, 1.2, 1.2], col, glow=True), box([-4.7, 4.2, 1.2], [0.3, 1.2, 1.2], col, glow=True)]
    return [G(parts, pulse=1.6)]


def knit_beanie(c1, c2, c3):
    def fn(side, x, y):
        if y == 0 or y == 6: return "c"
        if y in (2, 4): return "b" if x % 2 == 0 else "a"
        if y == 3: return "c" if (x + 1) % 4 == 0 else "a"
        return "a"
    parts = wrap(fn, 16, 7, 0.6, 4, 4, 9.2, 0.15, {"a": c1, "b": c2, "c": c3}, thick=0.6)
    top = [box([-4.3, 9.0, -4.3], [8.6, 1.3, 8.6], c1), box([-3.6, 10.2, -3.6], [7.2, 0.9, 7.2], c1),
           box([-1.6, 11.0, -1.6], [3.2, 2.6, 3.2], c3), box([-2.1, 11.4, -1.1], [4.2, 1.6, 2.2], c3), box([-1.1, 11.4, -2.1], [2.2, 1.6, 4.2], c3)]
    return [G(parts + top)]


def snow_halo():
    parts = []
    n = 16
    for i in range(n):
        a = 2 * math.pi * i / n
        x, z = math.cos(a) * 3.6, math.sin(a) * 3.6
        parts.append(box([x - 0.55, -0.35, z - 0.55], [1.1, 0.7, 1.1], "#d9f6ff" if i % 2 else "#9fe0ff", glow=True if i % 4 == 0 else None, rot=[0, -math.degrees(a), 0]))
    flake = Canvas(9, 9); snowflake(flake, 4, 4, 4, "w")
    for k in range(4):
        a = math.pi / 2 * k
        fp = to_parts(flake.px, {"w": {"color": "#ffffff", "depth": 0.3, "glow": True}}, 0.28, plane="xy", origin=(0, 0, 0), center=True)
        parts += shift([dict(p, rot=[0, -math.degrees(a), 0]) for p in fp], dx=math.cos(a) * 3.6, dz=math.sin(a) * 3.6, dy=0.2)
    return [G(parts, pivot=(0, 11.2, 0), spin=28, bob={"amp": 0.35, "speed": 1.1}, pulse=1.1)]


# =====================================================================
# Schuhe (beide Beine)
# =====================================================================
def boots(c, cuff, sole, toe=None, extra=None):
    out = []
    for bone in ("legL", "legR"):
        p = [shell(-2, -8.6, -2, 2, -12, 2, c, inflate=0.32), shell(-2, -12.0, -2, 2, -12.5, 2.5, sole, inflate=0.32),
             shell(-2, -7.6, -2, 2, -8.9, 2, cuff, inflate=0.62)]
        if toe: p.append(shell(-1.6, -10.6, 2.3, 1.6, -12.0, 2.9, toe, inflate=0.0))
        if extra: p += extra(bone)
        out.append(G(p, bone=bone))
    return out


def skates_extra(bone):
    return [box([-0.25, -13.6, -2.4], [0.5, 1.1, 5.6], "#d8dde6"), box([-0.25, -13.6, 3.0], [0.5, 0.6, 0.6], "#ffffff", glow=True)]


def sneaker_extra(bone):
    s = 1 if bone == "legL" else -1
    return [box([2.3 * s - (0.15 if s > 0 else 0.15), -11.4, -1.6], [0.3, 0.6, 3.6], "#ffd228", glow=True),
            box([2.3 * s - 0.15, -10.8, 0.4], [0.3, 0.6, 1.6], "#ffd228", glow=True)]


def bunny_slipper_extra(bone):
    return [box([-1.4, -10.4, 2.6], [0.9, 2.4, 0.5], "#ffd6e6", rot=[-15, 0, 10]), box([0.5, -10.4, 2.6], [0.9, 2.4, 0.5], "#ffd6e6", rot=[-15, 0, -10]),
            box([-1.0, -11.3, 2.95], [0.5, 0.5, 0.2], "#18181b"), box([0.5, -11.3, 2.95], [0.5, 0.5, 0.2], "#18181b")]


# =====================================================================
# Anzüge & Overlays
# =====================================================================
def sweater(base, c1, c2):
    pal = {"a": base, "b": c1, "c": c2}

    def fn(side, x, y):
        if y in (0, 13): return "b"
        if y == 2 or y == 11: return "c" if x % 2 == 0 else "a"
        if 4 <= y <= 9:
            if side in ("front", "back"):
                cx, cy = 7.5, 6.5
                d = abs(x - cx) + abs(y - cy)
                if d in (0, 2) or (x == cx - 0.5 and abs(y - cy) <= 2.5) : return "c"
                if d == 1: return "b"
            return "b" if (x + y) % 6 == 0 else "a"
        return "a"
    body = wrap(fn, 16, 14, 12 / 14, 4, 2, 0.2, 0.06, pal, thick=0.38)
    groups = [G(body)]
    for bone in ("armL", "armR"):
        arm = wrap(lambda s, x, y: "c" if y in (5, 7) else ("b" if y == 9 else "a"), 8, 10, 1.0, 2, 2, 0.25, 0.06, pal, thick=0.36)
        groups.append(G(arm, bone=bone))
    return groups


def hoodie():
    pal = {"a": "#16161a", "b": "#ffd228", "c": "#26262c"}
    lg = logo_small(7)

    def fn(side, x, y):
        if side == "front" and 2 <= y <= 8 and 4 <= x <= 10:
            k = lg.px[y - 2][x - 4] if 0 <= y - 2 < 7 and 0 <= x - 4 < 7 else None
            if k == "Y": return "b"
            if k == "L": return "w"
        if y >= 12: return "c"
        return "a"
    pal["w"] = "#ffffff"
    body = wrap(fn, 15, 14, 12 / 14, 4, 2, 0.2, 0.06, {**pal, "b": {"color": "#ffd228", "glow": True}}, thick=0.4)
    groups = [G(body)]
    for bone in ("armL", "armR"):
        groups.append(G(wrap(lambda s, x, y: "c" if y >= 10 else "a", 8, 12, 1.0, 2, 2, 0.25, 0.06, pal, thick=0.38), bone=bone))
    # Kapuze liegt zurückgeschlagen im Nacken (am Körper, nicht auf dem Kopf)
    hood = [box([-3.8, -2.6, -3.3], [7.6, 3.4, 1.2], "#16161a"), box([-3.2, 0.2, -3.0], [6.4, 1.4, 1.4], "#1d1d22"),
            box([-4.3, -0.6, -2.6], [1.0, 1.6, 4.0], "#16161a"), box([3.3, -0.6, -2.6], [1.0, 1.6, 4.0], "#16161a"),
            box([-2.6, -2.2, -3.45], [5.2, 0.4, 0.2], "#ffd228", glow=True),
            box([-1.2, -4.2, 2.05], [0.35, 3.6, 0.3], "#e6e6ec"), box([0.85, -4.2, 2.05], [0.35, 3.6, 0.3], "#e6e6ec")]  # Kordeln
    groups.append(G(hood))
    return groups


def overlay(keys, seed, density, glow_keys=(), lines=False):
    """Feine Pixel auf allen Körperteilen (Kopf, Körper, Arme, Beine)."""
    pal = {k: {"color": c, "glow": True} if k in glow_keys else c for k, c in keys.items()}
    r = rng(seed)
    ks = list(keys)

    def make(cols, rows):
        grid = {}
        for side in ("front", "back", "left", "right"):
            for y in range(rows):
                for x in range(cols):
                    if r() < density:
                        grid[(side, x, y)] = ks[int(r() * len(ks))]
                        if lines and r() < 0.6 and y + 1 < rows:
                            grid[(side, x, y + 1)] = grid[(side, x, y)]
        return lambda s, x, y: grid.get((s, x, y))
    groups = [G(wrap(make(16, 16), 16, 16, 0.5, 4, 4, 8.0, 0.02, pal, thick=0.14), bone="head"),
              G(wrap(make(16, 24), 16, 24, 0.5, 4, 2, 0.0, 0.02, pal, thick=0.14))]
    for bone in ("armL", "armR", "legL", "legR"):
        groups.append(G(wrap(make(8, 24), 8, 24, 0.5, 2, 2, 0.0, 0.02, pal, thick=0.14), bone=bone))
    return groups


def flame_overlay():
    r = rng(11)
    pal = {"a": {"color": "#ff5a14", "glow": True}, "b": {"color": "#ffb02e", "glow": True}, "c": {"color": "#ffe27a", "glow": True}}

    def leg(side, x, y):
        h = 9 + int(4 * math.sin(x * 1.7 + (3 if side in ("left", "back") else 0)))
        if y >= 24 - h:
            d = y - (24 - h)
            return "c" if d > h * 0.7 else ("b" if d > h * 0.35 else "a")
        return None
    groups = []
    for bone in ("legL", "legR"):
        groups.append(G(wrap(leg, 8, 24, 0.5, 2, 2, 0.0, 0.03, pal, thick=0.16), bone=bone, pulse=2.2))
    return groups


# =====================================================================
# Begleiter (Buddies) – kleine 3D-Figuren neben dem Spieler
# =====================================================================
def scale_parts(parts, k):
    out = []
    for p in parts:
        q = dict(p); q["from"] = [R3(v * k) for v in p["from"]]; q["size"] = [R3(v * k) for v in p["size"]]
        out.append(q)
    return out


BUDDY_POS = (12.5, -7.5, -1.0)
BUDDY_SCALE = 1.45


def buddy(parts, scale_to=BUDDY_POS, bob=1.0):
    return [G(scale_parts(parts, BUDDY_SCALE), pivot=scale_to, rot=[0, -28, 0], bob={"amp": bob, "speed": 1.05}, osc=[osc("z", 4, 0.9)])]


def eyes(y, z, gap=1.1, size=0.6, col="#121216", shine=True):
    p = [box([-gap - size / 2, y, z], [size, size * 1.2, 0.2], col), box([gap - size / 2, y, z], [size, size * 1.2, 0.2], col)]
    if shine:
        p += [box([-gap - size / 2 + 0.05, y + size * 0.7, z + 0.15], [0.22, 0.22, 0.1], "#ffffff"),
              box([gap - size / 2 + 0.05, y + size * 0.7, z + 0.15], [0.22, 0.22, 0.1], "#ffffff")]
    return p


def snow_fox():
    W, O, P = "#f4f8ff", "#dbe6f5", "#ffb3c8"
    p = [box([-1.8, -1.5, -2.6], [3.6, 3.0, 5.0], W),                      # Körper
         box([-2.0, 1.0, 1.0], [4.0, 3.4, 3.4], W),                        # Kopf
         box([-0.9, 1.4, 4.3], [1.8, 1.3, 1.2], O), box([-0.35, 2.3, 5.45], [0.7, 0.5, 0.25], "#18181b"),
         box([-2.0, 4.3, 2.0], [1.3, 1.6, 0.8], W), box([0.7, 4.3, 2.0], [1.3, 1.6, 0.8], W),
         box([-1.7, 4.6, 2.65], [0.7, 0.9, 0.2], P), box([1.0, 4.6, 2.65], [0.7, 0.9, 0.2], P),
         box([-1.6, -2.6, 1.0], [1.0, 1.2, 1.0], O), box([0.6, -2.6, 1.0], [1.0, 1.2, 1.0], O),
         box([-1.6, -2.6, -2.2], [1.0, 1.2, 1.0], O), box([0.6, -2.6, -2.2], [1.0, 1.2, 1.0], O),
         box([-1.2, -0.2, -5.4], [2.4, 2.2, 3.0], W, rot=[25, 0, 0]), box([-0.8, 0.6, -6.6], [1.6, 1.6, 1.4], "#ffffff", rot=[35, 0, 0]),
         box([-1.6, 1.6, 4.42], [0.6, 0.4, 0.1], P), box([1.0, 1.6, 4.42], [0.6, 0.4, 0.1], P)]
    p += eyes(2.6, 4.42, gap=0.95, size=0.55)
    return buddy(p)


def penguin():
    B, Wh, Y = "#1c2233", "#f4f6fb", "#ffb21a"
    p = [box([-2.2, -2.5, -1.8], [4.4, 5.0, 3.6], B), box([-1.6, -2.2, 1.6], [3.2, 3.8, 0.4], Wh),
         box([-2.0, 2.4, -1.6], [4.0, 3.2, 3.2], B), box([-1.5, 2.7, 1.5], [3.0, 2.2, 0.3], Wh),
         box([-0.5, 3.0, 1.75], [1.0, 0.6, 0.9], Y), box([-1.7, -3.1, 0.2], [1.3, 0.6, 1.8], Y), box([0.4, -3.1, 0.2], [1.3, 0.6, 1.8], Y),
         box([-2.9, -1.4, -0.9], [0.7, 3.2, 1.8], B, rot=[0, 0, 12]), box([2.2, -1.4, -0.9], [0.7, 3.2, 1.8], B, rot=[0, 0, -12]),
         # Mütze
         box([-2.2, 5.5, -1.8], [4.4, 0.8, 3.6], "#e8283c"), box([-1.7, 6.2, -1.3], [3.4, 1.2, 2.6], "#e8283c"),
         box([-0.6, 7.3, -0.6], [1.2, 1.2, 1.2], "#ffffff"), box([-2.3, 5.3, -1.9], [4.6, 0.5, 3.8], "#ffffff"),
         box([-1.5, 3.4, 1.75], [0.45, 0.35, 0.1], "#ff9ab5"), box([1.05, 3.4, 1.75], [0.45, 0.35, 0.1], "#ff9ab5")]
    p += eyes(4.0, 1.8, gap=0.8, size=0.5)
    return buddy(p)


def polar_bear():
    W, S = "#f6f8fc", "#e2e8f2"
    p = [box([-2.4, -2.4, -2.6], [4.8, 3.6, 5.0], W), box([-2.2, 0.6, 1.4], [4.4, 3.6, 3.4], W),
         box([-1.1, 0.9, 4.7], [2.2, 1.5, 0.9], S), box([-0.45, 1.9, 5.5], [0.9, 0.6, 0.2], "#202028"),
         box([-2.4, 3.9, 2.2], [1.3, 1.3, 0.9], W), box([1.1, 3.9, 2.2], [1.3, 1.3, 0.9], W),
         box([-2.0, 4.2, 2.6], [0.6, 0.6, 0.65], "#ffc6d8"), box([1.4, 4.2, 2.6], [0.6, 0.6, 0.65], "#ffc6d8"),
         box([-2.1, -3.4, 1.0], [1.3, 1.3, 1.3], S), box([0.8, -3.4, 1.0], [1.3, 1.3, 1.3], S),
         box([-2.1, -3.4, -2.3], [1.3, 1.3, 1.3], S), box([0.8, -3.4, -2.3], [1.3, 1.3, 1.3], S),
         box([-2.3, -0.5, 1.2], [4.6, 0.7, 0.7], "#5cc8ff")]  # Schal
    p += eyes(2.5, 4.82, gap=1.0, size=0.5)
    return buddy(p)


def gingerbread_buddy():
    cv = gingerbread()
    cv = outline(cv, "o")
    parts = to_parts(cv.px, {"m": {"color": "#b8692e", "depth": 1.6}, "w": {"color": "#ffffff", "depth": 1.8}, "p": {"color": "#ff7b98", "depth": 1.7},
                             "b": {"color": "#e8283c", "depth": 1.9, "glow": True}, "o": {"color": "#f6d7b0", "depth": 1.0}}, 0.42, plane="xy", center=True)
    return [G(scale_parts(parts, BUDDY_SCALE), pivot=BUDDY_POS, rot=[0, -28, 0], bob={"amp": 1.2, "speed": 1.2}, osc=[osc("z", 8, 1.4)])]


def mini_reindeer():
    Br, Lb, R = "#8a5a32", "#c9935c", "#ff2b3a"
    p = [box([-1.6, -1.6, -2.6], [3.2, 2.8, 5.0], Br), box([-1.8, 1.0, 1.4], [3.6, 3.0, 3.0], Br),
         box([-1.0, 1.2, 4.2], [2.0, 1.4, 1.0], Lb), box([-0.5, 1.9, 5.1], [1.0, 0.9, 0.5], R, glow=True),
         box([-1.4, -2.9, 1.2], [0.8, 1.6, 0.8], Br), box([0.6, -2.9, 1.2], [0.8, 1.6, 0.8], Br),
         box([-1.4, -2.9, -2.2], [0.8, 1.6, 0.8], Br), box([0.6, -2.9, -2.2], [0.8, 1.6, 0.8], Br),
         box([-1.5, -0.6, 1.35], [3.0, 0.6, 0.5], "#e8283c"), box([-0.4, -1.2, 1.5], [0.8, 0.8, 0.6], "#ffd228", glow=True)]
    for s in (-1, 1):
        p += [box([0.9 * s - 0.25, 3.8, 2.2], [0.5, 2.0, 0.5], "#e8d2a8", rot=[0, 0, -18 * s]),
              box([1.6 * s - 0.25, 5.1, 2.2], [0.5, 1.2, 0.5], "#e8d2a8", rot=[0, 0, -55 * s]),
              box([0.4 * s - 0.25, 5.2, 2.2], [0.5, 1.0, 0.5], "#e8d2a8", rot=[0, 0, 20 * s])]
    p += eyes(2.6, 4.42, gap=0.95, size=0.5)
    return buddy(p)


def blitz_bot():
    D, M, Y = "#1b1c24", "#2c2e38", "#ffd228"
    p = [box([-2.0, -1.0, -2.0], [4.0, 3.0, 4.0], M), box([-2.4, 2.0, -2.2], [4.8, 3.4, 4.4], D),
         box([-1.8, 2.6, 2.21], [3.6, 2.2, 0.15], "#0c0c10"),
         box([-1.2, 3.3, 2.3], [0.8, 0.8, 0.2], Y, glow=True), box([0.4, 3.3, 2.3], [0.8, 0.8, 0.2], Y, glow=True),
         box([-0.2, 5.4, -0.2], [0.4, 1.4, 0.4], "#8a8a99"), box([-0.5, 6.7, -0.5], [1.0, 1.0, 1.0], Y, glow=True),
         box([-3.0, -0.4, -0.6], [0.9, 2.0, 1.2], D), box([2.1, -0.4, -0.6], [0.9, 2.0, 1.2], D),
         box([-0.8, -0.3, 2.01], [1.6, 1.6, 0.2], Y, glow=True),
         box([-1.4, -2.4, -0.8], [2.8, 1.4, 1.6], "#5cc8ff", glow=True, opacity=0.7)]
    return [G(scale_parts(p, BUDDY_SCALE), pivot=BUDDY_POS, rot=[0, -28, 0], bob={"amp": 1.4, "speed": 1.3}, osc=[osc("z", 5, 1.1)], pulse=1.8)]


# =====================================================================
# Katalog (id, Name, Slot, Seltenheit, Set, Karte, Gruppen | particle, Varianten)
# =====================================================================
FROST = ["#06243d", "#5cc8ff"]; WIN = ["#0f2a3d", "#ffffff"]; QK = ["#101012", "#ffffff"]; THU = ["#14151c", "#ffd228"]
VOID = ["#0d0418", "#a05cff"]; GING = ["#2a1608", "#e0a46a"]; CLS = ["#18181b", "#c9c9d1"]


def V(id, name, card, groups):
    return {"id": id, "name": name, "card": card, "groups": groups}


def catalog():
    items = []

    def add(id, name, slot, rarity, set_, card, groups=None, particle=None, variants=()):
        d = {"id": id, "name": name, "slot": slot, "rarity": rarity, "set": set_, "card": card}
        if groups is not None: d["groups"] = groups
        if particle: d["particle"] = particle
        items.append(d)
        for v in variants:
            items.append({"id": v["id"], "name": v["name"], "slot": slot, "rarity": rarity, "set": set_, "card": v["card"],
                          "groups": v["groups"], "base": id})

    # ---- Flügel ----
    add("frostdragon-wings", "Frostdrachen-Flügel", "wings", "Legendär", "Froststurm", FROST,
        sprite_wings(bat_wing(), DRAGON["frost"], flap=18, speed=1.2, pulse=1.0),
        variants=[V("emberdragon-wings", "Glutdrachen-Flügel", ["#2a0705", "#ff6a1a"], sprite_wings(bat_wing(), DRAGON["ember"], flap=18, speed=1.2, pulse=1.4)),
                  V("voiddragon-wings", "Void-Drachen-Flügel", VOID, sprite_wings(bat_wing(), DRAGON["void"], flap=18, speed=1.2, pulse=1.2)),
                  V("thunderdragon-wings", "Donnerdrachen-Flügel", THU, sprite_wings(bat_wing(), DRAGON["thunder"], flap=18, speed=1.2, pulse=2.0))])
    add("snowfairy-wings", "Schneefeen-Flügel", "wings", "Legendär", "Froststurm", FROST,
        sprite_wings(fairy_wing(), FAIRY["snow"], flap=24, speed=2.0, yaw=-18, tilt=-4, pulse=1.3),
        variants=[V("rosefairy-wings", "Rosenfeen-Flügel", ["#3a0f24", "#ff9ec8"], sprite_wings(fairy_wing(), FAIRY["rose"], flap=24, speed=2.0, yaw=-18, tilt=-4, pulse=1.3)),
                  V("emeraldfairy-wings", "Smaragdfeen-Flügel", ["#062a17", "#3ad06b"], sprite_wings(fairy_wing(), FAIRY["emerald"], flap=24, speed=2.0, yaw=-18, tilt=-4, pulse=1.3))])
    add("azure-butterfly", "Azurfalter-Flügel", "wings", "Legendär", None, ["#061a3d", "#46a4ff"],
        sprite_wings(butterfly_wing(), BUTTERFLY["azure"], flap=30, speed=2.4, yaw=-14, tilt=-2),
        variants=[V("monarch-butterfly", "Monarchfalter-Flügel", ["#2a1206", "#ff8a3d"], sprite_wings(butterfly_wing(), BUTTERFLY["monarch"], flap=30, speed=2.4, yaw=-14, tilt=-2)),
                  V("qeeker-butterfly", "qeeker-Falter-Flügel", QK, sprite_wings(butterfly_wing(), BUTTERFLY["qeeker"], flap=30, speed=2.4, yaw=-14, tilt=-2, pulse=1.5))])
    add("goldangel-wings", "Goldengel-Flügel", "wings", "Legendär", None, ["#2a2410", "#ffe27a"],
        sprite_wings(feather_wing(), FEATHER["gold"], flap=16, speed=1.1, yaw=-20, pulse=1.0),
        variants=[V("shadowangel-wings", "Schattenengel-Flügel", VOID, sprite_wings(feather_wing(), FEATHER["shadow"], flap=16, speed=1.1, yaw=-20, pulse=1.4))])
    add("bloom-wings", "Blütenblatt-Flügel", "wings", "Episch", None, ["#3a0f24", "#ff4f86"],
        sprite_wings(petal_wing(), PETAL["bloom"], flap=26, speed=2.0, yaw=-16),
        variants=[V("autumn-wings", "Herbstlaub-Flügel", ["#2a1206", "#ffb02e"], sprite_wings(petal_wing(), PETAL["autumn"], flap=26, speed=2.0, yaw=-16))])

    # ---- Schilde ----
    for id_, name, rar, set_, card, fn in [
        ("snowflake-shield", "Schneeflocken-Schild", "Legendär", "Froststurm", FROST, snow_shield),
        ("peppermint-shield", "Zuckerstangen-Schild", "Episch", "Winterzauber", ["#3a0a0e", "#ff4a5c"], peppermint_shield),
        ("gingerbread-shield", "Lebkuchen-Schild", "Selten", "Lebkuchen", GING, ginger_shield),
        ("qeeker-shield", "qeeker-Schild", "Legendär", "qeeker", QK, qeeker_shield),
        ("thunder-shield", "Donnerschild", "Episch", "Donner", THU, thunder_shield),
        ("sunflower-shield", "Sonnenblumen-Schild", "Episch", None, ["#2a2206", "#ffc21a"], sunflower_shield),
    ]:
        cv, pal = fn()
        add(id_, name, "shield", rar, set_, card, shield_on_arm(cv, pal))
    cvE, palE = gem_shield("#1fae5b", "#0e6b37", "#9cffc6", "#d8ffe9")
    cvV, palV = gem_shield("#7b2fe0", "#4a1394", "#e4c2ff", "#f1e2ff")
    cvR, palR = gem_shield("#e0306a", "#8f1240", "#ffc2d6", "#ffe3ec")
    add("emerald-shield", "Smaragd-Schild", "shield", "Legendär", None, ["#062a17", "#3ad06b"], shield_on_arm(cvE, palE),
        variants=[V("void-shield", "Void-Kristallschild", VOID, shield_on_arm(cvV, palV)),
                  V("ruby-shield", "Rubin-Schild", ["#2a0510", "#ff4a7a"], shield_on_arm(cvR, palR))])

    # ---- Hand ----
    add("ice-sword", "Eisschwert", "hand", "Legendär", "Froststurm", FROST, held(sword(), blade_pal("#bfefff", "#ffffff", "#5cc8ff", "#2a3a55", "#e8fbff")),
        variants=[V("ember-sword", "Glutklinge", ["#2a0705", "#ff6a1a"], held(sword(), blade_pal("#ff8a3d", "#ffe27a", "#3a1008", "#2a1208", "#ffd0a0"))),
                  V("void-sword", "Void-Klinge", VOID, held(sword(), blade_pal("#a05cff", "#f1d6ff", "#1a0b2e", "#140a20", "#e8d4ff")))])
    add("thunder-blade", "Donnerklinge", "hand", "Legendär", "Donner", THU, held(sword(20, 3), blade_pal("#ffd228", "#fff6b0", "#18181b", "#2a2a30", "#fff4b8")))
    add("candy-cane", "Zuckerstange", "hand", "Selten", "Winterzauber", ["#3a0a0e", "#ff4a5c"],
        held(candy_cane(), {"a": {"color": "#ffffff", "depth": 0.9}, "b": {"color": "#e8283c", "depth": 0.95}, "o": {"color": "#ffe3e7", "depth": 0.5}}, tilt=-60))
    add("winter-gloves", "Winterhandschuhe", "hand", "Selten", "Winterzauber", WIN, gloves("#d8283a", "#f4f4f7", "#a51d2c"),
        variants=[V("frost-gloves", "Frosthandschuhe", FROST, gloves("#3a8fd6", "#e8fbff", "#2a6aa6")),
                  V("qeeker-gloves", "qeeker-Handschuhe", QK, gloves("#16161a", "#ffd228", "#2a2a30"))])

    # ---- Bandanas ----
    add("frost-bandana", "Frost-Bandana", "bandana", "Episch", "Froststurm", FROST, bandana("#2a74cc", {"color": "#e8fbff", "glow": True}))
    add("qeeker-bandana", "qeeker-Bandana", "bandana", "Episch", "qeeker", QK, bandana("#121216", ({"color": "#ffd228", "glow": True}, "#ffffff")))
    add("ginger-bandana", "Lebkuchen-Bandana", "bandana", "Selten", "Lebkuchen", GING, bandana("#9c5524", "#ffffff"))
    add("ninja-bandana", "Ninja-Bandana", "bandana", "Selten", None, ["#14141a", "#e8283c"], bandana("#16161c", "#e8283c", knot="#e8283c"),
        variants=[V("sakura-bandana", "Sakura-Bandana", ["#3a0f24", "#ff9ec8"], bandana("#ff9ec8", "#ffffff", knot="#ff6fa6"))])

    # ---- Gesicht ----
    add("ski-goggles", "Ski-Brille", "face", "Episch", "Froststurm", FROST, ski_goggles("#ffb02e", "#a05cff"),
        variants=[V("ice-goggles", "Eis-Brille", ["#06243d", "#5cc8ff"], ski_goggles("#e8fbff", "#2a74cc"))])
    add("pixel-shades", "Pixel-Sonnenbrille", "face", "Selten", None, CLS, pixel_shades())
    add("frost-mask", "Frostmaske", "face", "Legendär", "Froststurm", FROST, frost_mask())
    add("qeeker-visor", "qeeker-Visier", "face", "Legendär", "qeeker", QK, visor(),
        variants=[V("cyan-visor", "Cyber-Visier", ["#06243d", "#5cc8ff"], visor("#5cf0ff"))])

    # ---- Hüte ----
    add("knit-beanie", "Strickmütze", "hat", "Selten", "Winterzauber", WIN, knit_beanie("#1f8a4c", "#ffffff", "#d8283a"),
        variants=[V("frost-beanie", "Frost-Strickmütze", FROST, knit_beanie("#2a74cc", "#ffffff", "#bfeaff")),
                  V("qeeker-beanie", "qeeker-Strickmütze", QK, knit_beanie("#16161a", "#ffffff", "#ffd228"))])
    add("snow-halo", "Schneeflocken-Halo", "hat", "Legendär", "Froststurm", FROST, snow_halo())

    # ---- Schuhe ----
    add("snow-boots", "Schneestiefel", "shoes", "Selten", "Winterzauber", WIN, boots("#7a4a26", "#f6f6f8", "#2a1a10"))
    add("ice-skates", "Schlittschuhe", "shoes", "Episch", "Froststurm", FROST, boots("#f4f6fb", "#bfeaff", "#9aa3b2", extra=skates_extra))
    add("qeeker-sneaker", "qeeker-Sneaker", "shoes", "Episch", "qeeker", QK, boots("#f4f4f7", "#f4f4f7", "#16161a", toe="#e6e6ec", extra=sneaker_extra))
    add("bunny-slippers", "Hasen-Pantoffeln", "shoes", "Selten", None, ["#2a1a22", "#ffb3c8"], boots("#ffc6dc", "#ffe6f0", "#e39ab8", extra=bunny_slipper_extra))

    # ---- Anzüge ----
    add("xmas-sweater", "Weihnachtspulli", "suit", "Episch", "Winterzauber", WIN, sweater("#1f7a44", "#d8283a", "#ffffff"),
        variants=[V("frost-sweater", "Frost-Pulli", FROST, sweater("#1d4f8f", "#bfeaff", "#ffffff"))])
    add("qeeker-hoodie", "qeeker-Hoodie", "suit", "Legendär", "qeeker", QK, hoodie())

    # ---- Overlays ----
    add("frost-overlay", "Frost-Overlay", "overlay", "Legendär", "Froststurm", FROST,
        overlay({"a": "#bfeaff", "b": "#7fd0ff", "c": "#ffffff"}, 3, 0.075, glow_keys=("c",)))
    add("gold-overlay", "Goldglanz", "overlay", "Episch", None, ["#2a2410", "#ffe27a"],
        overlay({"a": "#ffd228", "b": "#fff1a8"}, 5, 0.07, glow_keys=("a", "b")))
    add("void-overlay", "Void-Risse", "overlay", "Legendär", "Void", VOID,
        overlay({"a": "#a05cff", "b": "#ff5fd2"}, 9, 0.05, glow_keys=("a", "b"), lines=True))
    add("flame-overlay", "Flammen-Overlay", "overlay", "Legendär", "Phönix", ["#2a0705", "#ff6a1a"], flame_overlay())

    # ---- Begleiter ----
    add("snow-fox", "Schneefuchs", "buddy", "Legendär", "Winterzauber", WIN, snow_fox())
    add("baby-penguin", "Pinguin-Baby", "buddy", "Legendär", "Winterzauber", WIN, penguin())
    add("polar-bear", "Eisbär", "buddy", "Legendär", "Froststurm", FROST, polar_bear())
    add("gingerbread-man", "Lebkuchenmann", "buddy", "Episch", "Lebkuchen", GING, gingerbread_buddy())
    add("mini-reindeer", "Mini-Rentier", "buddy", "Legendär", "Winterzauber", WIN, mini_reindeer())
    add("blitz-bot", "Blitz-Bot", "buddy", "Legendär", "qeeker", QK, blitz_bot())

    # ---- Auren ----
    add("aura-butterflies", "Eisfalter", "aura", "Legendär", "Froststurm", FROST, particle="butterfly")
    add("aura-hearts", "Herzchen", "aura", "Selten", None, ["#3a0f24", "#ff4f86"], particle="heart")
    add("aura-notes", "Musiknoten", "aura", "Selten", None, ["#14141a", "#5cc8ff"], particle="note")
    add("aura-stars", "Sternenstaub", "aura", "Episch", "qeeker", QK, particle="star")
    return items
