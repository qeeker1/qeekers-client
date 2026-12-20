"""Erzeugt launcher/resources/cosmetics.json – wird vom Launcher (3D-Vorschau) UND von der Mod (im Spiel) gelesen.

Koordinaten in Pixeln: Ursprung = Hals-Mitte, y nach oben, z nach vorne (Gesicht).
Kopf: x -4..4, y 0..8, z -4..4.  Körper: x -4..4, y -12..0, z -2..2 (Rücken bei z = -2).

Slots:  head (Kopf) | back (Rücken) | neck (Hals) | pet (Begleiter) | aura (Partikel)
Teil:   from, size, color  + optional opacity (0-1), glow (leuchtet), rot [x,y,z] Grad um die Teilmitte
Gruppe: pivot [x,y,z] (Teile sind relativ dazu), rot [x,y,z] Grundwinkel,
        osc [{axis, amp, speed, phase}] (Schwingen), spin (Grad/s um y), bob {amp, speed}, pulse (Leucht-Pulsieren, Tempo)
Aura:   particle = snow | flame | spark | portal | cherry | sparkle

Neu erzeugen:  python3 tools/make_cosmetics.py
"""
import json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = json.load(open(os.path.join(HERE, "logo_grid40.json")))  # 40x40, '#' = Ring, 'Y' = Blitz
FONT = {"Q": [".##.", "#..#", "#..#", "#.#.", ".#.#"], "E": ["####", "#...", "###.", "#...", "####"],
        "K": ["#..#", "#.#.", "##..", "#.#.", "#..#"], "R": ["###.", "#..#", "###.", "#.#.", "#..#"]}
R3 = lambda v: round(v, 3)


# ===================== Grundformen =====================
def part(f, s, c, **kw):
    p = {"from": [R3(v) for v in f], "size": [R3(v) for v in s], "color": c}
    p.update({k: v for k, v in kw.items() if v is not None})
    return p


def lerp(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * t):02x}" for i in range(3))


def grad(stops, t):
    """Farbe auf einem Verlauf mit mehreren Stopps (t = 0..1)."""
    if t <= 0: return stops[0]
    if t >= 1: return stops[-1]
    n = len(stops) - 1
    i = min(int(t * n), n - 1)
    return lerp(stops[i], stops[i + 1], t * n - i)


def cyl(cx, y, cz, r, h, color, **kw):
    """Voller Zylinder (y-Achse) als 16-Eck aus 4 gedrehten Quadern – wirkt rund."""
    a = 2 * r * math.cos(math.pi / 16)
    return [part([cx - a / 2, y, cz - a / 2], [a, h, a], color, rot=[0, ang, 0] if ang else None, **kw) for ang in (0, 22.5, 45, 67.5)]


def ring(cx, y, cz, r, h, thick, color, n=24, **kw):
    """Hohler Ring (y-Achse) aus n Segmenten."""
    w = 2 * r * math.tan(math.pi / n) + 0.04
    out = []
    for i in range(n):
        th = 2 * math.pi * i / n
        x, z = cx + r * math.cos(th), cz + r * math.sin(th)
        out.append(part([x - w / 2, y, z - thick / 2], [w, h, thick], color, rot=[0, R3(-math.degrees(th) - 90), 0], **kw))
    return out


def sphere(cx, cy, cz, r, color, steps=6, colors=None, **kw):
    """Kugel aus übereinander gestapelten Zylindern."""
    out, h = [], 2 * r / steps
    for i in range(steps):
        yc = -r + (i + 0.5) * h
        rr = math.sqrt(max(r * r - yc * yc, 0.01)) * 1.04
        col = colors[i] if colors else color
        out += cyl(cx, cy + yc - h / 2, cz, rr, h + 0.02, col, **kw)
    return out


def mirror(parts):
    out = []
    for p in parts:
        q = dict(p)
        q["from"] = [R3(-(p["from"][0] + p["size"][0])), p["from"][1], p["from"][2]]
        if "rot" in p: q["rot"] = [p["rot"][0], -p["rot"][1], -p["rot"][2]]
        out.append(q)
    return out


def mirror_group(g):
    q = dict(g)
    q["pivot"] = [-g["pivot"][0], g["pivot"][1], g["pivot"][2]]
    if "rot" in g: q["rot"] = [g["rot"][0], -g["rot"][1], -g["rot"][2]]
    if "osc" in g: q["osc"] = [dict(o, amp=-o["amp"]) if o["axis"] in ("y", "z") else o for o in g["osc"]]
    q["parts"] = mirror(g["parts"])
    return q


