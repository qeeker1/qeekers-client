"""Erzeugt alle Capes nach launcher/resources/capes/ (+ capes.json).

Braucht:  pip install playwright pillow  &&  playwright install chromium
Start:    python3 tools/make_capes.py

Alle Capes sind animiert: Einzelbilder (512x256) untereinander gestapelt, 16 Bilder, 100 ms pro Bild.
Der Elytra-Bereich bekommt eine echte Flügelform (transparent außerhalb), damit die Elytra wie eine Elytra aussieht.
"""
import io, json, math, os, random
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "launcher", "resources", "capes")) + "/"
BOLT = "63,50 84,50 74,65 89,65 59,95 67,76 53,76"
FRAMES = 16


def logo(ring, bolt, size, glow=None):
    style = f'style="filter:drop-shadow(0 0 {glow[0]}px {glow[1]})"' if glow else ""
    return (f'<svg viewBox="0 0 100 100" width="{size}" height="{size}" {style}><defs><mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="100" height="100">'
            f'<rect width="100" height="100" fill="#fff"/><polygon points="{BOLT}" fill="#000" stroke="#000" stroke-width="9" stroke-linejoin="round"/></mask></defs>'
            f'<circle cx="46" cy="45" r="29" fill="none" stroke="{ring}" stroke-width="12.5" mask="url(#m)"/>'
            f'<polygon points="{BOLT}" fill="{bolt}" stroke="{bolt}" stroke-width="2.5" stroke-linejoin="round"/></svg>')


def svg(inner, w=160, h=320):
    return f'<svg width="{w}" height="{h}" viewBox="0 0 160 320" preserveAspectRatio="none" style="position:absolute;inset:0">{inner}</svg>'


def dots(n, seed, col="#fff", rmin=0.6, rmax=1.7, t=None, fall=0, sway=0, twinkle=False):
    random.seed(seed)
    out = ""
    for _ in range(n):
        x, y, r, o, ph = random.uniform(2, 158), random.uniform(2, 318), random.uniform(rmin, rmax), random.uniform(.45, 1), random.uniform(0, 6.28)
        if t is not None:
            y = (y + fall * 320 * t) % 320
            x += math.sin(t * 6.283 + ph) * sway
            if twinkle: o *= 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 6.283 * 2 + ph))
        out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{col}" opacity="{o:.2f}"/>'
    return svg(out)


def bigbolt(col, scale=2.4, op=1, dy=0):
    tx, ty = 80 - 71 * scale, 150 - 72.5 * scale + dy
    return svg(f'<polygon points="{BOLT}" transform="translate({tx} {ty}) scale({scale})" fill="{col}" opacity="{op}" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')


# ---------------- statische Capes ----------------
# id, Name, Kategorie, Hintergrund, Deko, Logo (Ring, Blitz) oder None, Text, Textfarbe, Schriftgröße, Rahmen
def drops(col):
    random.seed(12); out = ""
    for _ in range(9):
        x, y, r = random.randint(15, 145), random.randint(20, 300), random.uniform(4, 8)
        out += f'<path d="M{x} {y-r*2.2} C{x+r} {y-r*.6} {x+r} {y+r} {x} {y+r} C{x-r} {y+r} {x-r} {y-r*.6} {x} {y-r*2.2}Z" fill="{col}" opacity=".35"/>'
    return svg(out)


def flakes():
    out = ""
    for cx, cy, r in [(40, 60, 14), (120, 40, 10), (110, 230, 16), (35, 250, 9), (80, 150, 8)]:
        for a in range(0, 180, 60):
            out += f'<line x1="{cx-r}" y1="{cy}" x2="{cx+r}" y2="{cy}" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity=".8" transform="rotate({a} {cx} {cy})"/>'
    return svg(out)


def petals():
    random.seed(4); out = ""
    for _ in range(26):
        x, y, a = random.randint(8, 152), random.randint(8, 312), random.randint(0, 180)
        out += f'<ellipse cx="{x}" cy="{y}" rx="6" ry="3.5" fill="#fff4f8" opacity=".85" transform="rotate({a} {x} {y})"/>'
    return svg(out)


