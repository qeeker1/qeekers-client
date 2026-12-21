"""Erzeugt alle Shop-Kartenbilder vorab (launcher/resources/cards/{cosmetic,emote,set}/<id>.webp),
damit der Launcher sie sofort anzeigen kann statt sie selbst zu zeichnen.
Braucht Playwright (nur beim Entwickeln):  python3 tools/make_cards.py
"""
import base64, json, os, shutil
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.normpath(os.path.join(HERE, "..", "launcher")) + "/"
OUT = R + "resources/cards/"
b64 = lambda p: "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()

defs = json.load(open(R + "resources/cosmetics.json"))["cosmetics"]
for d in defs:
    if d.get("tex"):
        d["texImg"] = b64(R + f"resources/cosmetics/tex/{d['tex']}.png")
        if d.get("emissive"): d["texEmi"] = b64(R + f"resources/cosmetics/tex/{d['tex']}_e.png")
emotes = json.load(open(R + "resources/emotes.json"))["emotes"]
shop = json.load(open(R + "resources/shop.json"))
slot = {d["id"]: d["slot"] for d in defs}
skin = b64(R + "resources/skins/default.png")

jobs = [("cosmetic", d["id"], d["id"]) for d in defs]
jobs += [("emote", e["id"], {"key": e["id"], "ids": [], "emote": e}) for e in emotes]
for b in shop["bundles"]:
    seen, ids = set(), []
    for k in b["items"]:
        i = k.split(":")[1]
        if slot.get(i) and slot[i] not in seen: seen.add(slot[i]); ids.append(i)
    jobs.append(("set", b["id"], {"key": b["id"], "ids": ids}))

html = f"""<html><body><script src="file://{R}renderer/vendor/skinview3d.bundle.js"></script>
<script src="file://{R}renderer/viewer.js"></script></body></html>"""
open("/tmp/cards.html", "w").write(html)
if os.environ.get("NUR_NEUE"):   # nur fehlende Bilder erzeugen (schnell)
    jobs = [j for j in jobs if not os.path.exists(f"{OUT}{j[0]}/{j[1]}.webp")]
else:
    shutil.rmtree(OUT, ignore_errors=True)
for k in ("cosmetic", "emote", "set"): os.makedirs(OUT + k, exist_ok=True)

with sync_playwright() as p:
    br = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
    pg = br.new_page()
    pg.goto("file:///tmp/cards.html")
    pg.evaluate("(a)=>{window.DEFS=a[0];window.SKIN=a[1]}", [defs, skin])
    total = 0
    for i in range(0, len(jobs), 8):
        chunk = jobs[i:i + 8]
        res = pg.evaluate("""async (list) => {
            const out = await QViewer.snapshots(DEFS, SKIN, false, list.map(j => j[2]), 220);
            const conv = {};
            for (const [k, u] of Object.entries(out)) {
              const blob = await (await fetch(u)).blob();
              const c = await createImageBitmap(blob);
              const cv = document.createElement('canvas'); cv.width = c.width; cv.height = c.height;
              cv.getContext('2d').drawImage(c, 0, 0);
              conv[k] = cv.toDataURL('image/webp', 0.88);
            }
            return conv;
        }""", chunk)
        for kind, id_, _ in chunk:
            if id_ in res:
                open(f"{OUT}{kind}/{id_}.webp", "wb").write(base64.b64decode(res[id_].split(",")[1]))
                total += 1
    br.close()
size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(OUT) for f in fs)
print(f"{total}/{len(jobs)} Kartenbilder -> {OUT} ({size // 1024} KB)")