def voxels(grid, cell, left, top, z, depth, colors, **kw):
    parts = []
    for gy, row in enumerate(grid):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch in colors:
                run = 1
                while x + run < len(row) and row[x + run] == ch: run += 1
                c = colors[ch]; extra = dict(kw)
                if isinstance(c, dict): extra.update({k: v for k, v in c.items() if k != "color"}); c = c["color"]
                parts.append(part([left + x * cell, top - (gy + 1) * cell, z], [run * cell, cell, depth], c, **extra))
                x += run
            else:
                x += 1
    return parts


def logo(cell, cx, cy, z, depth, ring_col="#ffffff", bolt_col="#ffd228", bolt_glow=True):
    size = len(LOGO) * cell
    return voxels(LOGO, cell, cx - size / 2, cy + size / 2, z, depth, {"#": ring_col, "Y": {"color": bolt_col, "glow": bolt_glow or None}})


def text(word, cell, left, top, z, depth, color):
    rows = ["" for _ in range(5)]
    for i, ch in enumerate(word):
        for r in range(5): rows[r] += FONT[ch][r] + ("." if i < len(word) - 1 else "")
    return voxels(rows, cell, left, top, z, depth, {"#": color})


def G(parts, pivot=(0, 0, 0), **kw):
    g = {"pivot": [R3(v) for v in pivot], "parts": parts}
    g.update({k: v for k, v in kw.items() if v is not None})
    return g


def osc(axis, amp, speed, phase=0):
    return {"axis": axis, "amp": amp, "speed": speed, "phase": phase}


# ===================== Flügel =====================
def feather(ax, ay, angle, length, w0, w1, z, stops, thick=0.3, segs=5, glow_from=None):
    """Feder mit Farbverlauf und spitz zulaufender Breite; angle = Grad nach außen (links)."""
    t = math.radians(angle)
    dx, dy = -math.sin(t), -math.cos(t)
    out = []
    for k in range(segs):
        s0, s1 = k / segs, (k + 1) / segs
        m = (s0 + s1) / 2 * length
        h = (s1 - s0) * length + 0.05
        w = w0 + (w1 - w0) * (s0 + s1) / 2
        px, py = ax + dx * m, ay + dy * m
        out.append(part([px - w / 2, py - h / 2, z], [w, h, thick], grad(stops, (s0 + s1) / 2),
                        glow=True if glow_from is not None and s0 >= glow_from else None, rot=[0, 0, R3(-angle)]))
    return out


def bone(points, color, thick=1.1):
    parts = []
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        parts.append(part([cx - L / 2 - 0.15, cy - thick / 2, -0.4], [L + 0.3, thick, 0.8], color, rot=[0, 0, R3(ang)]))
    return parts


def along(points, f):
    n = len(points) - 1
    i = min(int(f * n), n - 1)
    k = f * n - i
    (x0, y0), (x1, y1) = points[i], points[i + 1]
    return x0 + (x1 - x0) * k, y0 + (y1 - y0) * k


def wing_parts(stops, covert, glow_from, logo_on):
    """Echter Flügel: Oberflügel (am Rücken) + Handflügel (über das Handgelenk verbunden)."""
    arm_pts = [(0, 0), (-3.0, 1.2), (-6.0, 2.0), (-8.6, 2.3)]          # Schulter -> Handgelenk
    hand_pts = [(0, 0), (-3.0, -0.3), (-6.0, -1.2), (-8.4, -2.6)]      # Handgelenk -> Spitze (relativ zum Gelenk)
    arm = bone(arm_pts, grad(covert, 0.0))
    hand = bone(hand_pts, grad(covert, 0.0), thick=0.9)
    # Armschwingen: hängen am Oberflügel nach unten, leicht nach außen gefächert
    for i in range(8):
        ax, ay = along(arm_pts, 0.04 + i * 0.125)
        arm += feather(ax, ay - 0.2, 2 + i * 2.4, 9.2 + i * 0.45, 2.1, 1.25, -0.22 + (i % 2) * 0.1, stops, glow_from=glow_from)
    # Deckfedern (zwei Reihen, vorne)
    for i in range(9):
        ax, ay = along(arm_pts, 0.02 + i * 0.115)
        arm += feather(ax, ay + 0.2, 4 + i * 3, 4.2, 1.9, 1.3, 0.12, covert, segs=2)
        arm += feather(ax, ay + 0.4, 6 + i * 3, 2.4, 1.7, 1.2, 0.3, [covert[0], covert[0]], segs=1)
    # Handschwingen: lang, fächern weit nach außen
    for i in range(9):
        ax, ay = along(hand_pts, 0.02 + i * 0.12)
        length = 12.8 + i * 0.6 - max(0, i - 5) * 1.9
        hand += feather(ax, ay - 0.1, 14 + i * 9, length, 2.0, 0.9, -0.24 + (i % 2) * 0.1, stops, glow_from=glow_from)
    for i in range(7):
        ax, ay = along(hand_pts, 0.04 + i * 0.14)
        hand += feather(ax, ay + 0.25, 16 + i * 9, 3.6, 1.8, 1.2, 0.14, covert, segs=2)
    if logo_on:
        arm += logo(0.13, -5.0, -2.6, 0.48, 0.2)
    return arm, hand


