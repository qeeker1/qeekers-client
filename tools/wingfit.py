"""Lage der Flügel so anpassen, dass beim Schlagen und Laufen nichts in Kopf, Körper, Arme oder Beine ragt.
Die Werte (Abstand zum Rücken, Neigung, Rückwärts-Spreizung) wurden mit wingcheck.py gesucht (siehe FIT).
Wird von make_cosmetics.py nach dem Bauen angewendet – Launcher und Mod lesen dieselben Daten."""
import numpy as np
from wingcheck import cube_pts, pose

FIT = {  # Familie -> dz (nach hinten), lean (Neigung um x), yaw (zusätzlich nach hinten gespreizt)
    "angel-wings": (-0.6, 12, 0), "demon-wings": (-0.6, -24, 0), "monarch-wings": (-1.5, -6, 0),
    "mech-wings": (0, -6, 16), "crystal-wings": (0, -20, 8), "fairy-wings": (-1.0, -12, 0),
}


def children(gs, i):
    return [j for j, g in enumerate(gs) if g.get("parent") == i]


def apply(d, dz, lean, yaw):
    gs = d["groups"]
    rest = pose(d, 0, 0)
    pts = [(np.concatenate([np.zeros((0, 3))] + [cube_pts(c) for c in g["cubes"]]) @ R.T + p) if g.get("cubes") else np.zeros((0, 3))
           for g, (R, p) in zip(gs, rest)]

    def sub(i):
        return np.concatenate([pts[i]] + [sub(j) for j in children(gs, i)])

    def spread(i):
        s = sub(i)
        if len(s) and abs(s[:, 0].mean()) > 1.5:
            r = list(gs[i].get("rot", [0, 0, 0])); r[1] += -yaw if s[:, 0].mean() < 0 else yaw; gs[i]["rot"] = r
        else:
            for j in children(gs, i):
                spread(j)

    for i, g in enumerate(gs):
        if g.get("parent") is None:
            g["pivot"] = [g["pivot"][0], g["pivot"][1], round(g["pivot"][2] + dz, 3)]
            r = list(g.get("rot", [0, 0, 0])); r[0] = lean; g["rot"] = r
            if yaw:
                spread(i)


def fit_all(items):
    """items: Liste der Cosmetic-Definitionen. Familie über 'base' bzw. die eigene ID."""
    roots = {}
    for d in items:
        if d.get("slot") == "wings":
            fam = d.get("base") or d["id"]
            if fam in FIT:
                apply(d, *FIT[fam]); roots[fam] = roots.get(fam, 0) + 1
    return roots
