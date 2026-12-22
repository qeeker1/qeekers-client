"""Banger-Cosmetics: texturierte Modelle im NoRisk-Stil (Qeekers-Optik).

Koordinaten (Modell-Pixel): Ursprung am Hals, y hoch, z nach vorne (Gesicht).
  Kopf: x -4..4, y 0..8, z -4..4     Körper: x -4..4, y 0..-12, z -2..2 (Rücken bei z = -2)
Jede Funktion liefert (groups, img, emi) über ein Model.
"""
import math, os
import numpy as np
from wingart2 import angel2, demon2, butterfly2
from wingart import angel as angel_art, demon as demon_art, split as wsplit, butterfly as bfly_art, mech_blade, crystal_shard, fairy as fairy_art
import hats, items as IT
import dragonwing, wear as WR
from qtex import Tex, Model, shades, rgb, hexc, mix, nb, erode, dilate, dist_inside, face_flat, save_tex, R3


def osc(axis, amp, speed, phase=0, **kw):
    """kw: shape ("flap" | "noise"), move (Amplitude beim Laufen), moveSpeed (Tempo beim Laufen)."""
    d = {"axis": axis, "amp": amp, "speed": speed, "phase": phase}
    d.update({k: v for k, v in kw.items() if v is not None})
    return d


def S(c, **kw):
    return shades(c, **kw)