def wings(stops, covert=None, spread=24, flap=14, speed=1.35, glow_from=0.62, logo_on=False):
    covert = covert or stops[:2]
    arm, hand = wing_parts(stops, covert, glow_from, logo_on)
    left_arm = G(arm, pivot=(-1.0, -1.6, -2.7), rot=[0, -spread, 12], osc=[osc("y", -flap, speed), osc("z", 4, speed)])
    left_hand = G(hand, pivot=(-8.6, 2.3, 0), rot=[0, -8, 4], osc=[osc("y", -flap * 0.8, speed, -0.7), osc("z", 6, speed, -0.7)], parent=0)
    right_arm, right_hand = mirror_group(left_arm), mirror_group(left_hand)
    right_hand["parent"] = 2
    return [left_arm, left_hand, right_arm, right_hand]


def crystal_wing():
    parts = []
    for th, L, w in [(28, 10, 1.2), (46, 13.5, 1.4), (64, 15.5, 1.5), (82, 14, 1.4), (100, 11.5, 1.25), (118, 8.5, 1.05), (136, 5.5, 0.85)]:
        t = math.radians(th)
        for k, (s0, s1, col, op) in enumerate([(0, 0.55, "#7fd6ff", 0.55), (0.55, 1.0, "#c8f1ff", 0.7)]):
            m = (s0 + s1) / 2 * L; h = (s1 - s0) * L + 0.05
            cx, cy = -math.sin(t) * m, math.cos(t) * m
            ww = w * (1 - 0.35 * (s0 + s1) / 2)
            parts.append(part([cx - ww / 2, cy - h / 2, -0.2], [ww, h, 0.4], col, opacity=op, glow=True, rot=[0, 0, th]))
        cx, cy = -math.sin(t) * L * 0.5, math.cos(t) * L * 0.5
        parts.append(part([cx - 0.15, cy - L * 0.48, -0.26], [0.3, L * 0.96, 0.52], "#ffffff", opacity=0.85, glow=True, rot=[0, 0, th]))
    return parts


# ===================== Kopf =====================
def crown(band, spike, tip, gem_cols=("#e0304a", "#3aa0ff", "#3ad06b"), r=4.9, spikes=8, glow_tips=False, opacity=None):
    parts = ring(0, 7.8, 0, r, 1.6, 0.55, band, n=28, opacity=opacity)
    parts += ring(0, 7.75, 0, r + 0.12, 0.35, 0.6, tip, n=28, opacity=opacity)
    for i in range(spikes):
        th = 2 * math.pi * (i + 0.5) / spikes
        x, z = r * math.cos(th), r * math.sin(th)
        rot = [0, R3(-math.degrees(th) - 90), 0]
        parts.append(part([x - 0.6, 9.4, z - 0.25], [1.2, 1.6, 0.5], spike, rot=rot, opacity=opacity))
        parts.append(part([x - 0.35, 11.0, z - 0.22], [0.7, 0.9, 0.44], spike, rot=rot, opacity=opacity))
        parts.append(part([x - 0.3, 11.9, z - 0.3], [0.6, 0.6, 0.6], tip, rot=rot, glow=glow_tips or None, opacity=opacity))
    for i, c in enumerate(gem_cols):
        th = math.radians(90 + (i - 1) * 40)
        x, z = r * math.cos(th), r * math.sin(th)
        parts.append(part([x - 0.4, 8.25, z - 0.2], [0.8, 0.8, 0.4], c, glow=True, rot=[0, R3(-math.degrees(th) - 90), 0]))
    return parts


def halo_ring(color, inner=None, r=3.6, y=0):
    parts = ring(0, y, 0, r, 0.55, 0.55, color, n=28, glow=True)
    if inner: parts += ring(0, y + 0.05, 0, r - 0.55, 0.45, 0.35, inner, n=24, glow=True)
    return parts


def beanie(c1="#d8283a", c2="#f4f4f7"):
    parts = [part([-4.65, 7.0, -4.65], [9.3, 2.2, 9.3], c2)]
    for x in (-4.0, -2.4, -0.8, 0.8, 2.4):
        parts.append(part([x, 7.05, 4.66], [0.8, 2.1, 0.08], lerp(c2, "#000000", 0.08)))
    rad = [(4.55, 1.2, c1), (4.3, 1.1, c2), (3.85, 1.0, c1), (3.15, 0.9, c2), (2.2, 0.8, c1)]
    y = 9.2
    for r, h, c in rad:
        parts += cyl(0, y, 0, r, h, c); y += h
    parts += sphere(0, y + 1.3, 0, 1.6, c2)
    return parts


