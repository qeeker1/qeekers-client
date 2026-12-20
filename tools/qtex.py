"""Qeekers Textur-Modelle: Würfel und Flächen mit gemalten Pixel-Texturen (wie Blockbench-Modelle bei NoRisk).

Ein Cosmetic besteht aus Gruppen (Drehpunkt, Animation, Knochen) mit Würfeln:
  {"from": [x,y,z], "size": [w,h,d], "rot": [rx,ry,rz]?, "alpha": true?, "faces": {"f": [u,v,w,h], ...}}
Seiten: f vorne (z+), b hinten (z-), l links (x+, linke Seite des Spielers), r rechts (x-), t oben (y+), d unten (y-).
Textur-Ausrichtung je Seite (von außen betrachtet): u nach rechts, v nach unten; oben: u -> +x, v -> +z; unten: u -> +x, v -> -z.
Ein negatives w/h in einer UV spiegelt die Seite.

Texturen: <id>.png (Farbe) und <id>_e.png (leuchtende Pixel, optional).
"""
import colorsys, math, random
import numpy as np
from PIL import Image, ImageDraw

R3 = lambda v: round(float(v), 3)


# =====================================================================
# Farben
# =====================================================================
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, v))) for v in c[:3])


def shades(base, n=7, dark=0.55, light=0.42, hue=0.035, sat=0.12):
    """Farbtreppe von dunkel nach hell (Index n//2 ≈ Grundfarbe). Dunkle Töne kühler/satter, helle wärmer."""
    r, g, b = [v / 255 for v in rgb(base)]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    out = []
    mid = n // 2
    for i in range(n):
        t = (i - mid) / max(1, mid)            # -1 .. 1
        if t < 0:
            L = l * (1 + t * dark)
            H = h - t * hue * -1 if h > 0.5 else h + t * hue
            S = min(1, s * (1 - t * sat))
        else:
            L = l + (1 - l) * t * light
            H = h + t * hue * (1 if h < 0.5 else -1) * 0.6
            S = s * (1 - t * sat * 1.5)
        rr, gg, bb = colorsys.hls_to_rgb(H % 1, max(0, min(1, L)), max(0, min(1, S)))
        out.append((int(rr * 255), int(gg * 255), int(bb * 255), 255))
    return out


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(4))