def aurora(t=0.0):
    s = math.sin(t * 6.283); c = math.cos(t * 6.283)
    return svg(f'<defs><filter id="b"><feGaussianBlur stdDeviation="14"/></filter></defs><g filter="url(#b)" opacity=".85">'
               f'<ellipse cx="{40+18*s:.1f}" cy="90" rx="70" ry="22" fill="#2ef2a0" transform="rotate({-25+6*c:.1f} 40 90)"/>'
               f'<ellipse cx="{120-16*s:.1f}" cy="150" rx="80" ry="20" fill="#7b5cff" transform="rotate({-30-5*s:.1f} 120 150)"/>'
               f'<ellipse cx="{60+14*c:.1f}" cy="220" rx="60" ry="16" fill="#2ed3c6" transform="rotate(-20 60 220)"/></g>') + dots(30, 8, t=t, twinkle=True)


def lava(t=None):
    k = 1 if t is None else 0.55 + 0.45 * math.sin(t * 6.283)
    paths = '<path d="M10 40 L50 70 L40 120 L90 150 L80 210 L130 250"/><path d="M150 30 L110 90 L130 140"/><path d="M20 260 L60 230 L70 300"/>'
    return svg(f'<defs><filter id="g"><feGaussianBlur stdDeviation="{3+3*k:.1f}"/></filter></defs><g stroke="#ff8a1c" stroke-width="3" fill="none" stroke-linecap="round" filter="url(#g)" opacity="{k:.2f}">{paths}</g>'
               f'<g stroke="#ffd36b" stroke-width="1.2" fill="none" opacity="{0.5+0.5*k:.2f}">{paths}</g>')


def marble():
    return svg('<g stroke="#b9b9c2" fill="none" stroke-width="1.4" opacity=".8"><path d="M-10 40 C40 60 60 20 170 70"/><path d="M-10 140 C50 110 90 170 170 130"/><path d="M-10 250 C60 230 100 290 170 240"/><path d="M30 0 C40 80 20 160 60 320" stroke-width=".8"/></g>')


def sunset():
    return svg('<circle cx="80" cy="170" r="48" fill="#ffd36b"/><g fill="#5a1d4a">' + "".join(f'<rect x="0" y="{150+i*14}" width="160" height="{3+i}"/>' for i in range(6)) + '</g><rect y="215" width="160" height="110" fill="#3a1238"/>')


def carbon():
    return '<div style="position:absolute;inset:0;background:repeating-linear-gradient(45deg,#1a1a1e 0 6px,#232328 6px 12px)"></div><div style="position:absolute;inset:0;background:repeating-linear-gradient(-45deg,rgba(255,255,255,.035) 0 6px,transparent 6px 12px)"></div>'


def neon(t=None):
    off = 0 if t is None else -t * 760
    return svg(f'<defs><filter id="n" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter></defs>'
               f'<g fill="none" stroke-linecap="round"><rect x="12" y="12" width="136" height="232" rx="8" stroke="#2ef2ff" stroke-width="3" stroke-dasharray="120 70" stroke-dashoffset="{off:.0f}" filter="url(#n)"/>'
               f'<rect x="12" y="12" width="136" height="232" rx="8" stroke="#ff3ad1" stroke-width="2" stroke-dasharray="120 70" stroke-dashoffset="{off+95:.0f}"/></g>')


