"""Highlights: große, bewegte Einzelstücke (Himmelsdrache, Seraph, Neunschwanz, Koi, Schwarzes Loch, Klingenflügel,
Splitterkrone, Tier-Kapuzen, Schattenkapuze, Capybara, Ente) und die überarbeiteten Fassungen älterer Teile.
Koordinaten wie in banger.py: Hals = 0, Kopf y 0..8, Körper 0..-12, Füße -24, Rücken z = -2, vorne z+, x+ = links."""
import math
import numpy as np
from qtex import Tex, shades as S, mix, erode, dilate, face_flat as flat
from items import osc, noise, solid, scale_face, fur_face, tri_tex, flame_tex, furry, box6, eyes_face, look, leg, tail_chain, buddy_root, crystal_tex
from hats import circle_face

W = (255, 255, 255, 255)
K = (10, 8, 16, 255)


def G(c):
    """Leuchtende einfarbige Fläche."""
    return flat([tuple(c[:3]) + (255,)] * 7, glow=True, border=False, noise=0, grad=0)


def cross(m, g, t, px, planes=2, thick=0):
    for j in range(planes):
        q = m.group((0, 0, 0), parent=g, rot=[0, 180 / planes * j, 0])
        m.sprite(q, t, (-t.w * px / 2, t.h * px / 2, 0), px, thick, edges=thick > 0)


def disc(N, rings, alpha=255):
    """Scheibe aus Ringen: (innen, außen, Farbe, leuchtet)."""
    t = Tex(N, N); yy, xx = np.mgrid[0:N, 0:N]; r = np.hypot(xx - N / 2 + .5, yy - N / 2 + .5) / (N / 2)
    for lo, hi, c in rings:
        q = (r >= lo) & (r < hi); t.c[q] = (*c[:3], c[3] if len(c) > 3 else alpha); t.e[q] = True
    return t


# ============================================================ Himmelsdrache
def serpent(m, scale, belly, fin, mane, eye, R=10.2, turns=1.45, y0=-20.5, y1=3.2, speed=26):
    root = m.group((0, 0, 0))
    n = 24
    span = turns * 360
    f_tex = Tex(9, 8); fm = f_tex.poly([(0, 8), (2, 2), (4, 0), (5, 3), (9, 8)]); f_tex.bevel(fm, fin, outline=True, grad=2, glow=True)
    leg_t = flat(scale)
    def seg(k, extra=0.0):
        a = k / (n - 1)                                   # 0 = Kopf, 1 = Schwanzspitze
        ang = -a * span + extra
        y = y1 + (y0 - y1) * (a ** .92)
        g0 = m.group((0, y, 0), parent=root, rot=[0, ang, 0], spin=speed, osc=[osc("z", 6.5, 0.9, -k * 0.55)])
        return m.group((R, 0, 0), parent=g0, rot=[13, 0, 0], osc=[osc("y", 7, 0.9, -k * 0.55 + 1.2)]), a
    step = math.radians(span / (n - 1)) * R
    for k in range(1, n):
        g, a = seg(k)
        w = (2.9 - 0.5 * math.cos(a * math.pi * 2)) * (1 - a ** 3 * .78)
        h = w * .95
        sides = "lrtd" + ("b" if k == n - 1 else "") + ("f" if k == n - 1 else "")
        m.cube(g, (-w / 2, -h / 2, -step * .62), (w, h, step * 1.24), scale_face(scale, belly, seed=k), sides=sides)
        s = .30 * (1.25 - a * .7)
        fg = m.group((0, h / 2 - .15, 0), parent=g, rot=[0, 90, 0])
        m.sprite(fg, f_tex, (-f_tex.w * s / 2, f_tex.h * s, 0), s, .25, edges=False)
        if k in (4, 5, 13, 14) and k % 9 == 4:            # zwei Beinpaare mit Krallen
            for sx in (1, -1):
                lg = m.group((sx * w * .45, -h * .2, 0), parent=g, rot=[-35, 0, sx * 38], osc=[noise("x", 14, .8, k + sx)])
                m.cube(lg, (-.55, -2.6, -.55), (1.1, 2.8, 1.1), leg_t)
                m.cube(lg, (-.8, -3.3, -.4), (1.6, .8, 1.6), flat(S("#f4e8d0")))
    # Schwanzquaste
    g, _ = seg(n - 1)
    q = flame_tex(mane[6], mane[4], mane[2], 12, 18)
    tg = m.group((0, 0, step * .5), parent=g, rot=[90, 0, 0], pulse=1.6)
    cross(m, m.group((0, 1.8, 0), parent=tg), q, .36)
    # Kopf: Schnauze zeigt nach -z (Flugrichtung)
    g0, _ = seg(0)
    hd = m.group((0, .5, -step * .3), parent=g0, rot=[-10, 0, 0], osc=[noise("y", 9, .6), noise("x", 6, .5, 1.4)])
    sf = scale_face(scale, belly, seed=99)
    m.cube(hd, (-2.0, -1.5, -2.2), (4.0, 3.4, 4.4), sf)
    m.cube(hd, (-1.5, -.7, -5.2), (3.0, 1.7, 3.2), sf)                       # Schnauze
    m.cube(hd, (-1.7, .7, -5.4), (3.4, .7, 1.3), flat(scale, base=5))         # Nüstern
    for sx in (1, -1): m.cube(hd, (sx * .9 - .25, 1.0, -5.55), (.5, .3, .2), flat([K] * 7, border=False))
    jaw = m.group((0, -.8, -1.8), parent=hd, rot=[-16, 0, 0], osc=[noise("x", 5, 1.1)])
    m.cube(jaw, (-1.3, -.7, -3.2), (2.6, .8, 3.4), flat(belly))
    for sx in (1, -1):
        for z in (-4.9, -3.6): m.cube(hd, (sx * 1.25 - .2, -1.3, z), (.4, .7, .4), flat([W] * 7, border=False))
        m.cube(hd, (sx * 1.86 - .2, .35, -1.7), (.4, 1.0, 1.4), G(eye))       # Augen
        m.cube(hd, (sx * 1.9 - .3, 1.35, -2.1), (.6, .5, 2.2), flat(fin))     # Brauen
        hg = m.group((sx * 1.1, 1.7, .8), parent=hd, rot=[38, 0, -sx * 16])   # Geweih
        horn = flat(S("#f6e7c4"))
        m.cube(hg, (-.4, 0, -.4), (.8, 3.4, .8), horn); m.cube(hg, (sx * .3 - .25, 1.6, -.25), (1.6 if sx > 0 else -0.01 + 1.6, .5, .5) if sx > 0 else (.5, .5, .5), horn)
        h2 = m.group((0, 3.3, 0), parent=hg, rot=[-24, 0, 0]); m.cube(h2, (-.28, 0, -.28), (.56, 2.6, .56), horn)
        par = m.group((sx * 1.4, .4, -5.0), parent=hd, rot=[0, sx * -62, sx * 8])   # Barthaare schwingen nach
        for i in range(4):
            q = m.group((0, 0, 0 if i == 0 else 1.7), parent=par, osc=[noise("y", 10 + 4 * i, .9, -i * .8 + sx), noise("x", 8 + 3 * i, .7, -i * .7)])
            m.cube(q, (-.16, -.16, 0), (.32, .32, 1.8), G(mane[5])); par = q
    mt = flame_tex(mane[6], mane[4], mane[2], 14, 20)                         # Mähne aus drei Flammenkränzen
    for i, (z, s, rx) in enumerate(((1.6, .34, 62), (2.6, .30, 70), (.6, .26, 48))):
        for a in (-70, -35, 0, 35, 70):
            r = m.group((0, .3, z), parent=hd, rot=[0, 0, a])
            u = m.group((0, 1.4, 0), parent=r, rot=[rx, 0, 0], osc=[noise("x", 9, 1.0, a * .03 + i)], pulse=1.5)
            m.sprite(u, mt, (-mt.w * s / 2, mt.h * s, 0), s, 0, edges=False)
    return root


