"""Erzeugt Bilder für den Tebex-Store nach branding/tebex/ (Banner, Logo, Paketbilder).
Start:  python3 tools/make_store_assets.py   (braucht Playwright)
"""
import base64, json, os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
OUT = os.path.join(ROOT, "branding", "tebex")
os.makedirs(OUT, exist_ok=True)
L = os.path.join(ROOT, "launcher")
b64 = lambda p: "data:image/png;base64," + base64.b64encode(open(p, "rb").read()).decode()
BOLT = "63,50 84,50 74,65 89,65 59,95 67,76 53,76"


def logo(size, ring="#fff", bolt="#ffd228"):
    return (f'<svg viewBox="0 0 100 100" width="{size}" height="{size}"><defs><mask id="m{size}" maskUnits="userSpaceOnUse" x="0" y="0" width="100" height="100">'
            f'<rect width="100" height="100" fill="#fff"/><polygon points="{BOLT}" fill="#000" stroke="#000" stroke-width="9" stroke-linejoin="round"/></mask></defs>'
            f'<circle cx="46" cy="45" r="29" fill="none" stroke="{ring}" stroke-width="12.5" mask="url(#m{size})"/>'
            f'<polygon points="{BOLT}" fill="{bolt}" stroke="{bolt}" stroke-width="2.5" stroke-linejoin="round"/></svg>')


def coin(size, x, y, rot=0):
    return (f'<div style="position:absolute;left:{x}px;top:{y}px;width:{size}px;height:{size}px;border-radius:50%;transform:rotate({rot}deg);'
            f'background:radial-gradient(circle at 35% 30%,#fff6c2,#ffd228 45%,#c99400 100%);box-shadow:inset 0 -{size*0.08:.0f}px 0 rgba(0,0,0,.22),0 {size*0.12:.0f}px {size*0.3:.0f}px rgba(0,0,0,.45),0 0 {size*0.4:.0f}px rgba(255,210,40,.35);'
            f'display:grid;place-items:center;font:900 {size*0.5:.0f}px Inter;color:#7a5600">Q</div>')


def player_shots(page):
    """3D-Figuren für das Banner (mit den echten Cosmetics und Capes)."""
    skin = b64(os.path.join(ROOT, "branding", "qeeker-skin.png"))  # Skin von qeeker
    defs = json.load(open(os.path.join(L, "resources", "cosmetics.json")))["cosmetics"]
    page.set_content(f"<html><body style='margin:0;background:transparent'><script>{open(os.path.join(L, 'renderer', 'vendor', 'skinview3d.bundle.js')).read()}</script>"
                     f"<script>{open(os.path.join(L, 'renderer', 'viewer.js')).read()}</script></body></html>")
    page.wait_for_timeout(200)
    return page.evaluate(f"""async()=>{{
      const s = await QViewer.snapshots({json.dumps(defs)}, {json.dumps(skin)}, false, [
        {{key:'a', ids:['phoenix-wings','phoenix-crown'], rot:-0.42, zoom:0.55, y:-4, t:0}},
        {{key:'b', ids:['qeeker-wings','qeeker-halo'], rot:0.5, zoom:0.55, y:-4, t:0}},
        {{key:'c', ids:['angel-wings','halo'], rot:-0.55, zoom:0.55, y:-4, t:0}}], 1000);
      return s; }}""")