STATIC = [
    ("qeeker-white", "qeeker White", "qeeker", "linear-gradient(180deg,#ffffff,#d9d9de)", "", ("#18181b", "#18181b"), "qeeker", "#18181b", 33, "rgba(0,0,0,.12)"),
    ("qeeker", "qeeker", "qeeker", "linear-gradient(180deg,#2e2e33,#0f0f11)", "", ("#fff", "#fff"), "qeeker", "#fff", 33, "rgba(255,255,255,.18)"),
    ("qeeker-thunder", "qeeker Thunder", "qeeker", "linear-gradient(180deg,#26262b,#0c0c0e)", bigbolt("#ffd228", 1.9, .12), ("#fff", "#ffd228"), "qeeker", "#ffd228", 33, "#ffd228"),
    ("qeeker-galaxy", "qeeker Galaxy", "qeeker", "radial-gradient(circle at 30% 25%,#6b4bd8 0,#2a1b6b 45%,#0b0a1f 100%)", dots(45, 3), ("#fff", "#c9b8ff"), "qeeker", "#fff", 33, "rgba(255,255,255,.25)"),
    ("qeeker-gold", "qeeker Gold", "qeeker", "linear-gradient(180deg,#1e1b14,#070707)", "", ("#f0c14b", "#fff1c4"), "qeeker", "#f0c14b", 33, "#f0c14b"),
    # nur Logo
    ("logo-black", "Logo Schwarz", "Logo", "linear-gradient(180deg,#1c1c20,#0a0a0b)", "", ("#fff", "#fff"), "", "", 0, None),
    ("logo-white", "Logo Weiß", "Logo", "linear-gradient(180deg,#ffffff,#e4e4e8)", "", ("#141416", "#141416"), "", "", 0, None),
    ("logo-gold", "Logo Gold", "Logo", "linear-gradient(180deg,#141210,#050505)", "", ("#f0c14b", "#fff1c4"), "", "", 0, None),
    ("logo-yellow", "Logo Gelb", "Logo", "linear-gradient(180deg,#ffd84a,#f0b818)", "", ("#141416", "#141416"), "", "", 0, None),
    ("logo-purple", "Logo Lila", "Logo", "radial-gradient(circle at 50% 35%,#8f4dff,#3b128a 70%,#22094f)", "", ("#fff", "#e2c6ff"), "", "", 0, None),
    ("logo-ice", "Logo Eis", "Logo", "linear-gradient(180deg,#d6f3ff,#7cc8f0)", "", ("#ffffff", "#0f3a5c"), "", "", 0, None),
    ("logo-red", "Logo Rot", "Logo", "linear-gradient(180deg,#e0303f,#8a0f1a)", "", ("#fff", "#fff"), "", "", 0, None),
    # Team
    ("purpleblud", "PurpleBlud", "Team", "radial-gradient(circle at 50% 30%,#9b4dff 0,#5a1fb5 45%,#240a52 100%)", drops("#e2c6ff"), ("#fff", "#e2c6ff"), "PurpleBlud", "#fff", 23, "#c9a2ff"),
    ("thundersmp", "ThunderSMP", "Team", "linear-gradient(180deg,#1a1f3a,#07081a)", bigbolt("#ffd228", 1.9, 1, -40), None, "ThunderSMP", "#fff", 21, "rgba(255,210,40,.6)"),
    ("team-staff", "Staff", "Team", "linear-gradient(180deg,#0f3d2e,#06140f)", "", ("#fff", "#3ad06b"), "STAFF", "#3ad06b", 30, "#3ad06b"),
    # Saison
    ("winter", "Winter", "Saison", "linear-gradient(180deg,#bfe6ff,#3b7bd6)", flakes() + dots(30, 9, rmin=1, rmax=3), None, "", "", 0, "rgba(255,255,255,.5)"),
    ("xmas", "Weihnachten", "Saison", "linear-gradient(180deg,#d8283a,#7a0f1c)", dots(55, 2, rmin=1, rmax=3), ("#fff", "#fff"), "X-MAS", "#fff", 30, "rgba(255,255,255,.6)"),
    ("sakura", "Sakura", "Saison", "linear-gradient(180deg,#ffd1e3,#ff7fb2)", petals(), None, "", "", 0, "rgba(255,255,255,.6)"),
    # Muster
    ("aurora", "Aurora", "Muster", "linear-gradient(180deg,#071a24,#020608)", aurora(), None, "", "", 0, "rgba(255,255,255,.18)"),
    ("lava", "Lava", "Muster", "linear-gradient(180deg,#3a0a06,#120302)", lava(), None, "", "", 0, "rgba(255,138,28,.5)"),
    ("marble", "Marmor", "Muster", "linear-gradient(180deg,#fafafa,#e6e6ea)", marble(), None, "", "", 0, "rgba(0,0,0,.1)"),
    ("carbon", "Carbon", "Muster", "#1a1a1e", carbon(), ("#fff", "#fff"), "", "", 0, "rgba(255,255,255,.15)"),
    ("neon", "Neon", "Muster", "#07070b", neon(), ("#c9fbff", "#ff3ad1"), "", "", 0, None),
    ("sunset", "Sunset", "Muster", "linear-gradient(180deg,#ff9a3d,#c23a6b 55%,#3a1238)", sunset(), None, "", "", 0, "rgba(255,255,255,.25)"),
    # Farben
    ("thunder", "Thunder", "Farben", "linear-gradient(180deg,#5b2fb0,#22124a)", bigbolt("#ffd228", 2.4, 1), None, "", "", 0, "rgba(255,255,255,.2)"),
    ("ember", "Ember", "Farben", "linear-gradient(180deg,#ffb23d,#c21f1f)", "", None, "", "", 0, "rgba(255,255,255,.2)"),
    ("ocean", "Ocean", "Farben", "linear-gradient(180deg,#5cc8ff,#0b2a78)", "", None, "", "", 0, "rgba(255,255,255,.2)"),
    ("mint", "Mint", "Farben", "linear-gradient(180deg,#b6ffd9,#118a6c)", "", None, "", "", 0, "rgba(255,255,255,.25)"),
]