# ============================================================ Seraph: sechs Flügel + Strahlenkranz
def ray_ring(cols, N=88, rays=16):
    t = Tex(N, N); c = N / 2; yy, xx = np.mgrid[0:N, 0:N]
    r = np.hypot(xx - c + .5, yy - c + .5) / c; th = np.arctan2(yy - c + .5, xx - c + .5)
    ph = (th / (2 * math.pi) * rays) % 1; tri = 1 - np.abs(ph * 2 - 1)
    long_ = (np.floor(th / (2 * math.pi) * rays).astype(int) % 2 == 0)
    ln = np.where(long_, 1.0, .86)
    ray = (r > .66) & (r < .66 + (ln - .66) * tri ** .8 + .01)
    t.put(ray, cols[4], glow=True); t.put(erode(ray), cols[5], glow=True)
    for lo, hi, k in ((.56, .60, 3), (.60, .65, 6), (.65, .68, 4), (.44, .46, 5)): t.put((r >= lo) & (r < hi), cols[k], glow=True)
    dots = (np.abs(r - .51) < .025) & (((th / (2 * math.pi) * 24) % 1) < .45); t.put(dots, cols[6], glow=True)
    return t


def long_wing(sh, tip, w=104, h=78, seed=0):
    """Schlanker Flügel mit einzelnen, weich eingefärbten Federn. Wurzel rechts, Spitze links."""
    t = Tex(w, h); rng = np.random.RandomState(seed); yy, xx = np.mgrid[0:h, 0:w]
    arm = lambda u: (w - 3 - u * (w * .66), 20 - 15 * math.sin(min(1, u * 1.15) * math.pi * .62))       # Flügelarm: steigt an und biegt ab
    def feather(p0, p1, wd, k0, blend, dark=2):
        p0, p1 = np.array(p0), np.array(p1); d = p1 - p0; L = np.linalg.norm(d); d = d / L; n = np.array((-d[1], d[0]))
        u = ((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / L; bend = (u ** 2) * 3.0; v = (xx - p0[0]) * n[0] + (yy - p0[1]) * n[1] + bend * 0
        half = wd * np.where(u < .75, .75 + .25 * np.clip(u / .4, 0, 1), np.sqrt(np.clip(1 - ((u - .75) / .25) ** 2, 0, 1)))
        q = (u >= 0) & (u <= 1) & (np.abs(v) <= half)
        c1 = np.array(sh, float); c2 = np.array(tip, float); f = np.clip((u - blend) / (1 - blend), 0, 1)[..., None] ** 1.3
        idx = np.clip(np.round(k0 - v / wd * .9 + (rng.rand() - .5)), 2, 6).astype(int)
        col = c1[idx] * (1 - f) + c2[idx] * f; t.c[q] = col[q].astype(np.uint8); t.c[q, 3] = 255; t.e[q] = (f[..., 0] > .55)[q]
        ed = q & (v > half - 1.1); m_ = c1[dark] * (1 - f) + c2[1] * f; t.c[ed] = m_[ed].astype(np.uint8); t.c[ed, 3] = 255
        sh_ = q & (np.abs(v) < .55) & (u > .15) & (u < .9); t.c[sh_] = np.minimum(255, t.c[sh_].astype(int) + 22).astype(np.uint8)
    N = 15
    for i in range(N):                                                    # Schwungfedern von außen nach innen
        u = 1 - i / (N - 1); p0 = arm(u); a = math.radians(96 + 62 * u ** 1.5); ln = (30 + 26 * math.sin(min(1, u * 1.1) * math.pi * .55)) * (1 - .10 * (i % 2))
        feather(p0, (p0[0] + math.cos(a) * ln, p0[1] + math.sin(a) * ln), 4.6, 4.2, .45)
    for row, (cnt, ln, wd) in enumerate(((16, 21, 3.7), (15, 12, 3.2))):  # zwei Reihen Deckfedern
        for i in range(cnt):
            u = 1 - i / (cnt - 1); p0 = arm(u * .98); a = math.radians(98 + 56 * u ** 1.5); feather(p0, (p0[0] + math.cos(a) * ln, p0[1] + math.sin(a) * ln), wd, 4.9 + row * .6, 1.0, dark=3)
    pts = [arm(u / 24) for u in range(25)]
    for k, wd in ((4, 7), (5, 5), (6, 3)): t.put(t.line(pts, wd), sh[k])
    t.put(t.line([(x, y - 1) for x, y in pts], 1), sh[6]); return t


def angel(m, sh, tip):
    """Großes Flügelpaar mit einzelnen Federn, dahinter eine zweite, kleinere Federlage. Flügelspitze schlägt verzögert nach."""
    from banger import wing_base, mirror_tex
    for lay, (px, tilt, y, spread, z, seed) in enumerate(((.255, 13, -1.6, 28, 0, 1), (.20, -20, -4.2, 34, .3, 6))):
        full = long_wing(sh if lay == 0 else [mix(c, K, .16) for c in sh], tip, seed=seed); cut = 56
        inn, out = Tex(full.w - cut, full.h), Tex(cut + 2, full.h)
        inn.c = full.c[:, cut:].copy(); inn.e = full.e[:, cut:].copy(); out.c = full.c[:, :cut + 2].copy(); out.e = full.e[:, :cut + 2].copy()
        for side in (1, -1):
            ti, to = (inn, out) if side == 1 else (mirror_tex(inn), mirror_tex(out)); top = 20 * px; ph = -.7 * lay
            base = wing_base(m, -1.0 * side, y, lean=-14)
            g0 = m.group((0, 0, z), parent=base, rot=[0, -spread * side, -tilt * side], moveRot=[0, -10 * side, -6 * side],
                         osc=[osc("y", -15 * side, 1.0, ph, shape="flap", move=.5, moveSpeed=.9), osc("z", 7 * side, 1.0, ph + .25, shape="flap", move=.4), noise("x", 2, .5, 1.3)], pulse=1.0)
            win = ti.w * px; m.sprite(g0, ti, ((-win if side == 1 else 0), top, 0), px, .45, edges=False)
            g1 = m.group((-win if side == 1 else win, 0, 0), parent=g0, rot=[0, -8 * side, 0],
                         osc=[osc("y", -13 * side, 1.0, ph - .95, shape="flap", move=.5, moveSpeed=.9), osc("z", 5 * side, 1.0, ph - .7, shape="flap")], pulse=1.0)
            wo = to.w * px; m.sprite(g1, to, ((-wo + 2 * px if side == 1 else -2 * px), top, 0), px, .45, edges=False)


def seraph(m, sh, tip, shaft, ringc):
    from banger import wing_base, mirror_tex
    rg = m.group((0, .5, -5.4), rot=[-6, 0, 0], osc=[noise("x", 3, .4)], moveRot=[-10, 0, 0], pulse=1.2)
    N = ray_ring(ringc); spin = m.group((0, 0, 0), parent=rg, osc=[osc("z", 24, .12)])
    m.sprite(spin, N, (-7.6, 7.6, 0), 15.2 / N.w, .3, edges=False)
    full = long_wing(sh, tip, seed=2); cut = 56
    inn, out = Tex(full.w - cut, full.h), Tex(cut + 2, full.h)
    inn.c = full.c[:, cut:].copy(); inn.e = full.e[:, cut:].copy(); out.c = full.c[:, :cut + 2].copy(); out.e = full.e[:, :cut + 2].copy()
    for i, (y, tilt, px, spread, fold, ph, lean) in enumerate(((-1.0, 34, .215, 22, 12, 0, -10), (-3.2, -2, .20, 28, 13, -.8, -6), (-5.4, -36, .17, 34, 14, -1.6, 4))):
        for side in (1, -1):
            ti, to = (inn, out) if side == 1 else (mirror_tex(inn), mirror_tex(out)); top = 20 * px
            base = wing_base(m, -.9 * side, y, lean=lean)
            g0 = m.group((0, 0, -.25 * i), parent=base, rot=[0, -spread * side, -tilt * side], moveRot=[0, -8 * side, 0],
                         osc=[osc("y", -fold * side, 1.0, ph, shape="flap", move=.5, moveSpeed=.9), osc("z", 5 * side, 1.0, ph + .25, shape="flap")], pulse=1.0)
            win = ti.w * px; m.sprite(g0, ti, ((-win if side == 1 else 0), top, 0), px, .35, edges=False)
            g1 = m.group((-win if side == 1 else win, 0, 0), parent=g0, rot=[0, -7 * side, 0],
                         osc=[osc("y", -fold * .8 * side, 1.0, ph - .95, shape="flap"), osc("z", 3 * side, 1.0, ph - .7, shape="flap")], pulse=1.0)
            wo = to.w * px; m.sprite(g1, to, ((-wo + 2 * px if side == 1 else -2 * px), top, 0), px, .35, edges=False)


# ============================================================ Neunschwanz
def nine_tails(m, fur, tip, glow=True):
    """Neun lange Schweife im Fächer, S-förmig geschwungen, jeder mit eigener Welle."""
    root = m.group((0, -10.4, -2.0), moveRot=[14, 0, 0])
    sizes = [(1.3, 2.4), (1.7, 3.0), (2.3, 3.2), (2.9, 3.4), (3.1, 3.4), (2.7, 3.0), (1.9, 2.4), (1.0, 1.8)]
    tot = sum(q[1] for q in sizes)
    for j in range(9):
        a = (j - 4) * 25.0; back = j % 2                                     # jeder zweite liegt weiter hinten
        d = [mix(c, K, .10 * (1 - back)) for c in fur]
        fan = m.group((0, 0, 0), parent=root, rot=[0, 0, a], osc=[noise("z", 4, .45, j * 1.7)])
        par = m.group((0, .3, -.1), parent=fan, rot=[-4 + 16 * back, 0, 0]); prev = acc = 0; k = .92 if back else 1.0
        for i, (w, ln) in enumerate(sizes):
            w, ln = w * k, ln * k
            g = m.group((0, 0, -prev * .88), parent=par, rot=[(17, 17, 15, 9, 2, -7, -12)[i - 1] if i else 0, 0, 0],
                        osc=[noise("y", 3 + 1.6 * i, .7, -.7 * i + j * .9, move=.6), noise("x", 1.5 + 1.2 * i, .55, -.6 * i + j * 1.3, move=.8)], pulse=1.3 if glow and i > 4 else None)
            m.cube(g, (-w / 2, -w * .42, -ln * 1.12), (w, w * .84, ln * 1.12), fur_face(d, tip, acc / tot, (acc + ln / k) / tot, tip_at=.66, seed=j * 10 + i, glow_tip=glow), density=3, sides="lrtd" + ("b" if i == len(sizes) - 1 else "") + ("f" if i == 0 else ""))
            acc += ln / k; par = g; prev = ln
    return root


# ============================================================ Koi-Schwarm
def koi_side(base, spot, seed):
    def paint(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), base, outline=False, grad=2 if s in "lr" else 0, noise=.06, seed=seed)
        r = np.random.RandomState(seed * 7 + (3 if s in "lr" else ord(s)))
        for _ in range(2):
            c = t.ellipse(r.uniform(0, pw), r.uniform(0, ph * .5), r.uniform(1.6, 3.2), r.uniform(1.2, 2.4)); t.put(c, spot[3]); t.put(erode(c), spot[4])
        return t
    return paint


def koi(m, patterns, water, n=4, R=(10.5, 12.5)):
    root = m.group((0, 0, 0)); rng = np.random.RandomState(4)
    fin = lambda sh: (lambda t: (t.bevel(t.poly([(0, 1), (4, 0), (10, 5), (6, 6), (9, 11), (3, 9), (0, 7)]), [(*c[:3], 215) for c in sh], outline=False, grad=2), t)[1])(Tex(10, 11))
    for k in range(n):
        base, spot = patterns[k % len(patterns)]
        y = [-2.5, -12.5, -7.0, -17.5, 2.5][k]; rad = rng.uniform(*R)
        g0 = m.group((0, y, 0), parent=root, rot=[0, 360 / n * k + rng.uniform(-15, 15), 0], spin=32 + 5 * (k % 3), osc=[noise("z", 9, .35, k * 2.1), noise("x", 6, .3, k)])
        f = m.group((rad, 0, 0), parent=g0, rot=[0, 6, -14], osc=[osc("y", 9, 1.5, k), noise("x", 10, .4, k + 1)], scale=1.12)
        kp = lambda s: koi_side(base, spot, k * 5 + s)
        m.cube(f, (-1.3, -1.3, -3.4), (2.6, 2.8, 2.6), kp(1)); m.cube(f, (-.95, -.95, -4.3), (1.9, 1.9, 1.0), kp(2))
        for sx in (1, -1):
            m.cube(f, (sx * 1.32 - .12, .1, -2.9), (.24, .8, .8), flat([K] * 7, border=False)); m.cube(f, (sx * 1.40 - .12, .5, -2.9), (.24, .3, .3), G(W))
            fg = m.group((sx * 1.2, -.7, -1.4), parent=f, rot=[0, 0 if sx > 0 else 180, -sx * 30], osc=[osc("z", 22, 1.5, k + 1)])
            m.sprite(fg, fin(base), (0, 1.2, 0), .26, 0, edges=False)
            wg = m.group((sx * .9, -.6, -4.1), parent=f, rot=[20, sx * 25, 0]); m.cube(wg, (-.08, -1.2, -.08), (.16, 1.2, .16), flat(spot))
        dg = m.group((0, 1.4, -1.6), parent=f, rot=[0, -90, 0]); m.sprite(dg, fin(spot), (0, 2.1, 0), .3, 0, edges=False)
        par, w = f, 2.4
        for i, ln in enumerate((2.6, 2.2, 1.6)):
            q = m.group((0, 0, -.9 if i == 0 else (2.6, 2.2)[i - 1] * .92), parent=par, osc=[osc("y", 11 + 5 * i, 1.5, k - 1.0 * (i + 1))])
            w2 = (2.3, 1.7, 1.0)[i]
            m.cube(q, (-w2 / 2, -w2 * .55, 0), (w2, w2 * 1.1, ln), kp(3 + i)); par = q
        tg = m.group((0, 0, 1.4), parent=par, rot=[0, -90, 0], osc=[osc("y", 20, 1.5, k - 4)])
        m.sprite(tg, fin(base), (0, 2.6, 0), .48, 0, edges=False)
    # Wasserringe am Boden
    for i, (r, sp) in enumerate(((13.5, 10), (9, -16))):
        N = 72; t = disc(N, [(.93, .97, water[5]), (.80, .82, water[4]), (.60, .62, water[3])], 210)
        yy, xx = np.mgrid[0:N, 0:N]; th = np.arctan2(yy - N / 2, xx - N / 2); t.c[(np.sin(th * 3 + i) > .55)] = 0; t.e[t.c[..., 3] == 0] = False
        f = m.group((0, 0, 0), parent=m.group((0, -23.7 + i * .12, 0), parent=root, spin=sp, pulse=.9), rot=[-90, 0, 0]); m.sprite(f, t, (-r, r, 0), 2 * r / N, 0, edges=False)
    bt = disc(9, [(.62, 1.0, water[5]), (0, .25, W)], 230)
    for k in range(7):
        g0 = m.group((0, -21, 0), parent=root, rot=[0, rng.uniform(0, 360), 0], spin=9)
        gf = m.group((rng.uniform(7, 11), 0, 0), parent=g0, fall={"dist": 24.0, "speed": round(-rng.uniform(1.6, 2.8), 2), "phase": round(rng.uniform(0, 1), 3)})
        cross(m, gf, bt, rng.uniform(.14, .24))
    return root


# ============================================================ Schwarzes Loch
def black_hole(m, cols):
    root = m.group((0, -3.0, -10.0), scale=1.3, bob={"amp": .5, "speed": .6}, osc=[noise("x", 4, .3), noise("z", 5, .25, 2)], moveRot=[10, 0, 0])
    ball = m.group((0, 0, 0), parent=root); r = 3.3; d = flat([(6, 4, 12, 255)] * 7, border=False, noise=0)
    for a, b, c in ((r, r * .62, r * .62), (r * .62, r, r * .62), (r * .62, r * .62, r), (r * .86, r * .86, r * .62), (r * .86, r * .62, r * .86), (r * .62, r * .86, r * .86)):
        m.cube(ball, (-a, -b, -c), (2 * a, 2 * b, 2 * c), d)
    N = 128; yy, xx = np.mgrid[0:N, 0:N]; X, Y = xx - N / 2 + .5, yy - N / 2 + .5; rr = np.hypot(X, Y) / (N / 2); th = np.arctan2(Y, X)
    t = Tex(N, N); rng = np.random.RandomState(2)
    sw = np.zeros((N, N))
    for k in range(9): sw += rng.uniform(.3, 1) * np.sin(th * rng.randint(1, 6) + rr * rng.uniform(14, 34) * 1.0 + rng.uniform(0, 6))
    sw = sw / 3.2; v = np.clip((1 - (rr - .40) / .60) * 5.2 + sw * 1.5, 0, 6)
    on = (rr > .40) & (rr < 1) & (v > .8)
    t.c[on] = np.array(cols, np.uint8)[np.round(v).astype(int)][on]; t.e[on] = True
    t.c[on, 3] = np.clip(90 + v[on] * 40, 0, 255).astype(np.uint8)
    tilt = m.group((0, 0, 0), parent=root, rot=[22, 0, 14])
    sp = m.group((0, 0, 0), parent=tilt, spin=70); f = m.group((0, 0, 0), parent=sp, rot=[90, 0, 0]); m.sprite(f, t, (-9.6, 9.6, 0), 19.2 / N, 0, edges=False)
    lens = disc(56, [(.66, .72, cols[6]), (.72, .82, cols[5]), (.82, .92, (*cols[3][:3], 190)), (.92, 1.0, (*cols[2][:3], 90))])   # Lichtring um den Rand
    for ry in (0, 90): m.sprite(m.group((0, 0, 0), parent=root, rot=[0, ry, 0], pulse=1.1), lens, (-5.1, 5.1, 0), 10.2 / 56, 0, edges=False)
    for k in range(7):                                       # Trümmer stürzen hinein
        g0 = m.group((0, 0, 0), parent=tilt, rot=[0, k * 51, 0], spin=95 - k * 6); s = .35 + .15 * (k % 3)
        q = m.group((6.4 + (k * 37 % 5) * .7, (k % 3 - 1) * .5, 0), parent=g0, spin=140); m.cube(q, (-s, -s, -s), (2 * s, 2 * s, 2 * s), G(cols[5]) if k % 2 else flat(S("#5a5568")))
    return root


# ============================================================ Klingenflügel
def blade_wings(m, tex, light):
    from items import sword_tex
    for side in (1, -1):
        hub = m.group((side * 1.6, -2.6, -3.6), rot=[-14, side * 24, 0], moveRot=[-8, side * 8, 0], osc=[noise("x", 2, .5, side)])
        gem = m.group((side * 1.2, 0, 0), parent=hub, spin=80, pulse=2.0); cross(m, gem, crystal_tex(light), .3, thick=.4)
        for i in range(6):
            a = 26 + i * 21
            g = m.group((0, 0, -.35 * i), parent=hub, rot=[0, 0, -side * a], osc=[osc("z", -side * (5 + i * 1.4), .55, -.35 * i), osc("y", -side * 7, .55, -.35 * i + .8)], pulse=1.2)
            L = [.36, .41, .44, .43, .38, .31][i]
            q = m.group((0, 4.4, 0), parent=g, bob={"amp": .35, "speed": round(.9 + .13 * i, 2)})
            m.sprite(q, tex, (-tex.w * L / 2, tex.h * L, 0), L, .6)
        ar = disc(48, [(.88, .95, light[5]), (.72, .75, light[4])], 220); ar.c[24:, :] = 0; ar.e[24:, :] = False
    return m


# ============================================================ Splitterkrone
def shard_crown(m, sh, light):
    root = m.group((0, 10.4, 0), bob={"amp": .4, "speed": .7}, osc=[noise("x", 3, .4), noise("z", 3, .35, 1.7)], moveRot=[-8, 0, 0])
    sp = m.group((0, 0, 0), parent=root, spin=22)
    big, small = Tex(9, 24), Tex(7, 15)
    for t, p in ((big, [(4.5, 0), (9, 8), (6.5, 24), (2.5, 24), (0, 8)]), (small, [(3.5, 0), (7, 5), (5, 15), (2, 15), (0, 5)])):
        q = t.poly(p); t.bevel(q, sh, outline=True, glow=False, grad=3); c = t.w // 2
        t.put(t.line([(c, 2), (c, t.h - 2)], 1) & erode(q), light[6], glow=True); t.put(t.line([(c, 2), (1, t.h // 3)], 1) & erode(q), light[5], glow=True); t.e[q & ~erode(q)] = False
    for k in range(10):
        g = m.group((0, 0, 0), parent=sp, rot=[0, 36 * k, 0]); t, px = (big, .24) if k % 2 == 0 else (small, .24)
        q = m.group((0, 0, 5.3), parent=g, rot=[14, 0, 0], osc=[noise("x", 5, .5, k)], pulse=1.6)
        b = m.group((0, 0, 0), parent=q, bob={"amp": .35, "speed": round(1 + (k * 3 % 5) * .15, 2)})
        m.sprite(b, t, (-t.w * px / 2, t.h * px - .8, 0), px, .8)
    ring = disc(80, [(.90, 1.0, light[4]), (.93, .97, light[6])]); r2 = m.group((0, -.9, 0), parent=root, spin=-34, pulse=1.4)
    m.sprite(m.group((0, 0, 0), parent=r2, rot=[90, 0, 0]), ring, (-5.0, 5.0, 0), .125, .35, edges=False)
    for k in range(6):
        g = m.group((0, 1.2, 0), parent=root, rot=[0, 60 * k + 20, 0], spin=-50); q = m.group((3.4, 0, 0), parent=g, fall={"dist": 5.0, "speed": -1.4, "phase": k / 6}, pulse=3 + k * .4)
        m.cube(q, (-.18, -.18, -.18), (.36, .36, .36), G(light[6]))
    return root


# ============================================================ Kapuzen
def shell(m, outer, lining, top=2.2, side=1.0, bottom=.9, y0=-.5, r=4.7, h=9.4, belly=None):
    """Kapuze um den Kopf: vorne ein Loch fürs Gesicht."""
    g = m.group((0, 0, 0)); D = 2
    def front(pw, ph, s):
        t = Tex(pw, ph); a = solid(t); hole = t.rect(side * D, top * D, pw - 2 * side * D, ph - (top + bottom) * D); fr = a & ~hole
        t.bevel(fr, outer, outline=False, noise=.12, seed=5)
        if belly is not None: t.put(t.rect(0, ph - bottom * D, pw, bottom * D), belly[4])
        t.put(dilate(hole) & fr, lining[2]); t.c[hole] = 0
        return t
    def side_(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), outer, outline=False, noise=.14, grad=2, seed=ord(s))
        if belly is not None and s in "lrb": q = t.rect(0, ph - 5, pw, 5); t.put(q, belly[4]); t.put(t.rect(0, ph - 6, pw, 1) & (np.indices((ph, pw))[1] % 3 > 0), belly[3])
        return t
    m.cube(g, (-r, y0, -r), (2 * r, h, 2 * r), {"f": front, "b": side_, "l": side_, "r": side_, "t": side_, "d": None})
    return g


def shark_hood(m, skin, belly):
    g = shell(m, skin, S("#c8384a"), top=2.4, belly=belly)
    m.cube(g, (-4.3, 6.9, 4.4), (8.6, 2.4, 2.6), box6(flat(skin), flat(skin), bottom=flat(belly)))      # Schnauze
    m.cube(g, (-3.4, 7.5, 6.8), (6.8, 1.7, 1.2), box6(flat(skin), flat(skin), bottom=flat(belly)))
    tooth = Tex(5, 5); tooth.bevel(tooth.poly([(0, 0), (5, 0), (2.5, 5)]), S("#f6f4ee", light=.4), outline=False)
    up = Tex(5, 5); up.c = tooth.c[::-1].copy()
    for i in range(6):
        x = -4.0 + i * 1.35; m.sprite(g, tooth, (x, 6.95, 6.3 if 0 < i < 5 else 5.4), .26, .35, edges=False)
        if i < 6: m.sprite(g, up, (x, 1.7, 4.75), .24, .3, edges=False)
    for sx in (1, -1):
        m.cube(g, (sx * 4.72 - .25, 6.6, 2.0), (.5, 1.5, 1.5), flat([K] * 7, border=False)); m.cube(g, (sx * 4.86 - .25, 7.3, 2.8), (.5, .5, .5), G(W))
        for i in range(3): m.cube(g, (sx * 4.72 - .15, 2.6, -.6 - i * 1.2), (.3, 2.4, .45), flat(skin, base=1))
        fg = m.group((sx * 4.6, 1.6, -2.4), parent=g, rot=[0, 0, -sx * 28], osc=[noise("z", 7, .8, sx)]); fin = Tex(12, 9); fin.bevel(fin.poly([(0, 0), (12, 6), (9, 9), (0, 7)]), skin, grad=2)
        if sx < 0: fin.c = fin.c[:, ::-1].copy()
        m.sprite(fg, fin, (0 if sx > 0 else -12 * .3, 1.2, 0), .3, .6)
    f = Tex(16, 16); f.bevel(f.poly([(0, 16), (3, 7), (9, 1), (14, 0), (12, 6), (13, 11), (16, 16)]), skin, grad=3)
    m.sprite(m.group((0, 8.7, -.6), parent=g, rot=[0, 90, 0], osc=[noise("x", 3, .8)]), f, (-2.6, 5.2, 0), .34, 1.0)
    return g


def frog_hood(m, skin, belly, cheek=(255, 140, 160, 255)):
    g = shell(m, skin, belly, top=2.2, belly=belly)
    m.cube(g, (-4.4, 6.9, 4.5), (8.8, 1.3, .9), flat(skin)); m.cube(g, (-3.9, 7.05, 5.35), (7.8, .3, .1), flat([mix(skin[0], K, .4)] * 7, border=False))
    for sx in (1, -1):
        e = m.group((sx * 2.7, 9.3, 2.0), parent=g, osc=[noise("x", 5, .7, sx), noise("z", 4, .5, sx * 2)])
        m.cube(e, (-1.6, -.8, -1.6), (3.2, 2.9, 3.0), flat(skin))
        def eye(pw, ph, s):
            t = Tex(pw, ph); t.put(solid(t), skin[3]); q = t.ellipse(pw / 2, ph / 2, pw * .46, ph * .46); t.put(q, (250, 250, 245, 255)); t.put(t.ellipse(pw / 2, ph / 2, pw * .28, ph * .33), K); t.put(t.rect(pw / 2 - 1.5, ph / 2 - 2, 1.5, 1.5), W, glow=True); return t
        m.cube(e, (-1.3, -.4, 1.38), (2.6, 2.3, .3), {"f": eye, "b": None, "l": flat(skin), "r": flat(skin), "t": flat(skin), "d": flat(skin)}, density=4)
        m.cube(g, (sx * 3.95 - .6, 5.7 - 3.6, 4.6), (1.2, .8, .2), flat([cheek] * 7, border=False))
    return g


def dino_hood(m, skin, belly, spike):
    g = shell(m, skin, belly, top=2.4, belly=belly)
    m.cube(g, (-3.6, 7.0, 4.4), (7.2, 2.2, 2.2), box6(flat(skin), flat(skin), bottom=flat(belly)))
    for sx in (1, -1):
        m.cube(g, (sx * 1.2 - .3, 8.3, 6.5), (.6, .5, .2), flat([K] * 7, border=False))
        m.cube(g, (sx * 4.72 - .25, 6.8, 1.6), (.5, 1.5, 1.3), flat([W] * 7, border=False)); m.cube(g, (sx * 4.84 - .25, 6.9, 2.1), (.5, 1.2, .7), flat([K] * 7, border=False))
    tooth = Tex(4, 4); tooth.bevel(tooth.poly([(0, 0), (4, 0), (2, 4)]), S("#f6f4ee", light=.4), outline=False)
    for i in range(5): m.sprite(g, tooth, (-3.2 + i * 1.32, 7.05, 6.3), .27, .3, edges=False)
    sp = tri_tex(spike, 10, 9)
    for i, (y, z, a, s) in enumerate(((8.9, 2.6, 0, .26), (8.9, -.2, 0, .32), (8.7, -3.2, -30, .34), (6.4, -4.7, -80, .32), (3.4, -4.7, -90, .28), (.9, -4.7, -95, .22))):
        q = m.group((0, y, z), parent=g, rot=[a, 0, 0]); q2 = m.group((0, 0, 0), parent=q, rot=[0, 90, 0], osc=[noise("x", 3, .9, i)])
        m.sprite(q2, sp, (-5 * s, 9 * s, 0), s, .7)
    return g


def axolotl_hood(m, skin, gill, belly):
    g = shell(m, skin, belly, top=1.9, belly=belly)
    for sx in (1, -1):
        m.cube(g, (sx * 3.0 - .6, 7.6, 4.62), (1.2, 1.2, .25), flat([K] * 7, border=False)); m.cube(g, (sx * 3.0 - .1, 8.2, 4.75), (.45, .45, .25), G(W))
        for i, (y, a) in enumerate(((7.4, 34), (4.8, 6), (2.2, -20))):
            gg = m.group((sx * 4.6, y, -1.4), parent=g, rot=[0, sx * 26, sx * a], osc=[noise("z", sx * 9, .9, i * 1.1 + sx), noise("y", 8, .7, i)])
            t = Tex(18, 11); st = t.poly([(0, 4), (13, 3), (18, 5), (13, 7), (0, 7)]); t.bevel(st, skin, outline=False)
            for x in range(3, 17, 3):
                for sy in (1, -1): q = t.line([(x, 5), (x + 2, 5 - sy * 5)], 2) & ~st; t.put(q, gill[4]); t.put(q & t.rect(0, 0, 18, 2), gill[5]); t.put(q & t.rect(0, 9, 18, 2), gill[2])
            if sx < 0: t.c = t.c[:, ::-1].copy()
            m.sprite(gg, t, (0 if sx > 0 else -18 * .3, 1.65, 0), .3, .5)
    m.cube(g, (-1.6, 7.45, 4.66), (3.2, .3, .12), flat([gill[2]] * 7, border=False))
    f = Tex(22, 9); f.bevel(f.poly([(0, 9), (4, 3), (12, 0), (20, 4), (22, 9)]), gill, grad=2)
    m.sprite(m.group((0, 8.8, 0), parent=g, rot=[0, 90, 0]), f, (-4.0, 2.4, 0), .36, .4)
    return g


def shadow_hood(m, cloth, trim, eye):
    g = shell(m, cloth, S("#0e0b14"), top=1.6, side=.8, bottom=.6, r=4.9, h=9.8)
    fc = Tex(18, 18); fc.put(solid(fc), (7, 5, 11, 255))
    for x in (3, 11):
        q = fc.poly([(x, 7), (x + 4, 8 if x < 9 else 7), (x + 4, 10.5), (x, 10.5)]) if x < 9 else fc.poly([(x, 8), (x + 4, 7), (x + 4, 10.5), (x, 10.5)])
        fc.put(dilate(q), mix(eye, (7, 5, 11, 255), .55), glow=True); fc.put(q, eye, glow=True); fc.put(erode(q), W, glow=True)
    e = m.group((0, 0, 0), parent=g, pulse=1.3); m.cube(e, (-4.2, 0, 4.05), (8.4, 8.4, .1), {"f": lambda pw, ph, s: fc, "b": None, "l": None, "r": None, "t": None, "d": None})
    par, prev = g, None                                                         # Zipfel fällt nach hinten
    for i, (w, h, d) in enumerate(((7.4, 1.8, 7.4), (5.4, 2.0, 5.4), (3.6, 2.2, 3.4), (2.0, 2.4, 1.8))):
        q = m.group((0, 9.2 if i == 0 else (1.6, 1.8, 2.0)[i - 1], -.6 if i == 0 else -.5), parent=par, rot=[-6 if i == 0 else -24, 0, 0], osc=[noise("x", 2 + i, .6, -.6 * i), noise("z", 2 + i, .5, i)])
        m.cube(q, (-w / 2, 0, -d / 2), (w, h, d), flat(cloth, noise=.2)); par = q
    hem = Tex(44, 14)                                                           # zerfetzter Kragen über den Schultern
    for x in range(44): hh = 8 + int(3 * math.sin(x * .9) + 2 * math.sin(x * 2.3 + 1)); hem.c[:hh, x] = cloth[2 + (x * 7 % 3)]; hem.c[0:2, x] = trim[4]; hem.c[hh - 1, x] = cloth[1]
    for ry, z in ((0, 4.6), (90, 4.6), (180, 4.6), (270, 4.6)):
        q = m.group((0, .4, 0), parent=m.group((0, 0, 0), rot=[0, ry, 0], bone="body") if False else m.group((0, 0, 0), parent=g, rot=[0, ry, 0]))
        w = m.group((0, 0, z), parent=q, rot=[-16, 0, 0], osc=[noise("x", 4, .7, ry * .02)]); m.sprite(w, hem, (-5.5, .6, 0), .25, .25, edges=False)
    sm = flame_tex(mix(eye, W, .3), mix(eye, (20, 10, 30, 255), .3), mix(eye, (20, 10, 30, 255), .7), 10, 16); sm.c[sm.c[..., 3] > 0, 3] = 170
    for k in range(6):
        a = m.group((0, 3, 0), parent=g, rot=[0, k * 60, 0], spin=14); q = m.group((5.6, 0, 0), parent=a, fall={"dist": 11.0, "speed": -2.2, "phase": round(k * .37 % 1, 2)}, pulse=2 + k * .3); cross(m, q, sm, .2)
    return g


# ============================================================ Begleiter
def capybara(m, fur, dark, orange=True):
    import items as IT
    root = buddy_root(m, .8, .9, ground=4.4)
    m.cube(root, (-2.2, -3.0, -4.4), (4.4, 4.2, 6.6), box6(furry(fur), furry(fur), bottom=flat(dark)))
    head = look(m, root, (0, .3, 1.8), 16, 5, 1.1)
    def face(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), fur, outline=False, noise=.14); y = int(ph * .3)
        for x in (1, pw - 4): t.put(t.rect(x, y, 3, 1), K); t.put(t.rect(x, y + 1, 2, 1), dark[2])                 # entspannte Augen
        return t
    m.cube(head, (-1.9, -.4, -1.2), (3.8, 3.6, 3.6), box6(face, furry(fur)))
    def snout(pw, ph, s):
        t = Tex(pw, ph); t.bevel(solid(t), dark, outline=False, noise=.1, grad=1); t.put(t.rect(1, 1, 2, 1), K); t.put(t.rect(pw - 3, 1, 2, 1), K); t.put(t.rect(pw // 2, ph - 3, 1, 2), dark[0]); t.put(t.rect(2, ph - 2, pw - 4, 1), dark[0]); return t
    m.cube(head, (-1.6, -.4, 2.4), (3.2, 2.5, 1.7), box6(snout, flat(dark), top=furry(fur)))
    for sx in (1, -1):
        e = m.group((sx * 1.4, 3.1, -.6), parent=head, osc=[noise("z", sx * 9, 1.8, sx)]); m.cube(e, (-.5, 0, -.35), (1.0, .9, .7), flat(dark))
        leg(m, root, (sx * 1.3, -2.9, 1.2), (1.2, 1.6, 1.2), flat(dark), 0 if sx > 0 else math.pi); leg(m, root, (sx * 1.3, -2.9, -3.2), (1.3, 1.6, 1.4), flat(dark), math.pi if sx > 0 else 0)
    if orange:
        o = m.group((0, 3.2, .4), parent=head, osc=[noise("z", 5, .8), noise("x", 4, .7, 1)]); sh = S("#ff9a1c", light=.5)
        m.cube(o, (-1.0, 0, -1.0), (2.0, 1.7, 2.0), flat(sh)); m.cube(o, (-.75, 1.7, -.75), (1.5, .2, 1.5), flat(sh)); m.cube(o, (-.15, 1.8, -.15), (.3, .5, .3), flat(S("#6a4a22"))); m.cube(o, (0, 2.0, -.35), (1.2, .2, .7), flat(S("#4ab84a")))
    return root


def duck(m, body, beak, hat=None):
    root = buddy_root(m, .9, 1.2, ground=3.6)
    m.cube(root, (-1.9, -2.3, -2.6), (3.8, 3.0, 4.6), furry(body)); m.cube(root, (-1.3, -.6, -3.5), (2.6, 1.6, 1.2), furry(body))
    head = look(m, root, (0, .5, 1.0), 26, 9, .4)
    m.cube(head, (-1.7, -.2, -1.6), (3.4, 3.4, 3.2), box6(eyes_face(body, eye=(20, 18, 24, 255), blush=(255, 150, 120, 255), eye_y=.3, gap=.22), furry(body)))
    b = m.group((0, .9, 1.5), parent=head, osc=[noise("x", 6, 1.4)]); m.cube(b, (-1.0, 0, 0), (2.0, .55, 1.5), flat(beak)); m.cube(b, (-.8, -.4, 0), (1.6, .4, 1.1), flat(beak, base=2))
    for sx in (1, -1):
        w = m.group((sx * 1.9, .2, .4), parent=root, osc=[noise("z", -sx * 16, 1.6, sx), osc("z", -sx * 5, 5, 0, move=4)]); m.cube(w, (-.2 if sx > 0 else -.3, -1.7, -2.2), (.5, 1.9, 2.6), flat(body, base=2))
        leg(m, root, (sx * .9, -2.2, -.2), (.5, 1.3, .5), flat(beak), 0 if sx > 0 else math.pi)
    if hat is not None:
        h = m.group((0, 3.1, 0), parent=head, osc=[noise("z", 4, .8)])
        m.cube(h, (-1.5, 0, -1.5), (3.0, .35, 3.0), flat(hat)); m.cube(h, (-1.0, .3, -1.0), (2.0, 1.8, 2.0), flat(hat)); m.cube(h, (-1.05, .35, -1.05), (2.1, .5, 2.1), flat(S("#e8283c")))
    return root


# ============================================================ Überarbeitete ältere Teile
def halo(m, ring, y=11.8):
    """Heiligenschein: Strahlenring, innen ein zweiter Ring gegenläufig, Funken."""
    root = m.group((0, y, 0), bob={"amp": .45, "speed": .8}, pulse=1.3, osc=[noise("x", 6, .35), noise("z", 5, .3, 1.9)], moveRot=[-10, 0, 0])
    N = 96; t = Tex(N, N); c = N / 2; yy, xx = np.mgrid[0:N, 0:N]; r = np.hypot(xx - c + .5, yy - c + .5) / c; th = np.arctan2(yy - c + .5, xx - c + .5)
    for lo, hi, k in ((.62, .65, 2), (.65, .69, 5), (.69, .74, 6), (.74, .78, 5), (.78, .81, 3)): t.put((r >= lo) & (r < hi), ring[k], glow=True)
    ph = (th / (2 * math.pi) * 12) % 1; tri = 1 - np.abs(ph * 2 - 1); long_ = np.floor((th / (2 * math.pi) * 12)).astype(int) % 3 == 0
    ray = (r >= .81) & (r < .81 + np.where(long_, .19, .10) * np.clip(tri * 1.5 - .5, 0, 1)); t.put(ray, ring[4], glow=True)
    t.put((np.abs(r - .715) < .02) & (np.cos(th * 12) > .93), W, glow=True)
    a = m.group((0, 0, 0), parent=root, spin=26); m.sprite(m.group((0, 0, 0), parent=a, rot=[90, 0, 0]), t, (-6.2, 6.2, 0), 12.4 / N, .7)
    i = disc(64, [(.88, .93, ring[4]), (.93, 1.0, ring[6])]); yy, xx = np.mgrid[0:64, 0:64]; q = (np.arctan2(yy - 31.5, xx - 31.5) / (2 * math.pi) * 8 % 1) > .72; i.c[q] = 0; i.e[q] = False
    b = m.group((0, .55, 0), parent=root, spin=-44); m.sprite(m.group((0, 0, 0), parent=b, rot=[90, 0, 0]), i, (-3.3, 3.3, 0), 6.6 / 64, .25, edges=False)
    for k in range(5):
        g = m.group((0, -.6, 0), parent=root, rot=[0, 72 * k, 0], spin=20); f = m.group((4.4, 0, 0), parent=g, fall={"dist": 3.4, "speed": -1.0, "phase": k / 5}, pulse=3 + k * .3); m.cube(f, (-.16, -.16, -.16), (.32, .32, .32), G(ring[6]))
    return root


def planet(m, body, ring, y=13.8):
    root = m.group((0, y, 0), bob={"amp": .5, "speed": .8}, moveRot=[-8, 0, 0], osc=[noise("z", 5, .35)])
    ball = m.group((0, 0, 0), parent=root, rot=[0, 0, 18], spin=22); nb_ = len(body)
    def bands(pw, ph, s):
        t = Tex(pw, ph); yy, xx = np.mgrid[0:ph, 0:pw]
        v = np.sin(yy * 1.25 + .9 * np.sin(xx * .7)) + .6 * np.sin(yy * 2.7 + xx * .35); idx = np.clip(np.round(3.4 + v * 1.5), 1, nb_ - 1).astype(int); t.c[:] = np.array(body, np.uint8)[idx]
        q = t.ellipse(pw * .65, ph * .62, 2.6, 1.6); t.put(q, body[1]); t.put(erode(q), body[2]); return t
    r = 3.6
    for a, b, c in ((r, r * .55, r * .55), (r * .55, r, r * .55), (r * .55, r * .55, r), (r * .8, r * .8, r * .55), (r * .8, r * .55, r * .8), (r * .55, r * .8, r * .8), (r * .7, r * .7, r * .7)): m.cube(ball, (-a, -b, -c), (2 * a, 2 * b, 2 * c), bands, density=3)
    N = 110; t = Tex(N, N); yy, xx = np.mgrid[0:N, 0:N]; rad = np.hypot(xx - N / 2 + .5, yy - N / 2 + .5) / (N / 2); rng = np.random.RandomState(3); al = rng.randint(120, 255, 64); kk = rng.randint(2, 7, 64)
    q = (rad > .60) & (rad < 1) & ~((rad > .80) & (rad < .83)); b_ = (rad * 63).astype(int).clip(0, 63); t.c[q] = np.array(ring, np.uint8)[kk[b_]][q]; t.c[q, 3] = al[b_][q]; t.e[q] = True
    tilt = m.group((0, 0, 0), parent=root, rot=[16, 0, 18]); s = m.group((0, 0, 0), parent=tilt, spin=-26); m.sprite(m.group((0, 0, 0), parent=s, rot=[90, 0, 0]), t, (-7.6, 7.6, 0), 15.2 / N, 0, edges=False)
    for k, (R, sz, sp) in enumerate(((8.8, .9, 48), (7.0, .55, -70))):
        g = m.group((0, 0, 0), parent=root, rot=[-20 + 40 * k, 60 * k, 0], spin=sp); mo = m.group((R, 0, 0), parent=g, spin=30); m.cube(mo, (-sz, -sz * .7, -sz * .7), (2 * sz, 1.4 * sz, 1.4 * sz), flat(S("#c9c6d2"))); m.cube(mo, (-sz * .7, -sz, -sz * .7), (1.4 * sz, 2 * sz, 1.4 * sz), flat(S("#c9c6d2"))); m.cube(mo, (-sz * .7, -sz * .7, -sz), (1.4 * sz, 1.4 * sz, 2 * sz), flat(S("#c9c6d2")))
    return root


def neon_suit(m, cloth, light):
    """Techwear: Panzerplatten, Leiterbahnen, Reaktor auf der Brust, leuchtende Nähte."""
    from wear import BONES
    D = 4
    plate = S("#2b2d38", light=.3)
    for bone, frm, size in BONES + [("legL", (-2, -12, -2), (4, 12, 4)), ("legR", (-2, -12, -2), (4, 12, 4))]:
        g = m.group((0, 0, 0), bone=bone, pulse=1.2)
        def face(pw, ph, s, bone=bone):
            t = Tex(pw, ph); yy, xx = np.mgrid[0:ph, 0:pw]; a = solid(t); t.bevel(a, cloth, outline=False, rim=False, inner_shadow=False, grad=1)
            t.c[((xx + yy) % 4 == 0) & (yy % 2 == 0)] = cloth[4]                                  # feines Gewebe
            def pl(q, k=0): t.bevel(q, plate, grad=2, seed=k)
            def ln(p, k=4, w=1): t.put(t.line(p, w), light[k], glow=True)
            c = pw / 2
            if s in "td": t.put(a, plate[2]); return t
            if bone == "body" and s == "f":
                pl(t.poly([(2, 2), (c - 2, 4), (c - 2, 20), (4, 22), (2, 14)]), 1); pl(t.poly([(pw - 3, 2), (c + 1, 4), (c + 1, 20), (pw - 5, 22), (pw - 3, 14)]), 2)
                for y in (25, 32, 39): pl(t.poly([(6, y), (c - 2, y + 1), (c - 2, y + 5), (8, y + 5)]), y); pl(t.poly([(pw - 7, y), (c + 1, y + 1), (c + 1, y + 5), (pw - 9, y + 5)]), y + 1)
                o = t.ellipse(c, 12, 5.2, 5.2); t.put(o, plate[0]); t.put(t.ellipse(c, 12, 4.3, 4.3), light[4], glow=True); t.put(t.ellipse(c, 12, 2.9, 2.9), light[1], glow=True); t.put(t.ellipse(c, 12, 1.8, 1.8), W, glow=True)
                ln([(c, 18), (c, ph - 1)]); ln([(3, 23), (c - 3, 23)]); ln([(pw - 4, 23), (c + 2, 23)]); ln([(2, 1), (c - 5, 8)], 5); ln([(pw - 3, 1), (c + 4, 8)], 5)
            elif bone == "body" and s == "b":
                pl(t.poly([(4, 3), (pw - 5, 3), (pw - 8, 18), (7, 18)]), 3); ln([(c, 4), (c, ph - 2)], 5, 2)
                for y in range(6, ph - 6, 6): ln([(c - 5, y), (c, y + 3)]); ln([(c + 4, y), (c, y + 3)])
            elif bone == "body": ln([(c, 0), (c, 16)]); ln([(c, 16), (c + 3, 21)]); ln([(c + 3, 21), (c + 3, ph)]); pl(t.rect(2, 28, pw - 4, 8), 4)
            elif bone.startswith("arm"):
                pl(t.poly([(0, 0), (pw, 0), (pw, 10), (c, 14), (0, 10)]), 5); pl(t.rect(1, 28, pw - 2, 12), 6)
                ln([(0, 12), (c, 16)], 5); ln([(c, 16), (pw, 12)], 5); ln([(c, 17), (c, 27)]); ln([(2, 34), (pw - 3, 34)]); ln([(0, ph - 5), (pw, ph - 5)], 5)
            else:
                pl(t.poly([(2, 18), (pw - 3, 18), (pw - 4, 28), (c, 31), (3, 28)]), 7)                # Knie
                ln([(c, 0), (c, 16)]) if s in "lr" else None; ln([(2, 16), (pw - 3, 16)], 5); ln([(c, 33), (c, ph - 1)]); ln([(0, ph - 3), (pw, ph - 3)])
                if s in "lr": pl(t.rect(3, 5, pw - 6, 9), 8); ln([(5, 9), (pw - 6, 9)])
            return t
        m.cube(g, frm, size, face, inflate=.32, density=D, sides="fblrt")
    return m


def fairy_wings(m, sh, spark):
    """Libellenflügel: vier schlanke, durchscheinende Flügel mit Adern, die schnell zittern."""
    from banger import wing_base, mirror_tex
    def art(w, h, seed):
        t = Tex(w, h); yy, xx = np.mgrid[0:h, 0:w]; u = 1 - (xx + .5) / w; cy = h * (.62 - .16 * np.sin(u * math.pi * .9))
        half = h * .46 * np.clip(np.sin(np.clip(u * 1.02, 0, 1) ** .72 * math.pi), 0, 1) ** .62
        q = (np.abs(yy - cy) < half); edge = q & ~erode(erode(q)); f = np.clip((yy - cy) / np.maximum(half, 1) * .5 + .5, 0, 1)
        col = np.array(sh, float); idx = np.clip(np.round(6 - 3.2 * f - 1.0 * u), 0, 6).astype(int); t.c[q] = col[idx][q]; t.c[q, 3] = (120 + 90 * u)[q].astype(np.uint8)
        rng = np.random.RandomState(seed); v = np.zeros((h, w), bool)
        for k in range(5):                                             # Längsadern, von der Wurzel aufgefächert
            e = -.8 + k * .4; pts = [(w - 1 - i / 20 * w * .97, float(h * .60 + (h * (.62 - .16 * math.sin(i / 20 * math.pi * .9)) - h * .60) * min(1, i / 6) + e * h * .42 * math.sin(min(1, (i / 20) ** .8) * math.pi) ** .7)) for i in range(21)]; v |= t.line(pts, 1)
        for k in range(12): x = w * (.08 + .07 * k); v |= t.line([(x, rng.uniform(0, h * .4)), (x + rng.uniform(-5, 5), rng.uniform(h * .5, h))], 1) & (rng.rand(h, w) < .8)
        t.put(v & q, (*sh[6][:3], 235), glow=True); t.put(edge, (*sh[5][:3], 255), glow=True)
        for _ in range(9): x, y = rng.randint(2, w - 2), rng.randint(2, h - 2); (t.put(t.rect(x - 1, y, 3, 1) | t.rect(x, y - 1, 1, 3), spark, glow=True) if q[y, x] else None)
        return t
    big, low = art(76, 34, 3), art(56, 28, 5)
    for side in (1, -1):
        for i, (t, y, tilt, px, back, ph) in enumerate(((big, -1.6, 24, .27, 26, 0), (low, -4.6, -30, .27, 30, .9))):
            tt = t if side == 1 else mirror_tex(t); b0 = wing_base(m, side * -1.0, y, lean=-12)
            g = m.group((0, 0, -.6 - .3 * i), parent=b0, rot=[0, -side * back, -side * tilt], moveRot=[0, -side * 8, 0],
                        osc=[osc("y", side * 15, 4.6, ph, moveSpeed=.4), osc("z", side * 5, 4.6, ph + .8), osc("z", side * 4, .7, ph, shape="noise")], pulse=1.6)
            m.sprite(g, tt, ((-t.w * px if side == 1 else 0), t.h * px * .6, 0), px, 0, edges=False)
    rng = np.random.RandomState(8)
    dot = Tex(5, 5); dot.put(dot.rect(2, 0, 1, 5) | dot.rect(0, 2, 5, 1), spark, glow=True)
    for k in range(8):
        g = m.group((rng.uniform(-13, 13), 2, rng.uniform(-9, -4)), fall={"dist": 18.0, "speed": round(rng.uniform(1.6, 3), 2), "phase": round(rng.uniform(0, 1), 2)}, pulse=rng.uniform(2, 5), spin=60)
        cross(m, g, dot, .2)


def add(mk, creature, head_pet, sword_tex):
    L, E, N = "Legendär", "Episch", "Selten"
    c = lambda *a, **k: S(*a, **k)
    ink, fr, vo, au, re, gr, qe = ["#2a0508", "#ff4a4a"], ["#06243d", "#5cc8ff"], ["#0d0418", "#a05cff"], ["#2a1d05", "#f0c14b"], ["#2a0705", "#ff6a1a"], ["#062a17", "#3ad06b"], ["#101012", "#ffd228"]
    M = "Mythisch"
    mk("sky-dragon", "Himmelsdrache", "aura", M, ink, serpent, c("#d02a34"), c("#ffd98a", light=.6), c("#ffb02e", light=.6), c("#ff8a1c", light=.7), (255, 240, 120, 255))
    mk("jade-dragon", "Jadedrache", "aura", M, gr, serpent, c("#1fa06a"), c("#f4eec0", light=.6), c("#8affc0", light=.6), c("#3affa0", light=.7), (255, 230, 90, 255), base="sky-dragon")
    mk("frost-dragon", "Eisdrache", "aura", M, fr, serpent, c("#3a8ae0"), c("#eefaff", light=.6), c("#bff4ff", light=.6), c("#5cd8ff", light=.7), (240, 255, 255, 255), base="sky-dragon")
    mk("void-dragon", "Void-Drache", "aura", M, vo, serpent, c("#3a2060"), c("#c79bff", light=.6), c("#ff5fd2", light=.6), c("#b04dff", light=.7), (255, 120, 230, 255), base="sky-dragon")
    mk("seraph-wings", "Seraph", "wings", M, ["#2a2410", "#ffe27a"], seraph, c("#f4f3f0", light=.6), c("#ffd228", light=.6), c("#e8c060"), c("#ffcf3a", light=.7))
    mk("void-seraph-wings", "Void-Seraph", "wings", M, vo, seraph, c("#33264a"), c("#c77dff", light=.6), c("#7b2fe0"), c("#b04dff", light=.7), base="seraph-wings")
    mk("ember-seraph-wings", "Glut-Seraph", "wings", M, re, seraph, c("#d8401a"), c("#ffd86b", light=.6), c("#8a1c08"), c("#ff8a1c", light=.7), base="seraph-wings")
    mk("nine-tails", "Neunschwanz", "back", M, ["#2a1206", "#ff8a3d"], nine_tails, c("#f08a34"), c("#fff6ea", light=.6), False)
    mk("spirit-nine-tails", "Geister-Neunschwanz", "back", M, fr, nine_tails, c("#eef4ff", light=.5), c("#5cc8ff", light=.6), base="nine-tails")
    mk("void-nine-tails", "Void-Neunschwanz", "back", M, vo, nine_tails, c("#33264a"), c("#d06bff", light=.6), base="nine-tails")
    wa = c("#5cd8ff", light=.6)
    mk("aura-koi", "Koi-Schwarm", "aura", L, ["#06243d", "#ff7a4a"], koi, [(c("#f8f6f2", light=.5), c("#f0502a")), (c("#f8f6f2", light=.5), c("#2a2a34")), (c("#ff9a2a", light=.5), c("#fff2dc", light=.5))], wa)
    mk("aura-gold-koi", "Goldkoi-Schwarm", "aura", L, au, koi, [(c("#ffc83a", light=.6), c("#fff4c8", light=.5)), (c("#f8f6f2", light=.5), c("#ffb01c"))], c("#ffd86b", light=.6), base="aura-koi")
    hot = [(60, 10, 20, 255), (150, 30, 20, 255), (230, 80, 20, 255), (255, 140, 30, 255), (255, 190, 70, 255), (255, 228, 150, 255), (255, 255, 240, 255)]
    pur = [(20, 10, 60, 255), (70, 20, 140, 255), (140, 40, 220, 255), (190, 90, 255, 255), (230, 140, 255, 255), (255, 200, 255, 255), (255, 250, 255, 255)]
    mk("black-hole", "Schwarzes Loch", "back", M, re, black_hole, hot)
    mk("void-black-hole", "Void-Singularität", "back", M, vo, black_hole, pur, base="black-hole")
    sw = lambda a, b, g, gr_, p: sword_tex(c(a, light=.6), c(b), c(g), c(gr_), c(p), glow=True)
    mk("blade-wings", "Klingenflügel", "wings", L, fr, blade_wings, sw("#9fe2ff", "#ffffff", "#2a74cc", "#1d2a44", "#bfeaff"), c("#7fdcff", light=.7))
    mk("ember-blade-wings", "Glut-Klingenflügel", "wings", L, re, blade_wings, sw("#ff7a2a", "#ffe27a", "#2a1208", "#3a1a10", "#ffb02e"), c("#ff9a3a", light=.7), base="blade-wings")
    mk("void-blade-wings", "Void-Klingenflügel", "wings", L, vo, blade_wings, sw("#a05cff", "#f1d6ff", "#140a20", "#1e1428", "#ff5fd2"), c("#c77dff", light=.7), base="blade-wings")
    mk("shard-crown", "Splitterkrone", "hat", L, au, shard_crown, c("#f0b83a", light=.6), c("#ffe27a", light=.7))
    mk("void-shard-crown", "Void-Splitterkrone", "hat", L, vo, shard_crown, c("#6a2fc0", light=.6), c("#e08aff", light=.7), base="shard-crown")
    mk("frost-shard-crown", "Eissplitterkrone", "hat", L, fr, shard_crown, c("#5cb8ff", light=.7), c("#d8faff", light=.7), base="shard-crown")
    mk("ruby-shard-crown", "Rubinsplitterkrone", "hat", L, ink, shard_crown, c("#d8203a", light=.6), c("#ff9ab0", light=.7), base="shard-crown")
    mk("shark-hood", "Hai-Kapuze", "hat", L, ["#0b2238", "#6fa8d8"], shark_hood, c("#5b84ac"), c("#eef2f6", light=.4))
    mk("pink-shark-hood", "Rosa Hai-Kapuze", "hat", L, ["#3a0f24", "#ff9ec8"], shark_hood, c("#ff8fbd"), c("#fff0f6", light=.4), base="shark-hood")
    mk("frog-hood", "Frosch-Kapuze", "hat", E, gr, frog_hood, c("#58b848"), c("#e4f0a8", light=.4))
    mk("dino-hood", "Dino-Kapuze", "hat", E, ["#062a17", "#ffb02e"], dino_hood, c("#3f9e8a"), c("#f2ecc4", light=.4), c("#ff9a2a"))
    mk("axolotl-hood", "Axolotl-Kapuze", "hat", L, ["#3a0f24", "#ff9ec8"], axolotl_hood, c("#ffb6d0", light=.5), c("#f0407e"), c("#fff0f4", light=.4))
    mk("shadow-hood", "Schattenkapuze", "hat", L, vo, shadow_hood, c("#2a2434"), c("#7b2fe0"), (190, 110, 255, 255))
    mk("blood-hood", "Blutkapuze", "hat", L, ink, shadow_hood, c("#4a1620"), c("#d8a030"), (255, 60, 50, 255), base="shadow-hood")
    creature("capybara", "Capybara", L, ["#2a1206", "#d9a066"], capybara, c("#a8713e"), c("#6a4426"))
    creature("duck", "Ente", E, ["#2a2206", "#ffd93a"], duck, c("#ffd93a", light=.5), c("#ff8a1c"))
    creature("sir-duck", "Sir Ente", L, ["#18181b", "#ffd93a"], duck, c("#f6f6f0", light=.4), c("#ff8a1c"), c("#24242c"), base="duck")
    head_pet("capybara", "Capybara", L, ["#2a1206", "#d9a066"], capybara, c("#a8713e"), c("#6a4426"))
    head_pet("duck", "Ente", E, ["#2a2206", "#ffd93a"], duck, c("#ffd93a", light=.5), c("#ff8a1c"))