def santa():
    parts = [part([-4.7, 7.0, -4.7], [9.4, 2.0, 9.4], "#f4f4f7")]
    tip = []
    y = 0
    for i, r in enumerate([4.4, 3.9, 3.3, 2.7, 2.1, 1.5]):
        tip += cyl(0, y, -i * 0.55, r, 1.25, "#d8283a"); y += 1.2
    tip += sphere(0, y + 1.0, -6 * 0.55 - 0.3, 1.5, "#f4f4f7")
    return [G(parts), G(tip, pivot=(0, 9.0, 0), rot=[-12, 0, 0], osc=[osc("x", 5, 1.2), osc("z", 3, 0.9, 1.0)])]


def tophat():
    p = cyl(0, 8.0, 0, 5.6, 0.5, "#18181b") + cyl(0, 8.5, 0, 3.7, 5.6, "#1b1b20") + cyl(0, 8.5, 0, 3.78, 1.1, "#f4f4f7")
    p += cyl(0, 14.1, 0, 3.75, 0.2, "#26262c")
    return p


def cap_with_logo():
    p = [part([-4.5, 7.4, -4.5], [9.0, 1.8, 9.0], "#18181b")]
    p += cyl(0, 9.2, 0, 4.3, 0.9, "#18181b") + cyl(0, 10.1, 0, 3.5, 0.6, "#1d1d22") + cyl(0, 10.7, 0, 2.2, 0.35, "#222228")
    p += sphere(0, 11.15, 0, 0.45, "#ffd228", steps=3)
    p += cyl(0, 7.4, 3.6, 4.4, 0.35, "#141416")
    p += logo(0.13, 0, 8.6, 4.52, 0.12)
    return p


def antlers():
    one = []
    for (x, y, h, a, w) in [(-3.0, 7.9, 3.2, 18, 0.9), (-4.0, 10.8, 2.6, 30, 0.75), (-5.2, 13.0, 2.2, 14, 0.62),
                            (-3.9, 11.8, 1.8, -28, 0.6), (-6.0, 12.0, 1.6, 62, 0.58), (-5.1, 14.8, 1.4, -10, 0.5)]:
        one.append(part([x - w / 2, y, -w / 2], [w, h, w], "#8a5a34", rot=[0, 0, a]))
    nose = sphere(0, 2.8, 4.25, 0.8, "#ff2a3d", steps=4, glow=True)
    return [G(one + mirror(one)), G(nose, pulse=1.4)]


def earmuffs():
    band = []
    for i in range(13):
        th = math.radians(180 * i / 12)
        x, y = 5.0 * math.cos(th), 5.0 + 4.0 * math.sin(th)
        band.append(part([x - 0.65, y - 0.35, -0.6], [1.3, 0.7, 1.2], "#e9e9ef", rot=[0, 0, R3(math.degrees(th) - 90)]))
    cupL = cyl(0, 0, 0, 2.1, 1.4, "#ffffff") + cyl(0, 1.3, 0, 1.4, 0.25, "#7fd0ff", glow=True)
    gL = G(cupL, pivot=(-5.0, 3.5, 0), rot=[0, 0, 90])
    return [G(band), gL, mirror_group(gL)]


def headphones():
    band = []
    for i in range(13):
        th = math.radians(180 * i / 12)
        x, y = 4.9 * math.cos(th), 4.4 + 4.4 * math.sin(th)
        band.append(part([x - 0.6, y - 0.3, -0.75], [1.2, 0.6, 1.5], "#202025", rot=[0, 0, R3(math.degrees(th) - 90)]))
    cup = cyl(0, 0, 0, 2.0, 1.3, "#202025") + cyl(0, 1.25, 0, 1.3, 0.2, "#ffd228", glow=True)
    g = G(cup, pivot=(-4.9, 3.6, 0), rot=[0, 0, 90])
    return [G(band), g, mirror_group(g)]


def bunny():
    def ear(x):
        parts = []
        for k, (w, h) in enumerate([(1.7, 1.6), (1.9, 1.8), (1.8, 1.8), (1.4, 1.4)]):
            parts.append(part([-w / 2, k * 1.55, -0.5], [w, h, 1.0], "#f6f6f8"))
            if k < 3: parts.append(part([-w / 2 + 0.4, k * 1.55 + 0.2, 0.5], [w - 0.8, h - 0.2, 0.08], "#ffb3c8"))
        return G(parts, pivot=(x, 8.0, 0), rot=[0, 0, 8 if x < 0 else -8], osc=[osc("x", 6, 0.8, 0 if x < 0 else 1.3)])
    return [ear(-2.2), ear(2.2)]