# ---------------- animierte Capes (Funktion von t = 0..1) ----------------
def anim_qeeker(t):
    k = 0.5 + 0.5 * math.sin(t * 6.283)
    return ("radial-gradient(circle at 50% 38%,#26262c,#0b0b0d 70%)", "", ("#fff", "#ffd228"), (6 + 14 * k, f"rgba(255,210,40,{0.35+0.55*k:.2f})"), "qeeker", "#fff", None)


def anim_storm(t):
    flash = max(0.0, 1 - abs(t - 0.45) / 0.08) if 0.37 < t < 0.53 else 0
    random.seed(21)
    rain = "".join(f'<line x1="{x:.0f}" y1="{(y + t*320*2) % 340 - 20:.0f}" x2="{x-4:.0f}" y2="{(y + t*320*2) % 340 - 6:.0f}" stroke="#9fb4d6" stroke-width="1.2" opacity=".55"/>'
                   for x, y in [(random.uniform(0, 160), random.uniform(0, 320)) for _ in range(40)])
    clouds = '<g fill="#2b3245"><ellipse cx="30" cy="20" rx="50" ry="26"/><ellipse cx="100" cy="14" rx="60" ry="28"/><ellipse cx="150" cy="26" rx="40" ry="22"/></g>'
    deco = svg(clouds + rain) + (bigbolt("#ffe680", 1.5, min(1, flash * 1.4), -10) if flash else "")
    bg = f"linear-gradient(180deg,{'#5b6886' if flash > .5 else '#232a3c'},#0b0e17)"
    return (bg, deco, None, None, "", "", "rgba(255,230,128,.4)")


def anim_galaxy(t):
    return ("radial-gradient(circle at 30% 25%,#6b4bd8 0,#2a1b6b 45%,#0b0a1f 100%)", dots(60, 31, t=t, fall=1, twinkle=True), ("#fff", "#c9b8ff"), (8, "rgba(201,184,255,.6)"), "", "", "rgba(255,255,255,.2)")


def anim_snow(t):
    return ("linear-gradient(180deg,#a9dcff,#2f6fc9)", dots(45, 41, rmin=1.2, rmax=3.2, t=t, fall=1, sway=4) + dots(25, 42, rmin=0.6, rmax=1.4, t=t, fall=2, sway=2),
            ("#fff", "#fff"), None, "", "", "rgba(255,255,255,.5)")


def anim_rainbow(t):
    h = int(t * 360)
    return (f"linear-gradient(160deg,hsl({h},90%,58%),hsl({(h+60)%360},90%,55%),hsl({(h+120)%360},90%,52%))", "", ("#fff", "#fff"), (6, "rgba(0,0,0,.25)"), "", "", "rgba(255,255,255,.4)")


def anim_neon(t):
    return ("#07070b", neon(t), ("#c9fbff", "#ff3ad1"), (6, "rgba(46,242,255,.7)"), "", "", None)


