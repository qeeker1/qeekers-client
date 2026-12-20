"""Pixel-Cosmetics: Pixel-Bilder (Sprites) werden zu kleinen 3D-Würfeln (Voxeln) mit heller Umrandung.

Sprites werden hier prozedural gezeichnet (Formen, Linien, Muster), dadurch lassen sich
Farbvarianten einfach über eine andere Palette erzeugen.

Gitter: Liste von Zeilen, jede Zeile eine Liste von Palette-Schlüsseln (None = leer).
"""
import math

R3 = lambda v: round(v, 3)


# ---------------- Zeichnen ----------------
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = [[None] * w for _ in range(h)]

    def set(self, x, y, k):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.px[y][x] = k

    def get(self, x, y):
        return self.px[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def fill(self, test, k, only=None):
        """Malt jedes Pixel, für das test(x, y) wahr ist (Pixelmitte)."""
        for y in range(self.h):
            for x in range(self.w):
                if (only is None or self.px[y][x] in only) and test(x + 0.5, y + 0.5):
                    self.px[y][x] = k

    def poly(self, pts, k, only=None):
        self.fill(lambda x, y: inside(pts, x, y), k, only)

    def ellipse(self, cx, cy, rx, ry, k, only=None):
        self.fill(lambda x, y: ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1, k, only)

    def line(self, x0, y0, x1, y1, k, width=1, only=None):
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for i in range(n + 1):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for dx in range(-(width // 2), width - width // 2):
                for dy in range(-(width // 2), width - width // 2):
                    xx, yy = int(x + dx), int(y + dy)
                    if 0 <= xx < self.w and 0 <= yy < self.h and (only is None or self.px[yy][xx] in only):
                        self.px[yy][xx] = k

    def recolor(self, test, k, frm):
        """Färbt vorhandene Pixel (nur Schlüssel in frm) um, wenn test(x, y)."""
        for y in range(self.h):
            for x in range(self.w):
                if self.px[y][x] in frm and test(x, y):
                    self.px[y][x] = k

    def flip_x(self):
        self.px = [row[::-1] for row in self.px]
        return self

    def grid(self):
        return self.px


def inside(pts, x, y):
    c = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-9) + x1:
            c = not c
    return c


def from_rows(rows, keys=None):
    """ASCII-Zeilen -> Gitter ('.' oder ' ' = leer)."""
    w = max(len(r) for r in rows)
    cv = Canvas(w, len(rows))
    for y, r in enumerate(rows):
        for x, ch in enumerate(r):
            if ch not in ". ":
                cv.px[y][x] = keys.get(ch, ch) if keys else ch
    return cv


def outline(cv, key="o", diag=True):
    """Fügt eine Umrandung um alle gefüllten Pixel hinzu (Canvas wird um 1 Pixel vergrößert)."""
    out = Canvas(cv.w + 2, cv.h + 2)
    for y in range(cv.h):
        for x in range(cv.w):
            out.px[y + 1][x + 1] = cv.px[y][x]
    nb = [(1, 0), (-1, 0), (0, 1), (0, -1)] + ([(1, 1), (1, -1), (-1, 1), (-1, -1)] if diag else [])
    add = []
    for y in range(out.h):
        for x in range(out.w):
            if out.px[y][x] is None and any(out.get(x + dx, y + dy) not in (None, key) for dx, dy in nb):
                add.append((x, y))
    for x, y in add:
        out.px[y][x] = key
    return out


# ---------------- Gitter -> Teile ----------------
def to_parts(grid, palette, cell, plane="xy", origin=(0, 0, 0), depth=None, anchor="topleft", center=False):
    """Wandelt ein Gitter in Quader. plane xy: Bild liegt in x/y (Tiefe z), yz: Bild in z/y (Tiefe x).
    palette: Schlüssel -> Farbe oder {color, glow, opacity, depth, dz}.
    origin = Position der linken oberen Ecke (bzw. Mitte bei center=True)."""
    h, w = len(grid), max(len(r) for r in grid)
    depth = depth if depth is not None else cell
    ox, oy, oz = origin
    if center:
        ox, oy = ox - w * cell / 2, oy + h * cell / 2
    parts = []
    for gy, row in enumerate(grid):
        x = 0
        while x < len(row):
            k = row[x]
            if k is None or k not in palette:
                x += 1; continue
            run = 1
            while x + run < len(row) and row[x + run] == k:
                run += 1
            spec = palette[k]
            if isinstance(spec, str):
                spec = {"color": spec}
            d = spec.get("depth", depth)
            dz = spec.get("dz", 0)
            u0, v0 = ox + x * cell, oy - (gy + 1) * cell
            p = {"color": spec["color"]}
            if plane == "xy":
                p["from"] = [R3(u0), R3(v0), R3(oz - d / 2 + dz)]
                p["size"] = [R3(run * cell), R3(cell), R3(d)]
            else:  # yz: Bild-x läuft entlang z (nach vorne)
                p["from"] = [R3(oz - d / 2 + dz), R3(v0), R3(u0)]
                p["size"] = [R3(d), R3(cell), R3(run * cell)]
            if spec.get("glow"): p["glow"] = True
            if spec.get("opacity") is not None and spec["opacity"] < 1: p["opacity"] = spec["opacity"]
            parts.append(p)
            x += run
    return parts


def shift(parts, dx=0, dy=0, dz=0):
    out = []
    for p in parts:
        q = dict(p); f = p["from"]
        q["from"] = [R3(f[0] + dx), R3(f[1] + dy), R3(f[2] + dz)]
        out.append(q)
    return out


# ---------------- Prozedurale Sprites ----------------
def bat_wing(w=24, h=21):
    """Drachenflügel: Wurzel rechts (Rücken), Spitze links oben, gewellte Haut zwischen den Fingern."""
    cv = Canvas(w, h)
    root, elbow, tip = (w - 1, 5), (w * 0.52, 1.2), (1, 2.5)
    fingers = [(1.5, 10), (5, 16.5), (11, 20), (w - 4, 17)]
    pts = [root, (w - 3, 2.5), elbow, tip, fingers[0], (5.5, 10.5), fingers[1], (10, 15), fingers[2], (14.5, 15.5), fingers[3], (w - 1, 12)]
    cv.poly(pts, "m")
    cv.recolor(lambda x, y: (x - elbow[0]) ** 2 + (y - elbow[1]) ** 2 > 150, "m2", {"m"})  # Rand heller
    cv.line(root[0], root[1], elbow[0], elbow[1], "b", 2)
    cv.line(elbow[0], elbow[1], tip[0], tip[1], "b", 2)
    for fx, fy in fingers:
        cv.line(elbow[0] - 1, elbow[1] + 1, fx, fy, "b", 1)
    cv.set(elbow[0], elbow[1] - 1, "c"); cv.set(elbow[0] + 1, elbow[1] - 2, "c")  # Kralle
    cv.set(tip[0], tip[1] - 1, "c")
    return cv


def fairy_wing(w=18, h=22):
    cv = Canvas(w, h)
    cv.ellipse(9, 7.5, 8.5, 7.2, "m")       # oberer Flügel
    cv.ellipse(11, 16.5, 6.2, 5.2, "m")     # unterer Flügel
    cv.recolor(lambda x, y: x > 13 and 5 < y < 20, "m", {"m"})
    # Adern
    for tx, ty in [(2, 3), (1, 8), (4, 13), (7, 20), (12, 21)]:
        cv.line(w - 2, 11, tx, ty, "v", 1, only={"m"})
    # Punkte
    for x, y in [(4, 5), (6, 9), (8, 3), (9, 17), (12, 19), (3, 10)]:
        cv.set(x, y, "d")
    cv.recolor(lambda x, y: (x - 9) ** 2 / 50 + (y - 7) ** 2 / 30 < 0.35, "m2", {"m"})
    return cv


def butterfly_wing(w=18, h=20):
    cv = Canvas(w, h)
    cv.poly([(w - 1, 9), (w - 3, 2), (11, 0), (4, 0), (0, 3), (1, 8), (6, 10)], "m")
    cv.poly([(w - 1, 10), (5, 10), (2, 14), (4, 19), (9, 19), (14, 16)], "m2")
    cv.line(w - 1, 9, 2, 2, "v", 1, only={"m"})
    cv.line(w - 1, 9, 6, 9, "v", 1, only={"m", "m2"})
    cv.line(w - 1, 10, 5, 17, "v", 1, only={"m2"})
    # dunkler Rand mit weißen Punkten
    cv.recolor(lambda x, y: x <= 2 or y <= 1 or (y >= 17), "e", {"m", "m2"})
    for x, y in [(1, 4), (3, 1), (7, 1), (2, 6), (3, 15), (6, 18)]:
        cv.set(x, y, "d")
    return cv


def feather_wing(w=22, h=20, n=7):
    """Federflügel: runde Deckfedern oben, lange Schwungfedern fächern nach unten aus."""
    cv = Canvas(w, h)
    for i in range(n):
        t = i / (n - 1)
        bx = w - 3 - t * (w - 7)                     # Ansatz entlang der Unterkante der Deckfedern
        by = 6 + t * 1.5
        ang = math.radians(100 + t * 55)             # Richtung: nach unten, außen weiter nach links
        ln = 9 + math.sin(t * math.pi) * 4 + t * 2
        tx, ty = bx + math.cos(ang) * ln, by + math.sin(ang) * ln
        nx, ny = -math.sin(ang) * 1.6, math.cos(ang) * 1.6
        k = "f" if i % 2 == 0 else "f2"
        cv.poly([(bx + nx, by + ny), (bx - nx, by - ny), (tx - nx * 0.6, ty - ny * 0.6), (tx, ty + 0.8), (tx + nx * 0.6, ty + ny * 0.6)], k)
        cv.recolor(lambda x, y, tx=tx, ty=ty: (x - tx) ** 2 + (y - ty) ** 2 < 7, "t", {k})
    cv.poly([(w - 1, 3), (w - 4, 0.5), (11, 0), (3, 2.5), (1, 6), (5, 8.5), (w - 1, 9)], "m")
    for i in range(4):
        cv.recolor(lambda x, y, i=i: abs(y - (6.5 - i * 0.2) - (x - 4) * 0.02) < 0.6 and x > 3 + i, "m2", {"m"})
    return cv


def petal_wing(w=18, h=20):
    cv = Canvas(w, h)
    cv.poly([(w - 1, 9), (12, 1), (5, 0), (1, 3), (4, 6), (0, 9), (6, 11)], "m")
    cv.poly([(w - 1, 10), (8, 12), (3, 16), (7, 19), (13, 17)], "m2")
    cv.line(w - 1, 9, 3, 2, "v", 1, only={"m"}); cv.line(w - 1, 9, 2, 9, "v", 1, only={"m"})
    cv.line(w - 1, 10, 6, 17, "v", 1, only={"m2"})
    return cv


def octagon(n=15):
    cv = Canvas(n, n)
    a = n * 0.3
    cv.poly([(a, 0), (n - a, 0), (n, a), (n, n - a), (n - a, n), (a, n), (0, n - a), (0, a)], "r")
    cv.poly([(a + 1, 1.3), (n - a - 1, 1.3), (n - 1.3, a + 1), (n - 1.3, n - a - 1), (n - a - 1, n - 1.3), (a + 1, n - 1.3), (1.3, n - a - 1), (1.3, a + 1)], "m")
    return cv


def snowflake(cv, cx, cy, r, k):
    for i in range(6):
        a = math.pi / 3 * i + math.pi / 2
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r
        cv.line(cx, cy, x, y, k, 1)
        for s in (0.55,):
            bx, by = cx + math.cos(a) * r * s, cy + math.sin(a) * r * s
            for da in (-0.9, 0.9):
                cv.line(bx, by, bx + math.cos(a + da) * r * 0.32, by + math.sin(a + da) * r * 0.32, k, 1)


def round_shield(n=15, swirl=True):
    cv = Canvas(n, n)
    c = (n - 1) / 2
    cv.ellipse(c + 0.5, c + 0.5, n / 2, n / 2, "r")
    cv.ellipse(c + 0.5, c + 0.5, n / 2 - 1.1, n / 2 - 1.1, "m")
    if swirl:
        cv.recolor(lambda x, y: (math.atan2(y - c, x - c) * 3 / math.pi + math.hypot(x - c, y - c) * 0.42) % 2 < 1, "s", {"m"})
    return cv


def kite_shield(w=13, h=16):
    cv = Canvas(w, h)
    cv.poly([(0, 0), (w, 0), (w, h * 0.45), (w / 2, h), (0, h * 0.45)], "r")
    cv.poly([(1.2, 1.2), (w - 1.2, 1.2), (w - 1.2, h * 0.43), (w / 2, h - 1.8), (1.2, h * 0.43)], "m")
    return cv


def crystal_shield(w=13, h=16):
    cv = Canvas(w, h)
    cv.poly([(w / 2, 0), (w, h * 0.35), (w * 0.8, h), (w * 0.2, h), (0, h * 0.35)], "m")
    cv.line(w / 2, 0, w / 2, h, "m2", 1, only={"m"}); cv.line(0, h * 0.35, w, h * 0.35, "m2", 1, only={"m"})
    cv.recolor(lambda x, y: x < w / 2 and y < h * 0.35, "hl", {"m"})
    return cv


def gingerbread(w=14, h=16):
    rows = [
        "....mmmmmm....",
        "...mmmmmmmm...",
        "...mwmmmmwm...",
        "...mmmmmmmm...",
        "....mpmmpm....",
        ".....mmmm.....",
        ".mmmmmmmmmmmm.",
        "mmwmmmbmmmmwmm",
        "mmwmmmmmmmmwmm",
        ".mm.mmbmmm.mm.",
        "....mmmmmm....",
        "....mmbmmm....",
        "...mmm..mmm...",
        "...mmm..mmm...",
        "..mwmm..mmwm..",
        "..mmm....mmm..",
    ]
    return from_rows(rows)


def sword(len_=18, blade_w=2):
    """Klinge senkrecht: Griff unten (Bildzeile unten), Spitze oben."""
    w = 7
    cv = Canvas(w, len_)
    c = w // 2
    cv.poly([(c - blade_w / 2, len_ - 7), (c + blade_w / 2 + 1, len_ - 7), (c + blade_w / 2 + 1, 2), (c + 0.5, 0), (c - blade_w / 2, 2)], "b")
    cv.line(c + 1, 2, c + 1, len_ - 7, "hl", 1, only={"b"})
    cv.line(0, len_ - 6, w - 1, len_ - 6, "g", 1)
    cv.line(c, len_ - 5, c, len_ - 2, "h", 2)
    cv.set(c, len_ - 1, "g"); cv.set(c + 1, len_ - 1, "g")
    return cv


def candy_cane(h=18):
    cv = Canvas(8, h)
    for y in range(4, h):
        cv.set(1, y, "a"); cv.set(2, y, "a")
    for i in range(14):
        a = math.pi * i / 13
        x, y = 4.5 - math.cos(a) * 3, 4 - math.sin(a) * 3.3
        cv.set(x, y, "a"); cv.set(x, y + 1, "a")
    cv.recolor(lambda x, y: (x + y) % 4 < 2, "b", {"a"})
    return cv


# ---------------- 3D-Bausteine (Koordinaten wie make_cosmetics.py) ----------------
def box(f, s, c, **kw):
    p = {"from": [R3(v) for v in f], "size": [R3(v) for v in s], "color": c}
    p.update({k: v for k, v in kw.items() if v is not None})
    return p


def shell(x0, y0, z0, x1, y1, z1, color, inflate=0.0, **kw):
    """Quader zwischen zwei Ecken (y0 > y1 erlaubt), etwas aufgebläht – für Kleidung über Körperteilen."""
    lo = [min(x0, x1) - inflate, min(y0, y1) - inflate, min(z0, z1) - inflate]
    hi = [max(x0, x1) + inflate, max(y0, y1) + inflate, max(z0, z1) + inflate]
    return box(lo, [hi[i] - lo[i] for i in range(3)], color, **kw)


def wrap(grid_fn, cols, rows, cell, half_w, half_d, y_top, out, palette, thick=0.4):
    """Legt ein Muster rund um einen Quader (z. B. Kopf): grid_fn(side, x, y) -> Schlüssel oder None.
    Seiten: front (z+), back (z-), left (x+), right (x-). cols = Pixel je Seite."""
    parts = []
    for side in ("front", "back", "left", "right"):
        n = cols if side in ("front", "back") else int(round(cols * half_d / half_w))
        span = 2 * (half_w if side in ("front", "back") else half_d)
        c = span / n
        for y in range(rows):
            x = 0
            while x < n:
                k = grid_fn(side, x, y)
                if k is None or k not in palette:
                    x += 1; continue
                run = 1
                while x + run < n and grid_fn(side, x + run, y) == k: run += 1
                spec = palette[k] if isinstance(palette[k], dict) else {"color": palette[k]}
                t = spec.get("depth", thick)
                yy = y_top - (y + 1) * cell
                u = -span / 2 + x * c
                if side == "front":   f, s = [u, yy, half_d + out], [run * c, cell, t]
                elif side == "back":  f, s = [-u - run * c, yy, -half_d - out - t], [run * c, cell, t]
                elif side == "left":  f, s = [half_w + out, yy, -u - run * c], [t, cell, run * c]
                else:                 f, s = [-half_w - out - t, yy, u], [t, cell, run * c]
                extra = {k2: v for k2, v in spec.items() if k2 in ("glow", "opacity")}
                parts.append(box(f, s, spec["color"], **extra))
                x += run
    return parts


def rng(seed):
    s = seed & 0xffffffff
    def r():
        nonlocal s
        s = (s * 1664525 + 1013904223) & 0xffffffff
        return s / 4294967296
    return r