# =====================================================================
# Malhilfen
# =====================================================================
def capsule(t, p0, p1, w0, w1, tip_round=True, n=18):
    """Feder-/Blattform von p0 (Wurzel, Breite w0) nach p1 (Spitze, Breite w1)."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    left, right = [], []
    for i in range(n + 1):
        s = i / n
        wid = w0 + (w1 - w0) * s
        if tip_round and s > 0.75:
            wid *= math.sqrt(max(0.0, 1 - ((s - 0.75) / 0.25) ** 2)) * 0.9 + 0.1
        cx, cy = x0 + dx * s, y0 + dy * s
        left.append((cx + nx * wid / 2, cy + ny * wid / 2))
        right.append((cx - nx * wid / 2, cy - ny * wid / 2))
    return t.poly(left + right[::-1])


def feather(t, p0, p1, w0, w1, sh, shaft=None, tip=None, tip_len=0.0, tip_glow=False, seed=1):
    m = capsule(t, p0, p1, w0, w1)
    t.bevel(m, sh, outline=True, light=(-1, -1), grad=2, seed=seed)
    if shaft is not None:
        (x0, y0), (x1, y1) = p0, p1
        sl = t.line([(x0, y0), (x0 + (x1 - x0) * 0.78, y0 + (y1 - y0) * 0.78)], 1) & erode(m)
        t.put(sl, shaft)
    if tip is not None and tip_len > 0:
        (x0, y0), (x1, y1) = p0, p1
        L = math.hypot(x1 - x0, y1 - y0)
        yy, xx = np.mgrid[0:t.h, 0:t.w]
        proj = ((xx + .5 - x0) * (x1 - x0) + (yy + .5 - y0) * (y1 - y0)) / (L * L)
        tm = m & (proj > 1 - tip_len)
        sub = Tex(t.w, t.h); sub.c = t.c.copy()
        t.bevel(tm, tip, outline=False, light=(-1, -1), glow=tip_glow, seed=seed + 3)
        t.put(tm & ~erode(m), tip[0] if not tip_glow else tip[1], glow=tip_glow)
    return m


def gem(t, cx, cy, r, sh, glow=True):
    """Geschliffener Edelstein (Raute) mit Glanzpunkt."""
    m = t.poly([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)])
    t.bevel(m, sh, outline=True, light=(-1, -1), glow=glow)
    if r >= 2:
        t.put(t.rect(int(cx - r / 2), int(cy - r / 2), 1, 1) & m, (255, 255, 255, 255), glow=glow)
    return m


def outline_dark(t, col):
    a = t.alpha()
    o = dilate(a, diag=False) & ~a
    t.c[o] = col


# =====================================================================
# Flügel
# =====================================================================
def angel_wing_tex(sh, tip, shaft, glow_tip=False, w=26, h=40, outer=False, seed=0):
    """Ein Flügelsegment. Wurzel rechts oben (zum Körper hin), Federn hängen nach unten/außen."""
    t = Tex(w, h)
    if not outer:
        # Armschwingen (Secondaries), von außen nach innen gezeichnet
        n = 6
        for i in range(n):
            s = i / (n - 1)
            rx = 2 + s * (w - 6)
            feather(t, (rx + 2, 9), (rx - 1 - (1 - s) * 2, h - 2 - s * 6), 6, 5.5, sh, shaft, tip, 0.22, glow_tip, seed + i)
        # Deckfedern: zwei Reihen kurzer, runder Federn
        for row, (y0, ln, wd) in enumerate([(6, 13, 6), (2, 9, 5.5)]):
            k = 7 - row
            for i in range(k):
                s = i / (k - 1)
                rx = 1 + s * (w - 3)
                sh2 = sh if row else [mix(c, (255, 255, 255, 255), 0.12) for c in sh]
                feather(t, (rx + 1, y0), (rx - 1, y0 + ln - s * 3), wd, wd * 0.9, sh2, None, None, 0, False, seed + 20 + row * 10 + i)
        # Flügelknochen oben
        bone = capsule(t, (w - 1, 3), (0.5, 2.5), 4.5, 3.5, tip_round=False)
        t.bevel(bone, [mix(c, (255, 255, 255, 255), 0.25) for c in sh], outline=True, grad=0)
    else:
        # Handschwingen (Primaries): lang, fächern nach außen-unten
        n = 7
        for i in range(n):
            s = i / (n - 1)
            root = (w - 4 - s * 7, 6 + s * 2)
            tipp = (1.5 + s * 9, h - 1.5 - s * 9) if i else (1.5, h - 1.5)
            tipp = (2 + (1 - s) * 0 + s * 11, h - 2 - s * 10)
            feather(t, root, tipp, 5.5, 5, sh, shaft, tip, 0.25, glow_tip, seed + 40 + i)
        for i in range(5):
            s = i / 4
            feather(t, (w - 2 - s * 10, 3), (w - 6 - s * 12, 13 - s * 2), 5.5, 5, [mix(c, (255, 255, 255, 255), 0.1) for c in sh], None, None, 0, False, seed + 60 + i)
        bone = capsule(t, (w - 0.5, 3), (w - 14, 2.5), 4.5, 3, tip_round=True)
        t.bevel(bone, [mix(c, (255, 255, 255, 255), 0.25) for c in sh], outline=True, grad=0)
    return t



WING_Z = -2.15  # Flügel liegen direkt am Rücken (Rücken bei z = -2)
WING_LEAN = -24  # nach hinten geneigt, damit nichts im Kopf steckt (Kopf reicht hinten bis z = -4)


def wing_base(model, x, y, lean=WING_LEAN):
    """Ansatzpunkt am Rücken, nach hinten geneigt."""
    return model.group((x, y, WING_Z), rot=[lean, 0, 0])


def wing_mount(model, y, sh, x=1.2, w=1.4):
    """Kleines Gelenk vom Rücken (z = -2) bis zum Flügelansatz, damit nichts schwebt."""
    g = model.group((0, 0, 0))
    for side in (1, -1):
        model.cube(g, (side * x - w / 2, y - w / 2, WING_Z), (w, w, -2.0 - WING_Z), face_flat(sh, noise=0.1))
    return g


def mirror_tex(t):
    m = Tex(t.w, t.h); m.c = t.c[:, ::-1].copy(); m.e = t.e[:, ::-1].copy()
    return m


def articulated_wings(model, tex_in, tex_out, px=0.5, root=(-1.2, -1.0, -2.3), spread=-24, fold=16, speed=1.2,
                      tilt=-6, thick=0.7, pulse=None, top=5.4, lean=None):
    """Zwei Segmente je Seite: Oberflügel am Rücken, Handflügel am Gelenk.
    Echter Flügelschlag: schneller Abschlag, langsamer Aufschlag ("flap"), der Handflügel folgt verzögert
    (Follow-through), die Spitzen senken sich beim Abschlag, dazu ruhiges Atmen. Beim Laufen legen sich
    die Flügel nach hinten an und schlagen kräftiger.
    top = wie weit die Bild-Oberkante über dem Drehpunkt liegt (Wurzelzeile des Bildes)."""
    win = tex_in.w * px
    for side in (1, -1):                         # 1 = rechte Seite (x-), -1 = linke Seite (x+)
        ti, to = (tex_in, tex_out) if side == 1 else (mirror_tex(tex_in), mirror_tex(tex_out))
        base = wing_base(model, root[0] * side, root[1], lean=WING_LEAN if lean is None else lean)
        # Wert +1 = weiter nach hinten gefaltet, -1 = offen (Abschlag). Minimum bleibt hinter dem Rücken.
        g0 = model.group((0, 0, 0), parent=base, rot=[0, -spread * side, -tilt * side],
                         moveRot=[0, -10 * side, -7 * side],
                         osc=[osc("y", -fold * side, speed, 0, shape="flap", move=0.5, moveSpeed=0.9),
                              osc("z", 5 * side, speed, 0.25, shape="flap", move=0.4, moveSpeed=0.9),
                              osc("x", 2.0, speed * 0.45, 1.3, shape="noise")], pulse=pulse)
        model.sprite(g0, ti, ((-win if side == 1 else 0), top, 0), px, thick)
        jx = -win if side == 1 else win
        g1 = model.group((jx, 0, 0), parent=g0, rot=[0, -10 * side, 0],
                         osc=[osc("y", -fold * 0.8 * side, speed, -0.95, shape="flap", move=0.5, moveSpeed=0.9),
                              osc("z", 4 * side, speed, -0.7, shape="flap"),
                              osc("x", 1.5, speed * 0.6, 2.1, shape="noise")], pulse=pulse)
        wout = to.w * px
        model.sprite(g1, to, ((-wout + px if side == 1 else -px), top, 0), px, thick)


def demon_wing_tex(mem, bone, claw, w=28, h=36, outer=False, glow_veins=None, seed=0):
    """Drachen-/Dämonenflügel: Knochenfinger mit Haut dazwischen, gezackter Rand."""
    t = Tex(w, h)
    if not outer:
        pts = [(w, 2), (w, 18), (w - 6, 24), (w - 10, 21), (w - 14, 30), (w - 19, 26), (w - 23, h - 2), (0, h - 8), (0, 2)]
        skin = t.poly(pts)
        t.bevel(skin, mem, outline=True, grad=3, noise=0.12, seed=seed)
        if glow_veins:
            for (a, b) in [((w - 2, 5), (w - 9, 20)), ((w - 4, 5), (w - 17, 26)), ((w - 6, 4), (w - 24, 31))]:
                t.put(t.line([a, b], 1) & erode(skin), glow_veins, glow=True)
        arm = capsule(t, (w - 0.5, 4), (0, 3.5), 5, 4, tip_round=False)
        t.bevel(arm, bone, outline=True)
        for i, (fx, fy) in enumerate([(w - 10, 21), (w - 19, 26)]):
            f = capsule(t, (w - 8 - i * 9, 4), (fx, fy), 2.6, 1.8)
            t.bevel(f, bone, outline=True)
    else:
        pts = [(w, 2), (w - 2, 24), (w - 7, 20), (w - 11, 31), (w - 16, 26), (w - 20, h - 1), (w - 24, 27), (3, 20), (0, 6), (2, 2)]
        skin = t.poly(pts)
        t.bevel(skin, mem, outline=True, grad=3, noise=0.12, seed=seed + 5)
        if glow_veins:
            for (a, b) in [((w - 3, 5), (w - 7, 20)), ((w - 6, 5), (w - 15, 26)), ((w - 9, 5), (w - 24, 27))]:
                t.put(t.line([a, b], 1) & erode(skin), glow_veins, glow=True)
        arm = capsule(t, (w, 4), (3, 3), 4.5, 3.2)
        t.bevel(arm, bone, outline=True)
        for (rx, fx, fy) in [(w - 3, w - 7, 20), (w - 8, w - 16, 26), (w - 13, w - 24, 27), (w - 18, 4, 18)]:
            f = capsule(t, (rx, 4), (fx, fy), 2.4, 1.6)
            t.bevel(f, bone, outline=True)
        c = t.poly([(2, 1), (-1, 5), (4, 4)])
        t.bevel(c | t.poly([(3, 0), (0, 3), (5, 3)]), claw, outline=True)
    return t


# =====================================================================
# Kopf: Krone
# =====================================================================
def crown(model, gold, gemc, gem2, glow_gems=True, h=5.0, r=4.45, n=4):
    root = model.group((0, 8.0, 0))
    pw = int(r * 2 * model.density); ph = int(h * model.density)
    t = Tex(pw, ph)
    band = t.rect(0, ph - 5, pw, 5)
    spk = t.mask()
    for i in range(n):
        cx = (i + 0.5) * pw / n
        spk |= t.poly([(cx - 3.3, ph - 4), (cx, 0.5), (cx + 3.3, ph - 4)])
    body = band | spk
    t.bevel(body, gold, outline=True, grad=2)
    t.put(t.rect(1, ph - 5, pw - 2, 1), gold[-1])
    for i in range(n):
        cx = (i + 0.5) * pw / n
        gem(t, cx - 0.5, ph - 3, 1.6, gemc if i % 2 == 0 else gem2, glow_gems)
        t.put(t.rect(int(cx) - 1, 1, 2, 2), gold[-1], glow=glow_gems)
    for k in range(4):
        g = model.group((0, 0, 0), parent=root, rot=[0, 90 * k, 0])
        model.sprite(g, t, (-r, h, r - 0.3), 1 / model.density, 0.6)
    return root


# =====================================================================
# Katalog
# =====================================================================

FROST_IDS = {"frost-angel-wings", "ice-crystal-wings", "frost-dragon-wings", "frost-halo", "arctic-tail", "frost-dragon-tail",
             "frost-jetpack", "frost-sword", "pet-frost-mini-dragon", "buddy-frost-mini-dragon", "frost-rune-circle", "frost-crystals",
             "sword-orbit", "snowstorm-halo", "fjord-beanie", "fjord-earflap", "fjord-sweater", "shoe-frost-stiefel",
             "shield-frostschild", "arctic-fox-buddy"}
# Bereich (x0, x1, y0, y1, z0, z1) im Knochen-Raum, in dem Schnee rieselt
SNOW_BOX = {
    "wings": (-18, 18, -12, 12, -12, -5), "hat": (-7, 7, 6, 15, -7, 7), "back": (-5, 5, -22, -8, -16, -3),
    "hand": (-3, 3, -18, -6, -2, 12), "pet": (3, 10, 0, 8, -4, 4), "buddy": (6, 17, -24, -10, -19, -7),
    "effect": (-12, 12, -24, 2, -12, 12), "overlay": (-6, 6, -24, 10, -5, 5), "suit": (-6, 6, -14, 2, -4, 4),
    "shoes": (-4, 4, -13, -6, -4, 5), "shield": (2, 6, -14, 0, -6, 6),
}


def add_snow(model, slot, bone, n=14, seed=3):
    """Rieselnde Schneeflocken + Glitzer (Animation 'fall')."""
    import numpy as _np
    box = SNOW_BOX.get(slot)
    if not box: return
    x0, x1, y0, y1, z0, z1 = box
    rng = _np.random.RandomState(seed)
    flake = Tex(5, 5)
    for x, y in [(2, 0), (2, 1), (0, 2), (1, 2), (2, 2), (3, 2), (4, 2), (2, 3), (2, 4)]:
        flake.c[y, x] = (235, 250, 255, 255); flake.e[y, x] = True
    flake.c[2, 2] = (255, 255, 255, 255)
    dot = Tex(2, 2); dot.c[:] = (190, 240, 255, 255); dot.e[:] = True
    for k in range(n):
        x, z = rng.uniform(x0, x1), rng.uniform(z0, z1)
        g = model.group((x, y1, z), bone=bone, fall={"dist": round(float(y1 - y0), 2), "speed": round(float(rng.uniform(1.6, 3.2)), 2),
                                                     "phase": round(float(rng.uniform(0, 1)), 3)},
                        osc=[osc("x", 2, 0.8, k), osc("z", 25, rng.uniform(0.5, 1.2), k)], spin=float(rng.choice([-90, 90])), pulse=rng.uniform(2, 4))
        t = flake if k % 3 else dot
        s = 0.34 if t is flake else 0.3
        for j in range(2):
            g2 = model.group((0, 0, 0), parent=g, rot=[0, 90 * j, 0])
            model.sprite(g2, t, (-t.w * s / 2, t.h * s / 2, 0), s, 0, edges=False)


def build_all(outdir):
    os.makedirs(outdir, exist_ok=True)
    items = []

    def emit(id_, name, slot, rarity, set_, card, model, base=None, extra=None):
        if id_ in FROST_IDS:
            bone = next((g.get("bone") for g in model.groups if "parent" not in g and g.get("bone")), None)
            add_snow(model, slot, bone, n=8 if slot in ("wings", "effect", "overlay") else 5, seed=len(id_))
            for g in model.groups:
                if "parent" not in g and not g.get("pulse"): g["pulse"] = 1.4
        img, emi = model.build()
        has = save_tex(img, emi, os.path.join(outdir, id_))
        d = {"id": id_, "name": name, "slot": slot, "rarity": rarity, "set": set_, "card": card,
             "tex": id_, "texSize": [int(img.shape[1]), int(img.shape[0])], "groups": model.groups}
        if has: d["emissive"] = True
        if base: d["base"] = base
        if extra: d.update(extra)
        items.append(d)

    # ---- Engelsflügel ----
    for vid, name, main, tipc, glow, card in [
        ("angel-wings", "Engelsflügel", "#f2f3f8", "#ffd228", True, ["#2a2410", "#ffe27a"]),
        ("fallen-wings", "Gefallener Engel", "#2d2a36", "#b06cff", True, ["#0d0418", "#a05cff"]),
        ("frost-angel-wings", "Frostengel", "#d6efff", "#5cc8ff", True, ["#06243d", "#5cc8ff"]),
        ("phoenix-wings", "Phönixflügel", "#ff6a1a", "#ffe27a", True, ["#2a0705", "#ff6a1a"]),
        ("galaxy-wings", "Galaxieflügel", "#3a2f9e", "#8fe3ff", True, ["#0b0830", "#7d6bff"]),
        ("sunset-wings", "Abendrotflügel", "#ff7f9e", "#ffd86b", True, ["#3a1030", "#ff9a6b"]),
        ("daylight-wings", "Himmelblaue Flügel", "#6fc3ff", "#ffffff", True, ["#0a3a6e", "#8fd4ff"]),
    ]:
        m = Model(density=2)
        art = angel2(shades(main, n=7, dark=0.45, light=0.7), S(tipc), glow)
        ti, to = wsplit(art, 18)
        articulated_wings(m, ti, to, px=0.45, root=(-1.3, -3.0, WING_Z), spread=26, fold=15, speed=1.1, tilt=-26, lean=-14, top=6.2, pulse=1.2 if glow else None)
        emit(vid, name, "wings", "Legendär", None, card, m, base=None if vid == "angel-wings" else "angel-wings")

    # ---- Drachenflügel (3D-Knochen + Flughaut mit Verlauf) ----
    for vid, name, mem, edge, bonec, vein, glow_edge, card in [
        ("demon-wings", "Drachenflügel", "#8a0f22", "#ff5a2a", "#1c1622", None, False, ["#2a0508", "#e0304a"]),
        ("void-dragon-wings", "Void-Drache", "#3e1478", "#e07bff", "#0e0b14", (255, 120, 230, 255), True, ["#0d0418", "#a05cff"]),
        ("frost-dragon-wings", "Frostdrache", "#1f5aa8", "#bff4ff", "#e8f6ff", None, True, ["#06243d", "#5cc8ff"]),
        ("thunder-dragon-wings", "Donnerdrache", "#24252e", "#ffd228", "#101116", (255, 210, 40, 255), True, ["#14151c", "#ffd228"]),
        ("ember-dragon-wings", "Glutdrache", "#5a1206", "#ffb02e", "#140c0a", (255, 140, 40, 255), True, ["#2a0705", "#ff6a1a"]),
    ]:
        m = Model(density=2)
        dragonwing.dragon_wings(m, S(mem, light=0.75, dark=0.6), S(edge, light=0.4), S(bonec, light=0.35), S("#f0e6d6"), vein=vein, glow_edge=glow_edge)
        emit(vid, name, "wings", "Legendär", None, card, m, base=None if vid == "demon-wings" else "demon-wings")

    # ---- Schmetterling ----
    for vid, name, base, acc, edge, card in [
        ("monarch-wings", "Monarchfalter", "#ff7a1a", "#ffd228", "#1a0e06", ["#2a1206", "#ff8a3d"]),
        ("azure-wings", "Azurfalter", "#2a74ff", "#5cf0ff", "#081226", ["#061a3d", "#46a4ff"]),
        ("qeeker-butterfly", "qeeker Falter", "#ffd228", "#ffffff", "#101012", ["#101012", "#ffd228"]),
        ("sakura-wings", "Sakura-Falter", "#ff9ec8", "#ffffff", "#a8103f", ["#3a0f24", "#ff9ec8"]),
    ]:
        m = Model(density=2)
        up = butterfly2(S(base, light=0.55), S(acc, light=0.6), S(edge, light=0.3), lower=False)
        lo = butterfly2(S(base, light=0.55), S(acc, light=0.6), S(edge, light=0.3), lower=True)
        for side in (1, -1):
            u, l_ = (up, lo) if side == 1 else (mirror_tex(up), mirror_tex(lo))
            b0 = wing_base(m, side * -0.6, -5.0, lean=-28)
            # offen (6°) bis fast zusammengeklappt (74°) hinter dem Rücken, schneller Schlag
            g = m.group((0, 0, 0), parent=b0, rot=[0, -side * 40, side * 6], moveRot=[0, -side * 12, 0],
                        osc=[osc("y", -side * 34, 4.2, 0, shape="flap", moveSpeed=0.5),
                             osc("z", side * 4, 4.2, 0.4, shape="flap"), osc("x", 3, 0.9, 0, shape="noise")], pulse=1.6)
            ox = -up.w * 0.5 if side == 1 else 0
            m.sprite(g, u, (ox * 1.3, 12.0, 0), 0.65, 0.45)
            ox2 = -lo.w * 0.65 if side == 1 else 0
            g2 = m.group((0, -0.5, 0.1), parent=g, osc=[osc("y", -side * 9, 4.2, -0.7, shape="flap", moveSpeed=0.5),
                                                         osc("z", -side * 3, 2.1, 0.3, shape="noise")])
            m.sprite(g2, l_, (ox2, 0.5, 0), 0.65, 0.45)
        emit(vid, name, "wings", "Episch", None, card, m, base=None if vid == "monarch-wings" else "monarch-wings")

    # ---- Mech ----
    for vid, name, metal, light, card in [
        ("mech-wings", "Mech-Flügel", "#3a3d48", "#2ef2ff", ["#06243d", "#2ef2ff"]),
        ("red-mech-wings", "Rote Mech-Flügel", "#2a2a30", "#ff3a4a", ["#2a0508", "#ff3a4a"]),
        ("gold-mech-wings", "Gold-Mech-Flügel", "#d9a441", "#fff1a8", ["#2a1d05", "#f0c14b"]),
        ("qeeker-mech-wings", "qeeker Mech", "#f0f0f4", "#ffd228", ["#101012", "#ffd228"]),
    ]:
        m = Model(density=2)
        # Rückenmodul flach auf dem Rücken (z -3 bis -2), daran je Seite ein Tragarm schräg nach oben außen,
        # die Klingen sitzen gestaffelt am Arm und fächern nach außen – nichts ragt durch Kopf oder Nacken
        hub = m.group((0, 0, 0))
        m.cube(hub, (-3.0, -8.0, -3.1), (6.0, 6.0, 1.1), hats.flat(S(metal)))
        m.cube(hub, (-1.0, -6.0, -3.45), (2.0, 2.0, 0.4), hats.flat(S(light, light=0.6), glow=True, border=False))
        for side in (1, -1):
            root = m.group((side * 2.6, -3.6, -3.0), parent=hub, rot=[0, side * 22, 0], moveRot=[0, side * 14, 0],
                           osc=[osc("y", side * 6, 0.7, 0, shape="noise", move=0.6)])
            arm = m.group((0, 0, 0), parent=root, rot=[0, 0, side * -58])
            m.cube(arm, (-0.6, 0.0, -0.6), (1.2, 7.5, 1.2), hats.flat(S(metal)))
            m.cube(arm, (-0.3, 1.0, -0.75), (0.6, 5.5, 0.3), hats.flat(S(light, light=0.6), glow=True, border=False))
            for k in range(5):
                d = 1.2 + k * 1.5                       # Abstand vom Gelenk entlang des Arms
                ang = 44 + k * 18                       # von schräg oben (44°) bis leicht nach unten (116°)
                px_, py_ = side * d * 0.848, d * 0.530  # Richtung des Arms (58° von senkrecht)
                g = m.group((px_, py_, -0.2 - k * 0.12), parent=root, rot=[0, 0, side * -ang], moveRot=[0, 0, side * (6 + k * 3)],
                            osc=[osc("z", side * -(4 + k * 2.5), 0.9, -k * 0.55), osc("y", side * 3, 2.3, k, shape="noise")],
                            pulse=2.0 + k * 0.3)
                b = mech_blade(S(metal, light=0.5), S(light, light=0.6), L=24 + k * 3, seed=k)
                if side == -1: b = mirror_tex(b)
                m.sprite(g, b, (-b.w * 0.3, b.h * 0.6, 0), 0.6, 0.9)
        emit(vid, name, "wings", "Legendär", None, card, m, base=None if vid == "mech-wings" else "mech-wings")

    # ---- Kristall ----
    for vid, name, col, card in [
        ("crystal-wings", "Kristallflügel", "#7b2fe0", ["#0d0418", "#a05cff"]),
        ("ice-crystal-wings", "Eiskristall-Flügel", "#5cc8ff", ["#06243d", "#5cc8ff"]),
        ("emerald-crystal-wings", "Smaragd-Flügel", "#21c46b", ["#062a17", "#3ad06b"]),
        ("ruby-crystal-wings", "Rubin-Flügel", "#e0306a", ["#2a0510", "#ff4a7a"]),
    ]:
        m = Model(density=2)
        b0 = wing_base(m, 0, -4.5, lean=-26)
        root = m.group((0, 0, -0.4), parent=b0, bob={"amp": 0.45, "speed": 0.8}, pulse=1.4,
                       osc=[osc("x", 2.5, 0.5, 0, shape="noise")])
        for side in (1, -1):
            sg = m.group((side * 1.5, 0, 0), parent=root, moveRot=[0, -side * 10, 0],
                         osc=[osc("y", side * -7, 0.8, 0, shape="noise", move=0.8), osc("z", side * 3, 0.6, 1, shape="noise")])
            for k in range(4):
                ang = 22 + k * 24
                L = [34, 30, 24, 18][k]
                g = m.group((side * -(1.0 + k * 2.4), 2.0 - k * 1.6, -k * 0.3), parent=sg, rot=[0, -side * 18, side * ang],
                            osc=[osc("z", side * 5, 0.8, -k * 0.5, shape="noise"), osc("x", 3, 1.1, k * 1.3, shape="noise")])
                sh = crystal_shard(S(col, light=0.65), L=L)
                m.sprite(g, sh, (-sh.w * 0.3, L * 0.6, 0), 0.6, 0.8)
        emit(vid, name, "wings", "Legendär", None, card, m, base=None if vid == "crystal-wings" else "crystal-wings")

    # ---- Fee ----
    for vid, name, col, spark, card in [
        ("fairy-wings", "Feenflügel", "#bfefff", (255, 255, 255, 255), ["#06243d", "#bfefff"]),
        ("rose-fairy-wings", "Rosenfee", "#ffc2d9", (255, 240, 120, 255), ["#3a0f24", "#ff9ec8"]),
        ("emerald-fairy-wings", "Waldfee", "#bff5d6", (255, 255, 200, 255), ["#062a17", "#3ad06b"]),
    ]:
        m = Model(density=2)
        art = fairy_art(S(col, light=0.6), spark, seed=3)
        for side in (1, -1):
            a = art if side == 1 else mirror_tex(art)
            b0 = wing_base(m, side * -0.5, -5.0, lean=-28)
            g = m.group((0, 0, 0), parent=b0, rot=[0, -side * 30, side * 4], moveRot=[0, -side * 10, 0],
                        osc=[osc("y", -side * 22, 6.5, 0, shape="flap", moveSpeed=0.4),
                             osc("x", 4, 6.5, 0.6, shape="flap"), osc("z", side * 3, 0.8, 0, shape="noise")], pulse=2.0)
            m.sprite(g, a, ((-a.w * 0.62 if side == 1 else 0), 13.0, 0), 0.62, 0.3)
        emit(vid, name, "wings", "Episch", None, card, m, base=None if vid == "fairy-wings" else "fairy-wings")

    # ---- Hüte ----
    def hat(id_, name, rar, card, fn, *args, base=None, slot="hat", set_=None, **kw):
        m = Model(density=2); fn(m, *args, **kw); emit(id_, name, slot, rar, set_, card, m, base=base)

    hat("royal-crown", "Königskrone", "Legendär", ["#2a1d05", "#f0c14b"], hats.royal_crown, S("#f0c14b", light=0.55), S("#e8283c"), S("#2a74ff"))
    hat("diamond-crown", "Diamantkrone", "Legendär", ["#06243d", "#9ef0ff"], hats.royal_crown, S("#d8dde8", light=0.6), S("#5cf0ff"), S("#ffffff"), base="royal-crown")
    hat("void-crown", "Void-Krone", "Legendär", ["#0d0418", "#a05cff"], hats.royal_crown, S("#2a2236"), S("#c77dff"), S("#ff5fd2"), base="royal-crown")
    hat("qeeker-crown", "qeeker Krone", "Legendär", ["#101012", "#ffd228"], hats.royal_crown, S("#f4f4f8", light=0.6), S("#ffd228"), S("#18181b"), base="royal-crown", set_="qeeker")
    hat("cat-ears", "Katzenohren", "Selten", ["#2a1a22", "#ffb3c8"], hats.ears, S("#2a2a30"), S("#ff9ec0"))
    hat("white-cat-ears", "Weiße Katzenohren", "Selten", ["#2a2a33", "#ffffff"], hats.ears, S("#f0f0f5", light=0.5), S("#ffb3c8"), base="cat-ears")
    hat("fox-ears", "Fuchsohren", "Episch", ["#2a1206", "#ff8a3d"], hats.ears, S("#e8742a"), S("#fff1e6"), S("#2a1a14"), fox=True, base="cat-ears")
    hat("propeller-cap", "Propellermütze", "Episch", ["#06243d", "#ffd228"], hats.propeller_cap, S("#e8283c"), S("#2a74ff"), S("#ffd228"), S("#3ad06b"))
    hat("gold-halo", "Heiligenschein", "Episch", ["#2a2410", "#ffe27a"], hats.halo, S("#ffd228", light=0.7))
    hat("void-halo", "Void-Heiligenschein", "Episch", ["#0d0418", "#a05cff"], hats.halo, S("#b06cff", light=0.6), base="gold-halo")
    hat("frost-halo", "Frost-Heiligenschein", "Episch", ["#06243d", "#5cc8ff"], hats.halo, S("#7fdcff", light=0.7), base="gold-halo")
    hat("devil-horns", "Teufelshörner", "Episch", ["#2a0508", "#e0304a"], hats.horns, S("#b0182e"), S("#ff5a2a"))
    hat("void-horns", "Void-Hörner", "Episch", ["#0d0418", "#a05cff"], hats.horns, S("#2a1a3e"), S("#c77dff"), base="devil-horns")

    # ---- Rücken ----
    def mk(id_, name, slot, rar, card, fn, *args, base=None, set_=None, **kw):
        m = Model(density=2); fn(m, *args, **kw); emit(id_, name, slot, rar, set_, card, m, base=base)

    mk("fox-tail", "Fuchsschweif", "back", "Episch", ["#2a1206", "#ff8a3d"], IT.tail, S("#e8742a"), S("#f8f4ee", light=0.5))
    mk("arctic-tail", "Polarfuchs-Schweif", "back", "Episch", ["#06243d", "#bfeaff"], IT.tail, S("#e8f2fb", light=0.5), S("#8fd6ff"), base="fox-tail")
    mk("void-tail", "Void-Schweif", "back", "Episch", ["#0d0418", "#a05cff"], IT.tail, S("#2a1a3e"), S("#c77dff"), glow_tip=True, base="fox-tail")
    mk("dragon-tail", "Drachenschwanz", "back", "Legendär", ["#2a0508", "#e0304a"], IT.dragon_tail, S("#8a1424"), S("#ff5a2a"), S("#ff5a2a"))
    mk("frost-dragon-tail", "Frostdrachen-Schwanz", "back", "Legendär", ["#06243d", "#5cc8ff"], IT.dragon_tail, S("#2a64b0"), S("#9ef0ff"), S("#9ef0ff"), base="dragon-tail")
    mk("katana", "Katana", "back", "Episch", ["#18181b", "#e8283c"], IT.katana_back, S("#d0d4dc"), S("#1c1c22"), S("#c81e3a"), S("#d9a441"))
    mk("qeeker-katana", "qeeker Katana", "back", "Legendär", ["#101012", "#ffd228"], IT.katana_back, S("#ffffff"), S("#f0f0f4", light=0.5), S("#18181b"), S("#ffd228"), base="katana", set_="qeeker")
    mk("jetpack", "Jetpack", "back", "Legendär", ["#14141a", "#ff8a1c"], IT.jetpack, S("#9aa0ab", light=0.5), S("#e8283c"), ((255, 250, 220, 255), (255, 190, 40, 255), (255, 90, 20, 255)))
    mk("frost-jetpack", "Frost-Jetpack", "back", "Legendär", ["#06243d", "#5cc8ff"], IT.jetpack, S("#e8f2fb", light=0.5), S("#2a74cc"), ((255, 255, 255, 255), (150, 230, 255, 255), (60, 140, 255, 255)), base="jetpack")
    mk("qeeker-jetpack", "qeeker Jetpack", "back", "Legendär", ["#101012", "#ffd228"], IT.jetpack, S("#26262c"), S("#ffd228"), ((255, 255, 255, 255), (255, 230, 120, 255), (255, 200, 40, 255)), base="jetpack", set_="qeeker")

    # ---- Gesicht ----
    mk("pixel-shades", "Deal-With-It-Brille", "face", "Episch", ["#18181b", "#ffffff"], IT.shades_face, (16, 16, 18, 255), (16, 16, 18, 255))
    mk("gold-shades", "Gold-Brille", "face", "Legendär", ["#2a1d05", "#f0c14b"], IT.shades_face, (240, 193, 75, 255), (24, 20, 14, 255), base="pixel-shades")
    mk("cyber-visor", "Cyber-Visier", "face", "Legendär", ["#06243d", "#5cf0ff"], IT.visor, S("#1c1d24"), S("#2ef2ff"))
    mk("qeeker-visor", "qeeker Visier", "face", "Legendär", ["#101012", "#ffd228"], IT.visor, S("#f0f0f4", light=0.5), S("#ffd228"), base="cyber-visor", set_="qeeker")
    mk("red-visor", "Rotes Visier", "face", "Legendär", ["#2a0508", "#ff3a3a"], IT.visor, S("#1c1d24"), S("#ff3a4a"), base="cyber-visor")
    mk("gentleman", "Gentleman", "face", "Episch", ["#2a1d05", "#f0c14b"], IT.gentleman)
    mk("ninja-mask", "Ninja-Maske", "face", "Selten", ["#14141a", "#e8283c"], IT.ninja_mask, S("#1c1c22"), S("#e8283c"))
    mk("clown-nose", "Clownsnase", "face", "Normal", ["#2a0508", "#ff2b3a"], IT.clown_nose)

    # ---- Hand ----
    mk("frost-sword", "Frostschwert", "hand", "Legendär", ["#06243d", "#5cc8ff"], IT.held, IT.sword_tex(S("#9fe2ff", light=0.6), S("#ffffff"), S("#2a74cc"), S("#1d2a44"), S("#bfeaff"), glow=True))
    mk("ember-sword", "Glutklinge", "hand", "Legendär", ["#2a0705", "#ff6a1a"], IT.held, IT.sword_tex(S("#ff7a2a", light=0.6), S("#ffe27a"), S("#2a1208"), S("#3a1a10"), S("#ffb02e"), glow=True), base="frost-sword")
    mk("void-sword", "Void-Klinge", "hand", "Legendär", ["#0d0418", "#a05cff"], IT.held, IT.sword_tex(S("#a05cff", light=0.6), S("#f1d6ff"), S("#140a20"), S("#1e1428"), S("#ff5fd2"), glow=True), base="frost-sword")
    mk("qeeker-sword", "qeeker Klinge", "hand", "Legendär", ["#101012", "#ffd228"], IT.held, IT.sword_tex(S("#f4f4f8", light=0.6), S("#ffd228"), S("#ffd228"), S("#18181b"), S("#ffd228")), base="frost-sword", set_="qeeker")
    mk("magic-wand", "Zauberstab", "hand", "Episch", ["#2a2410", "#ffe27a"], IT.held, IT.wand_tex(S("#7a4a26"), S("#ffd228", light=0.6)), tilt=45)
    mk("lollipop", "Riesenlolli", "hand", "Selten", ["#3a0f24", "#ff4f86"], IT.held, IT.lollipop_tex(S("#ff4f86"), S("#ffffff", light=0.3)), tilt=30)
    mk("thunder-hammer", "Donnerhammer", "hand", "Legendär", ["#14151c", "#ffd228"], IT.held, IT.hammer_tex(S("#9aa0ab", light=0.5), S("#5a3a22"), (255, 210, 40, 255)), tilt=40)

    # ---- Pets (Schulter) und Buddys (laufen hinterher) ----
    def creature(id_, name, rar, card, fn, *args, base=None, set_=None, **kw):
        for place, slot, pre, label in (("pet", "pet", "pet-", ""), ("buddy", "buddy", "buddy-", " (Buddy)")):
            IT.PLACE = place
            m = Model(density=2); fn(m, *args, **kw)
            emit(pre + id_, name + label, slot, rar, set_, card, m, base=(pre + base) if base else None)

    creature("mini-dragon", "Mini-Drache", "Legendär", ["#2a0508", "#e0304a"], IT.mini_dragon, S("#c8283a"), S("#ffc76b"), S("#8a1424"), S("#4a1018"))
    creature("frost-mini-dragon", "Mini-Frostdrache", "Legendär", ["#06243d", "#5cc8ff"], IT.mini_dragon, S("#4aa8ff"), S("#e8fbff", light=0.5), S("#2a64b0"), S("#1d3f73"), eye=(190, 250, 255, 255), base="mini-dragon")
    creature("void-mini-dragon", "Mini-Void-Drache", "Legendär", ["#0d0418", "#a05cff"], IT.mini_dragon, S("#4a1c8a"), S("#c77dff"), S("#2c0f52"), S("#14081f"), eye=(255, 95, 210, 255), base="mini-dragon")
    creature("ghost", "Geistchen", "Episch", ["#1a1a22", "#f0f0ff"], IT.ghost, S("#f4f6ff", light=0.5), (255, 160, 190, 255))
    creature("pink-ghost", "Rosa Geistchen", "Episch", ["#3a0f24", "#ffb3d1"], IT.ghost, S("#ffc6dc", light=0.5), (255, 110, 150, 255), base="ghost")
    creature("bee", "Biene", "Episch", ["#2a2206", "#ffc21a"], IT.bee)
    creature("slime", "Schleimi", "Selten", ["#0a2a10", "#7ee05a"], IT.slime, S("#4cc23a"), S("#8af06a"))
    creature("magma-slime", "Magma-Schleimi", "Episch", ["#2a0705", "#ff6a1a"], IT.slime, S("#c8381a"), S("#ff8a3d"), base="slime")
    creature("qeeker-drone", "qeeker Drohne", "Legendär", ["#101012", "#ffd228"], IT.drone, S("#26262c"), S("#ffd228"), S("#9aa0ab"), set_="qeeker")
    creature("cyber-drone", "Cyber-Drohne", "Legendär", ["#06243d", "#5cf0ff"], IT.drone, S("#e8ecf4", light=0.5), S("#2ef2ff"), S("#3a3d46"), base="qeeker-drone")
    creature("fox-buddy", "Mini-Fuchs", "Episch", ["#2a1206", "#ff8a3d"], IT.fox, S("#e8742a"), S("#fff4ea", light=0.5), S("#2a1a14"))
    creature("arctic-fox-buddy", "Mini-Polarfuchs", "Episch", ["#06243d", "#bfeaff"], IT.fox, S("#eef4fa", light=0.5), S("#ffffff", light=0.3), S("#5a6a80"), base="fox-buddy")
    creature("cat-buddy", "Katze", "Selten", ["#1e1e24", "#9ae06a"], IT.cat, S("#2a2a32"), S("#e8e8ee", light=0.5))
    creature("orange-cat-buddy", "Orange Katze", "Selten", ["#2a1206", "#ffb36b"], IT.cat, S("#f08a3a"), S("#fff1e0", light=0.5), eye=(90, 170, 255, 255), base="cat-buddy")
    creature("axolotl", "Axolotl", "Episch", ["#3a0f24", "#ff9ec8"], IT.axolotl, S("#ffa9c9", light=0.5), S("#e8467e"))
    creature("blue-axolotl", "Blauer Axolotl", "Legendär", ["#06243d", "#7fb0ff"], IT.axolotl, S("#7f9cff"), S("#3a4fd0"), base="axolotl")
    creature("mini-qeeker", "Mini-qeeker", "Legendär", ["#101012", "#ffffff"], IT.mini_qeeker, set_="qeeker")

    # ---- Himmel: Wolken und Planeten schweben über dem Kopf ----
    mk("cloud-hat", "Wölkchen", "hat", "Episch", ["#0a3a6e", "#e8f6ff"], hats.cloud, S("#f2f8ff", light=0.3), None)
    mk("storm-cloud-hat", "Gewitterwolke", "hat", "Legendär", ["#14151c", "#ffd228"], hats.cloud, S("#59607a"), "bolt", base="cloud-hat")
    mk("rain-cloud-hat", "Regenwolke", "hat", "Legendär", ["#0b2238", "#6fc3ff"], hats.cloud, S("#8fa3c4"), "rain", base="cloud-hat")
    mk("sunset-cloud-hat", "Abendrotwolke", "hat", "Episch", ["#3a1030", "#ff9ec8"], hats.cloud, S("#ffb3c9", light=0.5), "star", base="cloud-hat")
    mk("saturn-hat", "Ringplanet", "hat", "Legendär", ["#1a0f33", "#ffc98a"], hats.planet, S("#e8a35c"), S("#ffe0a8"))
    mk("ice-planet-hat", "Eisplanet", "hat", "Legendär", ["#06243d", "#7fdcff"], hats.planet, S("#4aa8ff"), S("#e8fbff", light=0.4), base="saturn-hat")

    # ---- Tiere auf dem Kopf (sitzen oben drauf und schauen sich um) ----
    def head_pet(id_, name, rar, card, fn, *args, base=None, set_=None, **kw):
        IT.PLACE = "head"
        m = Model(density=2); fn(m, *args, **kw)
        emit("head-" + id_, name + " (Kopf)", "head", rar, set_, card, m, base=("head-" + base) if base else None)

    head_pet("cat", "Katze", "Selten", ["#1e1e24", "#9ae06a"], IT.cat, S("#2a2a32"), S("#e8e8ee", light=0.5))
    head_pet("orange-cat", "Orange Katze", "Selten", ["#2a1206", "#ffb36b"], IT.cat, S("#f08a3a"), S("#fff1e0", light=0.5), eye=(90, 170, 255, 255), base="cat")
    head_pet("fox", "Fuchs", "Episch", ["#2a1206", "#ff8a3d"], IT.fox, S("#e8742a"), S("#fff4ea", light=0.5), S("#2a1a14"))
    head_pet("arctic-fox", "Polarfuchs", "Episch", ["#06243d", "#bfeaff"], IT.fox, S("#eef4fa", light=0.5), S("#ffffff", light=0.3), S("#5a6a80"), base="fox")
    head_pet("mini-dragon", "Mini-Drache", "Legendär", ["#2a0508", "#e0304a"], IT.mini_dragon, S("#c8283a"), S("#ffc76b"), S("#8a1424"), S("#4a1018"))
    head_pet("axolotl", "Axolotl", "Episch", ["#3a0f24", "#ff9ec8"], IT.axolotl, S("#ffa9c9", light=0.5), S("#e8467e"))
    head_pet("slime", "Schleimi", "Selten", ["#0a2a10", "#7ee05a"], IT.slime, S("#4cc23a"), S("#8af06a"))

    # ---- Eigene Entwürfe: Helme, Masken, Rucksäcke, Weihnachten, Party (neu.py) ----
    import neu
    neu.add(mk, creature, head_pet, hats)

    # ---- Effekte ----
    mk("rune-circle", "Runenkreis", "effect", "Legendär", ["#0d0418", "#a05cff"], IT.rune_circle, (180, 110, 255, 255), (255, 140, 230, 255))
    mk("frost-rune-circle", "Frost-Runenkreis", "effect", "Legendär", ["#06243d", "#5cc8ff"], IT.rune_circle, (120, 220, 255, 255), (230, 250, 255, 255), base="rune-circle")
    mk("gold-rune-circle", "Gold-Runenkreis", "effect", "Legendär", ["#2a2410", "#ffe27a"], IT.rune_circle, (255, 210, 40, 255), (255, 250, 200, 255), base="rune-circle")
    mk("blood-rune-circle", "Blut-Runenkreis", "effect", "Legendär", ["#2a0508", "#ff3a3a"], IT.rune_circle, (255, 50, 60, 255), (255, 170, 120, 255), base="rune-circle")
    mk("orbit-crystals", "Kristall-Orbit", "effect", "Legendär", ["#062a17", "#3ad06b"], IT.orbit_crystals, S("#3ad06b", light=0.6))
    mk("void-crystals", "Void-Kristalle", "effect", "Legendär", ["#0d0418", "#a05cff"], IT.orbit_crystals, S("#a05cff", light=0.6), base="orbit-crystals")
    mk("frost-crystals", "Eiskristalle", "effect", "Legendär", ["#06243d", "#5cc8ff"], IT.orbit_crystals, S("#7fdcff", light=0.7), base="orbit-crystals")
    mk("sword-orbit", "Schwerterkreis", "effect", "Legendär", ["#06243d", "#9fe2ff"], IT.orbit_swords, IT.sword_tex(S("#9fe2ff", light=0.6), S("#ffffff"), S("#2a74cc"), S("#1d2a44"), S("#bfeaff"), glow=True))
    mk("ember-sword-orbit", "Glut-Schwerterkreis", "effect", "Legendär", ["#2a0705", "#ff6a1a"], IT.orbit_swords, IT.sword_tex(S("#ff7a2a", light=0.6), S("#ffe27a"), S("#2a1208"), S("#3a1a10"), S("#ffb02e"), glow=True), base="sword-orbit")
    mk("qeeker-logo-float", "Schwebendes qeeker-Logo", "effect", "Legendär", ["#101012", "#ffd228"], IT.floating_logo, set_="qeeker")

    # ---- Coole Hüte ----
    KN = {
        "cabin": (S("#d8c8b0"), [(1, 3, S("#a8283a"), None, None), (5, 5, S("#d8c8b0"), WR.MOTIF_DIAMOND, (60, 70, 90, 255))], S("#efe6d6", light=0.5)),
        "cranberry": (S("#c8283a"), [(1, 3, S("#f4f4f8", light=0.5), None, None), (5, 5, S("#2a4a9c"), WR.MOTIF_CHECK, (255, 255, 255, 255))], S("#f4f4f8", light=0.5)),
        "evergreen": (S("#4a7a3a"), [(1, 3, S("#efe6d6", light=0.5), None, None), (5, 5, S("#efe6d6", light=0.5), WR.MOTIF_TREE, (170, 30, 40, 255))], S("#efe6d6", light=0.5)),
        "fjord": (S("#f0f0f4", light=0.5), [(1, 3, S("#24407c"), None, None), (5, 5, S("#24407c"), WR.MOTIF_FLAKE, (255, 255, 255, 255))], S("#24407c")),
        "qeeker": (S("#1c1c22"), [(1, 3, S("#ffd228"), None, None), (5, 5, S("#1c1c22"), WR.MOTIF_DIAMOND, (255, 210, 40, 255))], S("#ffd228")),
    }
    names = {"cabin": "Hütten", "cranberry": "Preiselbeer", "evergreen": "Tannen", "fjord": "Fjord", "qeeker": "qeeker"}
    for k, (base_, bands, pom) in KN.items():
        card = [hexc(base_[1]), hexc(bands[0][2][4])]
        m = Model(density=2); WR.beanie(m, base_, bands, pom)
        emit(f"{k}-beanie", f"{names[k]}-Mütze", "hat", "Episch", "qeeker" if k == "qeeker" else "Winterzauber", card, m, base=None if k == "cabin" else "cabin-beanie")
        m = Model(density=2); WR.beanie(m, base_, bands, pom, flaps=True)
        emit(f"{k}-earflap", f"{names[k]}-Ohrenmütze", "hat", "Episch", "qeeker" if k == "qeeker" else "Winterzauber", card, m, base=None if k == "cabin" else "cabin-earflap")
    for k, (n, col, card) in enumerate([("Malachit", "#2ad06b", ["#062a17", "#3ad06b"]), ("Rhodonit", "#ff4f9a", ["#3a0f24", "#ff6fb0"]),
                                         ("Tansanit", "#8a7bff", ["#140a3d", "#9a8bff"]), ("Saphir", "#2a8bff", ["#06243d", "#46a4ff"])]):
        m = Model(density=2); WR.crystal_horns(m, S(col, light=0.65))
        emit(f"{n.lower()}-horns", f"{n}-Hörner", "hat", "Legendär", None, card, m, base=None if k == 0 else "malachit-horns")
    m = Model(density=2); WR.snow_halo(m, S("#5cc8ff", light=0.7))
    emit("snowstorm-halo", "Schneesturm-Halo", "hat", "Legendär", "Froststurm", ["#06243d", "#5cc8ff"], m)

    # ---- Bandanas ----
    for k, (n, col, dot, card) in enumerate([("Rot", "#c8283a", (255, 255, 255, 255), ["#3a0a0e", "#ff4a5c"]), ("Blau", "#2a4a9c", (255, 255, 255, 255), ["#0a1a3d", "#4a7aff"]),
                                              ("Schwarz", "#1c1c22", (255, 255, 255, 255), ["#101012", "#c9c9d1"]), ("Grün", "#3a8a3a", (255, 240, 120, 255), ["#062a17", "#3ad06b"]),
                                              ("qeeker", "#ffd228", (24, 24, 28, 255), ["#101012", "#ffd228"]), ("Lila", "#7b2fe0", (255, 200, 255, 255), ["#140a20", "#a05cff"])]):
        m = Model(density=2); WR.bandana(m, S(col), dot)
        emit(f"bandana-{n.lower()}", f"Bandana {n}", "bandana", "Selten", "qeeker" if n == "qeeker" else None, card, m, base=None if k == 0 else "bandana-rot")
        m = Model(density=2); WR.bandana(m, S(col), dot, neck=True)
        emit(f"neck-bandana-{n.lower()}", f"Halstuch {n}", "bandana", "Selten", "qeeker" if n == "qeeker" else None, card, m, base=None if k == 0 else "neck-bandana-rot")

    # ---- Schuhe ----
    SH = [("sneaker", "Sneaker", "#f4f4f8", "#2a2a30", "#e8283c", (40, 40, 48, 255), ["#18181b", "#e8283c"]),
          ("sneaker", "Sneaker Blau", "#f4f4f8", "#2a2a30", "#2a74ff", (40, 40, 48, 255), ["#0a1a3d", "#46a4ff"]),
          ("sneaker", "qeeker Sneaker", "#1c1c22", "#f4f4f8", "#ffd228", (255, 210, 40, 255), ["#101012", "#ffd228"]),
          ("sneaker", "Neon Sneaker", "#22232a", "#2ef2ff", "#ff4fd8", (46, 242, 255, 255), ["#06243d", "#2ef2ff"]),
          ("boot", "Winterstiefel", "#7a4a26", "#2a1a10", "#c81e3a", None, ["#2a1206", "#d9a441"]),
          ("boot", "Frost-Stiefel", "#d8eaf8", "#2a3a50", "#5cc8ff", None, ["#06243d", "#5cc8ff"]),
          ("boot", "Kampfstiefel", "#2a2c26", "#121210", "#6a7a3a", None, ["#14151c", "#8a9a5a"])]
    for k, (style, n, up, sole, acc, lace, card) in enumerate(SH):
        m = Model(density=2)
        WR.shoes(m, S(up, light=0.5), S(sole), S(acc), lace=lace, style=style, fur=S("#f6f6f8", light=0.5) if style == "boot" and k != 6 else None)
        id_ = "shoe-" + n.lower().replace(" ", "-").replace("ü", "ue")
        emit(id_, n, "shoes", "Selten" if k < 4 else "Episch", "qeeker" if "qeeker" in n else None, card, m,
             base=None if k in (0, 4) else ("shoe-sneaker" if style == "sneaker" else "shoe-winterstiefel"))

    # ---- Anzüge ----
    for k, (n, (base_, bands, cuff)) in enumerate(KN.items()):
        m = Model(density=2)
        sb = [(2, 3, bands[0][2], None, None), (7, 6, bands[1][2], bands[1][3], bands[1][4]), (15, 3, bands[0][2], None, None)]
        WR.sweater(m, base_, sb, bands[0][2])
        emit(f"{n}-sweater", f"{names[n]}-Pullover", "suit", "Episch", "qeeker" if n == "qeeker" else "Winterzauber", [hexc(base_[1]), hexc(bands[0][2][4])], m,
             base=None if k == 0 else "cabin-sweater")
    for k, (n, col, card) in enumerate([("Cyan", "#2ef2ff", ["#06243d", "#2ef2ff"]), ("Pink", "#ff4fd8", ["#3a0f24", "#ff6fd8"]),
                                         ("Gold", "#ffd228", ["#2a1d05", "#ffd228"]), ("Rot", "#ff3a4a", ["#2a0508", "#ff3a4a"])]):
        m = Model(density=2); WR.neon_suit(m, S("#16161c"), S(col, light=0.6))
        emit(f"neon-suit-{n.lower()}", f"Neon-Anzug {n}", "suit", "Episch", None, card, m, base=None if k == 0 else "neon-suit-cyan")

    # ---- Schilde ----
    for k, (n, face_, rim_, emb, ec, glow, card) in enumerate([
            ("Ritterschild", "#2a4a9c", "#d9a441", "cross", None, False, ["#0a1a3d", "#d9a441"]),
            ("Kreuzritter", "#f0f0f4", "#9aa0ab", "cross", (200, 30, 50, 255), False, ["#18181b", "#e8283c"]),
            ("Donnerschild", "#22242c", "#ffd228", "bolt", (255, 210, 40, 255), True, ["#14151c", "#ffd228"]),
            ("Frostschild", "#1f5aa8", "#e8f6ff", "flake", (190, 245, 255, 255), True, ["#06243d", "#5cc8ff"]),
            ("Glutschild", "#3a0f08", "#d9a441", "flame", (255, 130, 40, 255), True, ["#2a0705", "#ff6a1a"]),
            ("qeeker Schild", "#1c1c22", "#ffd228", "half", (255, 210, 40, 255), False, ["#101012", "#ffd228"])]):
        m = Model(density=2); WR.shield(m, WR.shield_tex(S(face_), S(rim_, light=0.5), emb, ec, glow))
        emit("shield-" + n.lower().replace(" ", "-"), n, "shield", "Episch" if k < 2 else "Legendär", "qeeker" if "qeeker" in n else None, card, m,
             base=None if k == 0 else "shield-ritterschild")

    # ---- Overlays: animierter Farbverlauf direkt auf dem Skin (keine Würfel) ----
    # colors laufen als Schleife über den Körper; shine = heller Glanzstreifen; strength = wie stark der Skin umgefärbt wird
    for k, (id_, name, cols, card, set_, shine) in enumerate([
        ("overlay-neon-pink", "Neon-Pink", ["#ff2bd6", "#a43dff", "#3b5bff", "#19d3c5"], ["#2a0630", "#ff2bd6"], None, False),
        ("overlay-ocean", "Ozean", ["#00e0ff", "#0077ff", "#3b2bff", "#00c9a7"], ["#03203d", "#00b4ff"], None, False),
        ("overlay-sunset", "Sonnenuntergang", ["#ff3d6e", "#ff8a2b", "#ffd23f", "#ff2e9a"], ["#3a0a1a", "#ff8a2b"], None, False),
        ("overlay-aurora", "Polarlicht", ["#00ffa3", "#00d4ff", "#7b61ff", "#00ff6a"], ["#041f24", "#00ffa3"], None, False),
        ("overlay-toxic", "Toxisch", ["#c6ff00", "#00e676", "#00bfa5", "#76ff03"], ["#0c2405", "#9dff00"], None, False),
        ("overlay-lava", "Lava", ["#ff1e00", "#ff7a00", "#ffd000", "#c40000"], ["#2a0705", "#ff5a14"], None, True),
        ("overlay-void", "Void", ["#3a0a8a", "#7b2cff", "#ff3df2", "#2a0060"], ["#0d0418", "#a05cff"], None, True),
        ("overlay-sakura", "Sakura", ["#ffd1e3", "#ff8fbd", "#ffffff", "#ff5fa2"], ["#3a0f24", "#ff9ec8"], None, True),
        ("overlay-frost", "Frost", ["#ffffff", "#bff4ff", "#5cc8ff", "#8fb8ff"], ["#06243d", "#bfeaff"], "Froststurm", True),
        ("overlay-gold", "Gold", ["#fff3b0", "#ffd228", "#ff9f1c", "#ffe680"], ["#2a1d05", "#ffd228"], None, True),
        ("overlay-rainbow", "Regenbogen", ["#ff3b3b", "#ffa53b", "#ffe53b", "#3bff6e", "#3bc4ff", "#8a3bff"], ["#1a1030", "#ff3bd0"], None, False),
        ("overlay-galaxy", "Galaxie", ["#0b0830", "#3a2f9e", "#b04dff", "#2a7bff", "#12104a"], ["#0b0830", "#7d6bff"], None, True),
        ("overlay-daylight", "Himmelblau", ["#3f9dff", "#ffffff", "#8fd4ff", "#ffffff"], ["#0a3a6e", "#8fd4ff"], None, True),
        ("overlay-moonlight", "Mondlicht", ["#141a3a", "#8f9fd8", "#f4f0d8", "#2a3566"], ["#0b1028", "#d8dcf4"], None, True),
        ("overlay-qeeker", "qeeker", ["#ffffff", "#ffd228", "#ffffff", "#5cc8ff"], ["#101012", "#ffd228"], "qeeker", True),
    ]):
        items.append({"id": id_, "name": name, "slot": "overlay", "rarity": "Legendär", "set": set_, "card": card,
                      "overlay": {"colors": cols, "speed": 0.12, "strength": 0.86, "shine": shine},
                      **({} if k == 0 else {"base": "overlay-neon-pink"})})

    # ---- Auren (schwebende Objekte) ----
    def au(id_, name, rar, card, kind, cols, base=None, set_=None, **kw):
        m = Model(density=2); WR.aura(m, kind, cols, **kw); emit(id_, name, "aura", rar, set_, card, m, base=base)
    W_ = (255, 255, 255, 255)
    au("aura-first-snow", "Erster Schnee", "Episch", ["#06243d", "#ffffff"], "flake", [WR.obj_snowflake(W_)], n=10, spin=18, sparkle=W_, tumble=False, set_="Froststurm")
    au("aura-ice-butterflies", "Eis-Schmetterlinge", "Legendär", ["#06243d", "#9ef0ff"], "butterfly", [S("#9ef0ff", light=0.6)], n=6, spin=55, sparkle=(190, 245, 255, 255), tumble=False)
    au("aura-gold-butterflies", "Gold-Schmetterlinge", "Legendär", ["#2a1d05", "#ffd228"], "butterfly", [S("#ffd228", light=0.6)], n=6, spin=55, sparkle=(255, 240, 160, 255), tumble=False, base="aura-ice-butterflies")
    au("aura-pink-butterflies", "Rosa Schmetterlinge", "Legendär", ["#3a0f24", "#ff9ec8"], "butterfly", [S("#ff9ec8", light=0.6)], n=6, spin=55, sparkle=(255, 210, 230, 255), tumble=False, base="aura-ice-butterflies")
    au("aura-abyss-pearls", "Abgrund-Perlen", "Legendär", ["#06143d", "#46a4ff"], "cube", [S("#1f3f9c", light=0.6)], n=5, spin=35, sparkle=(120, 240, 255, 255), size=0.7)
    au("aura-void-pearls", "Void-Perlen", "Legendär", ["#0d0418", "#a05cff"], "cube", [S("#5a1fb0", light=0.6)], n=5, spin=35, sparkle=(230, 150, 255, 255), size=0.7, base="aura-abyss-pearls", set_="Void")
    au("aura-twins", "Polarlicht-Zwillinge", "Legendär", ["#062a2a", "#7effc8"], "orb", [S("#7effc8"), S("#c99bff")], n=2, r=(9, 10), ys=(-10, -2), spin=110, sparkle=(200, 255, 230, 255), tumble=False)
    au("aura-binary-stars", "Doppelsterne", "Legendär", ["#2a2410", "#ffd228"], "star", [WR.obj_star((255, 210, 40, 255)), WR.obj_star((120, 200, 255, 255))], n=4, spin=70, sparkle=(255, 240, 160, 255), tumble=False, set_="Himmel")
    au("aura-blaze-rods", "Lohenruten", "Legendär", ["#2a1205", "#ffb02e"], "rod", [S("#ffb02e", light=0.6)], n=6, r=(8, 10), ys=(-18, -4), spin=30, sparkle=(255, 200, 120, 255), tumble=False, set_="Inferno")
    au("aura-blue-chip", "Blue Chip", "Legendär", ["#06243d", "#46a4ff"], "chip", [S("#2a74ff")], n=6, spin=40, sparkle=(200, 230, 255, 255))
    au("aura-red-chip", "Red Chip", "Legendär", ["#2a0508", "#ff4a5c"], "chip", [S("#e8283c")], n=6, spin=40, sparkle=(255, 210, 210, 255), base="aura-blue-chip")
    au("aura-bucks", "Geldregen", "Legendär", ["#062a17", "#3ad06b"], "bill", [WR.obj_bill((40, 140, 60, 255), (110, 210, 120, 255))], n=7, spin=35, sparkle=(255, 240, 160, 255))
    au("aura-bubblegum-bucks", "Kaugummi-Geld", "Legendär", ["#3a0f24", "#ff9ec8"], "bill", [WR.obj_bill((220, 90, 140, 255), (255, 180, 210, 255))], n=7, spin=35, sparkle=(255, 240, 160, 255), base="aura-bucks")
    au("aura-hearts", "Herzschlag", "Episch", ["#3a0f24", "#ff4f86"], "heart", [WR.obj_heart((255, 79, 134, 255))], n=7, spin=30, sparkle=(255, 200, 220, 255), tumble=False)
    au("aura-notes", "Ohrwurm", "Episch", ["#14141a", "#c9c9d1"], "note", [WR.obj_note((255, 255, 255, 255)), WR.obj_note((255, 210, 40, 255))], n=7, spin=30, sparkle=(255, 255, 255, 255), tumble=False)
    au("aura-autumn", "Herbstwind", "Episch", ["#2a1206", "#ff8a3d"], "leaf", [WR.obj_leaf((230, 110, 30, 255), (150, 60, 20, 255)), WR.obj_leaf((240, 180, 40, 255), (160, 100, 20, 255)), WR.obj_leaf((200, 50, 30, 255), (120, 30, 20, 255))], n=9, spin=45)
    au("aura-sakura", "Sakura-Sturm", "Episch", ["#3a0f24", "#ff9ec8"], "petal", [WR.obj_petal((255, 170, 205, 255), (255, 225, 240, 255))], n=10, spin=40, sparkle=(255, 230, 240, 255))
    au("aura-storm", "Gewitter", "Legendär", ["#14151c", "#ffd228"], "bolt", [WR.obj_bolt((255, 210, 40, 255))], n=5, spin=60, sparkle=(255, 250, 200, 255), tumble=False)
    au("aura-gems", "Juwelen", "Legendär", ["#062a17", "#3ad06b"], "gem", [WR.obj_gem((40, 200, 110, 255), (190, 255, 210, 255)), WR.obj_gem((60, 130, 255, 255), (200, 230, 255, 255)), WR.obj_gem((230, 50, 90, 255), (255, 200, 210, 255))], n=6, spin=40, sparkle=(255, 255, 255, 255), tumble=False)
    au("aura-runes", "Runenkreis-Aura", "Legendär", ["#0d0418", "#a05cff"], "rune", [WR.obj_rune((200, 130, 255, 255))], n=8, r=(9, 10), ys=(-12, -10), spin=50, sparkle=(230, 180, 255, 255), tumble=False, set_="Void")
    au("aura-fireflies", "Glühwürmchen", "Selten", ["#14200a", "#d8ff6a"], "cube", [[(220, 255, 110, 255)] * 7], n=12, size=0.25, spin=25, tumble=False)
    au("aura-qeeker", "qeeker Blitze", "Legendär", ["#101012", "#ffd228"], "bolt", [WR.obj_bolt((255, 210, 40, 255)), WR.obj_bolt((255, 255, 255, 255))], n=6, spin=70, sparkle=(255, 230, 120, 255), tumble=False, set_="qeeker")

    au("aura-moon", "Mond und Sterne", "Legendär", ["#0b1028", "#f4e6a8"], "star", [WR.obj_moon((245, 230, 160, 255)), WR.obj_star((255, 255, 255, 255)), WR.obj_star((150, 200, 255, 255))], n=6, spin=45, sparkle=(230, 235, 255, 255), tumble=False)

    # Sets: höchstens ein Teil pro Platz, damit es nicht überladen aussieht
    SETS = {
        "qeeker": ["qeeker-mech-wings", "qeeker-crown", "qeeker-sword", "pet-qeeker-drone", "aura-qeeker", "shoe-qeeker-sneaker"],
        "Himmel": ["angel-wings", "gold-halo", "magic-wand", "gold-rune-circle", "aura-binary-stars"],
        "Inferno": ["demon-wings", "devil-horns", "ember-sword", "pet-mini-dragon", "blood-rune-circle"],
        "Froststurm": ["frost-dragon-wings", "snowstorm-halo", "frost-sword", "pet-frost-mini-dragon", "aura-first-snow", "shoe-frost-stiefel"],
        "Void": ["void-dragon-wings", "void-crown", "void-sword", "pet-void-mini-dragon", "aura-void-pearls"],
        "Galaxie": ["galaxy-wings", "saturn-hat", "overlay-galaxy", "aura-moon"],
        "Wolkenreich": ["daylight-wings", "cloud-hat", "overlay-daylight"],
        "Weihnachten": ["santa-hat", "gift-sack", "candy-cane", "pet-snowman"],
        "Samurai": ["kabuto", "oni-mask", "katana"],
        "Party": ["headphones", "boombox", "dance-floor", "shoe-neon-sneaker"],
        "Winterzauber": ["cranberry-beanie", "cranberry-sweater", "shoe-winterstiefel", "pet-orange-cat-buddy"],
    }
    where = {i: k for k, ids in SETS.items() for i in ids}
    for d in items:
        d["set"] = where.get(d["id"])
    return items


if __name__ == "__main__":
    import json, sys
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/banger"
    items = build_all(out)
    print(len(items), "items")