def anim_lava(t):
    return ("linear-gradient(180deg,#3a0a06,#120302)", lava(t), None, None, "", "", "rgba(255,138,28,.5)")


def anim_aurora(t):
    return ("linear-gradient(180deg,#071a24,#020608)", aurora(t), None, None, "", "", "rgba(255,255,255,.18)")



# ---------------- Animationen für alle übrigen Capes ----------------
def sweep(t, strength=0.22):
    """Glanzstreifen, der schräg über das Cape läuft (mit kurzer Pause)."""
    k = min(1.0, t / 0.7)
    p = -30 + 160 * (k * k * (3 - 2 * k))
    return (f'<div style="position:absolute;inset:0;background:linear-gradient(115deg,transparent {p-14:.0f}%,'
            f'rgba(255,255,255,{strength}) {p:.0f}%,transparent {p+14:.0f}%)"></div>')


def falling_flakes(t):
    out = ""
    for cx, cy, r in [(40, 60, 14), (120, 40, 10), (110, 230, 16), (35, 250, 9), (80, 150, 8), (140, 140, 7)]:
        y = (cy + t * 320) % 360 - 20
        x = cx + math.sin(t * 6.283 + cx) * 6
        for a in range(0, 180, 60):
            out += (f'<line x1="{x-r:.1f}" y1="{y:.1f}" x2="{x+r:.1f}" y2="{y:.1f}" stroke="#fff" stroke-width="2" stroke-linecap="round" opacity=".85" '
                    f'transform="rotate({a + t*120:.0f} {x:.1f} {y:.1f})"/>')
    return svg(out)


def falling_petals(t):
    random.seed(4); out = ""
    for _ in range(26):
        x, y, a = random.randint(8, 152), random.randint(8, 312), random.randint(0, 180)
        y = (y + t * 320) % 330 - 5
        x += math.sin(t * 6.283 * 2 + a) * 5
        out += f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="6" ry="3.5" fill="#fff4f8" opacity=".85" transform="rotate({a + t*360:.0f} {x:.1f} {y:.1f})"/>'
    return svg(out)


def falling_drops(col, t):
    random.seed(12); out = ""
    for _ in range(9):
        x, y, r = random.randint(15, 145), random.randint(20, 300), random.uniform(4, 8)
        y = (y + t * 320) % 340 - 10
        out += f'<path d="M{x} {y-r*2.2:.1f} C{x+r:.1f} {y-r*.6:.1f} {x+r:.1f} {y+r:.1f} {x} {y+r:.1f} C{x-r:.1f} {y+r:.1f} {x-r:.1f} {y-r*.6:.1f} {x} {y-r*2.2:.1f}Z" fill="{col}" opacity=".35"/>'
    return svg(out)


def flash(t, at=0.5, col="255,240,180"):
    a = max(0.0, 1 - abs(t - at) / 0.06) * 0.45
    return f'<div style="position:absolute;inset:0;background:rgba({col},{a:.2f})"></div>' if a > 0.01 else ""


def pulse_glow(lg, t, col):
    if not lg: return None
    k = 0.5 + 0.5 * math.sin(t * 6.283)
    return (4 + 10 * k, col)


