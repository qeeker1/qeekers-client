"""Erzeugt launcher/resources/cosmetics.json und die Texturen unter launcher/resources/cosmetics/tex/.

Textur-Modelle (Würfel + Flächen mit gemalten Pixel-Texturen) kommen aus banger.py (+ hats.py, items.py, wingart.py),
Partikel-Auren aus auras.json. Die Mod packt beides beim Bauen mit ein.
Start:  python3 tools/make_cosmetics.py
"""
import json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.normpath(os.path.join(HERE, "..", "launcher", "resources"))


def bury(items, tex):
    """Für mehr FPS: Seiten weglassen, die komplett in einem anderen deckenden Würfel derselben Gruppe stecken (sieht man nie)."""
    import numpy as np
    from PIL import Image
    gone = 0
    ax = {"l": (0, 1), "r": (0, 0), "t": (1, 1), "d": (1, 0), "f": (2, 1), "b": (2, 0)}
    for d in items:
        if not d.get("tex"): continue
        a = np.asarray(Image.open(os.path.join(tex, d["tex"] + ".png")).convert("RGBA"))[..., 3]
        def solid(c):
            if c.get("rot") or c.get("inflate") or len(c["faces"]) < 3 or min(c["size"]) < .05: return False
            for u, v, w, h in c["faces"].values():
                q = a[int(min(v, v + h)):int(-(-max(v, v + h) // 1)), int(min(u, u + w)):int(-(-max(u, u + w) // 1))]
                if q.size and q.min() < 250: return False
            return True
        for g in d.get("groups", []):
            cs = g.get("cubes", []); full = [c for c in cs if solid(c)]
            for c in cs:
                if c.get("rot") or c.get("inflate"): continue
                lo, hi = c["from"], [c["from"][i] + c["size"][i] for i in range(3)]
                for s in list(c["faces"]):
                    k, up = ax[s]; p = hi[k] if up else lo[k]; o = [i for i in range(3) if i != k]
                    for b in full:
                        if b is c: continue
                        l2, h2 = b["from"], [b["from"][i] + b["size"][i] for i in range(3)]
                        if (l2[k] + .01 < p < h2[k] + (.005 if not up else -.01)) if up else (l2[k] - .005 < p < h2[k] - .01):
                            if all(l2[i] <= lo[i] + .02 and h2[i] >= hi[i] - .02 for i in o): del c["faces"][s]; gone += 1; break
            g["cubes"] = [c for c in cs if c["faces"]]
    print(gone, "verdeckte Seiten entfernt")


def slim(items, tex):
    """Für mehr FPS: unsichtbare Seiten weglassen, leuchtende Seiten markieren ("e"), deckende Texturen kennzeichnen ("cut")."""
    import numpy as np
    from PIL import Image
    gone = lit = total = cut = 0
    for d in items:
        if not d.get("tex"): continue
        a = np.asarray(Image.open(os.path.join(tex, d["tex"] + ".png")).convert("RGBA"))[..., 3]
        e = np.asarray(Image.open(os.path.join(tex, d["tex"] + "_e.png")).convert("RGBA"))[..., 3] if d.get("emissive") else None
        soft = False
        for g in d.get("groups", []):
            keep = []
            for c in g.get("cubes", []):
                es = ""
                for side, (u, v, w, h) in list(c["faces"].items()):
                    total += 1
                    x0, x1, y0, y1 = int(min(u, u + w)), int(-(-max(u, u + w) // 1)), int(min(v, v + h)), int(-(-max(v, v + h) // 1))
                    q = a[y0:y1, x0:x1]
                    if q.size and q.max() < 6: del c["faces"][side]; gone += 1; continue
                    soft |= bool(((q > 25) & (q < 245)).any())
                    if e is not None and e[y0:y1, x0:x1].size and e[y0:y1, x0:x1].max() > 8: es += side; lit += 1
                if es: c["e"] = es
                if c["faces"]: keep.append(c)
            if "cubes" in g: g["cubes"] = keep
        if not soft: d["cut"] = True; cut += 1
    print(f"{total} Seiten, {gone} unsichtbare entfernt, {lit} leuchten, {cut}/{len(items)} Cosmetics ohne halb durchsichtige Pixel")


def main():
    import banger
    tex = os.path.join(RES, "cosmetics", "tex")
    shutil.rmtree(tex, ignore_errors=True)
    items = banger.build_all(tex)
    import wingfit
    print('Flügel angepasst:', wingfit.fit_all(items))
    bury(items, tex)
    slim(items, tex)
    auras = []   # alte Partikel-Auren ersetzt durch Modell-Auren in banger.py
    allc = items + auras
    ids = [c["id"] for c in allc]
    assert len(ids) == len(set(ids)), "doppelte IDs"
    slots = ["hat", "bandana", "face", "head", "wings", "back", "shield", "hand", "suit", "overlay", "shoes", "pet", "buddy", "effect", "aura"]
    out = os.path.join(RES, "cosmetics.json")
    json.dump({"_info": "Erzeugt von tools/make_cosmetics.py", "slots": slots, "cosmetics": allc}, open(out, "w"), ensure_ascii=False, separators=(",", ":"))
    n = sum(len(g.get("cubes", [])) for c in allc for g in c.get("groups", []))
    print(f"{len(allc)} Cosmetics ({len(items)} Textur-Modelle, {len(auras)} Auren), {n} Würfel/Flächen, {os.path.getsize(out) // 1024} KB")


if __name__ == "__main__":
    main()
