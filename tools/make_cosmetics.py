"""Erzeugt launcher/resources/cosmetics.json – wird vom Launcher (3D-Vorschau) UND von der Mod (im Spiel) gelesen.

Koordinaten in Pixeln: Ursprung = Hals-Mitte, y nach oben, z nach vorne (Gesicht).
Kopf: x -4..4, y 0..8, z -4..4.  Körper: x -4..4, y -12..0, z -2..2 (Rücken bei z = -2).

Slots:  head (Kopf) | back (Rücken) | neck (Hals) | pet (Begleiter) | aura (Partikel)
Teil:   from, size, color  + optional opacity (0-1), glow (leuchtet im Dunkeln), rot [x,y,z] Grad um die Teilmitte
Gruppe: pivot [x,y,z], rot [x,y,z] Grundwinkel, flap {amp, speed} (Flügelschlag um y), spin (Grad/s um y),
        bob {amp, speed} (auf und ab), parts [...]
Aura:   particle = snow | flame | spark | portal | cherry | sparkle

Neu erzeugen:  python3 tools/make_cosmetics.py
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
LOGO = json.load(open(os.path.join(HERE, "logo_grid.json")))  # 26x26, '#' = Ring, 'Y' = Blitz

FONT = {  # 4x5 Pixel-Schrift
    "Q": [".##.", "#..#", "#..#", "#.#.", ".#.#"], "E": ["####", "#...", "###.", "#...", "####"],
    "K": ["#..#", "#.#.", "##..", "#.#.", "#..#"], "R": ["###.", "#..#", "###.", "#.#.", "#..#"],
}


def part(f, s, c, **kw):
    p = {"from": [round(v, 3) for v in f], "size": [round(v, 3) for v in s], "color": c}
    p.update({k: v for k, v in kw.items() if v is not None})
    return p


def mirror(parts):
    out = []
    for p in parts:
        q = dict(p)
        q["from"] = [round(-(p["from"][0] + p["size"][0]), 3), p["from"][1], p["from"][2]]
        if "rot" in p:
            q["rot"] = [p["rot"][0], -p["rot"][1], -p["rot"][2]]
        out.append(q)
    return out


def voxels(grid, cell, left, top, z, depth, colors, plane="xy", **kw):
    """Raster als Würfel; waagerechte Läufe werden zu einem Würfel zusammengefasst."""
    parts = []
    for gy, row in enumerate(grid):
        x = 0
        while x < len(row):
            ch = row[x]
            if ch in colors:
                run = 1
                while x + run < len(row) and row[x + run] == ch:
                    run += 1
                c = colors[ch]
                extra = dict(kw)
                if isinstance(c, dict):
                    extra.update({k: v for k, v in c.items() if k != "color"})
                    c = c["color"]
                if plane == "xy":   # liegt auf der Vorder-/Rückseite
                    parts.append(part([left + x * cell, top - (gy + 1) * cell, z], [run * cell, cell, depth], c, **extra))
                else:               # liegt flach (xz), z.B. über dem Kopf
                    parts.append(part([left + x * cell, z, top - (gy + 1) * cell], [run * cell, depth, cell], c, **extra))
                x += run
            else:
                x += 1
    return parts


def text_grid(word):
    rows = ["" for _ in range(5)]
    for i, ch in enumerate(word):
        for r in range(5):
            rows[r] += FONT[ch][r] + ("." if i < len(word) - 1 else "")
    return rows


def logo_parts(cell, cx, cy, z, depth, ring, bolt, **kw):
    size = len(LOGO) * cell
    return voxels(LOGO, cell, cx - size / 2, cy + size / 2, z, depth, {"#": ring, "Y": bolt}, **kw)


def wing_groups(parts, spread, flap_amp, flap_speed, pivot=(1, -3, -2.6)):
    px, py, pz = pivot
    return [
        {"pivot": [-px, py, pz], "rot": [0, -spread, 0], "flap": {"amp": -flap_amp, "speed": flap_speed}, "parts": parts},
        {"pivot": [px, py, pz], "rot": [0, spread, 0], "flap": {"amp": flap_amp, "speed": flap_speed}, "parts": mirror(parts)},
    ]


# ---------- Bausteine ----------
def feather_wing(c_base, c_mid, c_tip, glow_tip=True, n=9, edge=None, glow_mid=True, covert=None):
    """Gefächerter Flügel: Knochen schräg nach oben, Federn hängen daran und fächern nach außen auf."""
    up = math.radians(16)
    bdir = (-math.cos(up), math.sin(up))
    parts = []
    bone_len = 17
    cx, cy = bdir[0] * bone_len / 2, bdir[1] * bone_len / 2
    parts.append(part([cx - bone_len / 2, cy - 0.8, -0.4], [bone_len, 1.6, 0.8], edge or c_base, glow=True if edge else None, rot=[0, 0, -16]))
    for i in range(n):
        t = 1.2 + i * 1.75
        ax, ay = bdir[0] * t, bdir[1] * t - 0.4
        th = 3 + i * 6.2
        L = 6.2 + i * 1.15 + max(0, i - 5) * 0.9
        dx, dy = -math.sin(math.radians(th)), -math.cos(math.radians(th))
        z = -0.25 if i % 2 else 0.05
        segs = [(0, 0.42, c_base, None, 1.7), (0.42, 0.74, c_mid, glow_mid or None, 1.6), (0.74, 1.0, c_tip, glow_tip or None, 1.15)]
        for s0, s1, col, gl, w in segs:
            m = (s0 + s1) / 2 * L
            h = (s1 - s0) * L
            px, py = ax + dx * m, ay + dy * m
            parts.append(part([px - w / 2, py - h / 2, z], [w, h, 0.45], col, glow=gl, rot=[0, 0, -th]))
        if i < n - 2:  # kurze Deckfedern vorne
            m, h = L * 0.22, L * 0.44
            px, py = ax + dx * m, ay + dy * m
            parts.append(part([px - 0.9, py - h / 2, 0.45], [1.8, h, 0.35], covert or c_base, rot=[0, 0, -th]))
    return parts


def shard_wing():
    parts = []
    for th, L, w in [(32, 10, 1.3), (52, 13.5, 1.5), (72, 15, 1.6), (92, 13, 1.5), (112, 10.5, 1.3), (132, 7.5, 1.1), (150, 5, 0.9)]:
        t = math.radians(th)
        cx, cy = -math.sin(t) * L / 2, math.cos(t) * L / 2
        parts.append(part([cx - w / 2, cy - L / 2, -0.2], [w, L, 0.4], "#6fd0ff", opacity=0.55, glow=True, rot=[0, 0, th]))
        L2 = L * 0.55
        cx2, cy2 = -math.sin(t) * (L - L2 / 2), math.cos(t) * (L - L2 / 2)
        parts.append(part([cx2 - 0.25, cy2 - L2 / 2, -0.25], [0.5, L2, 0.5], "#d8f6ff", opacity=0.8, glow=True, rot=[0, 0, th]))
    return parts


def spike_crown(colors, glow=True, opacity=None, heights=(2.6, 3.6, 2.2, 4.2, 2.2, 3.6, 2.6)):
    parts = []
    for f, s in [([-4.6, 8, 4.1], [9.2, 1.2, 0.5]), ([-4.6, 8, -4.6], [9.2, 1.2, 0.5]),
                 ([-4.6, 8, -4.1], [0.5, 1.2, 8.2]), ([4.1, 8, -4.1], [0.5, 1.2, 8.2])]:
        parts.append(part(f, s, colors[0], opacity=opacity))
    for x, h in zip([-4.1, -2.8, -1.4, -0.5, 0.6, 1.8, 3.1], heights):
        for z in (4.1, -4.6):
            parts.append(part([x, 9.2, z], [1, h * 0.6, 0.5], colors[1], opacity=opacity))
            parts.append(part([x + 0.2, 9.2 + h * 0.6, z], [0.6, h * 0.4, 0.5], colors[2], glow=glow or None, opacity=opacity))
    for z in (-2, 0.5, 2.5):
        for x in (-4.6, 4.1):
            parts.append(part([x, 9.2, z], [0.5, 2.2, 1], colors[1], opacity=opacity))
            parts.append(part([x, 11.4, z + 0.2], [0.5, 1.2, 0.6], colors[2], glow=glow or None, opacity=opacity))
    return parts


def halo(color, y=11, r=3.4, opacity=None):
    o = dict(glow=True, opacity=opacity)
    return [part([-r + 0.6, y, r], [2 * r - 1.2, 0.6, 0.6], color, **o), part([-r + 0.6, y, -r - 0.6], [2 * r - 1.2, 0.6, 0.6], color, **o),
            part([-r - 0.6, y, -r + 0.6], [0.6, 0.6, 2 * r - 1.2], color, **o), part([r, y, -r + 0.6], [0.6, 0.6, 2 * r - 1.2], color, **o),
            part([-r, y, r - 0.6], [0.6, 0.6, 0.6], color, **o), part([r - 0.6, y, r - 0.6], [0.6, 0.6, 0.6], color, **o),
            part([-r, y, -r], [0.6, 0.6, 0.6], color, **o), part([r - 0.6, y, -r], [0.6, 0.6, 0.6], color, **o)]


def storm_cloud():
    g, d = "#5a5f6e", "#454a57"
    parts = [part([-4, 13, -3], [8, 2.2, 6], g), part([-2.5, 14.6, -2.2], [5, 1.8, 4.4], "#6b7182"),
             part([-5, 12.6, -2], [3, 1.8, 4], d), part([2.2, 12.8, -2.5], [3, 1.8, 4.5], d)]
    for x, z in [(-2.5, 0.5), (1.8, -1)]:
        parts.append(part([x, 11.2, z], [0.6, 1.6, 0.6], "#ffd228", glow=True, rot=[0, 0, 20]))
        parts.append(part([x + 0.5, 10.2, z], [0.6, 1.4, 0.6], "#fff3a8", glow=True, rot=[0, 0, -20]))
    return parts


def frost_shield():
    parts = [part([-w / 2, y, -3.4], [w, 1, 0.7], "#5cc8ff", opacity=0.85)
             for w, y in [(4, -1.5), (6, -2.5), (7, -3.5), (7, -4.5), (7, -5.5), (7, -6.5), (6, -7.5), (5, -8.5), (3, -9.5)]]
    return parts + [part([-0.6, -9.5, -3.6], [1.2, 8, 0.3], "#ffffff", glow=True),
                    part([-3, -5.2, -3.6], [6, 1, 0.3], "#ffffff", glow=True),
                    part([-1.2, -5.9, -3.75], [2.4, 2.4, 0.3], "#e8fbff", glow=True)]


# ---------- Winterzauber ----------
def beanie():
    parts, red, white = [], "#d8283a", "#f4f4f7"
    parts.append(part([-4.6, 7.4, -4.6], [9.2, 1.6, 9.2], white))            # Umschlag
    for i, (inset, h) in enumerate([(4.4, 1.2), (4.2, 1.2), (3.8, 1.1), (3.2, 1.0), (2.4, 0.9)]):
        parts.append(part([-inset, 9 + i * 1.1, -inset], [inset * 2, h, inset * 2], red if i % 2 == 0 else white))
    parts.append(part([-1.6, 14.4, -1.6], [3.2, 3.2, 3.2], white))            # Bommel
    for x in (-3.9, -1.3, 1.3):                                               # Strickmuster
        parts.append(part([x, 7.6, 4.62], [1.2, 1.2, 0.1], "#d8283a"))
    return parts


def earmuffs():
    band, fur = "#e8e8ee", "#ffffff"
    return [part([-4.6, 8, -0.7], [9.2, 0.8, 1.4], band), part([-5.1, 5, -0.6], [0.7, 3, 1.2], band), part([4.4, 5, -0.6], [0.7, 3, 1.2], band),
            part([-5.9, 2, -2.2], [1.9, 3.8, 4.4], fur), part([4, 2, -2.2], [1.9, 3.8, 4.4], fur),
            part([-6.2, 2.6, -1.4], [0.4, 2.6, 2.8], "#5cc8ff"), part([5.8, 2.6, -1.4], [0.4, 2.6, 2.8], "#5cc8ff")]


def antlers():
    b, l = "#7a4b2a", "#9a6a40"
    one = [part([-3.6, 8, -0.6], [1, 2.4, 1], b), part([-4.6, 10, -0.5], [1, 2.4, 0.8], l), part([-5.6, 12, -0.4], [0.8, 2.2, 0.7], l),
           part([-6.6, 11.4, -0.4], [1.4, 0.7, 0.7], l), part([-4.2, 12.6, -0.4], [0.7, 1.6, 0.7], l), part([-6.2, 13.6, -0.3], [0.7, 1.4, 0.6], l)]
    return one + mirror(one) + [part([-0.8, 2.2, 4.0], [1.6, 1.4, 1.0], "#ff2a3d", glow=True)]  # leuchtende Rentiernase


def scarf():
    red, stripe = "#c21f2b", "#f4f4f7"
    parts = [part([-4.6, -1.6, -2.6], [9.2, 2.2, 5.2], red),            # um den Hals
             part([-4.65, -0.8, -2.65], [9.3, 0.5, 5.3], stripe)]
    for i, y in enumerate([-3.4, -5.2, -7.0]):                              # Ende hängt vorne runter
        parts.append(part([1.2, y, 2.4], [2.2, 1.8, 0.7], red if i % 2 == 0 else stripe))
    parts += [part([1.2, -7.6, 2.4], [0.4, 0.6, 0.7], stripe), part([2.0, -7.6, 2.4], [0.4, 0.6, 0.7], stripe), part([2.8, -7.6, 2.4], [0.4, 0.6, 0.7], stripe)]
    return parts


def gift():
    box, rib = "#2a9d5c", "#ffd228"
    return [part([-3.6, -9.6, -6.2], [7.2, 7.2, 4.0], box),
            part([-0.6, -9.7, -6.3], [1.2, 7.4, 4.2], rib), part([-3.7, -6.6, -6.3], [7.4, 1.2, 4.2], rib),
            part([-2.2, -2.4, -5.0], [2, 1.4, 1.2], rib, rot=[0, 0, 25]), part([0.2, -2.4, -5.0], [2, 1.4, 1.2], rib, rot=[0, 0, -25])]


def snowman():
    w = "#f4f4f7"
    return [part([-2.2, -2.2, -2.2], [4.4, 4.4, 4.4], w), part([-1.6, 2.2, -1.6], [3.2, 3.2, 3.2], w),
            part([-0.9, 3.7, 1.6], [0.5, 0.5, 0.2], "#111"), part([0.4, 3.7, 1.6], [0.5, 0.5, 0.2], "#111"),
            part([-0.25, 3.0, 1.6], [0.5, 0.5, 1.4], "#ff8a1c"),                                  # Karottennase
            part([-0.3, 1, 2.2], [0.6, 0.6, 0.2], "#111"), part([-0.3, -0.4, 2.2], [0.6, 0.6, 0.2], "#111"),
            part([-1.8, 5.4, -1.8], [3.6, 0.5, 3.6], "#1b1b1f"), part([-1.2, 5.9, -1.2], [2.4, 2, 2.4], "#1b1b1f"),
            part([-1.25, 5.9, -1.25], [2.5, 0.5, 2.5], "#d8283a"),
            part([-1.7, 1.7, -1.7], [3.4, 0.8, 3.4], "#d8283a")]                                    # Schal


# ---------- qeeker ----------
def qeeker_logo_float():
    return logo_parts(0.36, 0, 0, -0.45, 0.9, "#ffffff", {"color": "#ffd228", "glow": True})


def qeeker_cap():
    blk = "#18181b"
    parts = [part([-4.4, 7.6, -4.4], [8.8, 1.8, 8.8], blk), part([-4.1, 9.4, -4.1], [8.2, 1.0, 8.2], blk),
             part([-3.3, 10.4, -3.3], [6.6, 0.5, 6.6], blk), part([-0.5, 10.9, -0.5], [1, 0.4, 1], "#ffd228"),
             part([-4.4, 7.6, 4.4], [8.8, 0.5, 4.2], blk)]                                             # Schirm
    parts += logo_parts(0.17, 0, 9.0, 4.42, 0.12, "#ffffff", {"color": "#ffd228", "glow": True})       # Logo vorne
    return parts


def qeeker_crown():
    parts = spike_crown(["#e0a92e", "#f0c14b", "#ffffff"], heights=(2, 3, 2, 3.6, 2, 3, 2))
    parts += logo_parts(0.16, 0, 9.2, 4.62, 0.15, "#ffffff", {"color": "#ffd228", "glow": True})
    return parts


def qeeker_wings():
    w = feather_wing("#26262b", "#d9d9de", "#ffffff", glow_tip=True, glow_mid=False, edge="#ffffff", covert="#18181b")
    w += logo_parts(0.24, -7.5, -2.5, -0.7, 0.3, "#ffffff", {"color": "#ffd228", "glow": True})  # Logo auf dem Flügel (Rückseite)
    return w


def qeeker_banner():
    pole, cloth = "#d9d9de", "#141416"
    parts = [part([-0.4, -11, -3.6], [0.8, 22, 0.8], pole), part([-0.9, 11, -4.1], [1.8, 1.0, 1.8], "#ffd228", glow=True),
             part([0.4, 0.6, -3.5], [8, 10, 0.5], cloth), part([0.4, 0.6, -3.55], [8, 0.4, 0.6], "#ffd228"),
             part([0.4, 10.2, -3.55], [8, 0.4, 0.6], "#ffd228")]
    for x in (0.4, 2.4, 4.4, 6.4):  # gezackter Rand unten
        parts.append(part([x + 0.5, 0.0, -3.5], [1, 0.6, 0.5], cloth))
    parts += logo_parts(0.2, 4.4, 6.7, -3.85, 0.3, "#ffffff", {"color": "#ffd228", "glow": True})
    parts += voxels(text_grid("QEEKER"), 0.24, 0.9, 3.0, -3.8, 0.25, {"#": "#ffffff"})
    return parts


def qeeker_orb():
    parts = [part([-1.8, -1.8, -1.8], [3.6, 3.6, 3.6], "#18181b"), part([-2, -2, -2], [4, 4, 4], "#ffffff", opacity=0.18, glow=True)]
    for z, side in ((1.85, 1), (-1.95, -1)):
        parts += logo_parts(0.12, 0, 0, z, 0.1, "#ffffff", {"color": "#ffd228", "glow": True})
    return parts


def qeeker_backpack():
    parts = [part([-3.5, -9.5, -4.6], [7, 8, 2.6], "#18181b"), part([-3, -6.2, -5.3], [6, 3.6, 0.8], "#26262b"),
             part([-3.6, -2.0, -4.7], [7.2, 0.8, 2.8], "#ffd228")]
    parts += logo_parts(0.16, 0, -7.0, -5.45, 0.15, "#ffffff", {"color": "#ffd228", "glow": True})
    parts += voxels(text_grid("QEEKER"), 0.2, -2.9, -3.6, -5.45, 0.15, {"#": "#ffffff"})
    return parts


# ---------- Liste ----------
def item(id, name, slot, rarity, set_, card, parts=None, groups=None, particle=None):
    d = {"id": id, "name": name, "slot": slot, "rarity": rarity, "set": set_, "card": card}
    if groups:
        d["groups"] = groups
    elif parts is not None:
        d["groups"] = [{"pivot": [0, 0, 0], "parts": parts}]
    if particle:
        d["particle"] = particle
    return d


FROST = ["#06243d", "#5cc8ff"]; PHX = ["#2a0705", "#ff6a1a"]; THUNDER = ["#14151c", "#ffd228"]
VOID = ["#0d0418", "#a05cff"]; WINTER = ["#0f2a3d", "#ffffff"]; QK = ["#101012", "#ffffff"]

C = [
    # qeeker
    item("qeeker-logo", "qeeker Logo", "head", "Legendär", "qeeker", QK,
         groups=[{"pivot": [0, 13.5, 0], "spin": 70, "bob": {"amp": 0.6, "speed": 1.6}, "parts": qeeker_logo_float()}]),
    item("qeeker-cap", "qeeker Cap", "head", "Selten", "qeeker", QK, parts=qeeker_cap()),
    item("qeeker-crown", "qeeker Krone", "head", "Episch", "qeeker", QK, parts=qeeker_crown()),
    item("qeeker-wings", "qeeker Flügel", "back", "Legendär", "qeeker", QK, groups=wing_groups(qeeker_wings(), 26, 10, 1.5)),
    item("qeeker-banner", "qeeker Banner", "back", "Episch", "qeeker", QK, parts=qeeker_banner()),
    item("qeeker-backpack", "qeeker Rucksack", "back", "Selten", "qeeker", QK, parts=qeeker_backpack()),
    item("qeeker-orb", "qeeker Orb", "pet", "Episch", "qeeker", QK,
         groups=[{"pivot": [-9, -1, -1], "spin": 45, "bob": {"amp": 1.2, "speed": 1.2}, "parts": qeeker_orb()}]),
    item("aura-sparkle", "qeeker Glanz", "aura", "Selten", "qeeker", QK, particle="sparkle"),
    # Winterzauber
    item("beanie", "Bommelmütze", "head", "Selten", "Winterzauber", WINTER, parts=beanie()),
    item("antlers", "Rentiergeweih", "head", "Episch", "Winterzauber", WINTER, parts=antlers()),
    item("earmuffs", "Ohrenschützer", "head", "Normal", "Winterzauber", WINTER, parts=earmuffs()),
    item("scarf", "Winterschal", "neck", "Normal", "Winterzauber", WINTER, parts=scarf()),
    item("gift", "Geschenk-Rucksack", "back", "Selten", "Winterzauber", WINTER, parts=gift()),
    item("snowman", "Mini-Schneemann", "pet", "Legendär", "Winterzauber", WINTER,
         groups=[{"pivot": [-10, -2, 0], "rot": [0, 20, 0], "bob": {"amp": 1.0, "speed": 1.4}, "parts": snowman()}]),
    item("aura-snow", "Schneefall", "aura", "Episch", "Winterzauber", WINTER, particle="snow"),
    # Froststurm
    item("frost-crown", "Frostkrone", "head", "Legendär", "Froststurm", FROST,
         parts=spike_crown(["#bdefff", "#7fd9ff", "#ffffff"], opacity=0.8) + halo("#d9f6ff", 13.6, 3.0, 0.7)),
    item("frost-wings", "Frostflügel", "back", "Legendär", "Froststurm", FROST, groups=wing_groups(shard_wing(), 22, 7, 1.1)),
    item("frost-shield", "Frostschild", "back", "Episch", "Froststurm", FROST, parts=frost_shield()),
    # Phönix
    item("phoenix-wings", "Phönixflügel", "back", "Legendär", "Phönix", PHX,
         groups=wing_groups(feather_wing("#8f0f12", "#ff5a14", "#ffd34d", covert="#5a0a0c"), 28, 10, 1.6)),
    item("phoenix-crown", "Flammenkrone", "head", "Episch", "Phönix", PHX, parts=spike_crown(["#8f0f12", "#ff5a14", "#ffd34d"])),
    item("aura-flame", "Phönixfeuer", "aura", "Episch", "Phönix", PHX, particle="flame"),
    # Donner
    item("thunder-wings", "Sturmflügel", "back", "Legendär", "Donner", THUNDER,
         groups=wing_groups(feather_wing("#1c1d24", "#3a3c48", "#ffd228", edge="#ffd228", glow_mid=False, covert="#111216"), 28, 10, 1.6)),
    item("storm-cloud", "Sturmwolke", "head", "Episch", "Donner", THUNDER,
         groups=[{"pivot": [0, 0, 0], "bob": {"amp": 0.4, "speed": 1.0}, "parts": storm_cloud()}]),
    item("aura-spark", "Funkenflug", "aura", "Selten", "Donner", THUNDER, particle="spark"),
    # Void
    item("void-wings", "Void-Flügel", "back", "Legendär", "Void", VOID,
         groups=wing_groups(feather_wing("#0c0612", "#4a1a8a", "#c77dff", covert="#1a0b2e"), 28, 10, 1.6)),
    item("void-halo", "Void-Heiligenschein", "head", "Episch", "Void", VOID,
         groups=[{"pivot": [0, 0, 0], "spin": 40, "parts": halo("#c77dff", 11.2, 3.6) + halo("#ff5fd2", 12.2, 2.4)}]),
    item("aura-portal", "Void-Aura", "aura", "Selten", "Void", VOID, particle="portal"),
    # Klassiker
    item("angel-wings", "Engelsflügel", "back", "Selten", None, ["#1e1e24", "#ffffff"],
         groups=wing_groups(feather_wing("#dcdce4", "#ececf2", "#ffffff", glow_tip=False, glow_mid=False), 26, 8, 1.3)),
    item("crown", "Krone", "head", "Selten", None, ["#2a1d05", "#f0c14b"],
         parts=spike_crown(["#e0a92e", "#f0c14b", "#fff1c4"], glow=False, heights=(1.6, 2.2, 1.4, 2.6, 1.4, 2.2, 1.6))),
    item("halo", "Heiligenschein", "head", "Normal", None, ["#2a2410", "#ffe27a"],
         groups=[{"pivot": [0, 0, 0], "bob": {"amp": 0.3, "speed": 1.2}, "parts": halo("#ffe27a")}]),
    item("tophat", "Zylinder", "head", "Normal", None, ["#1a1a1e", "#9d9da6"],
         parts=[part([-5.5, 8, -5.5], [11, 0.6, 11], "#1b1b1f"), part([-3.5, 8.6, -3.5], [7, 6, 7], "#1b1b1f"), part([-3.6, 8.6, -3.6], [7.2, 1.2, 7.2], "#ffffff")]),
    item("horns", "Hörner", "head", "Normal", None, ["#2a0508", "#e0304a"],
         parts=(lambda h: h + mirror(h))([part([-3.8, 8, -0.5], [1.6, 1.4, 1.6], "#a8141f"), part([-4.3, 9.4, -0.2], [1.2, 1.4, 1.2], "#c21f2b"), part([-4.8, 10.8, 0.1], [0.8, 1.2, 0.8], "#e0304a")])),
    item("headphones", "Kopfhörer", "head", "Normal", None, ["#18181b", "#ffd228"],
         parts=[part([-4.6, 8, -0.8], [9.2, 1, 1.6], "#202024"), part([-5.2, 4.5, -0.8], [0.8, 3.5, 1.6], "#202024"), part([4.4, 4.5, -0.8], [0.8, 3.5, 1.6], "#202024"),
                part([-5.6, 1.5, -2], [1.4, 3.5, 4], "#202024"), part([4.2, 1.5, -2], [1.4, 3.5, 4], "#202024"),
                part([-5.7, 2.3, -1.2], [0.2, 2, 2.4], "#ffd228", glow=True), part([5.5, 2.3, -1.2], [0.2, 2, 2.4], "#ffd228", glow=True)]),
    item("bunny", "Hasenohren", "head", "Normal", None, ["#2a1a22", "#ffb3c8"],
         parts=[part([-3.2, 8, -0.6], [1.6, 5.5, 1.2], "#f4f4f7"), part([1.6, 8, -0.6], [1.6, 5.5, 1.2], "#f4f4f7"),
                part([-2.8, 8.6, 0.6], [0.8, 4.4, 0.2], "#ffb3c8"), part([2.0, 8.6, 0.6], [0.8, 4.4, 0.2], "#ffb3c8")]),
    item("aura-cherry", "Kirschblüten", "aura", "Selten", None, ["#3a0f24", "#ff9ec8"], particle="cherry"),
]

out = {"_info": "Erzeugt von tools/make_cosmetics.py – Koordinaten siehe dort.", "slots": ["head", "back", "neck", "pet", "aura"], "cosmetics": C}
path = os.path.normpath(os.path.join(HERE, "..", "launcher", "resources", "cosmetics.json"))
with open(path, "w") as f:
    json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
n_parts = sum(len(g["parts"]) for c in C for g in c.get("groups", []))
print(f"{len(C)} Cosmetics, {n_parts} Teile -> {path} ({os.path.getsize(path) // 1024} KB)")