# Welche Animation jedes Cape bekommt (Deko-Funktion, Overlay-Funktion, Glanzfarbe für das Logo)
EFFECTS = {
    "qeeker-white":   dict(glow="rgba(0,0,0,.35)", sweep=0.35),
    "qeeker":         dict(glow="rgba(255,255,255,.55)"),
    "qeeker-thunder": dict(glow="rgba(255,210,40,.8)", deco=lambda t: bigbolt("#ffd228", 1.9, 0.12 + 0.2 * (0.5 + 0.5 * math.sin(t * 6.283))), flash=0.62),
    "qeeker-galaxy":  dict(glow="rgba(201,184,255,.7)", deco=lambda t: dots(45, 3, t=t, fall=1, twinkle=True), sweep=0.12),
    "qeeker-gold":    dict(glow="rgba(240,193,75,.8)", deco=lambda t: dots(30, 77, col="#ffe9a8", rmin=0.5, rmax=1.3, t=t, twinkle=True), sweep=0.3),
    "logo-black":     dict(glow="rgba(255,255,255,.5)"),
    "logo-white":     dict(glow="rgba(0,0,0,.3)", sweep=0.35),
    "logo-gold":      dict(glow="rgba(240,193,75,.8)", deco=lambda t: dots(24, 78, col="#ffe9a8", rmin=0.5, rmax=1.2, t=t, twinkle=True)),
    "logo-yellow":    dict(glow="rgba(255,255,255,.6)", sweep=0.35),
    "logo-purple":    dict(glow="rgba(226,198,255,.8)", deco=lambda t: dots(20, 79, t=t, twinkle=True)),
    "logo-ice":       dict(glow="rgba(255,255,255,.8)", deco=lambda t: dots(20, 80, rmin=0.8, rmax=1.8, t=t, fall=1, sway=3)),
    "logo-red":       dict(glow="rgba(255,255,255,.55)"),
    "purpleblud":     dict(glow="rgba(226,198,255,.8)", deco=lambda t: falling_drops("#e2c6ff", t)),
    "thundersmp":     dict(deco=lambda t: bigbolt("#ffd228", 1.9, 0.75 + 0.25 * math.sin(t * 6.283 * 2), -40), flash=0.45),
    "team-staff":     dict(glow="rgba(58,208,107,.8)"),
    "winter":         dict(deco=lambda t: falling_flakes(t) + dots(30, 9, rmin=1, rmax=3, t=t, fall=1, sway=3), sweep=0.15),
    "xmas":           dict(glow="rgba(255,255,255,.6)", deco=lambda t: dots(55, 2, rmin=1, rmax=3, t=t, fall=1, sway=3), sweep=0.12),
    "sakura":         dict(deco=falling_petals, sweep=0.15),
    "aurora":         dict(deco=aurora, sweep=0),
    "lava":           dict(deco=lava, sweep=0),
    "marble":         dict(sweep=0.45),
    "carbon":         dict(sweep=0.18),
    "neon":           dict(glow="rgba(46,242,255,.7)", deco=neon, sweep=0),
    "sunset":         dict(sweep=0.2),
    "thunder":        dict(deco=lambda t: bigbolt("#ffd228", 2.4, 0.8 + 0.2 * math.sin(t * 6.283 * 2)), flash=0.5),
    "ember":          dict(deco=lambda t: dots(30, 81, col="#ffd36b", rmin=0.6, rmax=1.6, t=t, fall=-1, sway=4), sweep=0.15),
    "ocean":          dict(deco=lambda t: dots(26, 82, col="#d6f3ff", rmin=0.8, rmax=2.2, t=t, fall=-1, sway=5), sweep=0.15),
    "mint":           dict(sweep=0.3),
}


ANIMATED = [
    ("anim-qeeker", "qeeker Pulse", anim_qeeker), ("anim-storm", "Gewitter", anim_storm), ("anim-galaxy", "Galaxy Drift", anim_galaxy),
    ("anim-snow", "Schneegestöber", anim_snow), ("anim-rainbow", "Regenbogen", anim_rainbow), ("anim-neon", "Neon Lauflicht", anim_neon),
    ("anim-lava", "Lavastrom", anim_lava), ("anim-aurora", "Polarlicht", anim_aurora),
]