def cat_ears(col="#26262b", inner="#ff9ec8"):
    def ear(x):
        p = [part([-1.3, 0, -0.45], [2.6, 1.0, 0.9], col), part([-1.0, 1.0, -0.45], [2.0, 0.9, 0.9], col),
             part([-0.6, 1.9, -0.45], [1.2, 0.8, 0.9], col), part([-0.25, 2.7, -0.45], [0.5, 0.5, 0.9], col),
             part([-0.8, 0.3, 0.46], [1.6, 1.5, 0.06], inner)]
        return G(p, pivot=(x, 8.0, 0.5), rot=[0, 0, 10 if x < 0 else -10], osc=[osc("z", 4, 0.5, 0 if x < 0 else 2)])
    return [ear(-2.6), ear(2.6)]


def horns():
    one = []
    for k, (r, a) in enumerate([(0.95, 10), (0.8, 25), (0.65, 40), (0.5, 58), (0.35, 75)]):
        one.append(part([-3.2 - k * 0.7 - r, 7.8 + k * 1.05, -r], [2 * r, 1.25, 2 * r], lerp("#7a0d16", "#ff4d5e", k / 4), rot=[0, 0, a]))
    return one + mirror(one)


def storm_cloud():
    p = []
    for (x, y, z, r) in [(0, 13.6, 0, 2.6), (-2.6, 13.0, 0.4, 2.0), (2.5, 13.1, -0.3, 2.1), (-1.0, 14.6, -0.6, 1.9), (1.3, 14.4, 0.6, 1.8)]:
        p += sphere(x, y, z, r, "#5d6272", steps=4, colors=["#4a4f5d", "#565b6a", "#646a7a", "#737a8b"])
    bolts = []
    for x, z in [(-2.0, 0.6), (1.6, -0.6)]:
        bolts += [part([x, 10.2, z], [0.55, 1.5, 0.55], "#ffd228", glow=True, rot=[0, 0, 22]),
                  part([x + 0.55, 9.0, z], [0.55, 1.4, 0.55], "#fff3a8", glow=True, rot=[0, 0, -22])]
    return [G(p, bob={"amp": 0.35, "speed": 0.9}), G(bolts, pulse=3.0, bob={"amp": 0.35, "speed": 0.9})]


def floating_logo():
    return [G(logo(0.22, 0, 0, -0.35, 0.7), pivot=(0, 14.0, 0), spin=60, bob={"amp": 0.6, "speed": 1.4}, pulse=1.2)]


# ===================== Rücken / Hals / Begleiter =====================
def scarf():
    red, white = "#c4202c", "#f4f4f7"
    wrap = [part([-4.7, -1.8, -2.7], [9.4, 2.4, 5.4], red), part([-4.75, -1.05, -2.75], [9.5, 0.55, 5.5], white)]
    tail = []
    for k in range(4):
        tail.append(part([-1.1, -1.9 * (k + 1), -0.35], [2.2, 1.95, 0.7], red if k % 2 == 0 else white))
    for x in (-1.0, -0.2, 0.6):
        tail.append(part([x, -8.4, -0.35], [0.4, 0.8, 0.7], white))
    return [G(wrap), G(tail, pivot=(1.6, -1.4, 2.8), rot=[8, 0, 4], osc=[osc("x", 6, 1.1), osc("z", 4, 0.8, 0.7)])]


def frost_shield():
    p = []
    for k, (w, y) in enumerate([(4.2, -1.6), (6.2, -2.6), (7.2, -3.6), (7.4, -4.6), (7.4, -5.6), (7.0, -6.6), (6.2, -7.6), (5.0, -8.6), (3.2, -9.6)]):
        p.append(part([-w / 2, y, -3.45], [w, 1.02, 0.7], grad(["#9be3ff", "#4fb8f0", "#2a7fc0"], k / 8), opacity=0.9))
    p += [part([-0.5, -9.6, -3.65], [1.0, 8.0, 0.25], "#ffffff", glow=True),
          part([-3.0, -5.3, -3.65], [6.0, 0.9, 0.25], "#ffffff", glow=True)]
    p += cyl(0, -3.7, -4.9, 1.0, 0.3, "#e8fbff", glow=True)
    return [G(p, pulse=0.8)]


def gift():
    box = [part([-3.6, -9.8, -6.3], [7.2, 7.2, 4.0], "#2a9d5c"), part([-3.65, -9.85, -6.35], [7.3, 1.2, 4.1], "#24864f"),
           part([-0.6, -9.9, -6.4], [1.2, 7.4, 4.2], "#ffd228"), part([-3.7, -6.8, -6.4], [7.4, 1.2, 4.2], "#ffd228")]
    bow = [part([-2.3, 0, -0.5], [2.2, 1.3, 1.0], "#ffd228", rot=[0, 0, 25]), part([0.1, 0, -0.5], [2.2, 1.3, 1.0], "#ffd228", rot=[0, 0, -25]),
           part([-0.5, -0.1, -0.55], [1.0, 1.0, 1.1], "#f0b818")]
    return [G(box), G(bow, pivot=(0, -2.2, -4.3), osc=[osc("z", 5, 1.0)])]


