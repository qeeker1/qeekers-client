"""Erzeugt launcher/resources/cosmetics.json und die Texturen unter launcher/resources/cosmetics/tex/.

Textur-Modelle (Würfel + Flächen mit gemalten Pixel-Texturen) kommen aus banger.py (+ hats.py, items.py, wingart.py),
Partikel-Auren aus auras.json. Die Mod packt beides beim Bauen mit ein.
Start:  python3 tools/make_cosmetics.py
"""
import json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
RES = os.path.normpath(os.path.join(HERE, "..", "launcher", "resources"))


def main():
    import banger
    tex = os.path.join(RES, "cosmetics", "tex")
    shutil.rmtree(tex, ignore_errors=True)
    items = banger.build_all(tex)
    import wingfit
    print('Flügel angepasst:', wingfit.fit_all(items))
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