# ---------------- Rendern ----------------
def page_html(w, h, bg, deco, lg, glow, text, tcol, tsize, frame, elytra=False, overlay=""):
    sc = w / 160  # Inhalte sind für 160 px Breite entworfen
    c = ""
    if lg and not elytra:
        if True:
            top = (40 if text else 86) * sc
            c += f'<div style="position:absolute;top:{top:.0f}px;left:0;right:0;display:flex;justify-content:center">{logo(*lg, int(84*sc), glow)}</div>'
    if text and not elytra:
        top = (150 if lg else 196) * sc
        c += (f'<div style="position:absolute;top:{top:.0f}px;left:0;right:0;text-align:center;font:800 {tsize*sc:.0f}px Inter;letter-spacing:.3px;color:{tcol}">{text}</div>'
              f'<div style="position:absolute;top:{top+(tsize+13)*sc:.0f}px;left:{50*sc:.0f}px;right:{50*sc:.0f}px;height:{max(1,3*sc):.0f}px;border-radius:2px;background:{tcol};opacity:.7"></div>')
    fr = f"<div style='position:absolute;inset:{5*sc:.0f}px;border:{max(1,2*sc):.0f}px solid {frame};border-radius:{6*sc:.0f}px'></div>" if frame and not elytra else ""
    deco = deco.replace('width="160" height="320"', f'width="{w}" height="{h}"')
    overlay = overlay.replace('width="160" height="320"', f'width="{w}" height="{h}"')
    return (f"<html><body style='margin:0'><div style='position:relative;width:{w}px;height:{h}px;overflow:hidden;background:{bg}'>{deco}{c}{fr}{overlay}</div></body></html>")


def shot(pg, w, h, html):
    pg.set_viewport_size({"width": w, "height": h})
    pg.set_content(html)
    pg.wait_for_timeout(30)
    return Image.open(io.BytesIO(pg.screenshot())).convert("RGBA")


def elytra_mask(S):
    """Echte Elytra-Form (Koordinaten der Rückseite: u=0 außen/Vorderkante, v=0 Gelenk, v=20 Spitze).
    Zusammengeklappt: außen geschlossen, unten in der Mitte die typische V-Öffnung.
    Ausgebreitet: am Gelenk breit, läuft zur Spitze an der Vorderkante schmal zu."""
    m = Image.new("L", (10 * S, 20 * S), 0)
    pts = [(0, 0), (10, 0), (10, 9.5)]
    for k in range(1, 13):                       # geschwungene Hinterkante
        t = k / 12
        u = 10 - 8.2 * (t ** 0.9)
        v = 9.5 + 10.5 * (1 - (1 - t) ** 1.6)
        pts.append((u, v))
    pts += [(1.1, 20), (0.35, 19.4), (0, 18.4)]
    ImageDraw.Draw(m).polygon([(x * S, y * S) for x, y in pts], fill=255)
    return m