# =====================================================================
# Leinwand (RGBA + Leuchtmaske)
# =====================================================================
class Tex:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.c = np.zeros((h, w, 4), np.uint8)
        self.e = np.zeros((h, w), bool)

    # --- Masken ---
    def mask(self):
        return np.zeros((self.h, self.w), bool)

    def poly(self, pts, scale=1.0, ox=0, oy=0):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([(x * scale + ox, y * scale + oy) for x, y in pts], fill=255)
        return np.array(im) > 127

    def ellipse(self, cx, cy, rx, ry):
        yy, xx = np.mgrid[0:self.h, 0:self.w]
        return ((xx + .5 - cx) / rx) ** 2 + ((yy + .5 - cy) / ry) ** 2 <= 1

    def rect(self, x, y, w, h):
        m = self.mask()
        m[max(0, int(y)):max(0, int(y + h)), max(0, int(x)):max(0, int(x + w))] = True
        return m

    def line(self, pts, width=1):
        im = Image.new("L", (self.w, self.h), 0)
        ImageDraw.Draw(im).line([tuple(p) for p in pts], fill=255, width=width)
        return np.array(im) > 127

    # --- Malen ---
    def put(self, mask, col, glow=False, only=None):
        m = mask if only is None else (mask & only)
        self.c[m] = col
        if glow: self.e[m] = True
        else: self.e[m] = False

    def bevel(self, mask, sh, base=None, light=(-1, -1), outline=True, grad=0.0, noise=0.0, seed=1, glow=False, rim=True, inner_shadow=True):
        """Malt eine Fläche mit Pixel-Schattierung: helle Kante zum Licht, dunkle Kante weg vom Licht, dunkle Umrandung."""
        n = len(sh)
        base = n // 2 if base is None else base
        idx = np.full(mask.shape, base, np.int32)
        if grad:
            ys = np.where(mask.any(1))[0]
            if len(ys):
                y0, y1 = ys[0], ys[-1] + 1
                yy = np.arange(self.h)[:, None] * np.ones((1, self.w))
                t = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)
                idx = idx + np.round((0.5 - t) * grad).astype(np.int32)
        if noise:
            r = np.random.RandomState(seed).rand(*mask.shape)
            idx = idx + (r < noise / 2).astype(np.int32) - (r > 1 - noise / 2).astype(np.int32)
        dx, dy = light
        if rim:
            lit = mask & ~nb(mask, dx, dy)
            idx[lit] += 1
            lit2 = mask & ~nb(mask, 2 * dx, 2 * dy) & ~lit
            idx[lit2 & (np.random.RandomState(seed + 7).rand(*mask.shape) < 0.0)] += 1
        if inner_shadow:
            dk = mask & ~nb(mask, -dx, -dy)
            idx[dk] -= 1
        if outline:
            border = mask & ~erode(mask)
            idx[border] = np.minimum(idx[border], 1) if outline == "soft" else 0
        idx = np.clip(idx, 0, n - 1)
        pal = np.array(sh, np.uint8)
        self.c[mask] = pal[idx[mask]]
        self.e[mask] = glow

    def glow(self, mask, col):
        self.c[mask] = col
        self.e[mask] = True

    def dots(self, mask, col, density, seed=3, glow=False):
        r = np.random.RandomState(seed).rand(self.h, self.w)
        m = mask & (r < density)
        self.c[m] = col
        if glow: self.e[m] = True

    def outline_outside(self, col, glow=False):
        """Fügt außen um alle deckenden Pixel eine 1-px-Umrandung hinzu."""
        m = self.c[..., 3] > 0
        o = dilate(m) & ~m
        self.c[o] = col
        if glow: self.e[o] = True

    def flipx(self):
        self.c = self.c[:, ::-1].copy(); self.e = self.e[:, ::-1].copy()
        return self

    def alpha(self):
        return self.c[..., 3] > 0


def nb(m, dx, dy):
    """Maske des Nachbarn in Richtung (dx, dy): out[y,x] = m[y+dy, x+dx] (außen = False)."""
    h, w = m.shape
    out = np.zeros_like(m)
    ys0, ys1 = max(0, -dy), min(h, h - dy)
    xs0, xs1 = max(0, -dx), min(w, w - dx)
    if ys1 > ys0 and xs1 > xs0:
        out[ys0:ys1, xs0:xs1] = m[ys0 + dy:ys1 + dy, xs0 + dx:xs1 + dx]
    return out


def erode(m):
    return m & nb(m, 1, 0) & nb(m, -1, 0) & nb(m, 0, 1) & nb(m, 0, -1)


def dilate(m, diag=True):
    o = m | nb(m, 1, 0) | nb(m, -1, 0) | nb(m, 0, 1) | nb(m, 0, -1)
    if diag: o |= nb(m, 1, 1) | nb(m, -1, 1) | nb(m, 1, -1) | nb(m, -1, -1)
    return o


def dist_inside(m, maxd=20):
    """Abstand jedes Pixels zum Rand (in Pixeln)."""
    d = np.zeros(m.shape, np.int32)
    cur = m.copy()
    for k in range(1, maxd + 1):
        d[cur] = k
        cur = erode(cur)
        if not cur.any(): break
    return d


# =====================================================================
# Seiten-Maler: f(w, h, side) -> Tex
# =====================================================================
def face_flat(sh, noise=0.18, border=True, seed=0, glow=False, base=None, grad=1):
    def paint(w, h, side):
        t = Tex(w, h)
        m = np.ones((h, w), bool)
        b = base if base is not None else len(sh) // 2
        bb = b + (1 if side == "t" else -1 if side == "d" else -1 if side in ("l", "r") and False else 0)
        t.bevel(m, sh, base=bb, outline=False, noise=noise, seed=seed + hash(side) % 97, glow=glow,
                rim=border, inner_shadow=border, grad=grad if side not in ("t", "d") else 0)
        return t
    return paint


