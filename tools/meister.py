"""Meisterstücke: ersetzt die flachen, einfachen Cosmetics durch richtig modellierte.
Gleiche IDs und gleiche Aufrufe wie vorher – patch() tauscht nur die Bau-Funktionen in items/hats/wear/neu/highlights/banger aus.
Licht kommt immer von oben vorne: vol() schattiert jeden Würfel nach seiner Lage im ganzen Modell, dadurch wirken gestapelte Würfel rund."""
import math
import numpy as np
import items as IT, wear as WR, hats as HA, highlights as HL
from qtex import Tex, Model, shades, mix, erode, nb, dilate, dist_inside
from items import osc, noise, logo_tex

S = lambda c, **k: shades(c, **k)
_mix = mix
mix = lambda a, b, k: _mix(tuple(int(v) for v in a), tuple(int(v) for v in b), k)      # auch für Farben aus Bildern
W, CLEAR = (255, 255, 255, 255), (0, 0, 0, 0)
BAYER = np.array([[0, 2], [3, 1]]) / 4 - 0.375
SIDE = {"t": 1.25, "f": 0.35, "l": 0.1, "r": -0.25, "b": -0.35, "d": -1.3}
rad, deg = math.radians, math.degrees


# ------------------------------------------------------------------ Licht und Formen
def lit(sh, v):
    """v = Helligkeit je Pixel (Kommazahl um 0) -> Farbe aus der Treppe, Übergänge gerastert."""
    h, w = v.shape
    d = np.tile(BAYER, (h // 2 + 1, w // 2 + 1))[:h, :w]
    return np.array(sh, np.uint8)[np.clip(np.round(len(sh) // 2 + v + d * 0.55).astype(int), 0, len(sh) - 1)]


def vol(m, g, frm, size, sh, Y=None, k=2.2, sides="fblrtd", glow=False, art=None, rot=None, density=None, edge=True, alpha=None, off=0.0):
    """Würfel mit durchgehendem Licht. Y = (unten, oben) des ganzen Körpers, art(t, seite) malt Einzelheiten darüber."""
    lo, hi = Y or (frm[1], frm[1] + size[1])
    def paint(pw, ph, s):
        t = Tex(pw, ph); yy, xx = np.mgrid[0:ph, 0:pw]
        y = frm[1] + size[1] * (1 - (yy + .5) / ph) if s in "fblr" else np.full((ph, pw), frm[1] + (size[1] if s == "t" else 0))
        v = ((y - lo) / max(.01, hi - lo) - .5) * k + SIDE[s] + off
        if edge and s in "fblr" and ph > 2 and pw > 2:
            v = v + (yy == 0) * .8 - (yy == ph - 1) * .6
        t.c[:] = lit(sh, v); t.e[:] = glow
        if art: art(t, s)
        if alpha is not None: t.c[..., 3] = np.minimum(t.c[..., 3], alpha)
        return t
    return m.cube(g, frm, size, paint, rot=rot, sides=sides, density=density, alpha=alpha is not None)


def ball(m, g, c, r, sh, n=5, k=3.0, glow=False, squash=1.0, density=None, art=None):
    """Kugel aus waagerechten Scheiben, mittlere Scheiben als Kreuz – rund, aber noch pixelig."""
    x, y, z = c; H = 2 * r * squash
    for i in range(n):
        a = -1 + (2 * i + 1) / n; w = 2 * r * math.sqrt(max(.05, 1 - a * a * .92)); h = H / n; y0 = y - H / 2 + i * h
        Y = (y - H / 2, y + H / 2); sd = "fblr" + ("t" if a >= 0 or n < 3 else "") + ("d" if a <= 0 or n < 3 else "")
        if abs(a) < .7 and r > .9:
            vol(m, g, (x - w / 2, y0, z - w * .36), (w, h, w * .72), sh, Y, k, sd, glow, density=density, edge=False, art=art)
            vol(m, g, (x - w * .36, y0, z - w / 2), (w * .72, h, w), sh, Y, k, sd, glow, density=density, edge=False, art=art)
        else: vol(m, g, (x - w / 2, y0, z - w / 2), (w, h, w), sh, Y, k, sd, glow, density=density, edge=False, art=art)


def pillow(m, g, frm, size, sh, r=.55, front=None, caps="tdlrb", k=2.0, bottom=None, art=None, density=3, Y=None):
    """Körper mit abgerundeten Kanten: Kasten plus eingerückte Deckel auf den Seiten."""
    x, y, z = frm; w, h, d = size; Y = Y or (y, y + h)
    c = vol(m, g, frm, size, sh, Y, k, "fblrtd" if front is None else "blrtd", art=art, density=density)
    if front is not None: m.cube(g, frm, size, front, sides="f", density=density)
    q = r * 1.35
    if "t" in caps: vol(m, g, (x + q, y + h, z + q), (w - 2 * q, r, d - 2 * q), sh, Y, k, "fblrt", art=art, density=density, edge=False)
    if "d" in caps: vol(m, g, (x + q, y - r, z + q), (w - 2 * q, r, d - 2 * q), bottom or sh, Y, k, "fblrd", density=density, edge=False)
    if "l" in caps:
        vol(m, g, (x + w, y + q, z + q), (r, h - 2 * q, d - 2 * q), sh, Y, k, "fbltd", art=art, density=density, edge=False)
        vol(m, g, (x - r, y + q, z + q), (r, h - 2 * q, d - 2 * q), sh, Y, k, "fbrtd", art=art, density=density, edge=False)
    if "b" in caps: vol(m, g, (x + q, y + q, z - r), (w - 2 * q, h - 2 * q, r), sh, Y, k, "blrtd", art=art, density=density, edge=False)
    return c


def prism(m, g, L, w, sh, both=False, y0=0.0, glow=True, tiers=None):
    """Achteckiger Kristall mit Facetten (zwei verdrehte Säulen je Stufe), Spitze oben, auf Wunsch auch unten."""
    T = tiers or ([(-.5, -.43, .18), (-.43, -.33, .42), (-.33, -.2, .7), (-.2, .2, 1.0), (.2, .33, .7), (.33, .43, .42), (.43, .5, .18)] if both else
                  [(0, .10, .62), (.10, .58, 1.0), (.58, .78, .76), (.78, .91, .46), (.91, 1.0, .20)])
    for a, b, f in T:
        ya, yb, q = y0 + a * L, y0 + b * L, w * f
        for j, base in enumerate(({"f": 1.2, "l": .1, "r": -.9, "b": -1.4, "t": 1.8, "d": -1.6}, {"f": .6, "l": 1.9, "r": -1.4, "b": -.5, "t": 1.8, "d": -1.6})):
            s = q * (1 if j == 0 else .98)
            def face(pw, ph, sd, base=base, a=a, b=b):
                t = Tex(pw, ph); yy, xx = np.mgrid[0:ph, 0:pw]; u = a + (b - a) * (1 - (yy + .5) / ph)
                v = base[sd] + (abs(u) if both else u) * 1.7 - .6
                if pw > 2: v = v + (xx == 0) * 1.6 - (xx == pw - 1) * .7
                t.c[:] = lit(sh, v); t.e[:] = glow
                return t
            m.cube(g, (-s / 2, ya, -s / 2), (s, yb - ya, s), face, rot=[0, 45 * j, 0] if j else None, sides="fblr" + ("t" if b > 0 else "") + ("d" if both and a < 0 else ""))


def ring_plane(N, bands, col_fn=None):
    """Leuchtende Kreise als eine einzige Fläche. bands: (innen, außen, Farbe, Deckkraft)."""
    t = Tex(N, N); c = N / 2; yy, xx = np.mgrid[0:N, 0:N]; r = np.hypot(xx + .5 - c, yy + .5 - c) / c
    for lo, hi, col, al in bands:
        q = (r >= lo) & (r < hi); t.c[q] = (*col[:3], al); t.e[q] = True
    return t


def lay(m, parent, t, R, y=0.0, tilt=(0, 0), **kw):
    """Bild flach hinlegen (Boden- oder Umlaufring), Radius R."""
    g = m.group((0, y, 0), parent=parent, rot=[tilt[0], 0, tilt[1]]); s = m.group((0, 0, 0), parent=g, **kw); f = m.group((0, 0, 0), parent=s, rot=[-90, 0, 0])
    m.sprite(f, t, (-R, R, 0), 2 * R / t.w, 0, edges=False)
    return g


def softglow(N, col, a=150, p=1.6, sy=1.0):
    """Weicher Lichtschein in wenigen Stufen (passt zum Pixel-Look)."""
    t = Tex(N, int(N * sy)); yy, xx = np.mgrid[0:t.h, 0:t.w]; r = np.hypot((xx + .5) / t.w - .5, (yy + .5) / t.h - .5) * 2
    q = np.round(np.clip(1 - r, 0, 1) ** p * 6) / 6 * a
    t.c[:] = (*col[:3], 0); t.c[..., 3] = q.astype(np.uint8); t.e[:] = q > 12; t.c[~t.e] = CLEAR
    return t


def shine(m, g, t, size, planes=2):
    for j in range(planes):
        q = m.group((0, 0, 0), parent=g, rot=[0, 180 / planes * j, 0]); px = size / t.w
        m.sprite(q, t, (-size / 2, t.h * px / 2, 0), px, 0, edges=False)


# ------------------------------------------------------------------ Gesichter
def eye(t, x, y, w, h, col, glow=False, sh=None):
    """Großes Kulleraug: dunkle Pupille, farbige Iris unten, zwei Glanzpunkte."""
    d = mix(col, (8, 6, 14, 255), .82); q = t.rect(x, y, w, h)
    if w >= 3 and h >= 4: q &= ~(t.rect(x, y, 1, 1) | t.rect(x + w - 1, y, 1, 1) | t.rect(x, y + h - 1, 1, 1) | t.rect(x + w - 1, y + h - 1, 1, 1))
    t.put(q, d, glow=glow)
    if h >= 4:
        t.put(t.rect(x, y + h - 2, w, 1) & q, mix(col, d, .35), glow=glow); t.put(t.rect(x, y + h - 1, w, 1) & q, col, glow=glow)
    t.put(t.rect(x + (1 if w >= 4 else 0), y + (1 if h >= 5 else 0), 2 if w >= 6 else 1, 2 if h >= 6 else 1), W, glow=glow)
    if w >= 3 and h >= 4: t.put(t.rect(x + w - 2, y + h - 2, 1, 1), mix(col, W, .7), glow=glow)


def face(sh, iris=(90, 60, 40, 255), blush=(255, 140, 160, 255), muzzle=None, mouth=(70, 35, 45, 255), nose=None, ey=.36, gap=.25, ew=.2, eh=.34, smile="w", k=2.0, mark=None, glow=False):
    """Gesicht mit weichem Licht. Maße als Anteil der Fläche."""
    def paint(pw, ph, s):
        t = Tex(pw, ph); yy, xx = np.mgrid[0:ph, 0:pw]; t.c[:] = lit(sh, (.5 - (yy + .5) / ph) * k + .35 + (yy == 0) * .6 - (yy == ph - 1) * .5)
        if mark: mark(t)
        w, h = max(2, round(pw * ew)), max(3, round(ph * eh)); y = round(ph * ey); c = pw / 2
        if muzzle is not None:
            q = t.ellipse(c, ph * .84, pw * .27, ph * .24); t.c[q] = lit(muzzle, np.full((ph, pw), .4) - (yy > ph * .9) * .8)[q]
        for sx in (-1, 1):
            x = int(round(c + sx * pw * gap - w / 2)); eye(t, x, y, w, h, iris, glow)
            if blush is not None: t.put(t.rect(x - (1 if sx < 0 else 0), y + h, w + 1, max(1, round(ph * .09))), mix(blush, sh[4], .25))
        my = min(ph - 2, y + h + (1 if nose is None else 2)); cx = int(c)
        if nose is not None: t.put(t.rect(cx - 1, y + h - 1, 2 + pw % 2, 1), nose); t.put(t.rect(cx - (0 if pw % 2 else 1), y + h, 1 + (pw + 1) % 2, 1), nose)
        if mouth is not None:
            if smile == "w":
                for q in (t.rect(cx - 3, my - 1, 1, 1), t.rect(cx - 2, my, 2, 1), t.rect(cx + pw % 2, my, 2, 1), t.rect(cx + 2 + pw % 2, my - 1, 1, 1)): t.put(q, mouth)
            elif smile == "o": t.put(t.rect(cx - 1, my - 1, 2 + pw % 2, 3), mouth); t.put(t.rect(cx - 1, my + 1, 2 + pw % 2, 1), (230, 110, 130, 255))
            elif smile == "wide":
                t.put(t.rect(cx - 4, my - 1, 1, 1) | t.rect(cx + 3 + pw % 2, my - 1, 1, 1), mouth); t.put(t.rect(cx - 3, my, 6 + pw % 2, 1), mouth)
        return t
    return paint


def eyes_face(base, eye=(24, 22, 30, 255), blush=(255, 150, 170, 255), shine=True, mouth=None, eye_y=0.38, gap=0.22, ew=2, eh=3, glow_eyes=False, muzzle=None, nose=None):
    """Bessere Augen für alle übrigen Begleiter (gleiche Aufrufe wie items.eyes_face)."""
    old = _old_eyes(base, eye, blush, shine, mouth, eye_y, gap, ew, eh, glow_eyes, muzzle, nose)
    def paint(pw, ph, s):
        t = old(pw, ph, s)
        if ew >= 2 and eh >= 3 and shine:
            y = int(round(ph * eye_y)); ir = mix(eye, (150, 110, 90, 255), .35) if sum(eye[:3]) < 160 else eye
            for sx in (-1, 1):
                x = int(round(pw / 2 + sx * pw * gap - ew / 2)); t.put(t.rect(x, y, ew, eh), mix(eye, (10, 8, 14, 255), .75), glow=glow_eyes)
                t.put(t.rect(x, y + eh - 1, ew, 1), ir, glow=glow_eyes); t.put(t.rect(x, y, 1, 1), W, glow=glow_eyes)
        return t
    return paint


# ------------------------------------------------------------------ Tiere
def paw(m, root, x, z, top, sock, ph, h=1.9, w=1.25, front=True, y=-2.4):
    def art(t, s):
        if s in "fblr": q = np.arange(t.h)[:, None] * np.ones((1, t.w)) >= t.h * .5; t.c[q] = lit(sock, np.full((t.h, t.w), SIDE[s]))[q]
        if s == "d": t.c[:] = sock[2]
    sit = [0, 0, 0] if front else [-80, 0, 0]
    if IT.PLACE in ("pet", "head"): g = m.group((x, y, z), parent=root, rot=sit)
    else: g = m.group((x, y, z), parent=root, osc=[osc("x", 3, 5, ph, move=10, moveSpeed=0.4)])
    vol(m, g, (-w / 2, -h, -w / 2), (w, h, w), top, art=art, density=3, sides="fblrd")
    vol(m, g, (-w / 2 - .08, -h, w / 2), (w + .16, .55, .35), sock, density=3, sides="flrt")


def ear(m, head, x, y, z, sh, inner, tip=None, h=(1.2, .9, .8), w=(2.0, 1.4, .8), lean=10, seed=0.0):
    sx = 1 if x > 0 else -1
    g = m.group((x, y, z), parent=head, rot=[0, 0, -sx * lean], osc=[noise("z", sx * 7, 1.9, sx * 2.3 + seed), noise("x", 6, 1.4, sx)]); a = 0
    for i, (hh, ww) in enumerate(zip(h, w)):
        c = tip if tip is not None and i == len(h) - 1 else sh
        vol(m, g, (-ww / 2, a, -.45 + i * .06), (ww, hh, .9 - i * .12), c, (0, sum(h)), 1.6, "fblrt", density=3, edge=False)
        if i < len(h) - 1 and inner is not None: vol(m, g, (-ww * .27, a + (.25 if i == 0 else 0), .45 - i * .06), (ww * .54, hh - (.25 if i == 0 else .1), .08), inner, sides="f", density=3, edge=False)
        a += hh


def fox(m, fur, light, dark):
    root = IT.buddy_root(m, 1.0, 1.0, ground=4.3)
    pillow(m, root, (-1.9, -2.4, -3.2), (3.8, 3.1, 5.2), fur, .4, caps="tdl", bottom=light)
    for x, y, w, h in ((0, -1.7, 3.0, 2.0), (-.7, -2.5, 1.2, 1.0), (.7, -2.5, 1.2, 1.0), (0, -2.9, 1.0, .9)): vol(m, root, (x - w / 2, y, 1.9), (w, h, .75), light, (-3, .4), 1.6, "flrtd", density=3)
    head = IT.look(m, root, (0, .4, 1.2), 24, 8, 0.0)
    def mask(t):                                                        # helle Wangen wie eine Maske
        for sx in (-1, 1): q = t.ellipse(t.w / 2 + sx * t.w * .34, t.h * .95, t.w * .27, t.h * .42); t.c[q] = lit(light, np.full((t.h, t.w), .3))[q]
    pillow(m, head, (-3.1, -.4, -1.9), (6.2, 4.6, 4.3), fur, .45, front=face(fur, iris=mix(dark[4], (200, 120, 40, 255), .6), blush=None, mouth=None, mark=mask, ey=.33, gap=.27), caps="tdlb")
    vol(m, head, (-1.25, -.2, 2.4), (2.5, 1.7, 1.0), light, density=3, sides="flrtd"); vol(m, head, (-.85, -.1, 3.4), (1.7, 1.2, .7), light, density=3, sides="flrtd")
    vol(m, head, (-.5, .75, 3.95), (1.0, .65, .35), dark, density=3)
    for sx in (1, -1):
        for j, (y, r) in enumerate(((.5, 24), (-.5, 44))): vol(m, m.group((sx * 3.3, y, .2), parent=head, rot=[0, sx * -14, sx * -r]), (0 if sx > 0 else -1.2, -.5, -.6), (1.2, .9, 1.2), light, density=3)
        ear(m, head, sx * 1.95, 4.4, -.1, fur, light, dark, h=(1.1, .9, .9), w=(2.1, 1.5, .8))
        paw(m, root, sx * 1.15, 1.0, fur, dark, 0 if sx > 0 else math.pi); paw(m, root, sx * 1.15, -2.3, fur, dark, math.pi if sx > 0 else 0, front=False)
    seg = [(1.7, 1.3), (2.6, 1.5), (3.3, 1.7), (3.1, 1.6), (2.2, 1.3), (1.2, .9)]; n = len(seg)
    IT.tail_chain(m, root, (0, -.8, -3.4), seg, lambda i: IT.fur_face(fur, light, i / n, (i + 1) / n, .62, seed=i + 1), base_rot=(-34, 0, 0), amp=14, speed=1.0, lift=24)
    return root


def cat(m, fur, light, eye=(110, 220, 90, 255)):
    root = IT.buddy_root(m, .9, 1.0, ground=4.3); dk = [mix(c, (10, 8, 14, 255), .42) for c in fur]
    dark = sum(fur[3][:3]) < 220; collar = S("#e8283c") if dark else S("#2a74ff"); bell = S("#ffd228", light=.6)
    if dark: dk = [mix(c, (150, 150, 175, 255), .22) for c in fur]
    def tabby(t, s):
        if s in "tlr":
            yy, xx = np.mgrid[0:t.h, 0:t.w]; q = ((yy if s == "t" else xx) % 5 == 2) & (True if s == "t" else yy < t.h * .62); t.c[q] = lit(dk, np.full((t.h, t.w), SIDE[s]))[q]
    pillow(m, root, (-1.75, -2.4, -3.2), (3.5, 2.9, 5.0), fur, .4, caps="tdl", bottom=light, art=tabby)
    vol(m, root, (-1.1, -2.3, 1.75), (2.2, 2.0, .45), light, density=3, sides="flrtd")
    vol(m, root, (-1.95, .1, 1.2), (3.9, .75, 1.3), collar, density=3); vol(m, root, (-.5, -.75, 2.4), (1.0, 1.0, .8), bell, density=3); vol(m, root, (-.18, -.75, 3.15), (.36, .35, .12), S("#6a4a10"), sides="f")
    head = IT.look(m, root, (0, .3, 1.0), 26, 9, 1.7)
    def mark(t):
        for x in (-3, 0, 3): t.put(t.rect(t.w // 2 + x - (0 if x else 0), 0, 1, 4 if x == 0 else 3), dk[4])
        for sx in (0, t.w - 2): t.put(t.rect(sx, t.h * .5, 2, 1) | t.rect(sx, t.h * .72, 2, 1), dk[4])
    pillow(m, head, (-3.0, -.3, -1.8), (6.0, 4.5, 4.1), fur, .45, front=face(fur, iris=eye, muzzle=light, nose=(255, 140, 170, 255), mark=mark, ey=.32, gap=.26, blush=None), caps="tdlb", art=lambda t, s: tabby(t, s) if s == "t" else None)
    for sx in (1, -1):
        ear(m, head, sx * 1.9, 4.2, .2, fur, S("#ff9ec0"), None, h=(1.0, .8, .6), w=(2.0, 1.3, .7), lean=12)
        for j in range(2):                                                # Schnurrhaare
            vol(m, m.group((sx * 1.9, .9 - j * .5, 2.35), parent=head, rot=[0, sx * -18, sx * (8 - j * 16)]), (0 if sx > 0 else -2.2, -.05, 0), (2.2, .1, .05), S("#f4f4f8"), sides="fb", edge=False)
        paw(m, root, sx * 1.0, 1.0, fur, light, 0 if sx > 0 else math.pi, w=1.15); paw(m, root, sx * 1.0, -2.2, fur, light, math.pi if sx > 0 else 0, w=1.15, front=False)
    def ringel(i):
        def p(pw, ph, s):
            t = Tex(pw, ph); a, _ = IT._along(s, pw, ph); t.c[:] = lit(light if i == 4 else fur, np.full((ph, pw), SIDE[s])); q = (a > .35) & (a < .7) & (i < 4); t.c[q] = lit(dk, np.full((ph, pw), SIDE[s]))[q]; return t
        return p
    IT.tail_chain(m, root, (0, -.4, -3.4), [(1.15, 1.6), (1.1, 1.6), (1.05, 1.6), (1.0, 1.5), (.95, 1.2)], ringel, base_rot=(-58, 0, 0), amp=10, speed=.7, lift=-10)
    return root


def axolotl(m, body, gill):
    root = IT.buddy_root(m, 1.1, 1.0, ground=2.6); belly = [mix(c, W, .35) for c in body]
    bd = m.group((0, 0, 0), parent=root, osc=[osc("y", 2, 5, 0, move=4, moveSpeed=0.4)])
    def dots(t, s):
        if s in "tlr": t.put(t.rect(0, 0, t.w, t.h) & (np.random.RandomState(t.w * 7 + ord(s)).rand(t.h, t.w) < .06), gill[4])
    pillow(m, bd, (-1.9, -1.7, -3.8), (3.8, 2.7, 5.4), body, .4, caps="tdl", bottom=belly, art=dots)
    head = IT.look(m, bd, (0, .1, 1.3), 16, 6, 0.7)
    pillow(m, head, (-3.3, -1.9, 0), (6.6, 4.1, 4.0), body, .5, front=face(body, iris=mix(gill[3], (40, 20, 60, 255), .5), smile="wide", mouth=mix(gill[1], (60, 10, 40, 255), .4), ey=.28, gap=.33, ew=.17, eh=.36), caps="tdlb", art=dots, bottom=belly)
    t = Tex(12, 9); stem = t.poly([(0, 3.4), (12, 2.4), (12, 4.4), (0, 5.8)]); fr = t.mask()   # gefiederte Kieme
    for i in range(1, 12, 2): L = 1 + (3.4 if i < 9 else 1.8) * math.sin(min(1, i / 7) * math.pi * .62); fr |= t.line([(i, 4), (min(11, i + 1), 4 - L)], 1) | t.line([(i, 4), (min(11, i + 1), 4 + L)], 1)
    xx = np.mgrid[0:9, 0:12][1]; t.c[fr] = lit(gill, (xx / 12) * 2.4)[fr]; t.c[stem] = lit(gill, np.full((9, 12), -.8))[stem]
    tm = Tex(12, 9); tm.c = t.c[:, ::-1].copy(); tm.e = t.e
    for sx in (1, -1):
        for j, (y, rz, L) in enumerate([(1.9, 44, .36), (.6, 10, .4), (-.7, -22, .34)]):
            g = m.group((sx * 3.5, y, 1.5), parent=head, rot=[0, sx * 24, sx * rz], osc=[noise("z", sx * 10, 1.3, j * 1.7 + sx), noise("y", 9, .9, j)])
            m.sprite(g, t if sx > 0 else tm, (0 if sx > 0 else -12 * L, 4.5 * L, 0), L, 0, edges=False)
            vol(m, g, (0 if sx > 0 else -2.6, -.3, -.3), (2.6, .6, .6), gill, density=3)
        IT.leg(m, bd, (sx * 1.8, -1.6, 1.0), (1.1, 1.0, 1.1), IT.flat(body), 0 if sx > 0 else math.pi, sit_rot=[0, 0, sx * 30])
        IT.leg(m, bd, (sx * 1.8, -1.6, -2.7), (1.1, 1.0, 1.1), IT.flat(body), math.pi if sx > 0 else 0, sit_rot=[0, 0, sx * 30])
    tl = m.group((0, -.4, -3.9), parent=bd, osc=[noise("y", 22, 1.0, move=.8, moveSpeed=.6)]); vol(m, tl, (-.55, -.7, -2.0), (1.1, 1.3, 2.0), body, density=3)
    f = Tex(22, 14); q = f.poly([(0, 7), (4, 2), (12, 0), (20, 4), (22, 7), (20, 10), (12, 14), (4, 12)]); r = np.abs(np.mgrid[0:14, 0:22][0] - 6.5) / 7   # Flossensaum
    f.c[q] = lit(body, 1.4 - r * .6)[q]; e = q & ~erode(erode(q)); f.c[e] = lit(gill, 1.6 - r)[e]; f.put(f.line([(2, 7), (20, 7)], 1) & q, body[2])
    g2 = m.group((0, 0, -1.6), parent=tl, osc=[noise("y", 18, 1.0, -1.0, move=.8, moveSpeed=.6)]); m.sprite(m.group((0, 0, 0), parent=g2, rot=[0, 90, 0]), f, (0, 2.1, 0), .3, .25, edges=False)
    return root


def ghost(m, body, cheek, op=220):
    root = IT.buddy_root(m, 1.6, .9, flying=True); g = m.group((0, 0, 0), parent=root, osc=[noise("z", 5, .6), noise("x", 4, .5, 1.4)])
    pillow(m, g, (-3.0, -2.0, -2.8), (6.0, 5.0, 5.6), body, .6, front=face(body, iris=(90, 80, 170, 255), blush=cheek, smile="o", mouth=(60, 40, 80, 255), ey=.24, gap=.23, ew=.19, eh=.42, k=.5), caps="tlb", k=.5, Y=(-9, 3))
    vol(m, g, (-1.6, 3.6, -1.4), (3.2, .5, 2.8), body, (-2, 4), 1.4, "fblrt", density=3, edge=False)
    for k, (x, z, r) in enumerate([(-2.25, 2.45, 0), (-.75, 2.45, 0), (.75, 2.45, 0), (2.25, 2.45, 0), (2.65, 1.0, 90), (2.65, -1.0, 90), (-2.25, -2.45, 0), (-.75, -2.45, 0), (.75, -2.45, 0), (2.25, -2.45, 0), (-2.65, 1.0, 90), (-2.65, -1.0, 90)]):
        L = 1.6 + .9 * ((k * 5) % 3) / 2                                    # wehender Saum, läuft nach unten durchsichtig aus
        def fade(t, s, L=L):
            if s in "fblr": t.c[..., 3] = np.clip(255 - (np.arange(t.h)[:, None] / t.h) ** 1.6 * 215, 30, 255) * np.ones((1, t.w))
        q = m.group((x, -1.9, z), parent=g, rot=[0, r, 0], osc=[noise("x", 13, 1.0, k * .8, move=2), noise("z", 5, .8, k * 1.3)])
        vol(m, q, (-.75, -L, -.32), (1.5, L, .64), body, (-9, 3), .5, "fblr", density=3, edge=False, art=fade, alpha=255)
    for sx in (1, -1):
        h = m.group((sx * 3.1, -.2, .8), parent=g, rot=[0, 0, sx * -14], osc=[noise("z", sx * 16, 1.1, sx * 1.3), noise("x", 14, .8, sx * 2.0, move=1.5)])
        vol(m, h, (0 if sx > 0 else -1.5, -.8, -.7), (1.5, 1.5, 1.4), body, (-2, 3), 1.4, density=3)
        if sx > 0:                                                         # kleine Laterne
            la = m.group((1.3, -.7, .7), parent=h, osc=[noise("z", 10, .9, 2), noise("x", 10, .8, 1)], pulse=2.4); ir, fl = S("#3a3440"), S("#ffc24a", light=.7)
            vol(m, la, (-.1, -.8, -.1), (.2, .8, .2), ir, density=3, sides="fblr"); vol(m, la, (-.75, -1.2, -.75), (1.5, .4, 1.5), ir, density=3); vol(m, la, (-.75, -2.9, -.75), (1.5, .3, 1.5), ir, density=3)
            vol(m, la, (-.55, -2.6, -.55), (1.1, 1.4, 1.1), fl, density=3, glow=True, sides="fblr", edge=False)
            for cx in (-.68, .5):
                for cz in (-.68, .5): vol(m, la, (cx, -2.6, cz), (.18, 1.4, .18), ir, sides="fblr", edge=False)
    return root


def bee(m):
    root = IT.buddy_root(m, 1.0, 1.6, osc_z=8, flying=True); Y, B, F = S("#ffc21a", light=.5), S("#3a2a22"), S("#fff0c0", light=.5)
    bd = m.group((0, 0, 0), parent=root, osc=[noise("x", 4, .7), noise("z", 4, .9, 1.0)])
    for z, d, w, c in ((-.6, 1.3, 5.2, B), (-1.9, 1.3, 5.6, Y), (-3.1, 1.2, 5.0, B), (-4.2, 1.1, 3.9, Y), (-5.0, .8, 2.5, B)): vol(m, bd, (-w / 2, -w * .46, z), (w, w * .92, d), c, (-2.6, 2.6), 2.4, density=3, edge=False)
    vol(m, bd, (-.3, -.4, -6.1), (.6, .6, 1.1), S("#e8e4e0"), density=3)
    for k in range(8):                                                     # flauschiger Kragen
        a = k * math.pi / 4; q = m.group((math.sin(a) * 2.1, math.cos(a) * 2.0, .9), parent=bd, rot=[0, 0, -deg(a)]); vol(m, q, (-1.0, -.2, -.5), (2.0, 1.1, 1.1), F, density=3, edge=False)
    pillow(m, bd, (-2.6, -2.2, 1.2), (5.2, 4.5, 2.8), Y, .45, front=face(Y, iris=(80, 50, 30, 255), smile="w", mouth=(90, 45, 25, 255), ey=.27, gap=.25, eh=.38), caps="tdl")
    for sx in (1, -1):
        a1 = m.group((sx * 1.2, 2.6, 3.0), parent=bd, rot=[20, 0, -sx * 18], osc=[noise("x", 12, 1.5, sx), noise("z", sx * 8, 1.2, sx * 2)]); vol(m, a1, (-.18, 0, -.18), (.36, 1.3, .36), B, sides="fblr")
        a2 = m.group((0, 1.2, 0), parent=a1, rot=[30, 0, 0]); vol(m, a2, (-.18, 0, -.18), (.36, .9, .36), B, sides="fblr"); vol(m, a2, (-.42, .8, -.42), (.84, .8, .84), Y, density=3)
        for j, (w, h, z, r, ph) in enumerate(((12, 17, .2, 24, 0), (9, 12, -1.6, 52, .5))):
            t = Tex(w, h); q = t.ellipse(w / 2, h * .46, w / 2, h * .47) | t.poly([(w * .35, h * .7), (w * .65, h * .7), (w * .55, h), (w * .45, h)]); t.put(q, (214, 238, 255, 120)); t.put(q & ~erode(q), (255, 255, 255, 235))
            for p in ((w * .2, h * .2), (w * .5, 1), (w * .82, h * .25)): t.put(t.line([(w / 2, h - 1), p], 1) & q, (255, 255, 255, 190))
            g = m.group((sx * .9, 2.2, z), parent=bd, rot=[-14 - j * 12, 0, -sx * r], osc=[osc("z", -sx * 30, 11.0, ph, shape="flap", moveSpeed=.3)]); m.sprite(g, t, (-w * .16, h * .32, 0), .32, 0, edges=False)
        for z in (.6, -.9, -2.4): vol(m, m.group((sx * 1.3, -2.2, z), parent=bd, rot=[12, 0, sx * 14], osc=[noise("x", 12, .9, z + sx)]), (-.2, -1.2, -.2), (.4, 1.2, .4), B, sides="fblrd")
    fl = m.group((-1.6, 2.7, 2.2), parent=bd, rot=[-20, 20, 24]); P = S("#ff8fc0", light=.6)   # Blümchen
    for k in range(5): vol(m, m.group((0, 0, 0), parent=fl, rot=[0, 72 * k, 0]), (-.42, 0, .25), (.84, .28, 1.0), P, density=3, sides="fblrt")
    vol(m, fl, (-.4, .1, -.4), (.8, .45, .8), S("#ffe14a"), density=3)
    return root


def slime(m, inner, outer):
    root = IT.buddy_root(m, 1.8, 1.4, osc_z=3, ground=3.6); bud = IT.PLACE == "buddy"; hot = outer[3][0] > outer[3][1] + 40
    hop = m.group((0, -3.6, 0), parent=root, bob={"amp": .9 if bud else .35, "speed": 2.2 if bud else 1.6}, osc=[osc("x", 4, 2.2, .8, move=1.5), noise("z", 3, .6)]); r = m.group((0, 3.6, 0), parent=hop, osc=[noise("y", 8, .3)])
    d = mix(inner[1], (10, 12, 10, 255), .4); pillow(m, r, (-2.1, -2.7, -1.8), (4.2, 3.9, 3.6), inner, .4, front=face(inner, iris=(255, 214, 90, 255) if hot else (170, 255, 150, 255), blush=mix(outer[6], (255, 120, 130, 255), .5), mouth=d, ey=.26, gap=.27, eh=.36, ew=.24, glow=hot), caps="tl")
    for x, y, z, s in ((2.5, 1.6, 1.2, .7), (-2.4, -1.9, 1.6, .55), (-2.3, 1.9, -1.4, .8), (1.9, -2.0, -2.0, .6)): vol(m, m.group((x, y, z), parent=r, osc=[noise("y", 40, .5, x)], bob={"amp": .5, "speed": .9 + s}), (-s / 2, -s / 2, -s / 2), (s, s, s), [mix(c, W, .3) for c in outer], glow=hot, density=3)
    def gel(pw, ph, s):
        t = Tex(pw, ph); yy, xx = np.mgrid[0:ph, 0:pw]; t.c[:] = lit(outer, (.5 - yy / ph) * 1.6 + SIDE[s] * .7); q = np.ones((ph, pw), bool); e = np.minimum(np.minimum(xx, pw - 1 - xx), np.minimum(yy, ph - 1 - yy))
        t.c[..., 3] = np.select([e == 0, e == 1], [205, 150], 96)
        cor = (np.minimum(xx, pw - 1 - xx) + np.minimum(yy, ph - 1 - yy)) < 2; t.c[cor] = CLEAR
        t.put(t.rect(2, 2, 5, 2) | t.rect(2, 4, 2, 3), (255, 255, 255, 225)); t.put(t.rect(pw - 4, ph - 5, 1, 2), (255, 255, 255, 150))
        for a, b in ((pw * .7, ph * .3), (pw * .3, ph * .75)): t.put(t.rect(int(a), int(b), 2, 2), (*outer[6][:3], 190))
        return t
    m.cube(r, (-3.5, -3.6, -3.5), (7.0, 7.0, 7.0), gel, alpha=True, density=3)
    pud = Tex(30, 30); q = pud.ellipse(15, 15, 14, 13) | pud.ellipse(22, 9, 6, 5) | pud.ellipse(7, 21, 6, 6); pud.put(q, (*outer[3][:3], 120), glow=hot); pud.put(q & ~erode(q), (*outer[5][:3], 190), glow=hot); lay(m, root, pud, 5.0, -3.55)
    if hot:
        f = IT.flame_tex((255, 250, 210, 255), (255, 190, 40, 255), (255, 90, 20, 255), w=9, h=14)
        for j in range(2): m.sprite(m.group((0, 3.2, 0), parent=r, rot=[0, 90 * j + 45, 0], osc=[noise("z", 8, 3, j)], pulse=7.0), f, (-1.6, 4.6, 0), .35, 0, edges=False)
    else:
        G = S("#3aa03a", light=.6); st = m.group((0, 3.3, 0), parent=r, osc=[noise("z", 9, 1.0), noise("x", 7, .8, 2)]); vol(m, st, (-.2, 0, -.2), (.4, 1.6, .4), G, sides="fblr")
        for sx in (1, -1): lf = m.group((0, 1.5, 0), parent=st, rot=[0, 20 * sx, sx * 24]); vol(m, lf, (0 if sx > 0 else -1.2, 0, -.65), (1.2, .35, 1.3), G, density=3); vol(m, lf, (1.2 if sx > 0 else -2.2, .1, -.4), (1.0, .3, .8), G, density=3)
    return root


# ------------------------------------------------------------------ Waffen
class Arm(Tex):
    """Bild wie bisher, merkt sich zusätzlich, aus welchen Farben es gebaut ist (kind, pal)."""


def keep(fn, kind):
    def f(*a, **k):
        t = fn(*a, **k); t.kind, t.pal, t.kw = kind, a, k
        return t
    return f


def flame_strip(cols, w, h):
    return IT.flame_tex(*cols, w=w, h=h)


def sword3d(m, g, pal, s=1.0):
    """Klinge in y, Breite in z, Dicke in x. Hand sitzt bei y = 0."""
    blade, edge, guard, grip, pom = pal[:5]; R, G, B = blade[3][:3]
    kind = "frost" if B > R + 25 and G > R else "ember" if R > B + 60 else "void" if B > G + 60 else "light"
    hot = kind != "light"; edge = [mix(a, b, .45) for a, b in zip(blade, edge)] if hot else edge; q = lambda *v: tuple(x * s for x in v)
    def fuller(t, sd):
        if sd in "lr" and t.w >= 4:
            c = t.w // 2; t.put(t.rect(c - 1, 0, 2, t.h), mix(blade[5], edge[5], .5) if hot else edge[4], glow=True); t.put(t.rect(c - 2, 0, 1, t.h) | t.rect(c + 1, 0, 1, t.h), blade[1])
            if kind == "light":
                t.put(t.rect(c - 2, 0, 4, t.h), blade[2])
                for y in range(2, t.h - 3, 7): t.put(t.rect(c, y, 1, 2) | t.rect(c - 1, y + 2, 2, 1) | t.rect(c - 1, y + 3, 1, 2), edge[4], glow=True)
    gap = [(2.4, 6.0, 0), (6.5, 9.3, .25), (9.9, 12.2, -.2)] if kind == "void" else [(2.4, 12.2, 0)]
    for a, b, dz in gap:
        p = m.group(q(0, 0, dz), parent=g, bob={"amp": .14, "speed": 1.1 + a * .1} if kind == "void" and a > 3 else None)
        vol(m, p, q(-.42, a, -.95), q(.84, b - a, 1.9), blade, q(2, 15), 1.8, art=fuller, density=3, edge=False, off=-.6)
        vol(m, p, q(-.17, a + .05, -1.55), q(.34, b - a - .1, 3.1), edge, q(2, 15), 1.0, glow=hot, density=3, edge=False)
        if b > 12:
            for y, h, w1, w2 in ((12.2, 1.1, .7, 1.25), (13.3, .9, .45, .9), (14.2, .8, .22, .55), (15.0, .6, 0, .25)):
                if w1: vol(m, p, q(-.34, y, -w1), q(.68, h, 2 * w1), blade, q(2, 15.6), 1.8, density=3, edge=False, off=-.6)
                vol(m, p, q(-.17, y - .1, -w2), q(.34, h, 2 * w2), edge, q(2, 15.6), 1.0, glow=hot, density=3, edge=False)
    if kind == "void": vol(m, g, q(-.16, 2.4, -.22), q(.32, 10, .44), edge, glow=True, sides="fblr")
    vol(m, g, q(-.85, 1.0, -1.25), q(1.7, 1.5, 2.5), guard, q(.6, 3.6), density=3)
    for sz in (1, -1):                                                    # geschwungene Parierstange
        a = m.group(q(0, 1.7, sz * 1.1), parent=g, rot=[-sz * 16, 0, 0]); vol(m, a, q(-.6, -.55, 0 if sz > 0 else -1.9), q(1.2, 1.1, 1.9), guard, density=3)
        b = m.group(q(0, 0, sz * 1.8), parent=a, rot=[-sz * 34, 0, 0]); vol(m, b, q(-.45, -.4, 0 if sz > 0 else -1.3), q(.9, .8, 1.3), guard, density=3); vol(m, b, q(-.3, -.28, sz * 1.3 - (0 if sz > 0 else .5)), q(.6, .56, .5), pom, glow=hot, density=3)
    for sx in (1, -1): vol(m, m.group(q(sx * .88, 1.75, 0), parent=g, rot=[45, 0, 0]), q(-.18, -.55, -.55), q(.36, 1.1, 1.1), pom, glow=True, density=3, edge=False)
    def wrap(t, sd):
        if sd in "fblr": yy, xx = np.mgrid[0:t.h, 0:t.w]; t.c[(yy + xx) % 4 == 0] = grip[1]; t.c[(yy + xx) % 4 == 1] = grip[5]
    vol(m, g, q(-.5, -2.2, -.5), q(1.0, 3.2, 1.0), grip, density=3, art=wrap, sides="fblr"); vol(m, g, q(-.7, -2.5, -.7), q(1.4, .45, 1.4), guard, density=3)
    vol(m, m.group(q(0, -3.0, 0), parent=g, rot=[45, 0, 0]), q(-.5, -.5, -.5), q(1.0, 1.0, 1.0), pom, glow=hot, density=3)
    if kind == "frost" and s == 1:
        for k, (y, z, a, L) in enumerate(((2.6, 1.0, 38, 3.0), (2.4, -1.1, -44, 3.6), (3.4, 1.0, 22, 2.2))): prism(m, m.group(q(.1, y, z), parent=g, rot=[a, 0, 0]), L * s, .8 * s, blade, glow=False, tiers=SPIKE)
    if kind == "ember":
        f = flame_strip(((255, 250, 210, 255), (255, 190, 40, 255), (255, 90, 20, 255)), 9, 14)
        for k, (y, z, r) in enumerate(((4.0, -1.2, -28), (7.0, -1.2, -24), (9.8, -1.0, -20), (5.5, 1.2, 30), (8.6, 1.2, 26))):
            o = m.group(q(0, y, z), parent=g, rot=[r, 0, 0], osc=[noise("x", 9, 3.2, k * 1.7)], pulse=6.0 + k); m.sprite(m.group((0, 0, 0), parent=o, rot=[0, 90, 0]), f, q(-1.0, 3.2, 0), .23 * s, 0, edges=False)
    if kind == "void":
        for k in range(4): o = m.group(q(0, 4 + k * 2.6, 0), parent=g, spin=60 + k * 14, rot=[0, k * 90, 0]); vol(m, m.group(q(1.9, 0, 0), parent=o, rot=[45, 20, 45]), q(-.22, -.22, -.22), q(.44, .44, .44), pom, glow=True)
    return g


def neon3d(m, g, pal):
    grip, col = pal; dk = S("#1a1b20")
    b = m.group((0, 0, 0), parent=g, pulse=3.0)
    for w, a, c, gl in ((.5, None, col[6], True), (.95, 150, col[4], True), (1.5, 58, col[3], True)):
        sh = [mix(c, W, .75 if w < .6 else 0)] * 7; vol(m, b, (-w / 2, 2.6, -w / 2), (w, 15.4 - (1.5 - w) * .3, w), sh, glow=gl, alpha=a, edge=False, sides="fblrt")
    for y, h, w, sh in ((2.0, .8, 1.5, grip), (1.3, .7, 1.15, dk), (.7, .6, 1.4, grip), (-3.2, 3.9, 1.15, dk), (-3.9, .8, 1.45, grip)):
        vol(m, g, (-w / 2, y, -w / 2), (w, h, w), sh, density=3); vol(m, m.group((0, 0, 0), parent=g, rot=[0, 45, 0]), (-w * .48, y + .02, -w * .48), (w * .96, h - .04, w * .96), sh, density=3)
    for k in range(4): vol(m, g, (-.72, -2.9 + k * .8, -.72), (1.44, .34, 1.44), grip, density=3)
    vol(m, g, (-.3, .2, .62), (.6, .45, .3), col, glow=True, density=3)
    return g


def star_tex(col, N=21):
    """Fünfstern mit Facetten: jede Zacke hat eine helle und eine dunkle Hälfte."""
    t = Tex(N, N); c = N / 2; sh = S("#%02x%02x%02x" % tuple(col[:3]), light=.7); P = [(c + math.cos(k * math.pi / 5 - math.pi / 2) * (c * (1 if k % 2 == 0 else .47)), c + .6 + math.sin(k * math.pi / 5 - math.pi / 2) * (c * (1 if k % 2 == 0 else .47))) for k in range(10)]
    for k in range(10):
        a, b = P[k], P[(k + 1) % 10]; q = t.poly([(c, c + .6), a, b]); ang = math.atan2((a[1] + b[1]) / 2 - c, (a[0] + b[0]) / 2 - c); v = 3.6 - math.cos(ang + math.pi * .75) * -1.2 + (1.1 if k % 2 else -.9)
        t.put(q, sh[int(max(1, min(5, round(v))))], glow=k % 2 == 0)
    q = t.alpha(); t.put(q & ~erode(q), sh[2], glow=True); t.put(t.rect(c - 1, c - 1, 2, 2), W, glow=True)
    return t


def wand3d(m, g, pal):
    wood, star = pal; gold = S("#e0aa3a", light=.6)
    for k in range(7): vol(m, m.group((math.sin(k * 1.3) * .16, -3.2 + k * 1.7, math.cos(k * 1.3) * .16), parent=g, rot=[math.sin(k * 1.3) * 7, k * 22, 0]), (-.45 + k * .02, 0, -.45 + k * .02), (.9 - k * .04, 1.8, .9 - k * .04), wood, density=3)
    for k in range(9): a = k * 1.05; vol(m, g, (math.cos(a) * .55 - .16, -2.6 + k * 1.15, math.sin(a) * .55 - .16), (.32, .8, .32), gold, density=3, rot=[math.sin(a) * -20, 0, 0])
    vol(m, g, (-.7, -3.7, -.7), (1.4, .6, 1.4), gold, density=3); vol(m, g, (-.65, 8.3, -.65), (1.3, .7, 1.3), gold, density=3)
    for sz in (1, -1): a = m.group((0, 9.0, sz * .5), parent=g, rot=[sz * 40, 0, 0]); vol(m, a, (-.25, 0, -.25), (.5, 1.7, .5), gold, density=3); b = m.group((0, 1.6, 0), parent=a, rot=[-sz * 52, 0, 0]); vol(m, b, (-.2, 0, -.2), (.4, 1.4, .4), gold, density=3)
    st = m.group((0, 12.0, 0), parent=g, bob={"amp": .25, "speed": 1.4}, spin=50, pulse=2.0); t = star_tex(star[4], 19); m.sprite(st, t, (-19 * .15, 19 * .15, 0), .3, .9); shine(m, st, softglow(16, star[3], 70), 8.5)
    for k in range(3): o = m.group((0, 12.0, 0), parent=g, rot=[18 * k - 18, 120 * k, 14], spin=110 - k * 26); vol(m, m.group((3.6, 0, 0), parent=o, rot=[45, 0, 45]), (-.25, -.25, -.25), (.5, .5, .5), star, glow=True)
    return g


def lolly3d(m, g, pal):
    a, b = pal; N = 26; t = Tex(N, N); yy, xx = np.mgrid[0:N, 0:N]; dx, dy = xx + .5 - N / 2, yy + .5 - N / 2; r = np.hypot(dx, dy) / (N / 2); th = np.arctan2(dy, dx); d = r <= 1
    sw = ((th / (2 * math.pi) * 5 + r * 1.35) % 1) < .5; v = 1.4 - (dx + dy) / N * 2.2 - (r > .84) * 1.3
    t.c[d & sw] = lit(a, v)[d & sw]; t.c[d & ~sw] = lit(b, v)[d & ~sw]; t.put((np.hypot(dx + 6, dy + 6) < 2.6) & d, W); t.put(t.rect(5, 11, 1, 2), W)
    st = S("#f4f4f8", light=.5)
    def tw(t2, s):
        if s in "fblr": y2, x2 = np.mgrid[0:t2.h, 0:t2.w]; t2.c[(y2 + x2 * (1 if s in "fb" else 1)) % 7 < 2] = a[4]
    vol(m, g, (-.38, -4.0, -.38), (.76, 11.5, .76), st, density=3, art=tw)
    m.sprite(m.group((0, 11.2, 0), parent=g, rot=[0, 90, 0]), t, (-N * .15, N * .15, 0), .3, 1.5)
    bow = m.group((0, 7.0, 0), parent=g, osc=[noise("z", 5, .8)]); R = S("#ffd228", light=.5)
    for sz in (1, -1): vol(m, m.group((0, 0, 0), parent=bow, rot=[sz * 18, 0, 0]), (-.5, -.75, .4 if sz > 0 else -2.4), (1.0, 1.5, 2.0), R, density=3); vol(m, m.group((0, -.3, 0), parent=bow, rot=[sz * -30, 0, 0], osc=[noise("x", 8, 1.0, sz)]), (-.3, -2.4, -.4), (.6, 2.4, .8), R, density=3)
    vol(m, bow, (-.65, -.6, -.6), (1.3, 1.2, 1.2), R, density=3)
    return g


def hammer3d(m, g, pal):
    head, handle, gl = pal; gold = S("#d9a441", light=.6); GL = S("#%02x%02x%02x" % tuple(gl[:3]), light=.7); st = [mix(c, (60, 70, 100, 255), .22) for c in head]
    def wrap(t, s):
        if s in "fblr": yy, xx = np.mgrid[0:t.h, 0:t.w]; t.c[(yy + xx) % 5 == 0] = handle[1]; t.c[(yy + xx) % 5 == 1] = handle[5]
    vol(m, g, (-.55, -4.0, -.55), (1.1, 12, 1.1), handle, density=3, art=wrap)
    for y in (-4.4, 1.6, 7.0): vol(m, g, (-.8, y, -.8), (1.6, .7, 1.6), gold, density=3)
    h = m.group((0, 10.0, 0), parent=g, pulse=3.0)
    def rune(t, s):
        if s in "lr" and t.w > 8:
            c = t.w // 2; y = t.h // 2; t.put(t.poly([(c + 2, y - 5), (c - 3, y + 1), (c, y + 1), (c - 2, y + 5), (c + 4, y - 1), (c + 1, y - 1)]), GL[5], glow=True)
            for x in (1, t.w - 3): t.put(t.rect(x, y - 3, 2, 1) | t.rect(x, y, 2, 1) | t.rect(x, y + 3, 2, 1), GL[4], glow=True)
    vol(m, h, (-2.1, -2.0, -2.6), (4.2, 4.0, 5.2), st, density=3, art=rune)
    for sz in (1, -1):
        z = 2.6 if sz > 0 else -3.2; vol(m, h, (-1.7, -1.6, z), (3.4, 3.2, .6), gold, density=3); z = 3.2 if sz > 0 else -5.0; vol(m, h, (-2.5, -2.4, z), (5.0, 4.8, 1.8), st, density=3); z = 5.0 if sz > 0 else -5.5; vol(m, h, (-2.0, -1.9, z), (4.0, 3.8, .5), st, density=3)
        for x, y in ((-2.65, -2.55), (1.75, -2.55), (-2.65, 1.65), (1.75, 1.65)): vol(m, h, (x, y, 3.6 if sz > 0 else -4.5), (.9, .9, .9), gold, density=3)
    vol(m, h, (-.8, 2.0, -.8), (1.6, .8, 1.6), gold, density=3); prism(m, m.group((0, 2.7, 0), parent=h), 2.4, 1.1, GL)
    z = Tex(7, 16); q = z.line([(5, 0), (1, 6), (5, 8), (2, 15)], 2); z.put(q, GL[4], glow=True); z.put(z.line([(5, 1), (2, 6), (5, 8), (2, 14)], 1), W, glow=True)
    for k in range(4): o = m.group((0, 10, 0), parent=g, rot=[0, 90 * k + 30, 0], osc=[noise("y", 50, 2.2, k * 2)], pulse=8.0 + k); m.sprite(m.group((3.4, 0, 0), parent=o, rot=[0, 0, 20 - k * 14]), z, (-1, 2.6, 0), .3, 0, edges=False)
    return g


def held(m, tex, px=0.62, grip=4, tilt=50, bone="armR"):
    kind = getattr(tex, "kind", None)
    if kind not in BUILD: return _old_held(m, tex, px, grip, tilt, bone)
    g = m.group((0, -10.4, .2), bone=bone, rot=[tilt, 0, 0], osc=[noise("x", 2.5, .7, move=2.5, moveSpeed=2.0), noise("z", 1.5, .5, 1.7)])
    BUILD[kind](m, m.group((0, 0, 0), parent=g), tex.pal)
    return g


BUILD = {"sword": sword3d, "neon": neon3d, "wand": wand3d, "lolly": lolly3d, "hammer": hammer3d}


def orbit_swords(m, tex, n=4, r=9, y=-3.0):
    root = m.group((0, y, 0), spin=-40); col = tex.pal[0]
    for k in range(3):
        g = m.group((0, 0, 0), parent=root, rot=[0, 120 * k, 0]); g2 = m.group((0, 3.2, r), parent=g, rot=[172, 90, 0], bob={"amp": .8, "speed": 1.2 + k * .15}, osc=[noise("x", 6, .5, k * 1.7), noise("z", 5, .45, k * 2.3)])
        sword3d(m, g2, tex.pal, .66)
    lay(m, m.group((0, y - 4.5, 0)), ring_plane(96, [(.86, .90, col[4], 230), (.90, .93, col[6], 255), (.93, .97, col[4], 120), (.70, .72, col[5], 170)]), 10.5, spin=30)
    return root


def shard(m, g, sh, L, w, thick=.7):
    """Geschliffener Doppelkristall: gemalte Facetten auf zwei gekreuzten Platten."""
    N, M = 15, 38; c = N / 2; t = Tex(N, M); a, b = 9, 29
    F = [([(c, 0), (3.6, a + 1), (0, a)], 6), ([(c, 0), (3.6, a + 1), (10.4, a + 1)], 5), ([(c, 0), (10.4, a + 1), (N, a)], 2), ([(0, a), (3.6, a + 1), (3.6, b - 1), (0, b)], 4), ([(3.6, a + 1), (10.4, a + 1), (10.4, b - 1), (3.6, b - 1)], 3),
         ([(10.4, a + 1), (N, a), (N, b), (10.4, b - 1)], 1), ([(c, M), (3.6, b - 1), (0, b)], 3), ([(c, M), (3.6, b - 1), (10.4, b - 1)], 2), ([(c, M), (10.4, b - 1), (N, b)], 1)]
    for p, k in F: q = t.poly(p); t.put(q, sh[k])
    t.put(t.line([(3.4, a + 1), (3.4, b - 2)], 1) | t.line([(c, 1), (3.6, a)], 1), W, glow=True); t.put(t.poly([(5, 24), (9, 14), (10.4, 14), (6.4, 24)]), mix(sh[5], W, .3), glow=True); q = t.alpha(); e = q & ~erode(q); t.c[e] = [np.array(mix(x, sh[0], .3), np.uint8) for x in t.c[e]]
    for j in range(2): px = L / M; m.sprite(m.group((0, 0, 0), parent=g, rot=[0, 90 * j, 0]), t, (-N * px * w / 2, L / 2, 0), px * w if w == 1 else px, thick, edges=thick > 0)


def orbit_crystals(m, sh, n=3, r=10, y=-5.0):
    root = m.group((0, y, 0), spin=44, pulse=1.6)
    for k in range(n):
        g = m.group((0, 0, 0), parent=root, rot=[0, 360 / n * k, 0]); g2 = m.group((r - .6, 0, 0), parent=g, bob={"amp": 1.2, "speed": 1.4 + k * .2}, spin=-90, osc=[noise("x", 10, .5, k * 2.1), noise("z", 9, .4, k * 1.3)])
        shard(m, g2, sh, 9.2, 1, 1.1)
        for j in range(2): o = m.group((0, 0, 0), parent=g2, rot=[26 - 50 * j, 180 * j, 0], spin=130 - 60 * j); shard(m, m.group((2.9, .8 - j * 2.2, 0), parent=o), sh, 3.0, 1, 0)
    lay(m, m.group((0, y, 0)), ring_plane(96, [(.93, .955, sh[5], 200), (.955, .98, sh[3], 90)]), 9.8, spin=-20)
    return root


# ------------------------------------------------------------------ Auren: jedes Teil ein kleines Modell
P = lambda col, **k: S("#%02x%02x%02x" % tuple(int(x) for x in col[:3]), **({"light": .6} | k))


def puffy(m, g, mask, sh, px, depths=(.35, .75, 1.05), glow=False, art=None, k=2.2, off=0.0, cy=None):
    """Aufgeblasene Form aus einer Maske: unten dünn mit Rand, darüber kleiner werdende Lagen."""
    h, w = mask.shape; q = mask; yy = np.mgrid[0:h, 0:w][0]
    for i, d in enumerate(depths):
        if not q.any(): break
        t = Tex(w, h); v = (.5 - yy / h) * k + off + i * .55
        hi = q & ~nb(q, 0, 1) if False else q & ~np.roll(q, 1, 0); lo = q & ~np.roll(q, -1, 0)
        t.c[q] = lit(sh, v + hi * .9 - lo * .7)[q]; t.e[q] = glow
        if art and i == len([x for x in depths]) - 1: art(t, q)
        if i == 0: m.sprite(g, t, (-w * px / 2, h * px / 2 if cy is None else cy, 0), px, d * 2)
        else:
            for sg in (1, -1): m.sprite(m.group((0, 0, sg * d), parent=g), t, (-w * px / 2, h * px / 2 if cy is None else cy, 0), px, 0, edges=False)
        q = erode(erode(q)) if min(w, h) > 14 else erode(q)


def o_heart(m, g, c, k):
    sh = P(c.pal[0]); t = Tex(17, 15); q = t.ellipse(4.7, 4.8, 4.7, 4.8) | t.ellipse(12.3, 4.8, 4.7, 4.8) | t.poly([(.6, 7), (16.4, 7), (8.5, 15)])
    def art(t, q): t.put((t.rect(3, 3, 3, 2) | t.rect(3, 5, 1, 2)) & q, W); t.put(t.rect(12, 9, 1, 2) & q, sh[5])
    s = (.36, .28, .32)[k % 3]; puffy(m, g, q, sh, s, (.4, .8, 1.15), art=art)


def o_star(m, g, c, k):
    if getattr(c, "kind", "") == "moon":
        sh = P(c.pal[0]); t = Tex(22, 22); q = t.ellipse(11, 11, 11, 11) & ~t.ellipse(15.5, 8.6, 8.2, 8.4)
        def art(t, q):
            for x, y, r in ((5, 12, 1.7), (9, 18, 1.5), (4, 7, 1.1)): t.put(t.ellipse(x, y, r, r) & q, sh[2]); t.put(t.rect(x, y, 1, 1) & q, sh[1])
        puffy(m, g, q, sh, .26, (.45, .85), art=art); shine(m, g, softglow(16, sh[4], 60), 8.0, 1); return
    t = star_tex(c.pal[0], 19); px = (.3, .22, .26)[k % 3]; m.sprite(g, t, (-19 * px / 2, 19 * px / 2, 0), px, .9)
    q = erode(erode(t.alpha())); t2 = Tex(19, 19); t2.c[q] = t.c[q]; t2.e[q] = True
    for sg in (1, -1): m.sprite(m.group((0, 0, sg * .8), parent=g), t2, (-19 * px / 2, 19 * px / 2, 0), px, 0, edges=False)
    shine(m, g, softglow(14, c.pal[0], 60), 19 * px * 1.5, 1)


def o_note(m, g, c, k):
    sh = P(c.pal[0]); lo = [mix(a, (30, 30, 60, 255), .15) for a in sh]
    def head(x): vol(m, m.group((x, -1.9, 0), parent=g, rot=[0, 0, 22]), (-1.1, -.75, -.7), (2.2, 1.5, 1.4), sh, density=3)
    if k % 2: head(-1.6); head(1.6)
    else: head(-.4)
    if k % 2:
        for x in (-.85, 2.35): vol(m, g, (x, -1.8, -.25), (.5, 4.6, .5), lo, density=3, sides="fblr")
        for y in (2.0, .9): vol(m, m.group((.98, y + .5, 0), parent=g, rot=[0, 0, 7]), (-1.9, -.4, -.35), (3.8, .8, .7), sh, density=3)
    else:
        vol(m, g, (.35, -1.8, -.25), (.5, 5.0, .5), lo, density=3, sides="fblr"); a = m.group((.6, 3.1, 0), parent=g, rot=[0, 0, -34], osc=[noise("z", 9, 1.4, k)]); vol(m, a, (0, -.7, -.3), (2.0, .8, .6), sh, density=3); vol(m, m.group((1.9, -.3, 0), parent=a, rot=[0, 0, -40]), (-.1, -.4, -.25), (1.3, .6, .5), sh, density=3)


def o_bolt(m, g, c, k):
    col = c.pal[0]; sh = P(col, light=.7); w = min(col[:3]) > 230; t = Tex(15, 26); q = t.poly([(9, 0), (1, 14), (6.5, 14), (4, 26), (14, 10), (8.5, 10), (13, 0)])
    def art(t, q): t.put(t.line([(9, 2), (4, 12), (8, 12.5), (6, 21)], 1) & q, W, glow=True)
    puffy(m, g, q, sh, .3, (.35, .65), art=art, glow=True, off=-1.0 if w else -.4)
    for j in range(2): z = Tex(9, 7); z.put(z.line([(0, 3), (3, 1), (5, 4), (9, 2)], 1), sh[4], glow=True); m.sprite(m.group((0, 1.5 - j * 3.4, 0), parent=g, rot=[0, 60 + j * 110, 12], osc=[noise("y", 40, 3.0, k + j)], pulse=9.0 + j), z, (1.0, 1.0, 0), .3, 0, edges=False)


def leafpair(m, g, t, px, fold, y0=None):
    """Blatt in zwei Hälften, in der Mitte geknickt – dadurch fängt es Licht und wirkt nie flach."""
    h = t.w // 2; y0 = t.h * px / 2 if y0 is None else y0
    for sx in (1, -1):
        a = Tex(h, t.h); a.c = (t.c[:, h:h * 2] if sx > 0 else t.c[:, :h]).copy(); a.e = (t.e[:, h:h * 2] if sx > 0 else t.e[:, :h]).copy()
        m.sprite(m.group((0, 0, 0), parent=g, rot=[0, sx * fold, 0]), a, (0 if sx > 0 else -h * px, y0, 0), px, 0, edges=False)


def o_leaf(m, g, c, k):
    sh, ve = P(c.pal[0]), P(c.pal[1]); N = 24; t = Tex(N, N)
    pts = [(12, 0), (14, 5), (17, 3.5), (17, 7), (23.5, 6), (21, 10), (24, 13), (18, 15), (18, 18), (13.4, 16.5), (13, 19), (11, 19), (10.6, 16.5), (6, 18), (6, 15), (0, 13), (3, 10), (.5, 6), (7, 7), (7, 3.5), (10, 5)]
    q = t.poly(pts); yy, xx = np.mgrid[0:N, 0:N]; t.c[q] = lit(sh, .9 - np.hypot(xx - 12, yy - 13) / 9 + (xx < 12) * .7)[q]; e = q & ~erode(q); t.c[e] = np.array(mix(sh[2], ve[2], .5), np.uint8)
    for p1 in ((12, 1), (22, 8), (2, 8), (17, 16), (7, 16)): t.put(t.line([(12, 18), p1], 1) & q, ve[3])
    t.put(t.rect(11, 18, 2, 6), ve[2]); leafpair(m, g, t, (.27, .22, .25)[k % 3], -20)


def petal_tex(sh, w=14, h=16):
    t = Tex(w, h); q = t.ellipse(w / 2, h * .42, w / 2, h * .43) | t.poly([(1.5, h * .5), (w - 1.5, h * .5), (w / 2, h)]); q &= ~t.poly([(w / 2 - 1.8, 0), (w / 2 + 1.8, 0), (w / 2, 3.2)])
    yy, xx = np.mgrid[0:h, 0:w]; t.c[q] = lit(sh, 1.8 - (yy / h) * 3.4 + (xx < w / 2) * .5)[q]; e = q & ~erode(q); t.c[e] = lit(sh, 2.4 - (yy / h) * 3)[e]
    return t


def o_petal(m, g, c, k):
    sh = P(c.pal[0], light=.5)
    if k % 3: return leafpair(m, g, petal_tex(sh), .24, 24)
    t = petal_tex(sh)                                                        # ganze Blüte
    for j in range(5):
        a = m.group((0, 0, 0), parent=g, rot=[0, 0, 72 * j]); b = m.group((0, .35, 0), parent=a, rot=[24, 0, 0]); m.sprite(b, t, (-14 * .19 / 2, 16 * .19, 0), .19, 0, edges=False)
        vol(m, m.group((0, 0, .2), parent=a, rot=[52, 0, 0]), (-.06, 0, -.06), (.12, .95, .12), S("#ffe08a"), sides="fb", edge=False)
    vol(m, g, (-.4, -.4, -.15), (.8, .8, .6), S("#e0407a"), density=3)


def o_gem(m, g, c, k):
    """Brillant mit gemalten Facetten, vorne und hinten ausgebeult."""
    sh = P(c.pal[0], light=.75); N = 21; t = Tex(N, N); em = k % 3 == 1
    if em:                                                                    # Smaragdschliff
        o = [(5, 1), (16, 1), (19, 4), (19, 17), (16, 20), (5, 20), (2, 17), (2, 4)]; i = [(7, 5), (14, 5), (15.5, 6.5), (15.5, 14.5), (14, 16), (7, 16), (5.5, 14.5), (5.5, 6.5)]
    else: o = [(5, 2), (16, 2), (20.5, 7.5), (15, 15), (10.5, 20.5), (6, 15), (.5, 7.5), (2.6, 4.8)]; i = [(7, 4.6), (14, 4.6), (16, 7.6), (13, 10.5), (10.5, 12), (8, 10.5), (5, 7.6), (6, 6)]
    V = [5, 6, 4, 2, 1, 2, 4, 5] if not em else [6, 4, 3, 1, 1, 2, 4, 5]
    for j in range(8): t.put(t.poly([o[j], o[(j + 1) % 8], i[(j + 1) % 8], i[j]]), sh[V[j]])
    q = t.poly(i); xx = np.mgrid[0:N, 0:N][1]; t.c[q] = lit(sh, np.where(xx + np.mgrid[0:N, 0:N][0] < 17, 2.6, .8))[q]; a = t.alpha(); e = a & ~erode(a); t.c[e] = [np.array(mix(x, sh[0], .55), np.uint8) for x in t.c[e]]
    t.put(t.rect(7, 5, 3, 1) | t.rect(7, 6, 1, 2), W); px = (.24, .26, .22)[k % 3]; m.sprite(g, t, (-N * px / 2, N * px / 2, 0), px, 1.0)
    t2 = Tex(N, N); q = dilate(q); t2.c[q] = t.c[q]
    for sg in (1, -1): m.sprite(m.group((0, 0, sg * .85), parent=g), t2, (-N * px / 2, N * px / 2, 0), px, 0, edges=False)
    shine(m, g, softglow(14, sh[4], 55), 6.6, 1); st = WR.obj_sparkle(W); m.sprite(m.group((1.2, 1.4, 1.1), parent=g, pulse=3.0 + k), st, (-st.w * .11, st.h * .11, 0), .22, 0, edges=False)


GLYPHS = [[(0, 4, 0, -4), (0, -4, 3, -1), (3, -1, 0, 1)], [(-2, 4, -2, -4), (-2, -4, 2, 0), (2, 0, 2, 4)], [(0, 4, 0, -1), (0, -1, -3, -4), (0, -1, 3, -4)], [(-2, -4, 2, -1), (2, -1, -2, 1), (-2, 1, 2, 4)],
          [(-3, 0, 0, -4), (0, -4, 3, 0), (3, 0, 0, 4), (0, 4, -3, 0)], [(-2, 4, -2, -4), (-2, -4, 2, -2), (-2, 0, 2, 2)], [(-3, -4, 3, 4), (3, 4, 3, -4), (3, -4, -3, 4), (-3, 4, -3, -4)], [(-2, -4, -2, 4), (-2, 4, 2, 1), (2, 1, 2, -4)]]


def glyph(t, x, y, k, s=1.0, w=1):
    q = t.mask()
    for a, b, c, d in GLYPHS[k % 8]: q |= t.line([(x + a * s, y + b * s), (x + c * s, y + d * s)], w)
    return q


def o_bill(m, g, c, k):
    if k % 3 == 2: return coin(m, g, S("#f0b429", light=.6), S("#b87a14"), 3.8, .7, "$")
    sh, hi = P(c.pal[0]), P(c.pal[1]); t = Tex(30, 16); q = np.ones((16, 30), bool); t.c[:] = hi[4]; e = q & ~erode(q); t.c[e] = sh[2]; r = erode(erode(q)) & ~erode(erode(erode(q))); t.c[r] = sh[3]
    t.put(t.ellipse(15, 8, 4.6, 5.4), sh[3]); t.put(t.ellipse(15, 8, 3.6, 4.4), hi[5])
    t.put(t.rect(13, 5, 4, 1) | t.rect(12, 6, 2, 1) | t.rect(13, 7, 4, 1) | t.rect(16, 8, 2, 1) | t.rect(13, 9, 4, 1) | t.rect(14, 4, 2, 8), sh[1])
    for x in (4, 24):
        for y in (4, 10): t.put(t.rect(x, y, 2, 2), sh[2])
    for x in (7, 21): t.put(t.rect(x, 7, 2, 1) | t.rect(x, 9, 2, 1), sh[4])
    par, px = g, .24                                                       # drei Teile hintereinander: der Schein wellt sich
    for i in range(3):
        a = Tex(10, 16); a.c = t.c[:, i * 10:i * 10 + 10].copy(); a.e = t.e[:, i * 10:i * 10 + 10].copy()
        par = m.group((-15 * px if i == 0 else 10 * px, 0, 0), parent=par, rot=[0, (-22, 26, 24)[i], 0], osc=[noise("y", 16, 1.6, i * 1.1 + k)] if i else None); m.sprite(par, a, (0, 8 * px, 0), px, .12 if i == 1 else 0, edges=False)


def coin(m, g, rim, face_, d, th, mark=None, spots=None):
    """Runde Scheibe mit achteckigem Rand."""
    N = 21; t = Tex(N, N); c = N / 2; yy, xx = np.mgrid[0:N, 0:N]; r = np.hypot(xx + .5 - c, yy + .5 - c) / c; q = r <= 1; an = np.arctan2(yy + .5 - c, xx + .5 - c)
    t.c[q] = lit(rim, 1.2 - (xx + yy) / N * 1.6)[q]
    if spots: s = q & (r > .72) & (((an / (2 * math.pi) * 8) % 1) < .5); t.c[s] = np.array(spots, np.uint8)
    i = r < .68; t.c[i] = lit(face_, .4 + (xx + yy) / N * 1.2)[i]; ring = (r >= .60) & (r < .70); t.c[ring] = np.array(rim[5 if not spots else 6], np.uint8)
    col = rim[6]
    if mark == "$": t.put(t.rect(8, 6, 5, 1) | t.rect(8, 7, 2, 2) | t.rect(8, 9, 5, 2) | t.rect(11, 11, 2, 2) | t.rect(8, 13, 5, 1) | t.rect(10, 5, 1, 10), col)
    if mark == "bolt": t.put(t.poly([(12, 5), (7, 11), (10, 11), (9, 16), (14, 9.5), (11, 9.5), (13, 5)]), W)
    for sg in (1, -1): m.sprite(m.group((0, 0, sg * th / 2), parent=g), t, (-d / 2, d / 2, 0), d / N, 0, edges=False)
    a = d * .4142
    for j in range(4):
        def side(t2, s, spots=spots):
            if spots and s in "lr": n = t2.h; t2.c[(np.arange(n)[:, None] % 5 < 2) & np.ones((1, t2.w), bool)] = spots
        vol(m, m.group((0, 0, 0), parent=g, rot=[0, 0, 45 * j]), (-d * .485, -a / 2, -th / 2), (d * .97, a, th), rim, sides="lr", art=side, density=3, edge=False)


def o_chip(m, g, c, k):
    col = c.pal[0]; sh = P(col); g2 = m.group((0, 0, 0), parent=g, rot=[20, 0, 0]); coin(m, g2, sh, [mix(a, (10, 10, 20, 255), .25) for a in sh], 4.6, .9, "bolt", spots=(245, 245, 250, 255))
    if k % 3 == 0: coin(m, m.group((.35, -.25, -.95), parent=g2, rot=[0, 0, 24]), sh, sh, 4.6, .9, "bolt", spots=(245, 245, 250, 255))


def o_rune(m, g, c, k):
    col = c.pal[0]; gl = P(col, light=.7); st = [mix(a, col, .14) for a in S("#4a4658")]
    def art(t, s):
        if s not in "fb": return
        t.put(t.rect(0, 0, 2, 1) | t.rect(0, 1, 1, 1) | t.rect(t.w - 1, t.h - 2, 1, 2), st[1]); q = glyph(t, t.w // 2, t.h // 2, k, .85)
        t.put(dilate(q) & ~q & t.rect(1, 1, t.w - 2, t.h - 2), mix(gl[2], st[2], .4), glow=True); t.put(q, gl[5], glow=True)
    vol(m, g, (-1.5, -2.2, -.5), (3.0, 4.4, 1.0), st, density=3, art=art); vol(m, g, (-1.05, 2.2, -.4), (2.1, .5, .8), st, density=3); vol(m, g, (-.9, -2.65, -.4), (1.8, .45, .8), st, density=3)
    vol(m, m.group((1.9, -2.2, .2), parent=g, rot=[20, 30, 40], bob={"amp": .3, "speed": 1.3}), (-.3, -.3, -.3), (.6, .6, .6), st, density=3); shine(m, g, softglow(14, col, 60), 7.0, 1)


def o_rod(m, g, c, k):
    au = S("#c8791a", light=.6)
    def art(t, s):
        if s in "fblr": yy, xx = np.mgrid[0:t.h, 0:t.w]; b = (yy + xx * 1) % 7 < 2; t.c[b] = c[6]; t.c[(yy + xx) % 7 == 3] = c[2]
    vol(m, g, (-.62, -3.4, -.62), (1.24, 6.8, 1.24), c, density=3, art=art, glow=True, off=-.5)
    for y in (-3.9, -.45, 3.0): vol(m, g, (-.85, y, -.85), (1.7, .8, 1.7), au, density=3)
    f = flame_strip(((255, 250, 210, 255), (255, 190, 40, 255), (255, 90, 20, 255)), 9, 13)
    for j in range(2): m.sprite(m.group((0, 3.7, 0), parent=g, rot=[0, 90 * j + 45, 0], pulse=8.0 + j), f, (-1.35, 3.9, 0), .3, 0, edges=False)


def o_pearl(m, g, c, k):
    def art(t, s):
        if s == "f" and t.w > 6: t.put(t.rect(t.w * .22, 0, 2, 2), W, glow=True)
    ball(m, g, (0, 0, 0), 1.6, [mix(x, W, .22) for x in c], 5, 4.0, art=art); vol(m, g, (-.75, .55, 1.12), (.6, .5, .3), S("#ffffff"), sides="flrt", density=3); hi = P(c[4], light=.6)
    lay(m, g, ring_plane(40, [(.80, .90, hi[4], 235), (.90, 1.0, hi[2], 110)]), 3.1, tilt=(24, 14), spin=70); shine(m, g, softglow(14, c[4], 80), 6.4, 1)
    o = m.group((0, 0, 0), parent=g, rot=[24, 0, 14], spin=-110); vol(m, m.group((2.75, 0, 0), parent=o, rot=[45, 0, 45]), (-.28, -.28, -.28), (.56, .56, .56), hi, glow=True, density=3)


def o_orb(m, g, c, k):
    ball(m, g, (0, 0, 0), 1.35, c, 5, 1.8, glow=True); shine(m, g, softglow(22, c[4], 150, 1.3), 8.4, 3)
    for j in range(2): lay(m, g, ring_plane(44, [(.84, .94, c[5], 230)]), 2.5 + j * .7, tilt=(35 - 80 * j, 20 + 30 * j), spin=120 - 230 * j)
    par = g
    for j, (z, w) in enumerate(((2.2, 1.5), (2.0, 1.2), (1.8, .9), (1.6, .6), (1.4, .4))):   # Schweif schlängelt hinterher
        par = m.group((0, 0, z), parent=par, osc=[noise("x", 14, 1.4, -j * .7 + k), noise("y", 10, 1.1, -j * .6)]); vol(m, m.group((0, 0, 0), parent=par, rot=[0, 0, 45 * (j % 2)]), (-w / 2, -w / 2, -.9), (w, w, 1.8), c, glow=True, density=3, alpha=235 - j * 38, edge=False)


def o_firefly(m, g, c, k):
    col = c[3]; sh = P(col, light=.7); br = S("#4a3626")
    vol(m, g, (-.4, -.4, -.9), (.8, .8, .9), br, density=3); ab = m.group((0, 0, 0), parent=g, pulse=2.0 + (k % 4) * .6); vol(m, ab, (-.45, -.45, 0), (.9, .9, 1.2), sh, density=3, glow=True); shine(m, m.group((0, 0, .6), parent=ab), softglow(14, col, 150), 4.6, 2)
    for sx in (1, -1): t = Tex(5, 8); q = t.ellipse(2.5, 4, 2.5, 4); t.put(q, (235, 245, 255, 130)); m.sprite(m.group((sx * .2, .4, -.4), parent=g, rot=[60, 0, sx * -24], osc=[osc("z", sx * -30, 14, k)]), t, (0 if sx > 0 else -1.0, 1.6, 0), .2, 0, edges=False)


def o_flake(m, g, c, k):
    ic = S("#a8dcff", light=.75); L = (2.9, 2.2, 2.5)[k % 3]
    for j in range(3):
        a = m.group((0, 0, 0), parent=g, rot=[0, 0, 60 * j]); vol(m, a, (-.2, -L, -.2), (.4, 2 * L, .4), ic, density=3, off=1.0, edge=False)
    N = 25; t = Tex(N, N); q = t.mask()
    for j in range(6):
        a = math.pi / 3 * j + math.pi / 2; dx, dy = math.cos(a), math.sin(a)
        for r, l in ((5, 4), (8.4, 3)):
            for s in (1, -1): b = a + s * math.pi / 3; q |= t.line([(12.5 + dx * r, 12.5 + dy * r), (12.5 + dx * r + math.cos(b) * l, 12.5 + dy * r + math.sin(b) * l)], 1)
    q |= t.poly([(12.5 + math.cos(math.pi / 3 * j) * 4, 12.5 + math.sin(math.pi / 3 * j) * 4) for j in range(6)]) & ~t.ellipse(12.5, 12.5, 2, 2); yy = np.mgrid[0:N, 0:N][0]; t.c[q] = lit(ic, 2.2 - yy / N * 2)[q]; t.e[q] = True
    m.sprite(g, t, (-L, L, 0), 2 * L / N, 0, edges=False); vol(m, m.group((0, 0, 0), parent=g, rot=[0, 0, 45]), (-.45, -.45, -.4), (.9, .9, .8), ic, density=3, glow=True, off=1)


def fly_wing(sh, edge, low=False):
    """Schmetterlingsflügel: dunkler Rand mit hellen Punkten, Adern, Augenfleck."""
    w, h = (17, 18) if not low else (14, 14); t = Tex(w, h)
    q = t.poly([(0, 14), (3, 5), (9, 0), (15, 0), (17, 4), (15, 10), (9, 15), (2, 17)]) if not low else t.poly([(0, 1), (7, 0), (13, 4), (13, 9), (9, 13), (7, 11), (4, 11), (1, 6)])
    yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot(xx, yy - (14 if not low else 1)) / (w * 1.15); t.c[q] = lit(sh, 1.9 - r * 3.4)[q]; t.e[q] = True
    e = q & ~erode(erode(q)); t.c[e] = np.array(edge, np.uint8); t.e[e] = False
    for p in (((9, 1), (14, 3), (12, 9)) if not low else ((11, 4), (9, 10))): t.put(t.line([(0, 14 if not low else 1), p], 1) & q & ~e, sh[2])
    for x, y in (((14, 2), (15, 5), (13, 9), (9, 13)) if not low else ((12, 6), (8, 11))): t.put(t.rect(x, y, 1, 1) & q, W, glow=True)
    x, y = (10, 5) if not low else (7, 6); t.put(t.ellipse(x + .5, y + .5, 2, 2) & q, edge); t.put(t.rect(x, y, 1, 1) & q, sh[6], glow=True)
    return t


def o_butterfly(m, g, c, k):
    ed = tuple(mix(c[0], (14, 14, 30, 255), .6)); sp = 4.6 + (k * 7 % 5) * .35; up, lo = fly_wing(c, ed), fly_wing(c, ed, True); B = S("#2c2430")
    vol(m, g, (-.25, -.25, -1.5), (.5, .5, 3.0), B, density=3); vol(m, g, (-.33, -.1, 1.2), (.66, .6, .7), B, density=3)
    for sx in (1, -1):
        vol(m, m.group((sx * .15, .4, 1.8), parent=g, rot=[-46, 0, sx * -22]), (-.06, 0, -.06), (.12, 1.3, .12), B, sides="fblr", edge=False)
        for j, (t, z, tw, px) in enumerate(((up, .5, 0, .21), (lo, -.2, .5, .21))):
            a = m.group((sx * .2, .25, z), parent=g, rot=[0, 0, sx * 16], osc=[osc("z", sx * 44, sp, tw + k, shape="flap")]); b = m.group((0, 0, 0), parent=a, rot=[-90, 0, 0]); u = t
            if sx < 0: u = Tex(t.w, t.h); u.c = t.c[:, ::-1].copy(); u.e = t.e[:, ::-1].copy()
            m.sprite(b, u, (0 if sx > 0 else -t.w * px, (14 if j == 0 else 1) * px, 0), px, 0, edges=False)


OBJS = {"heart": o_heart, "star": o_star, "note": o_note, "bolt": o_bolt, "leaf": o_leaf, "petal": o_petal, "gem": o_gem, "bill": o_bill, "chip": o_chip, "rune": o_rune, "rod": o_rod,
        "cube": o_pearl, "orb": o_orb, "firefly": o_firefly, "flake": o_flake, "butterfly": o_butterfly}


# ------------------------------------------------------------------ Schilde
def shield(m, tex):
    fc, rim = tex.pal[0], tex.pal[1]; emb = tex.pal[2] if len(tex.pal) > 2 else "cross"; ec = (tex.pal[3] if len(tex.pal) > 3 else None) or rim[5]; hot = bool(tex.pal[4]) if len(tex.pal) > 4 else False
    g = m.group((2.9, -6.5, 0), bone="armL", rot=[0, 90, 0], osc=[osc("x", 2.5, .6, 0, shape="noise", move=1.5), osc("z", 1.5, .5, 1.3, shape="noise", move=1.5)])
    N, M = 38, 46; pts = lambda k: [(k, k), (N - k, k), (N - k, M * .55 - k * .2), (N / 2, M - k * 1.3), (k, M * .55 - k * .2)]
    low = Tex(19, 23); lm = low.poly([(0, 0), (19, 0), (19, 12.6), (9.5, 23), (0, 12.6)]); low.c[lm] = lit(fc, np.full((23, 19), -1.4))[lm]
    for y in range(3, 23, 5): low.put(low.rect(0, y, 19, 1) & lm, S("#4a3020")[2])
    m.sprite(g, low, (-4.75, 5.75, 0), .5, .9)
    t = Tex(N, M); q = t.poly(pts(0)); yy, xx = np.mgrid[0:M, 0:N]; t.c[q] = lit(fc, 1.5 - yy / M * 2.2 + (xx < N / 2) * .9 - np.abs(xx - N / 2) / N * 1.4)[q]
    if emb in ("cross", "half"): alt = q & ((xx < N / 2) ^ (yy < M * .42)); t.c[alt] = lit([mix(c, (0, 0, 0, 255), .22) for c in fc], 1.2 - yy / M * 2)[alt]          # gevierteltes Feld
    dia = q & (((xx + yy) % 8 == 0) | ((xx - yy) % 8 == 0)) & erode(erode(q)); t.c[dia] = [np.array(mix(c, rim[4], .14), np.uint8) for c in t.c[dia]]
    for a, b, c, d in ((9, 30, 14, 26), (27, 12, 31, 17), (24, 33, 27, 31)): t.put(t.line([(a, b), (c, d)], 1) & q, fc[0]); t.put(t.line([(a, b + 1), (c, d + 1)], 1) & q, fc[6])     # Kampfspuren
    m.sprite(m.group((0, 0, .5), parent=g), t, (-4.75, 5.75, 0), .25, 0, edges=False)
    def bar(p, r, L): b = m.group(p, parent=g, rot=[0, 0, r]); vol(m, b, (-.45, 0, -.65), (.9, L, 1.55), rim, density=3, edge=False)
    bar((-5.0, 5.55, 0), -90, 10.0); bar((4.6, -.55, 0), 0, 6.3); bar((-4.6, -.55, 0), 0, 6.3); bar((0, -5.75, 0), -41.5, 7.0); bar((0, -5.75, 0), 41.5, 7.0)
    for x, y in ((4.6, 5.5), (-4.6, 5.5), (4.6, -.5), (-4.6, -.5), (0, -5.6)): vol(m, m.group((x, y, 0), parent=g, rot=[0, 0, 45]), (-.65, -.65, -.75), (1.3, 1.3, 1.95), rim, density=3, off=.6)
    E = P(ec); u = Tex(26, 30)
    if emb == "cross":
        for q in (((-.9, -3.4), (1.8, 7.6)), ((-3.0, .3), (6.0, 1.8))): vol(m, g, (*q[0], .45), (*q[1], .85), E, density=3)
        for x, y in ((0, 4.0), (0, -3.6), (3.2, 1.2), (-3.2, 1.2)): vol(m, m.group((x, y, 0), parent=g, rot=[0, 0, 45]), (-.8, -.8, .45), (1.6, 1.6, .7), E, density=3)
    elif emb == "bolt": puffy(m, m.group((0, .5, .55), parent=g), u.poly([(17, 1), (5, 16), (12, 16), (8, 29), (22, 12), (14.5, 12), (21, 1)]), E, .26, (.45, .8), glow=True, off=-.6)
    elif emb == "flame":
        puffy(m, m.group((0, .4, .55), parent=g), u.poly([(13, 0), (18, 8), (20, 5), (23, 15), (20, 25), (13, 30), (6, 25), (3, 15), (6, 9), (9, 12)]), E, .24, (.4,), glow=True, off=-1.0)
        puffy(m, m.group((0, -.6, .55), parent=g), u.poly([(13, 6), (17, 15), (18, 22), (13, 28), (8, 22), (9, 15)]), S("#ffd86b", light=.7), .24, (.8,), glow=True)
    elif emb == "flake":
        for j in range(3):
            a = m.group((0, .7, 0), parent=g, rot=[0, 0, 60 * j]); vol(m, a, (-.3, -3.5, .45), (.6, 7.0, .8), E, density=3, glow=True, edge=False, off=-.4)
            for sy in (1, -1):
                for sx in (1, -1): vol(m, m.group((0, sy * 1.9, 0), parent=a, rot=[0, 0, -sx * sy * 58 + (180 if sy < 0 else 0)]), (-.22, 0, .45), (.44, 1.5, .65), E, density=3, glow=True, edge=False, sides="flrt", off=-.4)
    else:
        lg = logo_tex(22); m.sprite(m.group((0, .6, .9), parent=g), lg, (-3.3, 3.3, 0), .3, .8)
    if emb in ("cross", "flake", "flame"):
        c = m.group((0, 1.2 if emb == "cross" else .7 if emb == "flake" else -.8, 1.35), parent=g, rot=[0, 0, 45], pulse=2.0); vol(m, c, (-.75, -.75, 0), (1.5, 1.5, .45), rim, density=3); vol(m, c, (-.5, -.5, .4), (1.0, 1.0, .4), E if emb != "cross" else S("#e8283c", light=.6), density=3, glow=True, off=-.3)
    if emb == "flame":
        f = flame_strip(((255, 250, 210, 255), (255, 190, 40, 255), (255, 90, 20, 255)), 9, 13)
        for k, x in enumerate((-3.4, 0, 3.4)): m.sprite(m.group((x, 5.9, 0), parent=g, pulse=7.0 + k, osc=[noise("z", 7, 3, k)]), f, (-1.3, 3.6, 0), .29, 0, edges=False)
    if emb == "flake":
        for k, (x, L) in enumerate(((-4.0, 1.8), (-2.2, 2.6), (0, 3.2), (2.2, 2.4), (4.0, 1.7))): prism(m, m.group((x, 5.7, 0), parent=g, rot=[0, 0, -x * 4]), L, .95, E, glow=False, tiers=SPIKE)
    return g


# ------------------------------------------------------------------ Schuhe
def half(m, o, g, frm, size, sh, *a, art=None, **k):
    """Schuhteil: außen dicker, innen bündig mit dem Bein. Dunkle Fuge innen, damit man zwei Schuhe sieht."""
    w = size[0]
    if abs(frm[0] + w / 2) > .01 or w <= 4.06: return vol(m, g, frm, size, sh, *a, art=art, **k)
    def seam(t, s):
        if art: art(t, s)
        if s in "fbt" and t.w > 4: x = 0 if (o > 0) != (s == "b") else t.w - 1; t.c[:, x] = [np.array(mix(c, (8, 8, 14, 255), .62), np.uint8) for c in t.c[:, x]]
    return vol(m, g, (-2.0 if o > 0 else -w / 2, frm[1], frm[2]), (w / 2 + 2.0, size[1], size[2]), sh, *a, art=seam, **k)


def shoes(m, upper, sole, accent, lace=None, style="sneaker", fur=None):
    neon = lace is not None and sum(abs(int(a) - int(b)) for a, b in zip(lace[:3], sole[4][:3])) < 120 and sole[3][0] < 90 and sole[3][2] > 200
    mid = S("#f4f4f8", light=.5) if upper[3][0] < 90 and not neon else sole if neon else S("#e4e6ee", light=.5); out = accent if style == "sneaker" and not neon else S("#1c1c22")
    for bone in ("legL", "legR"):
        o = 1 if bone == "legL" else -1; g = m.group((0, 0, 0), bone=bone); V = lambda *a_, **k_: half(m, o, *a_, **k_)
        def tread(t, s):
            if s in "fblr": t.c[-1, ::3] = out[0]
        if style == "sneaker":
            V(g, (-2.35, -12.7, -2.6), (4.7, .6, 6.5), out, density=3, art=tread); V(g, (-2.4, -12.1, -2.7), (4.8, .75, 6.5), mid, density=3, glow=neon, off=.4 if not neon else 0); V(g, (-2.2, -12.3, 3.8), (4.4, .75, .45), mid, density=3, glow=neon)
            def side(t, s):
                if s in "lr" and t.w > 12:
                    if s == "r": p = [(t.w * .06, t.h * .25), (t.w * .5, t.h * .75), (t.w * .95, t.h * .05), (t.w * .5, t.h * .98), (t.w * .2, t.h * .9)]
                    else: p = [(t.w * .94, t.h * .25), (t.w * .5, t.h * .75), (t.w * .05, t.h * .05), (t.w * .5, t.h * .98), (t.w * .8, t.h * .9)]
                    q = t.poly(p); t.c[q] = lit(accent, np.full((t.h, t.w), .8))[q]
                    for x in range(2, t.w - 1, 2): t.c[0, x] = upper[1]
            V(g, (-2.3, -11.35, -2.4), (4.6, 1.75, 4.6), upper, (-11.6, -8), 1.6, density=3, art=side)
            V(g, (-2.25, -11.35, 2.2), (4.5, 1.1, 1.65), upper, (-11.6, -9.6), 1.6, density=3, off=.2); V(g, (-2.0, -10.3, 2.0), (4.0, .4, 1.3), upper, density=3, off=.6)            # Zehenkappe
            V(g, (-2.32, -11.36, 3.0), (4.64, .5, 1.0), accent, density=3, sides="flr")
            V(g, (-2.35, -9.6, -2.45), (4.7, 1.15, 4.3), upper, (-11.6, -8), 1.6, density=3); V(g, (-2.5, -8.75, -2.55), (5.0, .6, 4.5), accent, density=3)
            tg = m.group((0, -9.7, 2.0), rot=[-24, 0, 0], bone=None, parent=g); vol(m, tg, (-1.35, -.8, -.2), (2.7, 2.7, .55), upper, density=3, off=.5); vol(m, tg, (-.7, 1.1, .32), (1.4, .7, .1), accent, density=3, sides="f")
            L = P(lace or (240, 240, 245, 255), light=.5)
            for k in range(3): vol(m, tg, (-1.5, -.65 + k * .62, .3), (3.0, .3, .18), L, density=3, edge=False, glow=neon, sides="flrt")
            for sx in (1, -1): vol(m, m.group((sx * .15, .1, .5), parent=tg, rot=[0, 0, -sx * 66]), (-.28, 0, 0), (.56, 1.05, .14), L, density=3, glow=neon, sides="fblrt")
            vol(m, g, (-.7, -11.2, -2.75), (1.4, 2.3, .4), accent, density=3, sides="blrt")
        else:
            army = fur is None; sh2 = [mix(c, (0, 0, 0, 255), .25) for c in upper]
            V(g, (-2.4, -12.75, -2.6), (4.8, .75, 6.6), sole, density=3, art=tread); V(g, (-2.45, -12.0, -2.65), (4.9, .4, 6.65), sh2, density=3)
            for z in (-2.3, -.5, 1.3, 3.0): V(g, (-2.5, -12.85, z), (5.0, .5, .8), sole, density=3, sides="lrfb", off=-.6)
            V(g, (-2.3, -11.7, -2.4), (4.6, 1.9, 4.6), upper, (-12, -6), 1.8, density=3); V(g, (-2.25, -11.7, 2.2), (4.5, 1.45, 1.6), upper, (-12, -9.6), 1.8, density=3, off=.2); vol(m, g, (-1.95, -10.3, 2.0), (3.9, .4, 1.2), upper, density=3, off=.7)
            def stitch(t, s):
                if s in "lr": t.c[:, t.w // 2] = upper[1]; t.c[1::3, t.w // 2 + 1] = accent[5]
            V(g, (-2.35, -9.8, -2.4), (4.7, 3.4 if not army else 4.0, 4.75), upper, (-12, -6), 1.8, density=3, art=stitch)
            for k in range(3 if not army else 4):
                y = -10.0 + k * 1.0; z = 2.35
                if army: vol(m, g, (-1.3, y, z), (2.6, .3, .25), S("#c8c0a0"), density=3, edge=False, sides="flrtd"); [vol(m, g, (sx * 1.35 - .2, y - .05, z), (.4, .4, .2), S("#9aa0ab"), sides="flrt") for sx in (1, -1)]
                elif k < 2:
                    V(g, (-2.5, y + .1 + k * .5, -2.55), (5.0, .65, 5.05), accent, density=3); vol(m, g, (o * 2.4 - (.0 if o > 0 else .3), y - .05 + k * .5, -.6), (.3, .95, 1.2), S("#e0aa3a", light=.6), density=3)
            if fur is not None:
                V(g, (-2.65, -6.7, -2.65), (5.3, 1.3, 5.3), fur, density=3, off=.2)
                rng = np.random.RandomState(4)
                for k in range(12):
                    side = k // 3; r = [0, 90, 180, 270][side]; q = m.group((0, -6.0, 0), parent=g, rot=[0, r, 0]); x = -1.7 + (k % 3) * 1.7; vol(m, m.group((x, 0, 2.55), parent=q, rot=[rng.randint(-14, 14), 0, rng.randint(-16, 16)]), (-.85, -.95, -.35), (1.7, 1.75, .75), fur, density=3, off=rng.choice([0, .5]), edge=False, sides="flrtd")
            else: V(g, (-2.5, -6.0, -2.55), (5.0, .55, 5.05), sh2, density=3); vol(m, g, (o * 2.35 - (0 if o > 0 else .9), -9.2, -1.0), (.9, 1.8, 2.0), sh2, density=3); vol(m, g, (o * 2.45 - (0 if o > 0 else 1.0), -7.7, -1.1), (1.0, .55, 2.2), accent, density=3)
    return m


def rocket_boots(m, body, stripe, flame):
    dk = S("#24262e")
    for k, bone in enumerate(("legL", "legR")):
        o = 1 if k == 0 else -1; g = m.group((0, 0, 0), bone=bone); V = lambda *a_, **k_: half(m, o, *a_, **k_)
        def panel(t, s):
            if s in "fblr" and t.h > 6 and t.w > 6:
                t.c[t.h // 2, :] = body[1]; t.c[t.h // 2 + 1, :] = body[6]
                for x, y in ((1, 1), (t.w - 2, 1), (1, t.h - 2), (t.w - 2, t.h - 2)): t.c[y, x] = body[0]
        V(g, (-2.4, -12.8, -2.6), (4.8, .8, 6.6), dk, density=3); V(g, (-2.35, -12.0, -2.5), (4.7, 2.0, 4.7), body, (-12, -6), 1.8, density=3, art=panel); V(g, (-2.3, -12.0, 2.2), (4.6, 1.5, 1.7), stripe, density=3); V(g, (-2.0, -10.6, 2.0), (4.0, .5, 1.3), stripe, density=3, off=.6)
        V(g, (-2.35, -10.0, -2.4), (4.7, 3.4, 4.75), body, (-12, -6), 1.8, density=3, art=panel); V(g, (-2.55, -7.0, -2.6), (5.1, .8, 5.15), stripe, density=3); V(g, (-2.5, -8.4, -2.55), (5.0, .35, 5.05), P(flame[1]), density=3, glow=True, edge=False)
        vol(m, g, (-.9, -9.9, 2.3), (1.8, 1.4, .4), dk, density=3); vol(m, g, (-.55, -9.55, 2.65), (1.1, .7, .12), P(flame[1]), density=3, glow=True, sides="f")
        j = m.group((o * 3.2, 0, 0), parent=g)
        for a in (0, 45): vol(m, m.group((0, 0, 0), parent=j, rot=[0, a, 0]), (-.95, -11.0, -.95), (1.9, 4.2, 1.9), stripe if a == 0 else body, (-11.2, -6), 1.8, density=3)
        vol(m, j, (-.7, -6.8, -.7), (1.4, .7, 1.4), body, density=3); vol(m, j, (-.4, -6.1, -.4), (.8, .6, .8), stripe, density=3); vol(m, j, (-.75, -11.5, -.75), (1.5, .6, 1.5), dk, density=3); vol(m, j, (-1.05, -12.0, -1.05), (2.1, .6, 2.1), dk, density=3)
        for z in (1, -1): vol(m, m.group((0, -10.6, z * 1.0), parent=j, rot=[z * 18, 0, 0]), (-.15, -.9, -.3 if z > 0 else -.9), (.3, 2.2, 1.2), stripe, density=3)
        f = m.group((0, -11.8, 0), parent=j, pulse=9.0, osc=[noise("x", 8, 6, k, move=2), noise("z", 6, 7, k + 1)], moveRot=[-25, 0, 0]); t = IT.flame_tex(*flame, w=10, h=18); t.c = t.c[::-1].copy(); t.e = t.e[::-1].copy()
        for a in range(3): m.sprite(m.group((0, 0, 0), parent=f, rot=[0, 60 * a, 0]), t, (-1.4, 0, 0), .28, 0, edges=False)
        shine(m, m.group((0, -.8, 0), parent=f), softglow(14, flame[1], 110), 5.0, 1)
    return m


# ------------------------------------------------------------------ Rücken
def balloons(m, cols, shape="round"):
    root = m.group((0, -4, -2.6)); vol(m, root, (-.9, -.9, -.6), (1.8, 1.8, .9), S("#d9d9e0")); R = S("#ffd228", light=.6)
    for sx in (1, -1): vol(m, m.group((sx * .3, 0, -.6), parent=root, rot=[0, 0, sx * -22]), (0 if sx > 0 else -1.7, -.6, -.35), (1.7, 1.2, .5), R, density=3); vol(m, m.group((sx * .3, -.4, -.5), parent=root, rot=[0, 0, sx * 24], osc=[noise("z", 9, .9, sx)]), (-.35, -2.6, -.2), (.7, 2.6, .25), R, density=3)
    for k, (dx, dy, dz) in enumerate([(-5.4, 15, -3.2), (.2, 18.5, -5.2), (5.6, 14.6, -2.8), (-2.2, 11.6, -7.0), (3.4, 11, -7.4)][:len(cols)]):
        L = math.sqrt(dx * dx + dy * dy + dz * dz)
        p = m.group((0, 0, -.4), parent=root, rot=[round(-deg(math.asin(-dz / L)), 1), 0, round(-deg(math.atan2(dx, dy)), 1)], osc=[noise("z", 5, .45, k * 1.7, move=3), noise("x", 4, .4, k * 2.3, move=3)], moveRot=[-20, 0, 0])
        vol(m, p, (-.07, 0, -.07), (.14, L, .14), S("#e8e8f0"), sides="fblr", edge=False); sh = S(cols[k], light=.65)
        q = m.group((0, L, 0), parent=p, osc=[noise("y", 25, .3, k)], bob={"amp": .3, "speed": round(.8 + k * .13, 2)})
        vol(m, q, (-.55, -.5, -.55), (1.1, .5, 1.1), sh, off=-.5, density=3); vol(m, q, (-.35, -.05, -.35), (.7, .5, .7), sh, density=3)
        if shape == "heart":
            t = Tex(23, 20); h = t.ellipse(6.2, 6.4, 6.2, 6.4) | t.ellipse(16.8, 6.4, 6.2, 6.4) | t.poly([(.7, 9), (22.3, 9), (11.5, 20)])
            def art(t, q): t.put((t.rect(5, 4, 3, 2) | t.rect(5, 6, 2, 2)) & q, W)
            puffy(m, m.group((0, 3.2, 0), parent=q), h, sh, .31, (.7, 1.3, 1.75, 2.0), art=art, k=2.8)
        else:
            r = 3.0; ball(m, q, (0, 3.5, 0), r, sh, 7, 4.2, squash=1.12)
            for z in (1, -1): vol(m, q, (-1.7, 4.7, z * 2.05 - (0 if z > 0 else .28)), (.9, 1.3, .28), S("#ffffff"), sides="fblrt", density=3); vol(m, q, (-.6, 5.4, z * 2.0 - (0 if z > 0 else .28)), (.5, .5, .28), S("#ffffff"), sides="fblrt", density=3)
    return root


def gift_sack(m, cloth, cord, gifts):
    cl = S("#c0322f", light=.55); fur = S("#f6f6fa", light=.5); g = m.group((0, -2.0, -2.2), osc=[noise("z", 1.0, .5, move=3), osc("x", .2, 8, move=2)]); Y = (-11.4, -1)
    def folds(t, s):
        if s in "fblr":
            for x in range(3, t.w, 7): t.c[:, x] = [np.array(mix(c, cl[0], .35), np.uint8) for c in t.c[:, x]]; t.c[:, min(t.w - 1, x + 1)] = [np.array(mix(c, cl[6], .25), np.uint8) for c in t.c[:, min(t.w - 1, x + 1)]]
    for y, h, w, d in ((-11.4, .9, 6.4, 4.2), (-10.5, 1.3, 8.6, 5.8), (-9.2, 3.4, 9.6, 6.6), (-5.8, 1.7, 8.8, 6.0), (-4.1, 1.1, 7.2, 4.9)):
        c = max(.8, w * .14); vol(m, g, (-w / 2, y, -3.3 - (d - 2 * c) / 2), (w, h, d - 2 * c), cl, Y, 2.6, density=3, art=folds, edge=False); vol(m, g, (-w / 2 + c, y, -3.3 - d / 2), (w - 2 * c, h, d), cl, Y, 2.6, density=3, art=folds, edge=False)
    vol(m, g, (-3.2, -3.0, -5.5), (6.4, .8, 4.4), cord, density=3)
    for k in range(10):                                                    # weißer Fellrand
        a = k * math.pi / 5; vol(m, m.group((math.sin(a) * 3.3, -1.5, -3.3 + math.cos(a) * 2.2), parent=g, rot=[14 * math.cos(a), deg(a), 0]), (-1.25, -.9, -.6), (2.5, 1.9, 1.2), fur, density=3, off=.3 * (k % 2), edge=False)
    vol(m, g, (-2.9, -1.2, -5.0), (5.8, .4, 3.6), S("#5a1a1a"), sides="t")
    for sx in (1, -1): b = m.group((sx * .4, -2.6, -5.6), parent=g, rot=[0, 0, sx * -24]); vol(m, b, (0 if sx > 0 else -2.0, -.7, -.35), (2.0, 1.4, .6), cord, density=3); vol(m, m.group((sx * .4, -2.8, -5.6), parent=g, rot=[0, 0, sx * 18], osc=[noise("z", 7, .9, sx)]), (-.35, -2.8, -.2), (.7, 2.8, .3), cord, density=3)
    vol(m, g, (-.6, -3.2, -6.0), (1.2, 1.2, .8), cord, density=3)
    for k, (x, y, z, s) in enumerate([(-1.9, -.2, -3.0, 3.1), (1.8, -.2, -2.4, 2.8), (.9, -.5, -4.4, 2.4)]):
        c, rib = gifts[k]
        def wrap(t, s_, c=c, rib=rib, k=k):
            yy, xx = np.mgrid[0:t.h, 0:t.w]; q = ((xx + yy) % 5 == 0) if k == 0 else (xx % 4 == 1) & (yy % 4 == 1) if k == 1 else (yy % 4 == 0); t.c[q] = c[6]; a = t.w // 2 - 1; t.c[:, a:a + 3] = rib[4]; t.c[:, a] = rib[5]
            if s_ in "td": t.c[t.h // 2 - 1:t.h // 2 + 2, :] = rib[4]
        q = m.group((x, y, z), parent=g, rot=[k * 9 - 8, k * 25, -12 + k * 12], osc=[noise("z", 3, .7, k, move=5)]); vol(m, q, (-s / 2, -.6, -s / 2), (s, s - .5, s), c, density=3, art=wrap); vol(m, q, (-s / 2 - .15, s - 1.2, -s / 2 - .15), (s + .3, .7, s + .3), c, density=3, art=wrap, off=.6)
        for sx in (1, -1):
            for zz in (0, 90): vol(m, m.group((0, s - .5, 0), parent=q, rot=[0, zz, sx * 34]), (0 if sx > 0 else -1.2, 0, -.35), (1.2, .55, .7), rib, density=3)
    c = m.group((-3.0, -.8, -4.4), parent=g, rot=[-10, 0, 16]); stick3d(m, c, S("#f8f8fc", light=.3), S("#e0203a"), .62, 5.0, 1.15)
    bear = m.group((3.0, .1, -3.9), parent=g, rot=[-8, 24, -12], osc=[noise("z", 6, .8, 2), noise("y", 10, .5)]); F = S("#a8713e"); pillow(m, bear, (-1.35, -.4, -1.1), (2.7, 2.4, 2.2), F, .25, front=face(F, iris=(60, 40, 30, 255), muzzle=S("#e8c9a0"), nose=(50, 30, 24, 255), blush=None, mouth=None, ey=.24, eh=.3, ew=.18), caps="tl")
    for sx in (1, -1): vol(m, bear, (sx * 1.1 - .55, 1.8, -.4), (1.1, 1.0, .7), F, density=3); vol(m, bear, (sx * 1.1 - .28, 2.0, .28), (.56, .55, .08), S("#e8c9a0"), sides="f", density=3)
    st = m.group((0, -5.8, 0), rot=[0, 0, 40]); vol(m, st, (-.65, -7.4, 2.15), (1.3, 14.6, .3), cord, density=3)
    return g


def stick3d(m, g, a, b, w, L, R):
    """Zuckerstange: gerader Stab und runder Haken aus Gliedern, Streifen laufen durch."""
    def st(off):
        def art(t, s):
            if s in "fblr": yy, xx = np.mgrid[0:t.h, 0:t.w]; q = ((xx + yy + off) % 7) < 3; t.c[q] = lit(b, np.full((t.h, t.w), SIDE[s] * .8))[q]; z = ((xx + yy + off) % 7) == 5; t.c[z] = b[5]
        return art
    vol(m, g, (-w / 2, -L * .45, -w / 2), (w, L * 1.1, w), a, density=3, art=st(0), off=.4, edge=False); n = 6; par = m.group((0, L * .65, 0), parent=g); s = math.pi * R / n
    for i in range(n): par = m.group((0, 0 if i == 0 else s, 0), parent=par, rot=[180 / n * (.5 if i == 0 else 1), 0, 0]); vol(m, par, (-w / 2, -.12, -w / 2), (w, s + .24, w), a, density=3, art=st(i * 2), off=.4, edge=False)


def boombox(m, body, light):
    g = m.group((0, -2.2, -2.1), osc=[osc("z", 1.6, 4.0), osc("x", .8, 8.0, .5)]); ch = S("#b4bac8", light=.6); dk = S("#17181e"); X = (light[4], light[5], S("#2ef2ff")[4], S("#ffd228")[4])
    pillow(m, g, (-6.2, -7.4, -3.2), (12.4, 6.6, 3.0), body, .35, caps="td")
    for y in (-7.5, -1.0): vol(m, g, (-6.35, y, -3.35), (12.7, .45, 3.3), ch, density=3)
    for sx in (1, -1):
        for j in range(4): vol(m, g, (sx * 6.2 - (0 if sx > 0 else .3), -6.5 + j * 1.3, -2.8), (.3, .6, 2.2), dk, density=3)
    for sx in (1, -1):
        N = 27; t = Tex(N, N); c = N / 2; yy, xx = np.mgrid[0:N, 0:N]; r = np.hypot(xx + .5 - c, yy + .5 - c) / c; v = 1.4 - (xx + yy) / N * 1.6
        for lo, hi, sh, gl in ((.84, 1.0, ch, 0), (.70, .84, dk, 0), (.60, .70, light, 1), (.26, .60, S("#3a3c46"), 0), (0, .26, ch, 0)): q = (r >= lo) & (r < hi); t.c[q] = lit(sh, v if not gl else v * .3)[q]; t.e[q] = bool(gl)
        q = (r > .3) & (r < .58) & ((r * 13).astype(int) % 2 == 0); t.c[q] = dk[3]
        q = m.group((sx * 3.95, -4.2, -3.55), parent=g, bob={"amp": .1, "speed": 8.0}, pulse=8.0); m.sprite(q, t, (-2.5, 2.5, 0), 5.0 / N, .5, edges=False); vol(m, q, (-1.5, -1.5, -.4), (3.0, 3.0, .3), ch, sides="lrtd", density=3); c2 = m.group((0, 0, -.25), parent=q, bob={"amp": .08, "speed": 16.0}); vol(m, m.group((0, 0, 0), parent=c2, rot=[0, 0, 45]), (-.5, -.5, -.35), (1.0, 1.0, .5), ch, density=3)
    def deck(t, s):
        if s != "b": return
        t.put(t.rect(1, 1, t.w - 2, t.h - 2), dk[2])
        for x in (3, t.w - 6): t.put(t.ellipse(x + 1.5, t.h / 2, 2, 2), ch[5]); t.put(t.rect(x + 1, t.h // 2 - 1, 1, 2), dk[0])
        t.put(t.rect(1, 1, t.w - 2, 1), light[4], glow=True)
    vol(m, g, (-1.35, -5.0, -3.5), (2.7, 1.9, .4), ch, density=4, art=deck)
    for i in range(6):                                                      # springender Equalizer
        h = (1.0, 1.7, 1.3, 2.0, 1.2, .8)[i]; e = m.group((-1.2 + i * .48, -7.0, -3.35), parent=g, bob={"amp": .22, "speed": 6.0 + (i * 5 % 4)}, pulse=5.0 + i); vol(m, e, (-.17, 0, -.12), (.34, h * .85, .24), P(X[i % 4]), glow=True, sides="blrt", density=3, edge=False)
    for i in range(5): vol(m, g, (-2.2 + i * .95, -.55, -2.6), (.65, .5, .7), P(X[i % 4]) if i in (1, 3) else ch, density=3)
    for sx in (1, -1): vol(m, g, (sx * 4.7 - .4, -.6, -2.1), (.8, 2.2, .8), ch, density=3)
    vol(m, g, (-5.1, 1.4, -2.25), (10.2, 1.0, 1.1), dk, density=3); vol(m, g, (-2.6, 1.3, -2.35), (5.2, 1.2, 1.3), body, density=3)
    an = m.group((5.4, -.6, -1.6), parent=g, rot=[-12, 0, -28], osc=[noise("z", 4, 3)]); vol(m, an, (-.12, 0, -.12), (.24, 5.2, .24), ch, sides="fblr"); vol(m, an, (-.3, 5.1, -.3), (.6, .6, .6), light, glow=True, density=3)
    for k in range(3): n = m.group((-4 + k * 4, 2.5, -2.4), parent=g); f = m.group((0, 0, 0), parent=n, fall={"dist": 7.0, "speed": -1.8, "phase": k / 3}, osc=[noise("z", 16, 1.2, k), noise("y", 40, .7, k)]); o_note(m, m.group((0, 0, 0), parent=f, scale=.5), type("C", (), {"pal": (X[k],)}), k)
    return g


# ------------------------------------------------------------------ Hand: lange Waffen
def scythe3d(m, g, pal):
    shaft, blade, edge, gm = pal; gold = [mix(c, edge[4], .2) for c in S("#6a6480", light=.6)]; dark = blade[3][0] < 200
    gold = gold if dark else S("#f0c14b", light=.6)
    for k in range(9): a = math.sin(k * .8) * .22; vol(m, m.group((0, -7.6 + k * 2.6, a), parent=g, rot=[math.cos(k * .8) * 4, 0, 0]), (-.48, 0, -.48), (.96, 2.75, .96), shaft, density=3, edge=False)
    for y in (-7.9, -4.6, 1.8, 5.0, 14.8): vol(m, g, (-.72, y, -.72), (1.44, .6, 1.44), gold, density=3)
    prism(m, m.group((0, -8.0, 0), parent=g, rot=[180, 0, 0]), 1.8, 1.0, gold, glow=False)
    h = m.group((0, 16.4, 0), parent=g); vol(m, h, (-.95, -1.2, -1.2), (1.9, 2.6, 2.4), gold, density=3)
    for sx in (1, -1): vol(m, m.group((sx * .95, .1, 0), parent=h, rot=[45, 0, 0], pulse=2.0), (-.2, -.7, -.7), (.4, 1.4, 1.4), gm, density=3, glow=True, off=-.3)
    vol(m, m.group((0, .8, -1.0), parent=h, rot=[-30, 0, 0]), (-.4, -.5, -2.6), (.8, 1.0, 2.7), blade, density=3); vol(m, m.group((0, 2.1, -3.2), parent=h, rot=[-50, 0, 0]), (-.3, -.35, -1.8), (.6, .7, 2.0), blade, density=3)
    par, L = m.group((0, .3, 1.0), parent=h, rot=[-16, 0, 0]), 2.15
    for i, w in enumerate((2.9, 3.0, 2.8, 2.45, 2.0, 1.45, .85)):
        if i: par = m.group((0, 0, L), parent=par, rot=[13 + i, 0, 0])
        vol(m, par, (-.36, -.15, -.15), (.72, w * .55, L + .5), blade, (-1.5, 1.6), 2.4, density=3, edge=False); vol(m, par, (-.24, -w * .45, -.15), (.48, w * .45, L + .5), blade, (-1.8, 1.4), 2.2, density=3, off=1.2, edge=False); vol(m, par, (-.13, -w * .45 - .4, -.1), (.26, .5, L + .2), edge, density=3, glow=True, edge=False)
        if i in (1, 3, 5): vol(m, par, (-.42, w * .12, .5), (.84, .3, 1.1), edge, density=3, glow=True, edge=False)
        if i == 0: vol(m, m.group((0, w * .5, 1.0), parent=par, rot=[-28, 0, 0]), (-.25, -.3, -.4), (.5, 1.5, .8), blade, density=3)
    if dark:                                                               # aufsteigende Seelen
        for k in range(3):
            f = m.group((0, 0, 3.0 + k * 3.2), parent=h, fall={"dist": 6.0, "speed": -1.4, "phase": k / 3}, osc=[noise("y", 40, .7, k), noise("z", 14, .9, k)], pulse=2.0 + k); s = m.group((0, -2, 0), parent=f); vol(m, s, (-.5, 0, -.5), (1.0, 1.0, 1.0), gm, glow=True, density=3, alpha=200); vol(m, s, (-.32, 1.0, -.32), (.64, .7, .64), gm, glow=True, density=3, alpha=130); vol(m, s, (-.16, 1.7, -.16), (.32, .6, .32), gm, glow=True, density=3, alpha=80)
    return g


def trident3d(m, g, pal):
    sh, orb = pal; gold = S("#e8c060", light=.6)
    def coil(t, s):
        if s in "fblr": yy, xx = np.mgrid[0:t.h, 0:t.w]; t.c[(yy + xx) % 9 == 0] = sh[1]; t.c[(yy + xx) % 9 == 1] = sh[6]
    vol(m, g, (-.5, -7.8, -.5), (1.0, 17.5, 1.0), sh, (-8, 10), 1.2, density=3, art=coil, edge=False)
    for y in (-8.2, -3.0, 2.4, 6.0): vol(m, g, (-.75, y, -.75), (1.5, .6, 1.5), gold, density=3)
    for k in range(5): vol(m, g, (-.62, -2.2 + k * .85, -.62), (1.24, .4, 1.24), S("#2a4a5a"), density=3, edge=False)
    h = m.group((0, 9.8, 0), parent=g); vol(m, h, (-.8, -.7, -1.3), (1.6, 1.7, 2.6), gold, density=3)
    for sx in (1, -1): vol(m, m.group((sx * .85, .15, 0), parent=h, rot=[45, 0, 0], pulse=2.2), (-.25, -.65, -.65), (.5, 1.3, 1.3), orb, glow=True, density=3, off=-.4)
    def prong(p, L, w):
        for a, b, f in ((0, .5, 1.0), (.5, .72, 1.25), (.72, .86, .8), (.86, 1.0, .35)): vol(m, p, (-.38 * min(1, f), L * a, -w * f / 2), (.76 * min(1, f), L * (b - a), w * f), sh, (0, L), 2.0, density=3, off=.4, edge=False); vol(m, p, (-.14, L * a, -w * f / 2 - .22), (.28, L * (b - a), w * f + .44), sh, (0, L), 1.0, density=3, off=2.0, edge=False)
        vol(m, p, (-.42, L * .1, -.14), (.84, L * .6, .28), orb, glow=True, density=3, sides="lr", edge=False)
        for sz in (1, -1): vol(m, m.group((0, L * .6, sz * w * .5), parent=p, rot=[sz * 130, 0, 0]), (-.2, 0, -.2), (.4, 1.3, .4), sh, density=3, off=1)
    prong(m.group((0, .9, 0), parent=h), 7.0, 1.25)
    for sz in (1, -1):
        a = m.group((0, .2, sz * 1.0), parent=h, rot=[sz * 68, 0, 0]); vol(m, a, (-.5, 0, -.5), (1.0, 1.8, 1.0), sh, density=3); b = m.group((0, 1.6, 0), parent=a, rot=[-sz * 34, 0, 0]); vol(m, b, (-.48, 0, -.48), (.96, 1.5, .96), sh, density=3); prong(m.group((0, 1.3, 0), parent=b, rot=[-sz * 40, 0, 0]), 4.6, 1.0)
    wt = P((120, 235, 255), light=.7)
    for k in range(5): o = m.group((0, 7 + k * 1.9, 0), parent=g, rot=[0, 72 * k, 12], spin=80 - k * 9); vol(m, m.group((2.4, 0, 0), parent=o, rot=[45, 0, 45], bob={"amp": .5, "speed": 1.2 + k * .2}), (-.24, -.24, -.24), (.48, .48, .48), wt, glow=True, density=3)
    lay(m, m.group((0, 8.6, 0), parent=g), ring_plane(40, [(.80, .9, wt[4], 190), (.9, 1.0, wt[6], 230)]), 2.4, tilt=(14, 8), spin=70)
    return g


def cane3d(m, g, pal):
    a, b = pal; stick3d(m, g, a, b, 1.35, 9.0, 2.5); bow = m.group((0, 4.0, 0), parent=g, osc=[noise("z", 4, .8)]); G = S("#2f9a4a", light=.55); R = S("#e0203a", light=.6)
    for sx in (1, -1):
        for k, r in enumerate((62, 112)): lf = m.group((sx * .5, 0, 0), parent=bow, rot=[0, sx * -20, -sx * r]); vol(m, lf, (-.75, 0, -.2), (1.5, 2.0, .4), G, density=3); vol(m, lf, (-.45, 2.0, -.15), (.9, .7, .3), G, density=3); vol(m, lf, (-.08, .1, .18), (.16, 2.0, .08), G, sides="f", off=-2)
    for x, y, z in ((0, .4, .75), (-.55, -.3, .75), (.55, -.35, .75)): ball(m, bow, (x, y, z), .5, R, 3, 3, density=3)
    return g


# ------------------------------------------------------------------ Gesicht
FZ = 4.62


def shades_face(m, frame, lens, shine_=W, gold=False):
    g = m.group((0, 0, 0)); au = frame[0] > 150; fs = P(frame, light=.6) if au else S("#26262c", light=.4); t = Tex(34, 11)
    q = t.poly([(1, 0), (15, 0), (15, 4), (13, 8), (11, 10), (5, 10), (3, 8), (1, 5)]); q = q | q[:, ::-1]; yy, xx = np.mgrid[0:11, 0:34]; ls = S("#3a2c14", light=.5) if au else S("#0e0e14", light=.16)
    t.c[q] = lit(ls, 2.6 - yy / 10 * 4.2)[q]
    for x0 in (3, 21): t.put((t.rect(x0 + 1, 2, 2, 2) | t.rect(x0 + 3, 4, 2, 2) | t.rect(x0 + 5, 6, 2, 2)) & q, W, glow=True); t.put(t.rect(x0 + 5, 2, 2, 2) & q, W, glow=True)
    e = q & ~erode(q); t.c[e] = np.array(fs[2] if not au else fs[4], np.uint8); m.sprite(g, t, (-4.25, 5.5, FZ), .25, .5)
    vol(m, g, (-4.55, 5.15, FZ - .35), (9.1, .55, .85), fs, density=4); vol(m, g, (-.6, 4.4, FZ - .3), (1.2, .8, .75), fs, density=4)
    for sx in (1, -1): vol(m, g, (4.5 if sx > 0 else -4.95, 4.85, .4), (.45, .6, 4.5), fs, density=4); vol(m, g, (4.5 if sx > 0 else -4.95, 4.0, .1), (.45, 1.2, .7), fs, density=4); vol(m, g, (sx * 4.35 - .3, 4.85, FZ - .2), (.6, .5, .8), S("#f0c14b", light=.6) if not au else S("#ffffff"), density=4)
    return g


def visor(m, body, light):
    g = m.group((0, 0, 0), pulse=2.4); ch = [mix(c, W, .3) for c in body]
    vol(m, g, (-4.7, 3.7, -4.7), (9.4, 2.1, 9.4), body, density=3, sides="blr"); vol(m, g, (-4.75, 4.6, -4.75), (9.5, .3, 9.5), light, density=3, glow=True, sides="blr", edge=False)
    def hud(t, s):
        if s != "f": return
        yy, xx = np.mgrid[0:t.h, 0:t.w]; t.c[:] = lit(light, 1.4 - yy / t.h * 3.2); t.e[:] = True; t.c[yy % 2 == 1] = [np.array(mix(c, light[0], .28), np.uint8) for c in t.c[yy % 2 == 1]]
        d = light[0]; c = t.w // 2; y = t.h // 2; t.put((t.rect(c - 4, y, 3, 1) | t.rect(c + 2, y, 3, 1) | t.rect(c, y - 2, 1, 1) | t.rect(c, y + 2, 1, 1)), W, glow=True)
        for x in range(2, 8, 2): t.put(t.rect(x, t.h - 2 - x // 2, 1, x // 2), W, glow=True)
        t.put(t.rect(t.w - 8, 2, 5, 1) | t.rect(t.w - 8, 4, 3, 1), W, glow=True); t.put(t.poly([(0, 0), (4, 0), (0, 4)]), W, glow=True)
    vol(m, g, (-3.9, 3.75, 4.6), (7.8, 2.1, .7), light, density=4, art=hud); vol(m, g, (-4.6, 5.75, 4.3), (9.2, .6, 1.25), body, density=3); vol(m, g, (-4.4, 3.25, 4.3), (8.8, .55, 1.15), body, density=3); vol(m, g, (-1.0, 2.8, 4.5), (2.0, .5, .9), ch, density=3); vol(m, g, (-1.3, 6.2, 4.5), (2.6, .35, .7), ch, density=3)
    for sx in (1, -1):
        vol(m, m.group((sx * 3.9, 0, 4.95), parent=g, rot=[0, sx * 40, 0]), (0 if sx > 0 else -1.2, 3.6, -.3), (1.2, 2.3, .7), ch, density=3)
        e = m.group((sx * 4.75, 4.75, -.2), parent=g); vol(m, e, (0 if sx > 0 else -1.0, -1.7, -1.3), (1.0, 3.4, 2.6), body, density=3); vol(m, e, (0 if sx > 0 else -.9, -1.3, -1.7), (.9, 2.6, 3.4), body, density=3); vol(m, m.group((sx * 1.0, 0, 0), parent=e, rot=[45, 0, 0]), (-.12, -.7, -.7), (.24, 1.4, 1.4), light, glow=True, density=3)
        if sx > 0: a = m.group((.5, 1.6, -.6), parent=e, rot=[-18, 0, -8], osc=[noise("x", 4, 2)]); vol(m, a, (-.15, 0, -.15), (.3, 3.6, .3), ch, sides="fblr"); vol(m, a, (-.3, 3.5, -.3), (.6, .6, .6), light, glow=True, density=3)
    return g


def gentleman(m):
    g = m.group((0, 0, 0)); H = S("#5a3622", light=.5); au = S("#f0c14b", light=.65)
    for sx in (1, -1):                                                      # gezwirbelter Schnurrbart
        par = m.group((sx * .1, 1.9, FZ), parent=g, rot=[0, 0, sx * -16], osc=[noise("z", 2, .9, sx)])
        for i, (l, h, r) in enumerate(((1.4, 1.5, 0), (1.2, 1.25, 16), (1.0, .9, 34), (.8, .6, 46), (.6, .42, 50))):
            if i: par = m.group((sx * prev, 0, 0), parent=par, rot=[0, 0, sx * r])
            vol(m, par, (0 if sx > 0 else -l - .1, -h / 2, -.35), (l + .1, h, .95 - i * .1), H, density=4, edge=False, off=.3); prev = l
    N = 24; t = Tex(N, N); c = N / 2; yy, xx = np.mgrid[0:N, 0:N]; r = np.hypot(xx + .5 - c, yy + .5 - c) / c; q = (r <= 1) & (r > .76); t.c[q] = lit(au, 1.8 - (xx + yy) / N * 2.2)[q]; q = r <= .76; t.c[q] = (205, 232, 255, 70); t.put(t.poly([(6, 14), (14, 6), (17, 7), (7, 17)]) & (r < .74), (255, 255, 255, 170))
    mo = m.group((-1.95, 4.1, FZ + .25), parent=g); m.sprite(mo, t, (-1.75, 1.75, 0), 3.5 / N, .5, edges=False); vol(m, mo, (-1.95, -.25, -.4), (.4, .5, .7), au, density=4)
    ch = m.group((-1.5, -.8, .05), parent=mo, rot=[0, 0, -16], osc=[noise("z", 6, .8)])
    for i in range(7): vol(m, m.group((0, -.55 * i, 0), parent=ch, rot=[0, 90 * (i % 2), 0]), (-.16, -.5, -.07), (.32, .42, .14), au, density=4, edge=False)
    for sx in (1, -1): bw = m.group((0, -.75, FZ - .5), parent=g); vol(m, m.group((sx * .3, 0, 0), parent=bw, rot=[0, 0, sx * 8]), (0 if sx > 0 else -1.8, -.75, -.3), (1.8, 1.5, .8), S("#1e1e26"), density=4)
    vol(m, g, (-.45, -1.25, FZ - .85), (.9, 1.0, 1.0), S("#c8283a"), density=4)
    return g


def ninja_mask(m, cloth, trim):
    g = m.group((0, 0, 0))
    def fold(t, s):
        yy, xx = np.mgrid[0:t.h, 0:t.w]; w = (yy * 1.0 + np.sin(xx * .35) * 1.4).astype(int) % 5; t.c[w == 0] = cloth[1]; t.c[w == 1] = cloth[5]
    vol(m, g, (-4.7, -.2, -4.7), (9.4, 2.9, 9.4), cloth, density=3, art=lambda t, s: fold(t, s) if s in "fblr" else None); vol(m, g, (-4.85, 2.35, -4.85), (9.7, .6, 9.7), trim, density=3); vol(m, g, (-1.0, 1.0, 4.6), (2.0, 1.9, .7), cloth, density=3, off=.5)
    vol(m, g, (-4.72, 5.6, -4.72), (9.44, 1.5, 9.44), trim, density=3, sides="fblrt" if False else "fblr", art=lambda t, s: fold2(t, trim)); st = S("#aab0bc", light=.6)
    def plate(t, s):
        if s == "f": t.put(t.line([(3, 4), (t.w - 5, 2)], 1) | t.line([(t.w - 9, 5), (t.w - 4, 4)], 1), st[1]); [t.put(t.rect(x, y, 1, 1), st[0]) for x in (1, t.w - 2) for y in (1, t.h - 2)]
    vol(m, g, (-2.6, 5.55, 4.65), (5.2, 1.6, .4), st, density=4, art=plate)
    k = m.group((0, 6.2, -4.8), parent=g, osc=[noise("x", 10, 1.4, move=1.5), noise("z", 5, 1.0, 1.1)], moveRot=[25, 0, 0]); vol(m, k, (-.9, -.9, -.8), (1.8, 1.8, 1.0), trim, density=3)
    for sx in (1, -1):
        par = m.group((sx * .5, -.3, -.4), parent=k, rot=[12, 0, sx * 18])
        for j, l in enumerate((2.2, 2.0, 1.8)):
            if j: par = m.group((0, -prev, 0), parent=par, moveRot=[12, 0, 0], osc=[noise("x", 9 + j * 3, .9, sx - j * .8, move=2), noise("z", 6, .7, sx - j)])
            vol(m, par, (-.65, -l, -.15), (1.3, l + .05, .3), trim, density=3, edge=False, off=.3 - j * .3); prev = l
    return g


def fold2(t, sh):
    yy, xx = np.mgrid[0:t.h, 0:t.w]; w = (yy + np.sin(xx * .3 + 1) * 1.2).astype(int) % 4; t.c[w == 0] = sh[2]


def clown_nose(m):
    g = m.group((0, 2.3, 5.2), osc=[noise("x", 3, 1.6)], bob={"amp": .05, "speed": 2.4}); R = S("#ff2b3a", light=.6); ball(m, g, (0, 0, 0), 1.35, R, 5, 3.4, density=3); vol(m, g, (-.75, .4, .9), (.5, .5, .2), S("#ffffff"), sides="flrt", density=3); h = m.group((0, 0, 0))
    for sx in (1, -1):
        t = Tex(12, 12); q = t.ellipse(6, 6, 6, 6); t.put(q, (255, 130, 140, 120)); t.put(t.ellipse(6, 6, 3.6, 3.6), (255, 100, 120, 150)); m.sprite(m.group((sx * 3.0, 1.9, FZ), parent=h), t, (-.8, .8, 0), 1.6 / 12, 0, edges=False)
        for k, (c, y, z) in enumerate((("#ff4a5c", 6.1, .4), ("#ffb02e", 4.6, 1.3), ("#3ea0ff", 4.4, -.9), ("#4ad06b", 5.9, -1.6), ("#c77dff", 3.0, .1))): ball(m, m.group((sx * 5.0, y, z), parent=h, osc=[noise("z", 5, 1.2, k + sx)]), (0, 0, 0), 1.35, S(c, light=.55), 3, 2.6, density=2)
    return g


# ------------------------------------------------------------------ Tücher
def bandana(m, cloth, dots, neck=False):
    D = P(dots, light=.3); dk = [mix(c, (0, 0, 0, 255), .2) for c in cloth]
    def pais(t, s):
        """Bandana-Muster: Tropfen, Punkte und eine Zierkante."""
        if t.w < 6 or t.h < 4: return
        for x in range(2, t.w, 8):
            y = t.h // 2 - 1 + (x // 8 % 2)
            for dx, dy in ((0, 0), (1, 0), (1, 1), (0, 1), (2, -1), (-1, 0)): 
                if 0 <= x + dx < t.w and 0 <= y + dy < t.h: t.c[y + dy, x + dx] = dots
            if x + 5 < t.w: t.c[max(1, y - 1), x + 5] = dots; t.c[min(t.h - 2, y + 2), x + 4] = dots
            if x + 1 < t.w: t.c[y, x + 1] = cloth[2]
    if neck:
        root = m.group((0, 0, 0), bone="body"); vol(m, root, (-4.45, -1.4, -2.55), (8.9, 1.2, 5.1), cloth, density=3, art=pais); vol(m, root, (-4.2, -.5, -2.8), (8.4, 1.0, 5.6), cloth, density=3, off=.5); vol(m, root, (-3.6, .3, -2.5), (7.2, .5, 5.2), dk, density=3)
        g = m.group((0, -.9, 2.7), parent=root, rot=[9, 0, 0], moveRot=[-12, 0, 0], osc=[osc("x", 4, .6, 0, shape="noise", move=1.5, moveSpeed=.8), osc("z", 3, .45, 1, shape="noise", move=1.2)]); N, M = 36, 26; t = Tex(N, M); q = t.poly([(0, 0), (N, 0), (N / 2, M)]); yy, xx = np.mgrid[0:M, 0:N]
        t.c[q] = lit(cloth, 1.2 - yy / M * 2 + (np.sin(xx * .7) > .6) * .8)[q]; e = q & ~erode(q); i2 = erode(erode(q)); r = i2 & ~erode(i2)
        t.c[r & ((xx + yy) % 2 == 0)] = dots; t.c[e] = np.array(cloth[1], np.uint8); inn = erode(erode(erode(i2)))
        for cx, cy, s in ((9, 6, 1), (18, 6, -1), (27, 6, 1), (13.5, 12, -1), (22.5, 12, 1), (18, 18, 1)):
            d = (t.ellipse(cx, cy, 2.2, 2) | t.line([(cx + 1.6 * s, cy - 1), (cx + 2.6 * s, cy - 3)], 1)) & inn; t.put(d, dots); t.put(t.rect(cx - .5, cy - .5, 1, 1) & d, cloth[2])
        m.sprite(g, t, (-4.3, .2, 0), 8.6 / N, .35, edges=False); par = root
        kn = m.group((0, -.4, -2.9), parent=root); vol(m, kn, (-.8, -.8, -.6), (1.6, 1.5, .8), cloth, density=3)
        for sx in (1, -1): vol(m, m.group((sx * .4, -.4, -.2), parent=kn, rot=[14, 0, sx * 26], osc=[noise("z", 6, .7, sx), noise("x", 6, .8, sx, move=2)], moveRot=[30, 0, 0]), (-.55, -2.4, -.2), (1.1, 2.4, .35), cloth, density=3, art=pais)
        return root
    root = m.group((0, 5.2, 0), bone="head"); vol(m, root, (-4.55, 0, -4.55), (9.1, 2.0, 9.1), cloth, density=3, art=pais, sides="fblr"); vol(m, root, (-4.75, -.15, -4.75), (9.5, .5, 9.5), dk, density=3, sides="fblrtd"); vol(m, root, (-4.7, 1.7, -4.7), (9.4, .5, 9.4), cloth, density=3, off=.6, sides="fblrtd")
    kn = m.group((0, 1.0, -4.9), parent=root); vol(m, kn, (-.95, -.95, -.9), (1.9, 1.9, 1.2), cloth, density=3); vol(m, kn, (-.35, -1.05, -1.0), (.7, 2.1, 1.3), dk, density=3)
    for sx in (1, -1):
        vol(m, m.group((sx * .7, .1, -.3), parent=kn, rot=[0, sx * 18, sx * 20], osc=[noise("z", 5, .8, sx)]), (0 if sx > 0 else -1.7, -.6, -.3), (1.7, 1.2, .6), cloth, density=3, art=pais); par = m.group((sx * .4, -.5, -.5), parent=kn, rot=[16, 0, sx * 20], moveRot=[35, 0, sx * 8], osc=[osc("x", 6, .7, sx, shape="noise", move=2.2, moveSpeed=1.2), osc("z", sx * 4, .55, sx + 1, shape="noise", move=1.5)])
        for j, (l, w) in enumerate(((1.8, 1.3), (1.7, 1.5), (1.5, 1.3), (.8, .7))):
            if j: par = m.group((0, -prev, 0), parent=par, moveRot=[12, 0, 0], osc=[osc("x", 7 + j * 3, .7, sx - j * .8, shape="noise", move=2.2, moveSpeed=1.2), osc("z", sx * (4 + j * 2), .55, sx + 1 - j * .8, shape="noise", move=1.5)])
            vol(m, par, (-w / 2, -l, -.2), (w, l + .05, .4), cloth, density=3, art=pais if j < 3 else None, edge=False, off=.3 - j * .25); prev = l
    return root


# ------------------------------------------------------------------ Über dem Kopf
def halo(m, ring, y=11.8):
    root = m.group((0, y, 0), bob={"amp": .45, "speed": .8}, pulse=1.3, osc=[noise("x", 6, .35), noise("z", 5, .3, 1.9)], moveRot=[-10, 0, 0]); a = m.group((0, 0, 0), parent=root, spin=22); n = 16; R = 4.5; L = 2 * R * math.tan(math.pi / n) + .32
    for k in range(n):
        q = m.group((0, 0, 0), parent=a, rot=[0, 360 / n * k, 0]); vol(m, q, (-L / 2, -.6, R - .55), (L, 1.2, 1.1), ring, (-.6, .6), 1.4, "fbtd", glow=k % 4 == 0, density=3, edge=False, off=-.2)
        if k % 2 == 0: h = 1.9 if k % 4 == 0 else 1.1; r = m.group((0, 0, R + .45), parent=q, rot=[90, 0, 0]); vol(m, r, (-.42, 0, -.22), (.84, h * .55, .44), ring, density=3, glow=True, off=-.8, edge=False); vol(m, r, (-.24, h * .55, -.16), (.48, h * .45, .32), ring, density=3, glow=True, edge=False)
        if k % 4 == 0: vol(m, m.group((0, .6, R), parent=q, rot=[0, 45, 0]), (-.38, 0, -.38), (.76, .3, .76), S("#ffffff"), density=3, glow=True)
    lay(m, root, ring_plane(72, [(.60, .64, ring[6], 255), (.64, .70, ring[4], 200), (.70, .78, ring[3], 80), (.36, .385, ring[5], 180)]), 4.6, .5, spin=-46)
    st = WR.obj_sparkle(tuple(ring[6]))
    for k in range(5): g = m.group((0, -.4, 0), parent=root, rot=[0, 72 * k, 0], spin=18); f = m.group((4.6, 0, 0), parent=g, fall={"dist": 4.2, "speed": -1.0, "phase": k / 5}, pulse=3 + k * .3, spin=60.0); m.sprite(f, st, (-st.w * .12, st.h * .12, 0), .24, 0, edges=False)
    return root


SPIKE = [(0, .5, 1.0), (.5, .8, .62), (.8, 1.0, .28)]


def snow_halo(m, col):
    root = m.group((0, 11.3, 0), bob={"amp": .45, "speed": .8}, osc=[noise("x", 6, .35), noise("z", 5, .3, 1.7)], moveRot=[-10, 0, 0], pulse=1.3); a = m.group((0, 0, 0), parent=root, spin=20); n = 12; R = 4.6; L = 2 * R * math.tan(math.pi / n) + .3; ic = S("#8fd8ff", light=.75)
    for k in range(n):
        q = m.group((0, 0, 0), parent=a, rot=[0, 360 / n * k, 0]); vol(m, q, (-L / 2, -.45, R - .5), (L, .9, 1.0), ic, density=3, edge=False, sides="fbtd", glow=k % 2 == 0)
        prism(m, m.group((0, .3, R), parent=q, rot=[12 + (k % 3) * 6, 0, (k % 2) * 10 - 5]), (3.0, 1.6, 2.2)[k % 3], (1.05, .7, .85)[k % 3], ic, glow=False, tiers=SPIKE)
        if k % 3 == 0: prism(m, m.group((0, -.3, R), parent=q, rot=[180, 0, 0]), 1.6, .6, ic, glow=False, tiers=SPIKE)
    lay(m, root, ring_plane(60, [(.70, .74, col[6], 255), (.74, .82, col[4], 130)]), 4.4, .1, spin=-50); c = type("C", (), {"pal": (W,)})
    for k in range(4): o = m.group((0, .5, 0), parent=root, rot=[0, 90 * k, 0], spin=-34); f = m.group((6.4, 0, 0), parent=o, bob={"amp": .8, "speed": 1.0 + k * .2}, osc=[noise("y", 60, .5, k), noise("x", 30, .6, k)], scale=.55); o_flake(m, f, c, k)
    return root


def crystal_horns(m, sh):
    root = m.group((0, 7.2, 0)); gl = [mix(c, W, .25) for c in sh]; rock = S("#2e2c38")
    for sx in (1, -1):
        b = m.group((sx * 2.6, .5, .8), parent=root, rot=[-16, 0, -sx * 24]); vol(m, b, (-1.45, -.7, -1.45), (2.9, 1.1, 2.9), rock, density=3); vol(m, b, (-1.15, .3, -1.15), (2.3, .7, 2.3), rock, density=3, off=.5); par, prev = b, .7
        for i, (w, l) in enumerate(((1.9, 1.7), (1.65, 1.7), (1.35, 1.6), (1.0, 1.5))):
            par = m.group((0, prev, 0), parent=par, rot=[-9 + i * 3, 0, sx * (9 + i * 3)], pulse=.9 + i * .3 if i else None)
            for j in range(2): vol(m, m.group((0, 0, 0), parent=par, rot=[0, 45 * j, 0]), (-w / 2, -.15, -w / 2), (w, l + .2, w), gl if j else sh, density=3, glow=i > 1, off=-.3 + i * .2, sides="fblrt")
            prev = l
        prism(m, m.group((0, prev, 0), parent=par), 2.3, .85, gl, tiers=[(0, .4, 1), (.4, .75, .6), (.75, 1, .25)])
        for k, (x, z, rx, rz, l) in enumerate(((.8, .9, 34, -24, 2.3), (-.9, .7, 30, 32, 1.7), (.1, -1.1, -40, 6, 2.0))): prism(m, m.group((x, .2, z), parent=b, rot=[rx, 0, rz]), l, .75, sh, glow=False, tiers=[(0, .55, 1), (.55, .85, .6), (.85, 1, .25)])
        o = m.group((0, 3.4, 0), parent=b, spin=60 * sx, rot=[10, 0, 14]); vol(m, m.group((2.4, 0, 0), parent=o, rot=[45, 0, 45]), (-.25, -.25, -.25), (.5, .5, .5), gl, glow=True, density=3)
    return root


# ------------------------------------------------------------------ Boden und Umlauf
def rune_circle(m, col, col2, R=13.0, n=None):
    root = m.group((0, -23.7, 0), pulse=1.2); N = 120; c = N / 2; yy, xx = np.mgrid[0:N, 0:N]; r = np.hypot(xx + .5 - c, yy + .5 - c) / c; th = np.arctan2(yy + .5 - c, xx + .5 - c); lo = mix(col, (0, 0, 0, 255), .1)
    t = Tex(N, N); q = r < 1; t.c[q] = [(*col[:3], int(a)) for a in (np.clip(r[q], 0, 1) ** 3 * 70)]; t.e[q] = t.c[q][:, 3] > 10
    for a, b, k, al in ((.965, 1.0, col, 235), (.94, .955, col2, 255), (.735, .75, col, 235), (.715, .725, col2, 200)): q = (r >= a) & (r < b); t.c[q] = (*k[:3], al); t.e[q] = True
    for k in range(16):
        a = k * math.pi / 8; x, y = c + math.cos(a) * c * .845, c + math.sin(a) * c * .845; t.put(glyph(t, x, y, k * 3, .95), W if k % 4 == 0 else col2, glow=True); b = a + math.pi / 16; t.put(t.rect(c + math.cos(b) * c * .845 - 1, c + math.sin(b) * c * .845 - 1, 2, 2), col, glow=True)
    lay(m, root, t, R, spin=14); N2 = 100; u = Tex(N2, N2); c = N2 / 2; yy, xx = np.mgrid[0:N2, 0:N2]; r = np.hypot(xx + .5 - c, yy + .5 - c) / c
    pt = [(c + math.cos(k * math.pi / 4) * c * .97, c + math.sin(k * math.pi / 4) * c * .97) for k in range(8)]
    for k in range(8): u.put(u.line([pt[k], pt[(k + 3) % 8]], 2), (*col[:3], 235), glow=True); u.put(u.line([pt[k], pt[(k + 3) % 8]], 1), col2, glow=True)
    for a, b, k in ((.95, .985, col), (.40, .43, col2), (.34, .36, col), (.14, .17, col2)): q = (r >= a) & (r < b); u.c[q] = k; u.e[q] = True
    for p in pt: u.put(u.ellipse(p[0] * .96 + c * .04, p[1] * .96 + c * .04, 3, 3), col2, glow=True); u.put(u.ellipse(p[0] * .96 + c * .04, p[1] * .96 + c * .04, 1.6, 1.6), W, glow=True)
    lay(m, root, u, R * .70, .35, spin=-26)
    w = Tex(26, 22)                                                        # Lichtwand
    for x in range(26): h = 10 + 7 * math.sin(x * 1.9) + 4 * math.sin(x * .7); yy = np.arange(22); v = np.clip((yy - (22 - h)) / h, 0, 1); w.c[:, x] = [(*col[:3], int(k * k * 150)) for k in v]; w.e[:, x] = v > .15
    sp = m.group((0, 0, 0), parent=root, spin=14); n = 12; L = 2 * R * .97 * math.tan(math.pi / n)
    for k in range(n): m.sprite(m.group((0, 0, 0), parent=sp, rot=[0, 360 / n * k, 0], pulse=1.5 + (k * 5 % 4) * .5), w, (-L / 2, 22 * L / 26, R * .97), L / 26, 0, edges=False)
    for k in range(6):                                                     # aufsteigende Runen
        g = Tex(9, 11); q = glyph(g, 4, 5, k * 3 + 1); g.put(dilate(q), (*col[:3], 110), glow=True); g.put(q, col2, glow=True); o = m.group((0, 0, 0), parent=sp, rot=[0, 60 * k + 15, 0]); f = m.group((0, 1.5, R * .84), parent=o, fall={"dist": 9.0, "speed": -1.5, "phase": k / 6}, osc=[noise("y", 20, .6, k)], pulse=2.0 + k * .3); m.sprite(f, g, (-1.25, 1.5, 0), .28, 0, edges=False)
    return root


def dance_floor(m, cols):
    root = m.group((0, -24.0, 0)); dk = S("#1a1a22"); vol(m, root, (-12.6, -.45, -12.6), (25.2, .45, 25.2), dk)
    for i in range(5):
        for j in range(5):
            sh = S(cols[(i * 2 + j * 3) % len(cols)], light=.6)
            def tile(pw, ph, s, sh=sh):
                t = Tex(pw, ph)
                if s != "t": t.glow(np.ones((ph, pw), bool), sh[2]); return t
                yy, xx = np.mgrid[0:ph, 0:pw]; d = np.maximum(np.abs(xx - pw / 2 + .5), np.abs(yy - ph / 2 + .5)) / (pw / 2); t.c[:] = lit(sh, 1.6 - d * 2.6); t.e[:] = True; t.put(np.abs(d - .62) < .06, sh[6], glow=True); t.put(t.rect(2, 2, 3, 1) | t.rect(2, 3, 1, 2), W, glow=True)
                return t
            q = m.group((-9.6 + i * 4.8, 0, -9.6 + j * 4.8), parent=root, pulse=round(1.4 + ((i * 7 + j * 5) % 9) * .35, 2), bob={"amp": .12, "speed": round(1 + (i + 2 * j) % 5 * .4, 1)}); m.cube(q, (-2.2, -.05, -2.2), (4.4, .4, 4.4), tile, density=3, sides="fblrt")
    for k in range(4):
        q = m.group((0, 0, 0), parent=root, rot=[0, 90 * k, 0]); c = P(S(cols[k % len(cols)])[4], light=.6); vol(m, q, (-12.6, 0, 12.2), (25.2, .5, .5), c, glow=True, sides="fbt", edge=False)
        p = m.group((12.0, 0, 12.0), parent=q); vol(m, p, (-1.1, 0, -1.1), (2.2, 1.6, 2.2), dk, density=3); vol(m, p, (-.75, 1.6, -.75), (1.5, .4, 1.5), c, density=3, glow=True)
        b = Tex(14, 40); yy, xx = np.mgrid[0:40, 0:14]; w = 2 + (40 - yy) / 40 * 5; q2 = np.abs(xx - 6.5) < w; b.c[q2] = [(*S(cols[k % len(cols)])[3][:3], int(a)) for a in (yy[q2] / 40) ** 1.5 * 170]; s = m.group((0, 1.8, 0), parent=p, osc=[noise("x", 20, .9, k), noise("z", 20, .8, k + 2)], pulse=3.0 + k)
        for j in range(2): m.sprite(m.group((0, 0, 0), parent=s, rot=[0, 90 * j, 0]), b, (-2.6, 15, 0), .375, 0, edges=False)
    return root


def floating_logo(m, y=13.5):
    root = m.group((0, y + .3, 0), bone="head", bob={"amp": .6, "speed": 1.0}, pulse=1.5, osc=[noise("x", 6, .4), noise("z", 6, .35, 1.9)]); s = m.group((0, 0, 0), parent=root, spin=50); t = logo_tex(28); m.sprite(s, t, (-3.5, 3.5, 0), .25, 1.3); a = t.alpha(); q = erode(a); u = Tex(28, 28); u.c[q] = t.c[q]; u.e[q] = t.e[q]
    for sg in (1, -1): m.sprite(m.group((0, 0, sg * .95), parent=s), u, (-3.5, 3.5, 0), .25, 0, edges=False)
    Y = S("#ffd228", light=.7); shine(m, root, softglow(20, Y[4], 70), 11.0, 2); lay(m, root, ring_plane(64, [(.88, .93, Y[4], 235), (.93, .97, Y[6], 255)]), 5.4, tilt=(18, 10), spin=60); lay(m, root, ring_plane(64, [(.91, .95, S("#ffffff")[5], 220)]), 6.0, tilt=(-24, 26), spin=-44)
    for k in range(3): o = m.group((0, 0, 0), parent=root, rot=[18, 120 * k, 10], spin=60); z = Tex(9, 15); z.put(z.poly([(6, 0), (1, 8), (4, 8), (2, 15), (8, 6), (5, 6), (7, 0)]), Y[4], glow=True); m.sprite(m.group((5.4, 0, 0), parent=o, spin=-120), z, (-1.0, 1.7, 0), .22, .4)
    return root


# ------------------------------------------------------------------ Weitere Begleiter
def snowman(m, scarf):
    sn = S("#f2f7ff", light=.4, dark=.35); r = IT.buddy_root(m, ground=3.6); C = S("#26262e"); ca = S("#ff8a1c", light=.55); br = S("#6a4326")
    ball(m, r, (0, -1.5, 0), 2.6, sn, 7, 2.4, squash=.88)
    for y in (-2.5, -1.4, -.4): vol(m, r, (-.32, y, 2.45 - abs(y + 1.5) * .22), (.64, .6, .35), C, density=3)
    h = m.group((0, .9, 0), parent=r, osc=[noise("y", 16, .4), noise("z", 6, .5, 1)]); pillow(m, h, (-1.95, .1, -1.7), (3.9, 3.0, 3.4), sn, .4, front=face(sn, iris=(70, 90, 130, 255), blush=(255, 150, 160, 255), smile="wide", mouth=(50, 50, 66, 255), ey=.24, gap=.27, ew=.2, eh=.34), caps="tlb", k=1.2)
    for i, (w, l) in enumerate(((.75, .7), (.5, .7), (.28, .6))): vol(m, h, (-w / 2, 1.35 - w / 2, 1.65 + i * .65), (w, w, l), ca, density=3)
    vol(m, h, (-2.15, -.55, -1.95), (4.3, .95, 3.9), scarf, density=3, art=lambda t, s: stripes(t, S("#ffffff")[4])); t1 = m.group((1.0, -.4, 1.9), parent=h, rot=[-8, 0, 10], osc=[noise("x", 7, .9), noise("z", 5, .8, 1)])
    vol(m, t1, (-.55, -2.4, -.2), (1.1, 2.4, .5), scarf, density=3, art=lambda t, s: stripes(t, S("#ffffff")[4], 1)); [vol(m, t1, (-.5 + i * .38, -2.9, -.1), (.22, .5, .3), S("#ffffff"), density=3) for i in range(3)]
    ht = m.group((.2, 3.3, 0), parent=h, rot=[0, 0, -9]); vol(m, ht, (-2.15, 0, -2.15), (4.3, .4, 4.3), C, density=3); vol(m, ht, (-1.4, .4, -1.4), (2.8, 2.1, 2.8), C, density=3); vol(m, ht, (-1.5, .4, -1.5), (3.0, .6, 3.0), scarf, density=3); vol(m, ht, (.9, .5, 1.4), (.9, .8, .3), S("#3a9a4a"), density=3); vol(m, ht, (1.1, .5, 1.65), (.4, .4, .25), S("#ff3a4a"), density=3)
    for sx in (1, -1):
        a = m.group((sx * 2.2, -.7, .1), parent=r, rot=[0, 0, sx * 26], osc=[noise("z", 14, 1.1, sx)]); vol(m, a, (0 if sx > 0 else -2.5, -.18, -.18), (2.5, .36, .36), br, density=3)
        for rz in (40, -30): vol(m, m.group((sx * 2.2, 0, 0), parent=a, rot=[0, 0, sx * rz]), (0 if sx > 0 else -.9, -.12, -.12), (.9, .24, .24), br, density=3)
    return r


def stripes(t, col, d=0):
    yy, xx = np.mgrid[0:t.h, 0:t.w]; q = ((xx if not d else yy) % 5) < 2
    if t.h > 1 and t.w > 1: t.c[q] = [np.array(mix(c, col, .82), np.uint8) for c in t.c[q]]


def penguin(m, coat, belly):
    r = IT.buddy_root(m, ground=3.6); O = S("#ff9a2a", light=.55); b = m.group((0, -3.6, 0), parent=r, osc=[noise("z", 3, .7), osc("z", .3, 5, move=7, moveSpeed=.4)])
    def front(pw, ph, s):
        t = Tex(pw, ph); yy, xx = np.mgrid[0:ph, 0:pw]; t.c[:] = lit(coat, .8 - yy / ph * 1.8); q = t.ellipse(pw / 2, ph * .58, pw * .38, ph * .56); t.c[q] = lit(belly, 1.0 - yy / ph * 1.8)[q]; return t
    pillow(m, b, (-2.25, .4, -1.9), (4.5, 4.2, 3.8), coat, .45, front=front, caps="tlb"); h = m.group((0, 4.4, 0), parent=b, osc=[noise("y", 18, .4), noise("z", 7, .5, 2)])
    def mark(t): 
        for sx in (-1, 1): q = t.ellipse(t.w / 2 + sx * t.w * .22, t.h * .58, t.w * .27, t.h * .46); t.c[q] = lit(belly, np.full((t.h, t.w), .5))[q]
        t.c[:max(1, round(t.h * .2)), :] = coat[4]
    pillow(m, h, (-2.35, .2, -1.95), (4.7, 3.6, 3.9), coat, .45, front=face(coat, iris=(60, 80, 140, 255), mouth=None, mark=mark, ey=.3, gap=.27, eh=.36), caps="tlb")
    vol(m, h, (-.65, 1.2, 1.9), (1.3, .45, 1.1), O, density=3); vol(m, h, (-.5, .8, 1.9), (1.0, .4, .8), O, density=3, off=-.8); tu = m.group((0, 4.1, 0), parent=h, osc=[noise("z", 10, 1.2)])
    for k in range(3): vol(m, m.group((0, 0, 0), parent=tu, rot=[-20 + k * 20, 0, (k - 1) * 26]), (-.18, 0, -.18), (.36, 1.1, .36), coat, density=3)
    sc = S("#e8283c"); vol(m, h, (-2.5, -.25, -2.15), (5.0, .8, 4.3), sc, density=3, art=lambda t, s: stripes(t, W)); vol(m, m.group((1.1, -.1, 2.1), parent=h, rot=[-8, 0, 12], osc=[noise("x", 7, .9)]), (-.5, -2.0, -.2), (1.0, 2.0, .4), sc, density=3, art=lambda t, s: stripes(t, W, 1))
    for sx in (1, -1):
        a = m.group((sx * 2.6, 4.0, 0), parent=b, rot=[0, 0, sx * 16], osc=[noise("z", 12, 1.6, sx, move=10)]); vol(m, a, (-.3, -2.3, -1.0), (.6, 2.4, 2.0), coat, density=3); vol(m, a, (-.25, -3.0, -.7), (.5, .7, 1.4), coat, density=3, off=-.4)
        f = m.group((sx * 1.15, 0, .3), parent=b, osc=[osc("x", 2, 5, 0 if sx > 0 else math.pi, move=8, moveSpeed=.4)]); vol(m, f, (-.8, 0, -1.0), (1.6, .5, 2.2), O, density=3); [vol(m, f, (-.8 + i * .58, 0, 1.2), (.44, .45, .55), O, density=3) for i in range(3)]
    return r


def duck(m, body, beak, hat=None):
    root = IT.buddy_root(m, .9, 1.2, ground=3.6); wh = body[3][2] > 200; pillow(m, root, (-2.15, -2.3, -2.8), (4.3, 3.0, 4.9), body, .45, caps="tdlb"); vol(m, root, (-1.6, -.9, 1.9), (3.2, 1.9, .5), body, density=3)
    for i, (w, y, rx) in enumerate(((2.4, .2, 26), (1.7, .7, 44), (1.0, 1.1, 62))): vol(m, m.group((0, y, -3.0 - i * .25), parent=root, rot=[rx, 0, 0], osc=[noise("y", 8, 2.0, i)]), (-w / 2, -.35, -1.2), (w, .7, 1.3), body, density=3)
    head = IT.look(m, root, (0, .8, 1.1), 26, 9, .4); pillow(m, head, (-2.1, -.1, -1.8), (4.2, 3.7, 3.6), body, .45, front=face(body, iris=(70, 50, 40, 255), blush=(255, 150, 110, 255), mouth=None, ey=.26, gap=.28, ew=.2, eh=.38), caps="tlb")
    b = m.group((0, 1.0, 1.7), parent=head, osc=[noise("x", 6, 1.4)]); vol(m, b, (-1.15, 0, 0), (2.3, .5, 1.3), beak, density=3); vol(m, b, (-.95, .02, 1.3), (1.9, .38, .45), beak, density=3); vol(m, b, (-.6, .45, 0), (1.2, .35, .7), beak, density=3, off=.6); vol(m, b, (-.95, -.42, 0), (1.9, .42, 1.2), beak, density=3, off=-1.0)
    for sx in (1, -1):
        w = m.group((sx * 2.55, .3, .7), parent=root, osc=[noise("z", -sx * 14, 1.6, sx), osc("z", -sx * 5, 5, 0, move=4)])
        for i, (l, y, z) in enumerate(((2.9, 0, 0), (2.5, -.65, -.4), (1.9, -1.25, -.7))): vol(m, w, (-.05 if sx > 0 else -.55, y - .75, z - l), (.6, .8, l), body, density=3, off=.5 - i * .5)
        IT.leg(m, root, (sx * 1.0, -2.5, -.2), (.5, .9, .5), IT.flat(beak), 0 if sx > 0 else math.pi); fy = m.group((sx * 1.0, -3.4, 0), parent=root); vol(m, fy, (-.7, -.2, -.4), (1.4, .35, 1.6), beak, density=3)
    cr = m.group((0, 4.0, -.2), parent=head)
    if hat is None: [vol(m, m.group((0, 0, 0), parent=cr, rot=[-24 + k * 18, 0, (k - 1) * 22], osc=[noise("z", 8, 1.4, k)]), (-.2, 0, -.2), (.4, 1.2, .4), body, density=3) for k in range(3)]
    else:
        h = m.group((0, -.1, .1), parent=cr, rot=[0, 0, -7], osc=[noise("z", 4, .8)]); vol(m, h, (-1.9, 0, -1.9), (3.8, .4, 3.8), hat, density=3); vol(m, h, (-1.25, .4, -1.25), (2.5, 2.3, 2.5), hat, density=3); vol(m, h, (-1.35, .4, -1.35), (2.7, .65, 2.7), S("#e8283c"), density=3); vol(m, h, (.6, .5, 1.3), (.6, .6, .2), S("#f0c14b", light=.6), density=3)
        for sx in (1, -1): vol(m, m.group((0, -.35, 1.85), parent=head, rot=[0, 0, sx * 6]), (.15 if sx > 0 else -1.25, -.55, 0), (1.1, 1.1, .5), S("#c8283a"), density=3)
        vol(m, head, (-.28, -.65, 1.95), (.56, .6, .55), S("#f0c14b", light=.6), density=3)
        N = 16; t = Tex(N, N); q = t.ellipse(8, 8, 8, 8) & ~t.ellipse(8, 8, 6, 6); t.put(q, S("#f0c14b", light=.6)[4]); t.put(t.ellipse(8, 8, 6, 6), (210, 235, 255, 70)); m.sprite(m.group((1.15, 2.15, 1.95), parent=head), t, (-.95, .95, 0), 1.9 / N, .2, edges=False)
    return root


def capybara(m, fur, dark, orange=True):
    root = IT.buddy_root(m, .8, .9, ground=4.4); K = (24, 18, 18, 255)
    def hair(t, s):
        if s in "tlrb": r = np.random.RandomState(t.w * 3 + ord(s)); q = r.rand(t.h, t.w) < .13; t.c[q] = [np.array(mix(c, dark[3], .35), np.uint8) for c in t.c[q]]
    pillow(m, root, (-2.45, -2.9, -4.4), (4.9, 4.0, 6.8), fur, .5, caps="tdlb", bottom=dark, art=hair); vol(m, root, (-2.0, -2.0, 2.3), (4.0, 2.8, .5), fur, density=3)
    head = IT.look(m, root, (0, .6, 1.8), 16, 5, 1.1)
    def eyes(pw, ph, s):
        t = Tex(pw, ph); yy = np.mgrid[0:ph, 0:pw][0]; t.c[:] = lit(fur, 1.0 - yy / ph * 1.8); y = 2
        for x, d in ((1, 1), (pw - 5, -1)): t.put(t.rect(x, y, 4, 1), dark[1]); t.put(t.rect(x, y + 1, 4, 1), K); t.put(t.rect(x + (0 if d > 0 else 3), y + 2, 1, 1), K); t.put(t.rect(x + 1, y + 2, 2, 1), dark[2])      # zufrieden halb zu
        return t
    pillow(m, head, (-2.25, -.4, -1.5), (4.5, 4.0, 4.0), fur, .4, front=eyes, caps="tlb", art=hair)
    def nose(pw, ph, s):
        t = Tex(pw, ph); yy = np.mgrid[0:ph, 0:pw][0]; t.c[:] = lit(dark, 1.4 - yy / ph * 2.4)
        for x in (2, pw - 4): t.put(t.rect(x + (0 if x > 3 else 1), 1, 1, 1), K)
        c = pw // 2; t.put(t.rect(c, ph - 5, 1, 2), K); t.put(t.rect(c - 2, ph - 3, 2, 1) | t.rect(c + 1, ph - 3, 2, 1) | t.rect(c, ph - 3, 1, 1), K); return t
    pillow(m, head, (-1.75, -.5, 2.5), (3.5, 2.0, 1.5), [mix(a, b, .5) for a, b in zip(fur, dark)], .3, front=nose, caps="tl")
    for sx in (1, -1):
        e = m.group((sx * 1.7, 3.8, -.6), parent=head, osc=[noise("z", sx * 9, 1.8, sx)]); vol(m, e, (-.6, 0, -.45), (1.2, 1.1, .9), dark, density=3); vol(m, e, (-.32, .15, .42), (.64, .65, .08), S("#d8908a"), sides="f", density=3)
        paw(m, root, sx * 1.45, 1.4, fur, dark, 0 if sx > 0 else math.pi, h=1.6, w=1.5, y=-2.8); paw(m, root, sx * 1.45, -3.1, fur, dark, math.pi if sx > 0 else 0, h=1.6, w=1.6, y=-2.8)
    if orange:
        o = m.group((0, 4.0, .2), parent=head, osc=[noise("z", 5, .8), noise("x", 4, .7, 1)]); sh = S("#ff9a1c", light=.55); ball(m, o, (0, 1.2, 0), 1.35, sh, 5, 3.2, density=3); G = S("#4aa83a", light=.5); vol(m, o, (-.15, 2.3, -.15), (.3, .55, .3), S("#6a4a22"), density=3)
        for sx in (1, -1): vol(m, m.group((0, 2.6, 0), parent=o, rot=[0, sx * 30, sx * 20]), (0 if sx > 0 else -1.3, 0, -.4), (1.3, .2, .8), G, density=3)
    return root


def mini_dragon(m, body, belly, wing_m, wing_b, eye=(255, 210, 40, 255)):
    root = IT.buddy_root(m, 1.4, 1.1, flying=True); horn = S("#f0e6d6")
    def scales(t, s):
        if s in "tlrb": yy, xx = np.mgrid[0:t.h, 0:t.w]; q = ((xx + (yy // 2 % 2) * 2) % 4 == 0) & (yy % 2 == 0); t.c[q] = [np.array(mix(c, body[1], .45), np.uint8) for c in t.c[q]]
    def plates(t, s):
        if s == "f": t.c[::3, :] = belly[2]
    pillow(m, root, (-2.0, -2.5, -3.2), (4.0, 3.5, 4.6), body, .4, caps="tdlb", bottom=belly, art=scales); vol(m, root, (-1.45, -2.6, 1.1), (2.9, 3.2, .55), belly, density=3, art=plates); vol(m, root, (-1.4, -2.95, -2.4), (2.8, .3, 3.6), belly, density=3)
    head = IT.look(m, root, (0, .9, .9), 20, 8, .3); pillow(m, head, (-2.75, 0, -2.2), (5.5, 4.5, 4.4), body, .45, front=face(body, iris=eye, blush=mix(body[5], (255, 130, 150, 255), .6), mouth=None, ey=.24, gap=.28, ew=.23, eh=.42), caps="tlb", art=scales)
    vol(m, head, (-1.7, .1, 2.2), (3.4, 1.55, 1.3), body, density=3); vol(m, head, (-1.45, -.05, 2.2), (2.9, .5, 1.45), belly, density=3)
    for sx in (1, -1):
        vol(m, head, (sx * .85 - .3, 1.45, 2.9), (.6, .4, .5), body, density=3, off=.8); vol(m, head, (sx * .85 - .15, 1.25, 3.48), (.3, .3, .06), body, sides="f", off=-3); vol(m, head, (sx * 1.15 - .2, -.35, 3.2), (.4, .5, .3), S("#ffffff"), density=3)
        par = m.group((sx * 1.6, 4.4, -.9), parent=head, rot=[-34, 0, -sx * 18])
        for i, (w, l) in enumerate(((1.15, 1.1), (.9, 1.0), (.6, .9), (.3, .6))):
            if i: par = m.group((0, prev, 0), parent=par, rot=[14, 0, sx * 7])
            vol(m, par, (-w / 2, -.05, -w / 2), (w, l + .1, w), horn, density=3, off=.4 - i * .5, edge=False); prev = l
        ea = m.group((sx * 2.9, 2.6, -.5), parent=head, rot=[0, sx * 26, sx * 18], osc=[noise("z", sx * 9, 1.4, sx)]); [vol(m, ea, (0 if sx > 0 else -l, y, -.2), (l, .75, .4), wing_m, density=3, off=y) for l, y in ((1.9, .5), (1.5, -.2), (1.0, -.8))]
    for i in range(4): vol(m, m.group((0, (4.6, 4.2, 1.2, 1.1)[i], (-.3, -2.0, -.8, -2.4)[i]), parent=head if i < 2 else root, rot=[-24, 0, 0]), (-.25, 0, -.45), (.5, 1.1, .9), wing_m if i % 2 else wing_b, density=3, off=1)
    N, M = 40, 30; wt = Tex(N, M); sk = wt.poly([(40, 5), (24, 0), (4, 1), (1, 3), (5, 13), (9, 15), (13, 11), (17, 24), (21, 25), (24, 17), (31, 29), (35, 28), (40, 18)]); yy, xx = np.mgrid[0:M, 0:N]; wt.c[sk] = lit(wing_m, 1.7 - np.hypot(xx - 38, yy - 4) / 24 * 1.6)[sk]; rim = sk & ~erode(sk); wt.c[rim] = np.array(wing_b[2], np.uint8)
    for tp in ((3, 12), (7, 14), (18, 24), (33, 28)): wt.put(wt.line([(38, 3), tp], 2) & sk, wing_b[3]); wt.put(wt.line([(38, 3), tp], 1) & sk, wing_b[5])
    wt.put(wt.line([(39, 3), (24, 1), (3, 2)], 3) & sk, wing_b[4]); wt.put(wt.rect(1, 0, 3, 3), horn[4])
    for sx in (1, -1):
        tt = wt
        if sx < 0: tt = Tex(N, M); tt.c = wt.c[:, ::-1].copy(); tt.e = wt.e[:, ::-1].copy()
        g = m.group((-sx * 1.6, .9, -1.2), parent=root, rot=[0, sx * 25, -sx * 10], osc=[osc("z", -sx * 34, 2.6, 0, shape="flap", move=.3, moveSpeed=.5), osc("y", sx * 6, 2.6, .8, shape="flap")]); m.sprite(g, tt, (-N * .25 if sx == 1 else 0, 2.2, 0), .25, .3, edges=False)
        for zz, ph in ((.7, 0), (-2.4, 1.6)): lg = m.group((sx * 1.15, -2.4, zz), parent=root, osc=[noise("x", 10, .8, ph + sx)], rot=[20, 0, 0]); vol(m, lg, (-.6, -1.2, -.6), (1.2, 1.3, 1.2), body, density=3); vol(m, lg, (-.6, -1.45, -.5), (1.2, .4, 1.4), belly, density=3)
    gs = IT.tail_chain(m, root, (0, -1.0, -3.3), [(1.8, 1.7), (1.5, 1.7), (1.15, 1.6), (.8, 1.6), (.5, 1.4)], lambda i: IT.scale_face(body, belly), base_rot=(8, 0, 0), amp=14, speed=.9, lift=-10)
    t = Tex(16, 16); q = t.poly([(8, 0), (15, 7), (11, 9), (8, 16), (5, 9), (1, 7)]); t.c[q] = lit(wing_m, 1.4 - np.mgrid[0:16, 0:16][0] / 8)[q]; t.c[q & ~erode(q)] = np.array(wing_b[3], np.uint8); m.sprite(m.group((0, 0, -1.0), parent=gs[-1], rot=[-90, 0, 0]), t, (-1.7, 3.2, 0), .21, .3)
    return root


def mini_qeeker(m, skin_c=None):
    """Der echte qeeker in klein: Maße wie ein Spieler, ganz weiß, mit dem schiefen Smiley aus branding/qeeker-skin.png."""
    from PIL import Image
    import os
    sk = np.asarray(Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "branding", "qeeker-skin.png")).convert("RGBA"))
    root = IT.buddy_root(m, 1.2, 1.0, ground=4.9); u = .36; sit = IT.PLACE in ("pet", "head"); Wt = [(196, 199, 214, 255), (210, 213, 226, 255), (224, 227, 237, 255), (237, 239, 246, 255), (245, 246, 250, 255), (251, 252, 254, 255), (255, 255, 255, 255)]
    r = m.group((0, -3.5 if sit else 0, 0), parent=root); hip = -4.9 + 12 * u; top = hip + 12 * u
    def part(g, w, h, d, y, dy=0.0, front=None):
        """w, h, d in Skin-Pixeln, y = Oberkante."""
        def art(t, s_):
            t.c[:] = Wt[{"t": 6, "f": 5, "l": 5, "r": 4, "b": 4, "d": 2}[s_]]    # sauber weiß wie der Skin, nur ein Hauch Schatten an den Kanten
            if s_ in "fblr" and t.w > 2: t.c[:, 0] = Wt[3]; t.c[:, -1] = Wt[3]; t.c[-1, :] = Wt[2]
            if front is not None and s_ == "f":                             # Gesicht Pixel für Pixel vom Skin
                yy, xx = np.mgrid[0:t.h, 0:t.w]; f = front[(yy * 8 // t.h), (xx * 8 // t.w)]; q = f[..., :3].astype(int).sum(-1) < 300; t.c[q] = f[q]
        vol(m, g, (-w * u / 2, y - h * u, -d * u / 2), (w * u, h * u, d * u), Wt, (-5, 7), 1.6, density=16 / (8 * u), art=art, edge=False)
    hd = IT.look(m, r, (0, top, 0), 18, 7, 2.5); part(hd, 8, 8, 8, 8 * u, front=sk[8:16, 8:16]); part(r, 8, 12, 4, top)
    for sx in (1, -1):
        p = 0 if sx > 0 else math.pi
        lg = m.group((sx * 2 * u, hip, 0), parent=r, rot=[-84, sx * -10, 0]) if sit else m.group((sx * 2 * u, hip, 0), parent=r, osc=[osc("x", 2, 5, p, move=14, moveSpeed=.4)]); part(lg, 3.96, 12, 3.96, 0)
        ar = m.group((sx * 6 * u, top - .5, 0), parent=r, rot=[-28 if sit else 0, 0, sx * 4], osc=[noise("z", sx * 4, .6, sx), osc("x", 3, 5 if not sit else .7, p + math.pi, move=0 if sit else 12, moveSpeed=.4)]); part(ar, 3.96, 12, 3.96, .5)
    return root


def drone(m, body, light, rotor):
    """Runde Kamera-Drohne: großes Linsenauge, vier Propeller in Schutzringen, Antenne, Landekufen."""
    root = IT.buddy_root(m, 1.0, 1.2, osc_z=4, flying=True); r = m.group((0, 1.0, 0), parent=root, scale=1.15, osc=[noise("x", 6, .7), noise("z", 6, .8, 1.5)]); dk = S("#1c1d24"); ch = [mix(c, W, .35) for c in body]
    def panel(t, s):
        if s in "lrb": t.c[t.h // 2, :] = body[1]; t.c[min(t.h - 1, t.h // 2 + 1), :] = body[6]; t.put(t.rect(2, t.h - 3, 3, 1), light[5], glow=True)
        if s == "t": t.c[t.h // 2, :] = body[1]; t.c[:, t.w // 2] = body[1]
    pillow(m, r, (-2.7, -1.9, -2.7), (5.4, 4.0, 5.4), body, .5, caps="tdlb", art=panel); vol(m, r, (-2.85, -.2, -2.85), (5.7, .4, 5.7), light, density=3, glow=True, sides="lrb", edge=False)
    N = 24; t = Tex(N, N); c = N / 2; yy, xx = np.mgrid[0:N, 0:N]; d = np.hypot(xx + .5 - c, yy + .5 - c) / c; v = 1.4 - (xx + yy) / N * 1.8
    for lo, hi, sh, gl in ((.84, 1.0, ch, 0), (.66, .84, dk, 0), (.36, .66, light, 1), (0, .36, S("#0c0c12"), 0)): q = (d >= lo) & (d < hi); t.c[q] = lit(sh, v if not gl else (yy / N - .7) * 4)[q]; t.e[q] = bool(gl)
    t.put(t.rect(8, 7, 3, 3) | t.rect(14, 14, 2, 2), W, glow=True)
    e = m.group((0, .1, 2.8), parent=r, osc=[noise("y", 12, .35), noise("x", 6, .3, 1.2)]); vol(m, e, (-1.9, -1.9, -.4), (3.8, 3.8, .7), dk, density=3); m.sprite(m.group((0, 0, .55), parent=e), t, (-2.1, 2.1, 0), 4.2 / N, .5, edges=False); vol(m, e, (-2.0, 1.9, -.3), (4.0, .5, 1.2), ch, density=3)
    vol(m, r, (-1.2, 2.5, -1.2), (2.4, .6, 2.4), ch, density=3); an = m.group((.9, 3.0, -.8), parent=r, rot=[-10, 0, -10], osc=[noise("z", 6, 2)]); vol(m, an, (-.12, 0, -.12), (.24, 1.8, .24), ch, sides="fblr"); vol(m, m.group((0, 1.8, 0), parent=an, pulse=4.0), (-.32, 0, -.32), (.64, .64, .64), light, glow=True, density=3)
    b = Tex(26, 26); d = np.hypot(np.mgrid[0:26, 0:26][1] - 12.5, np.mgrid[0:26, 0:26][0] - 12.5) / 13; q = d < .86; b.c[q] = (215, 222, 235, 46); q = (d >= .86) & (d <= 1); b.c[q] = ch[4]; q = (d >= .78) & (d < .86); b.c[q] = light[4]; b.e[q] = True
    for k, (dx, dz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        a = m.group((dx * 2.4, .9, dz * 2.2), parent=r, rot=[0, (-1 if dx * dz > 0 else 1) * 42 + (0 if dx > 0 else 180), 0]); vol(m, a, (0, -.35, -.45), (3.2, .7, .9), body, density=3); mo = m.group((3.7, 0, 0), parent=a); vol(m, mo, (-.6, -.8, -.6), (1.2, 1.5, 1.2), dk, density=3); vol(m, mo, (-.4, -1.05, -.4), (.8, .3, .8), light, density=3, glow=True)
        m.sprite(m.group((0, .85, 0), parent=mo, rot=[-90, 0, 0]), b, (-2.2, 2.2, 0), 4.4 / 26, 0, edges=False); vol(m, m.group((0, .7, 0), parent=mo, spin=1440 * (1 if k % 2 else -1)), (-1.8, 0, -.25), (3.6, .14, .5), rotor, density=3); vol(m, mo, (-.25, .7, -.25), (.5, .4, .5), ch, density=3)
    for sx in (1, -1):
        for z in (-1.4, 1.1): vol(m, m.group((sx * 1.4, -2.2, z), parent=r, rot=[0, 0, sx * 20]), (-.18, -1.1, -.18), (.36, 1.2, .36), dk, density=3)
        vol(m, r, (sx * 1.8 - .25, -3.4, -2.3), (.5, .4, 4.6), ch, density=3)
    return root


BUILD.update({"scythe": scythe3d, "trident": trident3d, "cane": cane3d})


# ------------------------------------------------------------------ Einbau
_old_eyes, _old_held = IT.eyes_face, IT.held


def patch():
    """Tauscht die Bau-Funktionen aus. Wird am Anfang von banger.build_all aufgerufen."""
    import neu
    if getattr(IT, "_meister", False): return
    IT._meister = True
    for mod in (IT, HL): mod.eyes_face = eyes_face
    for n in ("fox", "cat", "axolotl", "ghost", "bee", "slime", "held", "orbit_swords", "orbit_crystals"): setattr(IT, n, globals()[n])
    IT.sword_tex = keep(IT.sword_tex, "sword"); IT.wand_tex = keep(IT.wand_tex, "wand"); IT.lollipop_tex = keep(IT.lollipop_tex, "lolly"); IT.hammer_tex = keep(IT.hammer_tex, "hammer")
    neu.neon_blade_tex = keep(neu.neon_blade_tex, "neon")
    for n in ("heart", "star", "moon", "note", "bolt", "leaf", "petal", "gem", "bill", "rune", "snowflake"): setattr(WR, "obj_" + n, keep(getattr(WR, "obj_" + n), n))
    WR.OBJ.update(OBJS)
    # In den Auren kommen Chips, Stäbe usw. als Farbtreppe an – dort reicht die Mittelfarbe
    WR.OBJ["chip"] = lambda m, g, c, k: o_chip(m, g, type("C", (), {"pal": (c[3],)}), k)
    patch2(neu)


def patch2(neu):
    for n in ("shades_face", "visor", "gentleman", "ninja_mask", "clown_nose", "rune_circle", "floating_logo", "mini_dragon", "mini_qeeker", "drone"): setattr(IT, n, globals()[n])
    for n in ("shield", "shoes", "bandana", "snow_halo", "crystal_horns"): setattr(WR, n, globals()[n])
    for n in ("halo", "duck", "capybara"): setattr(HL, n, globals()[n])
    for n in ("balloons", "gift_sack", "boombox", "rocket_boots", "dance_floor", "snowman", "penguin"): setattr(neu, n, globals()[n])
    WR.shield_tex = keep(WR.shield_tex, "shield")
    for n in ("scythe", "trident", "cane"): setattr(neu, n + "_tex", keep(getattr(neu, n + "_tex"), n))