def elytra_face(wing, S):
    """Muster des Capes + sanfter Glanz oben und Schatten unten, vollständig deckend."""
    face = wing.resize((10 * S, 20 * S)).convert("RGBA")
    shade = Image.new("RGBA", face.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    H = 20 * S
    for y in range(H):
        t = y / H
        a = int(70 * max(0, t - 0.55) / 0.45)        # unten etwas dunkler
        g = int(40 * max(0, 0.18 - t) / 0.18)         # oben heller Glanz
        if a: d.line([(0, y), (10 * S, y)], fill=(0, 0, 0, a))
        if g: d.line([(0, y), (10 * S, y)], fill=(255, 255, 255, g))
    face = Image.alpha_composite(face, shade)
    face.putalpha(255)
    out = Image.new("RGBA", face.size, (0, 0, 0, 0))
    out.paste(face, (0, 0), elytra_mask(S))
    return out


def compose(front, wing, S):
    """Setzt Vorderseite, Innenseite, Ränder und Elytra in eine 64x32-Textur (mal S)."""
    W, H = 10 * S, 16 * S
    tex = Image.new("RGBA", (64 * S, 32 * S), (0, 0, 0, 0))
    avg = front.resize((1, 1), Image.BOX).getpixel((0, 0))
    inner = Image.new("RGBA", (W, H), tuple(int(c * .6) for c in avg[:3]) + (255,))
    side = front.resize((S, H)); top = front.crop((0, 0, W, S))
    tex.paste(front, (S, S)); tex.paste(inner, (12 * S, S)); tex.paste(side, (0, S)); tex.paste(side, (11 * S, S))
    tex.paste(top, (S, 0)); tex.paste(top.transpose(Image.FLIP_TOP_BOTTOM), (11 * S, 0))
    face = elytra_face(wing, S)                       # in Koordinaten der Rückseite
    tex.paste(face, (36 * S, 2 * S), face)            # Rückseite (von hinten sichtbar)
    front = face.transpose(Image.FLIP_LEFT_RIGHT)     # Vorderseite ist gespiegelt
    tex.paste(front, (24 * S, 2 * S), front)
    # Ränder: nur dort deckend, wo der Flügel auch Fläche hat (sonst entstehen Linien in der V-Öffnung)
    col = face.crop((0, 0, S, 20 * S)).resize((2 * S, 20 * S))
    keep = Image.new("L", col.size, 0); ImageDraw.Draw(keep).rectangle([0, 0, 2 * S, int(9.5 * S)], fill=255)
    edge = Image.new("RGBA", col.size, (0, 0, 0, 0)); edge.paste(col, (0, 0), keep)
    tex.paste(edge, (22 * S, 2 * S), edge); tex.paste(edge, (34 * S, 2 * S), edge)
    topstrip = face.crop((0, 0, 10 * S, 2 * S)); topstrip.putalpha(255)
    tex.paste(topstrip, (24 * S, 0))
    return tex


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(OUT + f)
    manifest = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        S = 8
        for cid, name, cat, bg, deco, lg, text, tcol, tsize, frame in STATIC:
            fx = EFFECTS.get(cid, {})
            strip = Image.new("RGBA", (64 * S, 32 * S * FRAMES), (0, 0, 0, 0))
            for i in range(FRAMES):
                t = i / FRAMES
                d = fx["deco"](t) if "deco" in fx else deco
                glow = pulse_glow(lg, t, fx["glow"]) if fx.get("glow") else None
                ov = (sweep(t, fx.get("sweep", 0.22)) if fx.get("sweep", 0.22) else "") + (flash(t, fx["flash"]) if fx.get("flash") else "")
                front = shot(pg, 10 * S, 16 * S, page_html(10 * S, 16 * S, bg, d, lg, glow, text, tcol, tsize, frame, overlay=ov))
                wing = shot(pg, 10 * S, 20 * S, page_html(10 * S, 20 * S, bg, d, lg, glow, text, tcol, tsize, frame, elytra=True, overlay=ov))
                strip.paste(compose(front, wing, S), (0, i * 32 * S))
            strip.save(OUT + cid + ".png", optimize=False)
            manifest.append({"id": cid, "name": name, "category": cat, "animated": True, "frames": FRAMES, "frameMs": 100})
        S = 8
        for cid, name, fn in ANIMATED:
            strip = Image.new("RGBA", (64 * S, 32 * S * FRAMES), (0, 0, 0, 0))
            for i in range(FRAMES):
                bg, deco, lg, glow, text, tcol, frame = fn(i / FRAMES)
                front = shot(pg, 10 * S, 16 * S, page_html(10 * S, 16 * S, bg, deco, lg, glow, text, tcol, 33, frame))
                wing = shot(pg, 10 * S, 20 * S, page_html(10 * S, 20 * S, bg, deco, lg, glow, text, tcol, 33, frame, elytra=True))
                strip.paste(compose(front, wing, S), (0, i * 32 * S))
            strip.save(OUT + cid + ".png", optimize=False)
            manifest.append({"id": cid, "name": name, "category": "Animiert", "animated": True, "frames": FRAMES, "frameMs": 100})
        b.close()
    json.dump({"capes": manifest}, open(OUT + "capes.json", "w"), indent=1, ensure_ascii=False)
    big = max(os.path.getsize(OUT + f) for f in os.listdir(OUT) if f.endswith(".png"))
    print(f"{len(manifest)} Capes (alle animiert) -> {OUT}  größte Datei: {big // 1024} KB")




def shrink(folder):
    """Capes auf 128 Farben verkleinern (ca. 4x kleiner, sieht gleich aus) – lädt im Launcher viel schneller."""
    try:
        import imagequant
    except ImportError:
        print("Hinweis: pip install imagequant für kleinere Capes"); return
    for f in os.listdir(folder):
        if f.endswith(".png"):
            im = Image.open(os.path.join(folder, f)).convert("RGBA")
            imagequant.quantize_pil_image(im, dithering_level=0.6, max_colors=128, min_quality=0, max_quality=90).save(os.path.join(folder, f), optimize=True)


if __name__ == "__main__":
    main()
    shrink(OUT)
