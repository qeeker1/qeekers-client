"""Himmel für das Spiel: je Preset ein Atlas 1536x1024 (Würfel, 6 Seiten à 512) im Pixel-Look.
Reihenfolge: oben  vorne(-z) rechts(+x) hinten(+z) / unten  links(-x) oben(+y) unten(-y).  Start: python3 tools/make_skies.py"""
import json, os
import numpy as np
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mod/src/main/resources/assets/qeekers")
N, PX = 512, 2                       # 512 Texel je Seite, Farbflächen in 2er-Pixeln
n = N // PX
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255
u, v = np.meshgrid((np.arange(n) + .5) / n * 2 - 1, (np.arange(n) + .5) / n * 2 - 1)   # u rechts, v nach unten
o = np.ones_like(u)
FACES = [(u, -v, -o), (o, -v, u), (-u, -v, o), (-o, -v, -u), (u, o, v), (u, -o, -v)]
D = np.stack([np.stack(f, -1) for f in FACES]); D /= np.linalg.norm(D, axis=-1, keepdims=True)
E = D[..., 1]                        # Höhe -1..1

def noise(p, seed):
    g = np.random.RandomState(seed).rand(64, 64, 64); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                r = r + w * g[(i[..., 0] + a) & 63, (i[..., 1] + b) & 63, (i[..., 2] + c) & 63]
    return r

def fbm(p, seed, oct=5): return sum(noise(p * 2 ** k + 17.3 * k, seed + k) * .5 ** k for k in range(oct)) / (2 - .5 ** (oct - 1))
sm = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def grad(stops):
    xs = [s[0] for s in stops]; cs = np.array([hexc(s[1]) for s in stops]); return np.stack([np.interp(E, xs, cs[:, i]) for i in range(3)], -1)
def over(img, col, a): return img * (1 - a[..., None]) + hexc(col) * a[..., None]
def add(img, col, a): return img + hexc(col) * a[..., None]
def unit(*p): p = np.array(p, float); return p / np.linalg.norm(p)

def stars(img, k, seed, lo=-.15):
    rng = np.random.RandomState(seed); p = rng.normal(size=(k, 3)); p /= np.linalg.norm(p, axis=1)[:, None]
    tint = [hexc(c) for c in ("#ffffff", "#ffffff", "#bcd8ff", "#ffe6b8")]
    for q in p:
        if q[1] < lo: continue
        ax = np.argmax(abs(q)); s = q / abs(q[ax]); x, y, z = s
        f, a, b = {(2, -1): (0, x, -y), (0, 1): (1, z, -y), (2, 1): (2, -x, -y), (0, -1): (3, -z, -y), (1, 1): (4, x, z), (1, -1): (5, x, -z)}[(ax, int(np.sign(q[ax])))]
        i, j = int((b + 1) / 2 * n), int((a + 1) / 2 * n)
        if not (1 <= i < n - 1 and 1 <= j < n - 1): continue
        m = rng.rand() ** 3; c = tint[rng.randint(4)]; img[f, i, j] += c * (.35 + .65 * m)
        if m > .72:
            for di, dj in ((0, 1), (1, 0), (0, -1), (-1, 0)): img[f, i + di, j + dj] += c * .45 * m
    return img

def disc(img, pos, r, col, dark=None, glow=None, gs=9, seed=3):
    d = unit(*pos); c = (D * d).sum(-1); ang = np.degrees(np.arccos(np.clip(c, -1, 1)))
    if glow: img = add(img, glow, np.exp(-np.maximum(0, ang - r) / gs) * .55)
    m = ang < r; k = np.ones_like(ang)
    if dark: k = np.floor(np.clip(fbm(D * 26, seed, 3) * 1.9 - .45, 0, 1) * 4) / 4
    body = hexc(dark or col) * (1 - k[..., None]) + hexc(col) * k[..., None]
    img[m] = body[m]; return img

def clouds(img, top, shade, seed, cover=.52, sc=(3, 9, 3), lo=.02, hi=.75, op=.92):
    f = fbm(D * np.array(sc) + 5, seed); f2 = fbm((D + np.array([0, .05, 0])) * np.array(sc) + 5, seed)
    mask = sm(E, lo, lo + .1) * (1 - sm(E, hi - .25, hi)); a = (f > cover) * mask
    lit = np.floor(np.clip((f - f2) * 9 + .55, 0, 1) * 4) / 4
    return img * (1 - (a * op)[..., None]) + (hexc(shade) * (1 - lit[..., None]) + hexc(top) * lit[..., None]) * (a * op)[..., None]

def band(axis, width): return np.exp(-((D * unit(*axis)).sum(-1) / width) ** 2)

def galaxy():
    s = grad([(-1, "#05050f"), (0, "#151038"), (.35, "#0a0a24"), (1, "#05051a")]); b = band((.5, .62, .35), .34); f = fbm(D * 3.2, 11); g = fbm(D * 5, 31)
    s = add(s, "#7a35e0", b * sm(f, .38, .78) * .95); s = add(s, "#1f7bff", b * sm(g, .45, .8) * .8); s = add(s, "#ff5fc0", band((.5, .62, .35), .13) * sm(fbm(D * 7, 51), .46, .75) * .8)
    s = s * (1 - .55 * (b * sm(fbm(D * 6, 71), .5, .72)))[..., None]; return disc(stars(s, 5200, 1), (-.7, .55, -.6), 4.5, "#ffd9a0", "#c07a4a", "#ff9e5e", 5)