def face_tex(tex):
    """Gleiche fertige Textur auf jeder Seite (wird auf Seitengröße skaliert)."""
    def paint(w, h, side):
        t = Tex(w, h)
        t.c = np.array(Image.fromarray(tex.c).resize((w, h), Image.NEAREST))
        t.e = np.array(Image.fromarray(tex.e.astype(np.uint8) * 255).resize((w, h), Image.NEAREST)) > 127
        return t
    return paint


# =====================================================================
# Atlas + Modell
# =====================================================================
class Model:
    """Sammelt Gruppen/Würfel und packt alle Seiten in eine Textur."""

    def __init__(self, density=2, width=128):
        self.density = density      # Texel je Modell-Pixel
        self.groups = []
        self.rects = []             # (w, h, Tex, cube, side, flip)
        self.W = width

    def group(self, pivot=(0, 0, 0), **kw):
        g = {"pivot": [R3(v) for v in pivot], "cubes": []}
        g.update({k: v for k, v in kw.items() if v is not None})
        self.groups.append(g)
        return len(self.groups) - 1

    def _add_face(self, cube, side, tex):
        self.rects.append([tex.w, tex.h, tex, cube, side])

    def cube(self, gi, frm, size, paint, rot=None, sides="fblrtd", alpha=False, density=None, inflate=0):
        """paint: f(w,h,side)->Tex oder dict side->f."""
        dn = density or self.density
        frm = [frm[i] - inflate for i in range(3)]
        size = [size[i] + 2 * inflate for i in range(3)]
        c = {"from": [R3(v) for v in frm], "size": [R3(v) for v in size], "faces": {}}
        if rot: c["rot"] = [R3(v) for v in rot]
        if alpha: c["alpha"] = True
        w, h, d = size
        dims = {"f": (w, h), "b": (w, h), "l": (d, h), "r": (d, h), "t": (w, d), "d": (w, d)}
        for s in sides:
            fw, fh = dims[s]
            if fw <= 0 or fh <= 0: continue
            pw, ph = max(1, int(round(fw * dn))), max(1, int(round(fh * dn)))
            fn = paint[s] if isinstance(paint, dict) else paint
            if fn is None: continue
            self._add_face(c, s, fn(pw, ph, s))
        self.groups[gi]["cubes"].append(c)
        return c

    def plane(self, gi, frm, w, h, tex, axis="z", rot=None, alpha=True, back=True, mirror_back=True):
        """Doppelseitige Fläche mit fertiger Textur. axis z: Fläche in x/y (vorne sichtbar), x: in z/y."""
        if axis == "z":
            c = {"from": [R3(frm[0]), R3(frm[1]), R3(frm[2])], "size": [R3(w), R3(h), 0], "faces": {}}
            sides = ("f", "b")
        else:
            c = {"from": [R3(frm[0]), R3(frm[1]), R3(frm[2])], "size": [0, R3(h), R3(w)], "faces": {}}
            sides = ("l", "r")
        if rot: c["rot"] = [R3(v) for v in rot]
        if alpha: c["alpha"] = True
        self._add_face(c, sides[0], tex)
        if back: self.rects.append([tex.w, tex.h, tex, c, sides[1], "share"])
        self.groups[gi]["cubes"].append(c)
        return c

    def sprite(self, gi, tex, origin, px, thick=0.5, alpha=True, edges=True):
        """Wie ein Minecraft-Item: Bild als Platte mit Dicke und Kanten je Pixel, in der x/y-Ebene.
        origin = linke obere Ecke (x, y) und z-Mitte; px = Modell-Pixel je Texel.
        Seitlich stehende Sprites: in eine Gruppe mit rot=[0, 90, 0] legen."""
        h, w = tex.h, tex.w
        ox, oy, oz = origin
        W, H = w * px, h * px
        z0 = oz - thick / 2
        c = {"from": [R3(ox), R3(oy - H), R3(z0)], "size": [R3(W), R3(H), R3(thick)], "faces": {}}
        if alpha: c["alpha"] = True
        idx = len(self.rects)
        self.rects.append([w, h, tex, c, "f"])
        self.rects.append([w, h, tex, c, "b", "share", idx, True])
        self.groups[gi]["cubes"].append(c)
        if not edges or thick <= 0:
            return c
        a = tex.alpha()
        for y in range(h):          # obere/untere Kanten
            for side, dy in (("t", -1), ("d", 1)):
                x = 0
                while x < w:
                    def is_edge(xx):
                        return a[y, xx] and (y + dy < 0 or y + dy >= h or not a[y + dy, xx])
                    if not is_edge(x): x += 1; continue
                    x1 = x
                    while x1 < w and is_edge(x1): x1 += 1
                    yy = oy - (y if side == "t" else y + 1) * px
                    e = {"from": [R3(ox + x * px), R3(yy), R3(z0)], "size": [R3((x1 - x) * px), 0, R3(thick)], "faces": {}}
                    if alpha: e["alpha"] = True
                    self.rects.append([0, 0, None, e, side, "edge", idx, (x, y, x1 - x, 1)])
                    self.groups[gi]["cubes"].append(e)
                    x = x1
        for x in range(w):          # linke/rechte Kanten
            for side, dx in (("r", -1), ("l", 1)):
                y = 0
                while y < h:
                    def is_edge(yy):
                        return a[yy, x] and (x + dx < 0 or x + dx >= w or not a[yy, x + dx])
                    if not is_edge(y): y += 1; continue
                    y1 = y
                    while y1 < h and is_edge(y1): y1 += 1
                    xx = ox + (x if side == "r" else x + 1) * px
                    e = {"from": [R3(xx), R3(oy - y1 * px), R3(z0)], "size": [0, R3((y1 - y) * px), R3(thick)], "faces": {}}
                    if alpha: e["alpha"] = True
                    self.rects.append([0, 0, None, e, side, "edge", idx, (x, y, 1, y1 - y)])
                    self.groups[gi]["cubes"].append(e)
                    y = y1
        return c

    # --- Packen ---
    def build(self, pad=0):
        own = [r for r in self.rects if len(r) < 6 or r[5] is None]
        # nach Höhe sortiert in Regale packen
        order = sorted(range(len(own)), key=lambda i: -own[i][1])
        W = self.W
        while True:
            x = y = shelf = 0
            pos = {}
            ok = True
            for i in order:
                w, h = own[i][0], own[i][1]
                if w > W: ok = False; break
                if x + w > W: x = 0; y += shelf + pad; shelf = 0
                pos[i] = (x, y); x += w + pad; shelf = max(shelf, h)
            if ok: break
            W *= 2
        H = 1
        while H < y + shelf: H *= 2
        H = max(H, 16)
        img = np.zeros((H, W, 4), np.uint8); emi = np.zeros((H, W), bool)
        where = {}
        for i, r in enumerate(own):
            x0, y0 = pos[i]; w, h, t = r[0], r[1], r[2]
            img[y0:y0 + h, x0:x0 + w] = t.c; emi[y0:y0 + h, x0:x0 + w] = t.e
            where[id(r)] = (x0, y0, w, h)
        for k, r in enumerate(self.rects):
            cube, side = r[3], r[4]
            kind = r[5] if len(r) > 5 else None
            if kind is None:
                u = where[id(r)]
            elif kind == "share":
                if len(r) > 6 and r[6] is not None:
                    base = where[id(self.rects[r[6]])]
                else:
                    base = cube["faces"][{"b": "f", "r": "l", "f": "b", "l": "r"}[side]]
                    base = (base[0], base[1], abs(base[2]), abs(base[3]))
                mirror = r[7] if len(r) > 7 else True
                u = (base[0] + base[2], base[1], -base[2], base[3]) if mirror else base
            else:  # edge
                bx, by, bw, bh = where[id(self.rects[r[6]])]
                ex, ey, ew, eh = r[7]
                u = (bx + ex, by + ey, ew, eh)
            cube["faces"][side] = [int(v) for v in u]
        return img, emi


def save_tex(img, emi, path_base):
    Image.fromarray(img, "RGBA").save(path_base + ".png")
    has = bool(emi.any())
    if has:
        e = np.zeros_like(img)
        e[emi] = img[emi]
        e[..., 3] = np.where(emi, 255, 0)
        Image.fromarray(e, "RGBA").save(path_base + "_e.png")
    return has