def crop(data_url):
    """Schneidet ein Vorschaubild auf den sichtbaren Bereich zu."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(base64.b64decode(data_url.split(",")[1]))).convert("RGBA")
    im = im.crop(im.getbbox())
    buf = io.BytesIO(); im.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(), im.size


def render(page, html, w, h, name, transparent=False):
    page.set_viewport_size({"width": w, "height": h})
    page.set_content(f"<html><body style='margin:0;{'' if transparent else 'background:#0b0b0d'}'>{html}</body></html>")
    page.wait_for_timeout(120)
    page.screenshot(path=os.path.join(OUT, name), omit_background=transparent)


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist"])
        page = b.new_page()
        shots = player_shots(page)

        # Banner 1920x480: ruhiger Verlauf, Text links, drei saubere 3D-Figuren rechts
        figs = {k: crop(v) for k, v in shots.items()}

        def fig(key, right, h, z=1, glow="255,210,40"):
            src, (w0, h0) = figs[key]
            w = round(w0 * h / h0)
            return (f'<div style="position:absolute;right:{right}px;bottom:56px;width:{w}px;height:{h}px;z-index:{z}">'
                    f'<div style="position:absolute;left:50%;top:44%;width:{w*1.1:.0f}px;height:{w*1.1:.0f}px;transform:translate(-50%,-50%);border-radius:50%;'
                    f'background:radial-gradient(circle,rgba({glow},.22),rgba({glow},0) 62%)"></div>'
                    f'<div style="position:absolute;left:50%;bottom:-14px;width:{w*0.42:.0f}px;height:26px;transform:translateX(-50%);border-radius:50%;'
                    f'background:radial-gradient(ellipse,rgba(0,0,0,.55),rgba(0,0,0,0) 70%)"></div>'
                    f'<img src="{src}" style="position:relative;width:{w}px;height:{h}px"></div>')

        chip = ('display:inline-flex;align-items:center;gap:10px;padding:10px 20px;border-radius:999px;font:700 22px Inter;'
                'background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);color:#e9e9ee')
        banner = f"""<div style="position:relative;width:1920px;height:480px;overflow:hidden;
            background:radial-gradient(ellipse 900px 520px at 1430px 300px,#2a2410 0%,rgba(20,18,12,0) 70%),linear-gradient(180deg,#141417,#0c0c0e)">
          <div style="position:absolute;inset:0;opacity:.35;background-image:radial-gradient(rgba(255,255,255,.12) 1.2px,transparent 1.4px);background-size:28px 28px;
              -webkit-mask-image:linear-gradient(90deg,transparent 0%,#000 40%,#000 100%)"></div>
          <div style="position:absolute;left:0;right:0;bottom:0;height:1px;background:linear-gradient(90deg,transparent,rgba(255,210,40,.5),transparent)"></div>
          <div style="position:absolute;left:170px;top:50%;transform:translateY(-50%);font-family:Inter">
            <div style="display:flex;align-items:center;gap:28px">
              <div style="filter:drop-shadow(0 0 26px rgba(255,210,40,.35))">{logo(150)}</div>
              <div><div style="font-size:96px;font-weight:800;color:#fff;line-height:.95;letter-spacing:-2.5px">Qeekers</div>
                <div style="font-size:34px;font-weight:600;color:#a9a9b2;margin-top:10px;letter-spacing:.5px">Client Store</div></div>
            </div>
            <div style="display:flex;gap:12px;margin-top:38px">
              <span style="{chip};background:#ffd228;border-color:#ffd228;color:#231900">● Q-Coins</span>
              <span style="{chip}">Capes</span><span style="{chip}">Flügel</span><span style="{chip}">Cosmetics</span>
            </div>
          </div>
          {fig('b', 790, 250, 1, '255,255,255')}{fig('c', 70, 250, 1, '255,255,255')}{fig('a', 395, 350, 2)}
          {coin(44, 1052, 118, -12)}{coin(28, 1100, 160, 14)}{coin(34, 1795, 120, 8)}
        </div>"""
        render(page, banner, 1920, 480, "banner.png")

        # Logo (quadratisch, transparent)
        render(page, f'<div style="width:512px;height:512px;display:grid;place-items:center">{logo(470)}</div>', 512, 512, "logo.png", transparent=True)

        # Paketbilder 512x512
        packs = [
            ("coins-500.png", "500", [(150, 181, 160, -8)], ""),
            ("coins-1100.png", "1.100", [(120, 150, 210, -10), (140, 250, 230, 8)], "+10 %"),
            ("coins-2400.png", "2.400", [(110, 120, 220, -12), (120, 220, 200, 6), (110, 300, 250, 14)], "+20 %"),
            ("coins-5000.png", "5.000", [(100, 90, 230, -14), (110, 190, 190, 4), (110, 300, 230, 12), (90, 220, 280, -6)], "+25 %"),
            ("coins-11000.png", "11.000", [(90, 70, 240, -14), (100, 160, 180, 4), (110, 260, 160, 10), (100, 330, 240, 16), (90, 190, 280, -6), (80, 120, 300, 8)], "+38 %"),
        ]
        for name, amount, coins_, bonus in packs:
            cs = "".join(coin(s, x, y, r) for s, x, y, r in coins_)
            badge = (f'<div style="position:absolute;right:26px;top:26px;padding:8px 16px;border-radius:12px;background:#ff3d5a;color:#fff;font:900 30px Inter;'
                     f'box-shadow:0 8px 20px rgba(255,61,90,.4)">{bonus}</div>') if bonus else ""
            html = f"""<div style="position:relative;width:512px;height:512px;overflow:hidden;border-radius:36px;background:radial-gradient(circle at 50% 42%,#3a2f0c,#141210 62%,#0b0b0d)">
              <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 46%,rgba(255,210,40,.25),transparent 55%)"></div>
              <div style="position:absolute;left:26px;top:26px;opacity:.9">{logo(64)}</div>{badge}{cs}
              <div style="position:absolute;left:0;right:0;bottom:46px;text-align:center;font-family:Inter">
                <div style="font-size:66px;font-weight:900;color:#fff;letter-spacing:-1px;text-shadow:0 4px 18px rgba(0,0,0,.6)">{amount}</div>
                <div style="font-size:26px;font-weight:800;color:#ffd228;letter-spacing:2px">Q-COINS</div></div></div>"""
            render(page, html, 512, 512, name)

        # Starter-Paket: Coins + qeeker Cape
        cape = b64(os.path.join(L, "resources", "capes", "qeeker.png"))
        html = f"""<div style="position:relative;width:512px;height:512px;overflow:hidden;border-radius:36px;background:radial-gradient(circle at 50% 40%,#2c2c33,#101012 65%)">
          <div style="position:absolute;left:26px;top:26px">{logo(64)}</div>
          <div style="position:absolute;right:26px;top:26px;padding:8px 16px;border-radius:12px;background:#ffd228;color:#2a1d00;font:900 26px Inter">STARTER</div>
          <div style="position:absolute;left:150px;top:96px;width:140px;height:224px;border-radius:10px;overflow:hidden;box-shadow:0 20px 40px rgba(0,0,0,.6);transform:rotate(-6deg)">
            <div style="width:140px;height:224px;background:url('{cape}') -14px -14px/896px 448px no-repeat"></div></div>
          {coin(110, 290, 200, 10)}{coin(70, 270, 290, -8)}
          <div style="position:absolute;left:0;right:0;bottom:40px;text-align:center;font-family:Inter">
            <div style="font-size:40px;font-weight:900;color:#fff">1.000 Q-Coins</div>
            <div style="font-size:24px;font-weight:700;color:#d9d9de">+ qeeker Cape</div></div></div>"""
        render(page, html, 512, 512, "starter.png")
        b.close()
    print("Store-Bilder ->", OUT, sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