def aurora():
    s = grad([(-1, "#04101a"), (0, "#0c3040"), (.4, "#071a30"), (1, "#040a1c")]); s = stars(s, 2600, 2); az = np.arctan2(D[..., 0], D[..., 2])
    for k, (c, c2, h) in enumerate([("#35ffa0", "#1fd0ff", .20), ("#36ffc8", "#a04dff", .36), ("#58ff7a", "#ff4dc4", .10)]):
        base = h + .10 * np.sin(az * (2 + k) + k * 2) + .05 * np.sin(az * (5 + k)); e = E - base; ray = .45 + .55 * noise(np.stack([np.sin(az) * 22, np.cos(az) * 22, o[None] * k * 9 + 0 * az], -1) + 40, 60 + k)
        a = sm(e, -.02, .015) * np.exp(-np.maximum(0, e) / .17) * ray; t = np.clip(e / .34, 0, 1); s = add(s, c, a * (1 - t) * .85); s = add(s, c2, a * t * 1.1)
    return s
def sunset():
    s = grad([(-1, "#5a2a58"), (-.05, "#ff9a5a"), (.04, "#ffc27a"), (.2, "#ff7f86"), (.45, "#a2559e"), (1, "#2f2a6e")]); s = disc(s, (0, .1, -1), 7, "#fff0b8", None, "#ffb347", 14)
    s = clouds(s, "#ffd0a0", "#c4567e", 21, .53, lo=.05); return stars(s, 700, 3, .55)
def night():
    s = grad([(-1, "#060a18"), (0, "#22356a"), (.3, "#121d48"), (1, "#070c26")]); s = stars(s, 3600, 4); s = disc(s, (.45, .5, -.85), 9, "#fbf6dc", "#c9c4ae", "#93a8ff", 11)
    return clouds(s, "#4b5f9c", "#1b2752", 41, .58, lo=.02, hi=.45)
def sakura():
    s = grad([(-1, "#c06a94"), (0, "#ffe3ea"), (.25, "#ffbfd6"), (.6, "#e28fc4"), (1, "#a06fc8")]); s = disc(s, (-.5, .35, -.9), 6, "#fff7f0", None, "#fff0dc", 12); return clouds(s, "#fffafc", "#f59cc0", 51, .5)
def void():
    s = grad([(-1, "#030106"), (0, "#260a48"), (.5, "#0e0420"), (1, "#050110")]); c = unit(.0, .5, -1); ang = np.degrees(np.arccos(np.clip((D * c).sum(-1), -1, 1)))
    f = fbm(D * 4, 61); s = add(s, "#7a1fff", sm(f, .45, .8) * .5); s = stars(s, 1800, 5); r = np.exp(-((ang - 15) / 3.2) ** 2); s = add(s, "#c04dff", r * (.6 + .6 * noise(D * 30, 62))); s = add(s, "#ffd0ff", np.exp(-((ang - 13) / .9) ** 2)); s[ang < 12.3] = hexc("#020005"); return s
def blood():
    s = grad([(-1, "#0d0204"), (0, "#6a1418"), (.3, "#30080f"), (1, "#0c0206")]); s = stars(s, 1200, 6); s = disc(s, (0, .42, -1), 11, "#ff5a40", "#a81e20", "#ff2a1e", 14); return clouds(s, "#8a2024", "#2a070c", 81, .54, hi=.6)
def day():
    s = grad([(-1, "#6fb4e8"), (0, "#cdeeff"), (.25, "#7cc6ff"), (1, "#1f78e0")]); s = disc(s, (.5, .6, -.7), 5, "#fffbe0", None, "#fff3b0", 9); return clouds(s, "#ffffff", "#a9cdf0", 91, .5, sc=(3.4, 10, 3.4))

SKIES = [("galaxie", "Galaxie", galaxy), ("polarlicht", "Polarlicht", aurora), ("abendrot", "Abendrot", sunset), ("sternennacht", "Sternennacht", night),
         ("sakura", "Sakura", sakura), ("void", "Schwarzes Loch", void), ("blutmond", "Blutmond", blood), ("wolkenreich", "Wolkenreich", day)]

def main():
    d = os.path.join(OUT, "textures/sky"); os.makedirs(d, exist_ok=True); meta = []
    for id_, name, fn in SKIES:
        s = np.clip(fn(), 0, 1); hor = s[:4, int(n * .47):int(n * .53)].mean((0, 1, 2))
        lev = np.floor(s * 40 + np.random.RandomState(1).rand(6, n, n, 1) * .8) / 40           # wenige Farbstufen = Pixel-Look + kleine Dateien
        q = (np.clip(lev, 0, 1) * 255).astype(np.uint8); atlas = np.vstack([np.hstack(q[:3]), np.hstack(q[3:])]).repeat(PX, 0).repeat(PX, 1)
        Image.fromarray(atlas).save(os.path.join(d, id_ + ".png")); meta.append({"id": id_, "name": name, "fog": "#%02x%02x%02x" % tuple((hor * 255).astype(int))})
        print(id_, meta[-1]["fog"], os.path.getsize(os.path.join(d, id_ + ".png")) // 1024, "KB")
    json.dump(meta, open(os.path.join(OUT, "skies.json"), "w"), ensure_ascii=False)
if __name__ == "__main__": main()
