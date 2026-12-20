"""Baut cape-server/worker/worker.js (Cloudflare Worker) mit eingesetzten Shop- und Tebex-Daten.
Start:  python3 tools/build_worker.py
"""
import json, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
W = os.path.join(ROOT, "cape-server", "worker")
shop = json.load(open(os.path.join(ROOT, "launcher", "resources", "shop.json")))
shop = {"currency": shop["currency"], "daily": shop["daily"],
        "items": [{k: i[k] for k in ("key", "price", "exclusive") if k in i} for i in shop["items"]],
        "bundles": [{k: b[k] for k in ("id", "items", "price", "fullPrice")} for b in shop["bundles"]]}
tebex_file = os.path.join(ROOT, "cape-server", "tebex.json")
if not os.path.exists(tebex_file):
    tebex_file = os.path.join(ROOT, "cape-server", "tebex.example.json")
packages = json.load(open(tebex_file))["packages"]
full = json.load(open(os.path.join(ROOT, "launcher", "resources", "shop.json")))
catalog = {
    "items": [{"key": i["key"], "name": i["name"], "type": i.get("type", "cosmetic"), "exclusive": bool(i.get("exclusive"))} for i in full["items"]],
    "bundles": [{"id": b["id"], "name": b["name"]} for b in full["bundles"]],
}
panel = open(os.path.join(W, "admin-panel.html"), encoding="utf-8").read()
src = open(os.path.join(W, "worker.template.js")).read()
src = src.replace("__SHOP__", json.dumps(shop, separators=(",", ":"), ensure_ascii=False))
src = src.replace("__TEBEX__", json.dumps(packages, separators=(",", ":")))
src = src.replace("__CATALOG__", json.dumps(catalog, separators=(",", ":"), ensure_ascii=False))
src = src.replace("__PANEL__", json.dumps(panel, ensure_ascii=False))
ADMINS = ["6ff570e199e24eeeb81776ea711420b0"]  # qeeker
src = src.replace("__ADMINS__", json.dumps(ADMINS))
open(os.path.join(W, "worker.js"), "w").write(src)
print("worker.js:", len(src), "Bytes")
