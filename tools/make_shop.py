"""Erzeugt launcher/resources/shop.json aus capes.json und cosmetics.json.
Der Cape-Server liest dieselbe Datei, damit Preise und Besitz überall gleich sind.

Start:  python3 tools/make_shop.py
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.normpath(os.path.join(HERE, "..", "launcher", "resources"))
capes = json.load(open(os.path.join(RES, "capes", "capes.json")))["capes"]
cosmetics = json.load(open(os.path.join(RES, "cosmetics.json")))["cosmetics"]
emotes = json.load(open(os.path.join(RES, "emotes.json")))["emotes"]

COSMETIC_PRICE = {"Normal": 0, "Selten": 250, "Episch": 450, "Legendär": 800, "Mythisch": 1200}
# Varianten kosten gleich viel wie das Original
CAPE_PRICE = {"Farben": 0, "Logo": 0, "qeeker": 300, "Muster": 300, "Saison": 300, "Animiert": 600}
CAPE_RARITY = {"Farben": "Normal", "Logo": "Normal", "qeeker": "Selten", "Muster": "Selten", "Saison": "Selten", "Animiert": "Legendär", "Team": "Exklusiv"}

items = []
for c in capes:
    cat = c["category"]
    exclusive = cat == "Team"  # nur per Admin-Gutschrift (z. B. PurpleBlud, Staff)
    items.append({"key": f"cape:{c['id']}", "type": "cape", "id": c["id"], "name": c["name"], "category": cat,
                  "rarity": CAPE_RARITY.get(cat, "Selten"), "price": None if exclusive else CAPE_PRICE.get(cat, 300),
                  "exclusive": exclusive})
for d in cosmetics:
    items.append({"key": f"cosmetic:{d['id']}", "type": "cosmetic", "id": d["id"], "name": d["name"], "category": d.get("set") or "Klassiker",
                  "rarity": d["rarity"], "price": COSMETIC_PRICE[d["rarity"]], "exclusive": False, "slot": d["slot"],
                  **({"base": f"cosmetic:{d['base']}"} if d.get("base") else {})})

for e in emotes:
    items.append({"key": f"emote:{e['id']}", "type": "emote", "id": e["id"], "name": e["name"], "category": "Emote",
                  "rarity": e["rarity"], "price": e["price"], "exclusive": False})

# Sets als Bundles: alle kostenpflichtigen Teile eines Sets (inkl. Varianten) mit 25 % Rabatt
bundles = []
for set_name in ["qeeker", "Himmel", "Inferno", "Froststurm", "Void", "Winterzauber", "Galaxie", "Wolkenreich", "Weihnachten", "Samurai", "Party"]:
    keys = [i["key"] for i in items if i["type"] == "cosmetic" and i["category"] == set_name and i["price"]]
    full = sum(i["price"] for i in items if i["key"] in keys)
    bundles.append({"id": f"set-{set_name.lower().replace('ö', 'oe')}", "name": f"{set_name} Set", "set": set_name,
                    "items": keys, "fullPrice": full, "price": int(round(full * 0.75 / 50) * 50)})

shop = {
    "currency": {"name": "Q-Coins", "daily": 50, "start": 200},
    "daily": {"count": 6, "discounted": 2, "discount": 0.3},  # Tages-Shop: 6 Items, 2 davon 30 % günstiger
    "featured": ["set-weihnachten", "set-qeeker", "set-inferno", "set-froststurm", "set-winterzauber", "set-himmel", "set-void"],
    "items": items,
    "bundles": bundles,
}
json.dump(shop, open(os.path.join(RES, "shop.json"), "w"), ensure_ascii=False, indent=1)
paid = [i for i in items if i["price"]]
print(f"{len(items)} Items ({len(paid)} kostenpflichtig, {sum(i['exclusive'] for i in items)} exklusiv), {len(bundles)} Bundles")
