"""Drachenflügel wie im Referenzbild: echte 3D-Knochen (Würfel) + Flughaut als Fläche mit Verlauf."""
import math
import numpy as np
from qtex import Tex, mix, erode, dilate, nb, face_flat
from wingart import lerp, bez

PX = 0.5                         # Modell-Pixel je Texel
X0, Y1, TW, TH = -20.0, 12.0, 44, 46   # Texturfeld der Haut im Flügelraum


def osc(axis, amp, speed, phase=0, **kw):
    d = {"axis": axis, "amp": amp, "speed": speed, "phase": phase}
    d.update({k: v for k, v in kw.items() if v is not None})
    return d


S_, E_, W_ = (0.0, 0.0), (-5.0, 7.5), (-11.5, 9.5)
FINGERS = [(-19.0, 4.0), (-17.5, -3.5), (-13.5, -9.0), (-7.5, -10.5)]
BACK = (-1.0, -7.0)


def to_tex(p):
    return ((p[0] - X0) / PX, (Y1 - p[1]) / PX)


def membrane(mem, edge, vein=None, glow_edge=False):
    t = Tex(TW, TH)
    poly = [to_tex(S_), to_tex(E_), to_tex(W_), to_tex(FINGERS[0])]
    pts = FINGERS + [BACK]
    for a, b in zip(pts, pts[1:]):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        ctrl = lerp(mid, W_, 0.28)
        for k in range(1, 10):
            poly.append(to_tex(bez(a, ctrl, b, k / 10)))
        poly.append(to_tex(b))
    m = t.poly(poly)
    yy, xx = np.mgrid[0:TH, 0:TW]
    lx, ly = X0 + (xx + .5) * PX, Y1 - (yy + .5) * PX
    d = np.hypot(lx - W_[0], ly - W_[1])
    idx = np.clip(1 + (d / 4.2).astype(int), 1, 5)
    # Falten: dunkler direkt neben jedem Finger (Schattenseite)
    for f in FINGERS:
        vx, vy = f[0] - W_[0], f[1] - W_[1]
        L = math.hypot(vx, vy)
        px_, py_ = lx - W_[0], ly - W_[1]
        proj = (px_ * vx + py_ * vy) / L
        dist = np.abs(px_ * vy - py_ * vx) / L
        near = (dist < 1.6) & (proj > 0) & (proj < L)
        idx = np.where(near, np.maximum(idx - 1, 1), idx)
    pal = np.array(mem, np.uint8)
    t.c[m] = pal[idx[m]]
    # heller Rand (wie im Bild: orange-rote Kante)
    rim = m & ~erode(erode(m))
    t.c[rim] = edge[4]
    t.e[rim] = glow_edge
    t.c[m & ~erode(m)] = edge[2]
    if vein is not None:
        for f in FINGERS:
            a, b = to_tex(lerp(W_, f, 0.15)), to_tex(lerp(W_, f, 0.85))
            off = (a[0] + 2.5, a[1] + 1.5), (b[0] + 2.5, b[1] + 1.5)
            v = t.line(list(off), 1) & erode(m)
            t.c[v] = vein; t.e[v] = True
    return t


def bone(model, g, p0, p1, thick, paint, z=0.0):
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0) + thick * 0.6
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
    model.cube(g, (cx - L / 2, cy - thick / 2, z - thick / 2), (L, thick, thick), paint, rot=[0, 0, ang])


SPLIT_X = E_[0]                  # Falz am Ellbogen: äußerer Teil (Unterarm, Finger, Haut) schwingt nach


def dragon_wings(model, mem, edge, bone_pal, claw_pal, vein=None, glow_edge=False, root=(-1.6, -4.0, -2.15), lean=-24,
                 spread=28, tilt=-6, flap=17, speed=1.1, pulse=1.6):
    """Schulter schlägt mit echtem Flügelschlag ("flap"), der äußere Teil ab dem Ellbogen faltet verzögert
    nach (Follow-through) – die Haut knickt am Ellbogen wie bei einer echten Fledermaus/Drachen-Schwinge.
    Beim Laufen werden die Flügel enger angelegt und schlagen schneller."""
    tex = membrane(mem, edge, vein, glow_edge)
    cut = int(round((SPLIT_X - X0) / PX))
    t_out = Tex(cut + 1, TH); t_out.c = tex.c[:, :cut + 1].copy(); t_out.e = tex.e[:, :cut + 1].copy()
    t_in = Tex(TW - cut, TH); t_in.c = tex.c[:, cut:].copy(); t_in.e = tex.e[:, cut:].copy()
    bp = face_flat(bone_pal, noise=0.1)
    cp = face_flat(claw_pal, noise=0.0)
    for side in (1, -1):
        base = model.group((root[0] * side, root[1], root[2]), rot=[lean, 0, 0])
        # +1 = weiter nach hinten gefaltet; Minimum (spread - flap) bleibt hinter dem Rücken
        g = model.group((0, 0, 0), parent=base, rot=[0, -spread * side, -tilt * side], moveRot=[0, -10 * side, -6 * side],
                        osc=[osc("y", -flap * side, speed, 0, shape="flap", move=0.5, moveSpeed=0.9),
                             osc("z", -6 * side, speed, 0.3, shape="flap", move=0.3, moveSpeed=0.9),
                             osc("x", 2.0, speed * 0.4, 1.0, shape="noise")], pulse=pulse)
        sg = model.group((0, 0, 0), parent=g, rot=[0, 0 if side == 1 else 180, 0])
        # innerer Teil: Haut bis zum Ellbogen + Oberarm
        model.sprite(sg, t_in, (SPLIT_X, Y1, 0), PX, 0, edges=False)
        bone(model, sg, S_, E_, 1.4, bp)
        bone(model, sg, (E_[0], E_[1]), (E_[0] + 0.6, E_[1] + 1.4), 0.7, cp)  # Ellbogendorn
        # äußerer Teil: dreht um die senkrechte Falzlinie am Ellbogen (die Naht bleibt geschlossen)
        # lokal -z ist für beide Seiten "nach hinten" im Flügelraum -> Vorzeichen je Seite
        og = model.group((SPLIT_X, 0, 0), parent=sg,
                         osc=[osc("y", -side * 11, speed, -1.0, shape="flap", move=0.4, moveSpeed=0.9),
                              osc("y", -side * 2.5, speed * 0.7, 0.5, shape="noise")])
        dx = -SPLIT_X
        sh = lambda p: (p[0] + dx, p[1])
        model.sprite(og, t_out, (X0 + dx, Y1, 0), PX, 0, edges=False)
        bone(model, og, sh(E_), sh(W_), 1.2, bp)
        bone(model, og, sh(W_), sh((W_[0] - 1.8, W_[1] + 1.6)), 0.8, cp)          # Daumenkralle
        # Finger: eigene Gelenke am Handgelenk, Spitzen schwingen leicht nach (ohne die Haut zu verlassen)
        for i, f in enumerate(FINGERS):
            bone(model, og, sh(W_), sh(f), 0.9 if i < 2 else 0.8, bp)
            bone(model, og, sh(f), sh(lerp(W_, f, 1.08)), 0.6, cp)                # Fingerspitze