def qeeker_banner():
    pole = [part([-0.35, -11, -3.6], [0.7, 22, 0.7], "#d9d9de")] + sphere(0, 11.4, -3.25, 0.8, "#ffd228", steps=4, glow=True)
    cloth = [part([0.3, -10, -0.25], [8, 10, 0.5], "#141416"), part([0.3, -0.45, -0.3], [8, 0.45, 0.6], "#ffd228"),
             part([0.3, -10, -0.3], [8, 0.45, 0.6], "#ffd228")]
    cloth += logo(0.17, 4.3, -3.8, -0.55, 0.3)
    cloth += text("QEEKER", 0.22, 1.1, -7.1, -0.55, 0.25, "#ffffff")
    return [G(pole), G(cloth, pivot=(0.2, 10.8, -3.25), osc=[osc("y", 9, 0.9)])]


def qeeker_backpack():
    p = [part([-3.6, -9.6, -4.8], [7.2, 8.2, 2.8], "#18181b"), part([-3.1, -6.6, -5.5], [6.2, 3.6, 0.8], "#232328"),
         part([-3.7, -2.0, -4.9], [7.4, 0.8, 3.0], "#ffd228"), part([-3.7, -9.7, -4.9], [7.4, 0.5, 3.0], "#26262c")]
    p += cyl(0, -1.2, -3.4, 0.5, 0.7, "#ffd228")
    p += logo(0.12, 0, -7.6, -5.62, 0.12)
    return [G(p)]


def fox_tail(c1="#ff8a3d", c2="#ffffff"):
    segs, y = [], 0
    for k, r in enumerate([1.1, 1.5, 1.85, 2.0, 1.85, 1.45, 0.9]):
        col = c1 if k < 5 else c2
        segs += cyl(0, y - 1.5, 0, r, 1.55, col)
        y -= 1.5
    return [G(segs, pivot=(0, -10.5, -2.4), rot=[62, 0, 0], osc=[osc("y", 14, 1.0), osc("x", 4, 0.7, 1.0)])]


def snowman():
    w = "#f4f4f7"
    p = sphere(0, 0, 0, 2.3, w, steps=6) + sphere(0, 3.4, 0, 1.6, w, steps=5)
    p += [part([-0.75, 3.7, 1.45], [0.4, 0.4, 0.2], "#111"), part([0.35, 3.7, 1.45], [0.4, 0.4, 0.2], "#111")]
    p += [part([-0.2, 3.1, 1.4], [0.4, 0.4, 1.3], "#ff8a1c")]
    p += cyl(0, 4.7, 0, 1.75, 0.3, "#18181b") + cyl(0, 5.0, 0, 1.1, 1.6, "#1b1b20") + cyl(0, 5.0, 0, 1.14, 0.35, "#d8283a")
    p += ring(0, 1.9, 0, 1.75, 0.6, 0.45, "#d8283a", n=16)
    for y in (0.9, 0.0, -0.9):
        p.append(part([-0.2, y, 2.2], [0.4, 0.4, 0.2], "#111"))
    return [G(p, pivot=(-10, -3, 0), rot=[0, 25, 0], bob={"amp": 0.9, "speed": 1.2}, osc=[osc("z", 4, 0.9)])]


def qeeker_orb():
    p = sphere(0, 0, 0, 1.9, "#18181b", steps=6, colors=["#141416", "#18181b", "#1c1c21", "#1c1c21", "#18181b", "#141416"])
    p += ring(0, -0.2, 0, 2.0, 0.4, 0.3, "#ffd228", n=20, glow=True)
    p += logo(0.075, 0, 0.4, 1.86, 0.08)
    return [G(p, pivot=(-9, -1, -1), spin=50, bob={"amp": 1.1, "speed": 1.1}, pulse=1.6)]


def ghost():
    p = sphere(0, 0, 0, 2.0, "#f0f0f6", steps=5, opacity=0.85)
    for k, x in enumerate((-1.4, -0.45, 0.5, 1.45)):
        p.append(part([x - 0.45, -2.6 - (k % 2) * 0.4, -0.45], [0.9, 1.4, 0.9], "#f0f0f6", opacity=0.85))
    p += [part([-0.85, 0.3, 1.7], [0.5, 0.7, 0.3], "#18181b"), part([0.35, 0.3, 1.7], [0.5, 0.7, 0.3], "#18181b")]
    return [G(p, pivot=(9.5, 0, -1), rot=[0, -25, 0], bob={"amp": 1.3, "speed": 1.0}, osc=[osc("z", 6, 0.8)])]


# ===================== Katalog =====================
def item(id, name, slot, rarity, set_, card, groups=None, particle=None):
    d = {"id": id, "name": name, "slot": slot, "rarity": rarity, "set": set_, "card": card}
    if groups is not None:
        d["groups"] = groups if isinstance(groups[0], dict) and "parts" in groups[0] else [G(groups)]
    if particle: d["particle"] = particle
    return d


QK = ["#101012", "#ffffff"]; WIN = ["#0f2a3d", "#ffffff"]; FROST = ["#06243d", "#5cc8ff"]; PHX = ["#2a0705", "#ff6a1a"]
THU = ["#14151c", "#ffd228"]; VOID = ["#0d0418", "#a05cff"]; CLS = ["#18181b", "#c9c9d1"]

C = [
    # qeeker
    item("qeeker-logo", "qeeker Logo", "head", "Legendär", "qeeker", QK, floating_logo()),
    item("qeeker-halo", "qeeker Halo", "head", "Episch", "qeeker", QK, [G(halo_ring("#ffffff", "#ffd228"), pivot=(0, 11.0, 0), spin=25, bob={"amp": 0.35, "speed": 1.1}, pulse=1.2)]),
    item("qeeker-crown", "qeeker Krone", "head", "Episch", "qeeker", QK, [G(crown("#f4f4f7", "#f4f4f7", "#ffd228", ("#ffd228", "#18181b", "#ffd228"), glow_tips=True) + logo(0.11, 0, 8.6, 5.42, 0.1))]),
    item("qeeker-cap", "qeeker Cap", "head", "Selten", "qeeker", QK, [G(cap_with_logo())]),
    item("qeeker-wings", "qeeker Flügel", "back", "Legendär", "qeeker", QK, wings(["#ffffff", "#ececf0", "#c9c9d1", "#3a3a42"], ["#ffffff", "#f2f2f5"], glow_from=2, logo_on=True)),
    item("qeeker-banner", "qeeker Banner", "back", "Episch", "qeeker", QK, qeeker_banner()),
    item("qeeker-backpack", "qeeker Rucksack", "back", "Selten", "qeeker", QK, qeeker_backpack()),
    item("qeeker-orb", "qeeker Orb", "pet", "Episch", "qeeker", QK, qeeker_orb()),
    item("aura-sparkle", "qeeker Glanz", "aura", "Selten", "qeeker", QK, particle="sparkle"),
    # Winterzauber
    item("beanie", "Bommelmütze", "head", "Selten", "Winterzauber", WIN, [G(beanie())]),
    item("santa", "Weihnachtsmütze", "head", "Selten", "Winterzauber", WIN, santa()),
    item("antlers", "Rentiergeweih", "head", "Episch", "Winterzauber", WIN, antlers()),
    item("earmuffs", "Ohrenschützer", "head", "Normal", "Winterzauber", WIN, earmuffs()),
    item("scarf", "Winterschal", "neck", "Normal", "Winterzauber", WIN, scarf()),
    item("gift", "Geschenk-Rucksack", "back", "Selten", "Winterzauber", WIN, gift()),
    item("snowman", "Mini-Schneemann", "pet", "Legendär", "Winterzauber", WIN, snowman()),
    item("aura-snow", "Schneefall", "aura", "Episch", "Winterzauber", WIN, particle="snow"),
    # Froststurm
    item("frost-crown", "Frostkrone", "head", "Legendär", "Froststurm", FROST,
         [G(crown("#bdefff", "#8fdcff", "#ffffff", ("#5cc8ff", "#ffffff", "#5cc8ff"), glow_tips=True, opacity=0.85)),
          G(halo_ring("#d9f6ff", r=3.0), pivot=(0, 13.8, 0), spin=-30, pulse=1.0)]),
    item("frost-wings", "Frostflügel", "back", "Legendär", "Froststurm", FROST,
         [G(crystal_wing(), pivot=(-1.2, -2.6, -2.6), rot=[0, -22, 0], osc=[osc("y", -10, 1.0), osc("z", 4, 1.0)], pulse=0.9)] +
         [mirror_group(G(crystal_wing(), pivot=(-1.2, -2.6, -2.6), rot=[0, -22, 0], osc=[osc("y", -10, 1.0), osc("z", 4, 1.0)], pulse=0.9))]),
    item("frost-shield", "Frostschild", "back", "Episch", "Froststurm", FROST, frost_shield()),
    # Phönix
    item("phoenix-wings", "Phönixflügel", "back", "Legendär", "Phönix", PHX, wings(["#6e0b10", "#c4161c", "#ff5a14", "#ffb02e", "#ffe27a"], ["#8f0f12", "#b3141b"], glow_from=0.5, flap=16, speed=1.5)),
    item("phoenix-crown", "Flammenkrone", "head", "Episch", "Phönix", PHX, [G(crown("#8f0f12", "#ff5a14", "#ffd34d", ("#ffd34d", "#ff5a14", "#ffd34d"), glow_tips=True), pulse=2.0)]),
    item("aura-flame", "Phönixfeuer", "aura", "Episch", "Phönix", PHX, particle="flame"),
    # Donner
    item("thunder-wings", "Sturmflügel", "back", "Legendär", "Donner", THU, wings(["#1a1b22", "#2c2e38", "#3f4250", "#ffd228"], ["#121318", "#1e2028"], glow_from=0.78)),
    item("storm-cloud", "Sturmwolke", "head", "Episch", "Donner", THU, storm_cloud()),
    item("aura-spark", "Funkenflug", "aura", "Selten", "Donner", THU, particle="spark"),
    # Void
    item("void-wings", "Void-Flügel", "back", "Legendär", "Void", VOID, wings(["#0c0612", "#2a0f4d", "#5a22a8", "#c77dff", "#ffb8f0"], ["#120820", "#1e0d36"], glow_from=0.55)),
    item("void-halo", "Void-Heiligenschein", "head", "Episch", "Void", VOID,
         [G(halo_ring("#c77dff", "#ff5fd2", r=3.7), pivot=(0, 11.2, 0), spin=40, pulse=1.4), G(halo_ring("#ff5fd2", r=2.5), pivot=(0, 12.3, 0), spin=-60, pulse=1.4)]),
    item("ghost", "Void-Geist", "pet", "Episch", "Void", VOID, ghost()),
    item("aura-portal", "Void-Aura", "aura", "Selten", "Void", VOID, particle="portal"),
    # Klassiker
    item("angel-wings", "Engelsflügel", "back", "Selten", None, CLS, wings(["#ffffff", "#f4f4f7", "#e6e6ec", "#d4d4dc"], ["#ffffff", "#f6f6f8"], glow_from=2, flap=12, speed=1.15)),
    item("crown", "Krone", "head", "Selten", None, ["#2a1d05", "#f0c14b"], [G(crown("#e0a92e", "#f0c14b", "#fff1c4"))]),
    item("halo", "Heiligenschein", "head", "Normal", None, ["#2a2410", "#ffe27a"], [G(halo_ring("#ffe27a"), pivot=(0, 11.0, 0), bob={"amp": 0.3, "speed": 1.1}, pulse=1.0)]),
    item("tophat", "Zylinder", "head", "Normal", None, CLS, [G(tophat())]),
    item("headphones", "Kopfhörer", "head", "Normal", None, ["#18181b", "#ffd228"], headphones()),
    item("horns", "Hörner", "head", "Normal", None, ["#2a0508", "#e0304a"], [G(horns())]),
    item("bunny", "Hasenohren", "head", "Normal", None, ["#2a1a22", "#ffb3c8"], bunny()),
    item("cat-ears", "Katzenohren", "head", "Normal", None, ["#1e1e24", "#ff9ec8"], cat_ears()),
    item("fox-tail", "Fuchsschwanz", "back", "Selten", None, ["#2a1206", "#ff8a3d"], fox_tail()),
    item("aura-cherry", "Kirschblüten", "aura", "Selten", None, ["#3a0f24", "#ff9ec8"], particle="cherry"),
]

# Slots wie im NoRisk-Stil aufteilen (ein Teil pro Slot)
WING_IDS = {"qeeker-wings", "frost-wings", "phoenix-wings", "thunder-wings", "void-wings", "angel-wings"}
for c in C:
    if c["slot"] == "head": c["slot"] = "hat"
    elif c["slot"] == "pet":
        c["slot"] = "buddy"
        for g in c.get("groups", []):
            if "parent" not in g: g["pivot"] = [g["pivot"][0] + 3, g["pivot"][1] - 3, g["pivot"][2]]  # weiter zur Seite wie die neuen Begleiter
    elif c["slot"] == "back" and c["id"] in WING_IDS: c["slot"] = "wings"

from cosmetics_v2 import catalog
C += catalog()
SLOTS = ["hat", "bandana", "face", "wings", "back", "shield", "hand", "neck", "suit", "overlay", "shoes", "buddy", "aura"]
assert len({c["id"] for c in C}) == len(C), "doppelte IDs"
out = {"_info": "Erzeugt von tools/make_cosmetics.py – Koordinaten siehe dort und in cosmetics_v2.py.", "slots": SLOTS, "cosmetics": C}
path = os.path.normpath(os.path.join(HERE, "..", "launcher", "resources", "cosmetics.json"))
with open(path, "w") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
n_parts = sum(len(g["parts"]) for c in C for g in c.get("groups", []))
print(f"{len(C)} Cosmetics, {n_parts} Teile -> {path} ({os.path.getsize(path) // 1024} KB)")
