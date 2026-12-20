// Qeekers Cape-Server für Cloudflare Workers (kostenlos, ohne Karte).
// Diese Datei wird von tools/build_worker.py zu worker.js gebaut (Shop- und Tebex-Daten werden eingesetzt).
//
// Einstellungen im Cloudflare-Dashboard (Worker -> Settings):
//   KV-Namespace-Binding:  QK              (Speicher für Coins, Capes, Cosmetics)
//   Variable:              PRESET_BASE     (z. B. https://qeekers-capes.qeekers.workers.dev – dort liegen die Shop-Capes)
//   Secret:                TEBEX_SECRET    (Webhook-Secret aus Tebex)
//   Variable (optional):   ADMIN_UUIDS     (weitere Admin-Accounts, kommagetrennt)
//   Secret (optional):     ADMIN_KEY       (Notfall-Schlüssel für /admin/*)
//
// Endpunkte wie beim Node-Server: /capes, /cosmetics, /shop/*, /admin/grant, /tebex/webhook, /health

const SHOP = {"currency":{"name":"Q-Coins","daily":50,"start":200},"daily":{"count":6,"discounted":2,"discount":0.3},"items":[{"key":"cape:qeeker-white","price":300,"exclusive":false},{"key":"cape:qeeker","price":300,"exclusive":false},{"key":"cape:qeeker-thunder","price":300,"exclusive":false},{"key":"cape:qeeker-galaxy","price":300,"exclusive":false},{"key":"cape:qeeker-gold","price":300,"exclusive":false},{"key":"cape:logo-black","price":0,"exclusive":false},{"key":"cape:logo-white","price":0,"exclusive":false},{"key":"cape:logo-gold","price":0,"exclusive":false},{"key":"cape:logo-yellow","price":0,"exclusive":false},{"key":"cape:logo-purple","price":0,"exclusive":false},{"key":"cape:logo-ice","price":0,"exclusive":false},{"key":"cape:logo-red","price":0,"exclusive":false},{"key":"cape:purpleblud","price":null,"exclusive":true},{"key":"cape:thundersmp","price":null,"exclusive":true},{"key":"cape:team-staff","price":null,"exclusive":true},{"key":"cape:winter","price":300,"exclusive":false},{"key":"cape:xmas","price":300,"exclusive":false},{"key":"cape:sakura","price":300,"exclusive":false},{"key":"cape:aurora","price":300,"exclusive":false},{"key":"cape:lava","price":300,"exclusive":false},{"key":"cape:marble","price":300,"exclusive":false},{"key":"cape:carbon","price":300,"exclusive":false},{"key":"cape:neon","price":300,"exclusive":false},{"key":"cape:sunset","price":300,"exclusive":false},{"key":"cape:thunder","price":0,"exclusive":false},{"key":"cape:ember","price":0,"exclusive":false},{"key":"cape:ocean","price":0,"exclusive":false},{"key":"cape:mint","price":0,"exclusive":false},{"key":"cape:anim-qeeker","price":600,"exclusive":false},{"key":"cape:anim-storm","price":600,"exclusive":false},{"key":"cape:anim-galaxy","price":600,"exclusive":false},{"key":"cape:anim-snow","price":600,"exclusive":false},{"key":"cape:anim-rainbow","price":600,"exclusive":false},{"key":"cape:anim-neon","price":600,"exclusive":false},{"key":"cape:anim-lava","price":600,"exclusive":false},{"key":"cape:anim-aurora","price":600,"exclusive":false},{"key":"cosmetic:angel-wings","price":800,"exclusive":false},{"key":"cosmetic:fallen-wings","price":800,"exclusive":false},{"key":"cosmetic:frost-angel-wings","price":800,"exclusive":false},{"key":"cosmetic:phoenix-wings","price":800,"exclusive":false},{"key":"cosmetic:demon-wings","price":800,"exclusive":false},{"key":"cosmetic:void-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:frost-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:thunder-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:ember-dragon-wings","price":800,"exclusive":false},{"key":"cosmetic:monarch-wings","price":450,"exclusive":false},{"key":"cosmetic:azure-wings","price":450,"exclusive":false},{"key":"cosmetic:qeeker-butterfly","price":450,"exclusive":false},{"key":"cosmetic:sakura-wings","price":450,"exclusive":false},{"key":"cosmetic:mech-wings","price":800,"exclusive":false},{"key":"cosmetic:red-mech-wings","price":800,"exclusive":false},{"key":"cosmetic:gold-mech-wings","price":800,"exclusive":false},{"key":"cosmetic:qeeker-mech-wings","price":800,"exclusive":false},{"key":"cosmetic:crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:ice-crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:emerald-crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:ruby-crystal-wings","price":800,"exclusive":false},{"key":"cosmetic:fairy-wings","price":450,"exclusive":false},{"key":"cosmetic:rose-fairy-wings","price":450,"exclusive":false},{"key":"cosmetic:emerald-fairy-wings","price":450,"exclusive":false},{"key":"cosmetic:royal-crown","price":800,"exclusive":false},{"key":"cosmetic:diamond-crown","price":800,"exclusive":false},{"key":"cosmetic:void-crown","price":800,"exclusive":false},{"key":"cosmetic:qeeker-crown","price":800,"exclusive":false},{"key":"cosmetic:cat-ears","price":250,"exclusive":false},{"key":"cosmetic:white-cat-ears","price":250,"exclusive":false},{"key":"cosmetic:fox-ears","price":450,"exclusive":false},{"key":"cosmetic:propeller-cap","price":450,"exclusive":false},{"key":"cosmetic:gold-halo","price":450,"exclusive":false},{"key":"cosmetic:void-halo","price":450,"exclusive":false},{"key":"cosmetic:frost-halo","price":450,"exclusive":false},{"key":"cosmetic:devil-horns","price":450,"exclusive":false},{"key":"cosmetic:void-horns","price":450,"exclusive":false},{"key":"cosmetic:fox-tail","price":450,"exclusive":false},{"key":"cosmetic:arctic-tail","price":450,"exclusive":false},{"key":"cosmetic:void-tail","price":450,"exclusive":false},{"key":"cosmetic:dragon-tail","price":800,"exclusive":false},{"key":"cosmetic:frost-dragon-tail","price":800,"exclusive":false},{"key":"cosmetic:katana","price":450,"exclusive":false},{"key":"cosmetic:qeeker-katana","price":800,"exclusive":false},{"key":"cosmetic:jetpack","price":800,"exclusive":false},{"key":"cosmetic:frost-jetpack","price":800,"exclusive":false},{"key":"cosmetic:qeeker-jetpack","price":800,"exclusive":false},{"key":"cosmetic:pixel-shades","price":450,"exclusive":false},{"key":"cosmetic:gold-shades","price":800,"exclusive":false},{"key":"cosmetic:cyber-visor","price":800,"exclusive":false},{"key":"cosmetic:qeeker-visor","price":800,"exclusive":false},{"key":"cosmetic:red-visor","price":800,"exclusive":false},{"key":"cosmetic:gentleman","price":450,"exclusive":false},{"key":"cosmetic:ninja-mask","price":250,"exclusive":false},{"key":"cosmetic:clown-nose","price":0,"exclusive":false},{"key":"cosmetic:frost-sword","price":800,"exclusive":false},{"key":"cosmetic:ember-sword","price":800,"exclusive":false},{"key":"cosmetic:void-sword","price":800,"exclusive":false},{"key":"cosmetic:qeeker-sword","price":800,"exclusive":false},{"key":"cosmetic:magic-wand","price":450,"exclusive":false},{"key":"cosmetic:lollipop","price":250,"exclusive":false},{"key":"cosmetic:thunder-hammer","price":800,"exclusive":false},{"key":"cosmetic:pet-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:buddy-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:pet-frost-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:buddy-frost-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:pet-void-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:buddy-void-mini-dragon","price":800,"exclusive":false},{"key":"cosmetic:pet-ghost","price":450,"exclusive":false},{"key":"cosmetic:buddy-ghost","price":450,"exclusive":false},{"key":"cosmetic:pet-pink-ghost","price":450,"exclusive":false},{"key":"cosmetic:buddy-pink-ghost","price":450,"exclusive":false},{"key":"cosmetic:pet-bee","price":450,"exclusive":false},{"key":"cosmetic:buddy-bee","price":450,"exclusive":false},{"key":"cosmetic:pet-slime","price":250,"exclusive":false},{"key":"cosmetic:buddy-slime","price":250,"exclusive":false},{"key":"cosmetic:pet-magma-slime","price":450,"exclusive":false},{"key":"cosmetic:buddy-magma-slime","price":450,"exclusive":false},{"key":"cosmetic:pet-qeeker-drone","price":800,"exclusive":false},{"key":"cosmetic:buddy-qeeker-drone","price":800,"exclusive":false},{"key":"cosmetic:pet-cyber-drone","price":800,"exclusive":false},{"key":"cosmetic:buddy-cyber-drone","price":800,"exclusive":false},{"key":"cosmetic:pet-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:buddy-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:pet-arctic-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:buddy-arctic-fox-buddy","price":450,"exclusive":false},{"key":"cosmetic:pet-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:buddy-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:pet-orange-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:buddy-orange-cat-buddy","price":250,"exclusive":false},{"key":"cosmetic:pet-axolotl","price":450,"exclusive":false},{"key":"cosmetic:buddy-axolotl","price":450,"exclusive":false},{"key":"cosmetic:pet-blue-axolotl","price":800,"exclusive":false},{"key":"cosmetic:buddy-blue-axolotl","price":800,"exclusive":false},{"key":"cosmetic:pet-mini-qeeker","price":800,"exclusive":false},{"key":"cosmetic:buddy-mini-qeeker","price":800,"exclusive":false},{"key":"cosmetic:rune-circle","price":800,"exclusive":false},{"key":"cosmetic:frost-rune-circle","price":800,"exclusive":false},{"key":"cosmetic:gold-rune-circle","price":800,"exclusive":false},{"key":"cosmetic:blood-rune-circle","price":800,"exclusive":false},{"key":"cosmetic:orbit-crystals","price":800,"exclusive":false},{"key":"cosmetic:void-crystals","price":800,"exclusive":false},{"key":"cosmetic:frost-crystals","price":800,"exclusive":false},{"key":"cosmetic:sword-orbit","price":800,"exclusive":false},{"key":"cosmetic:ember-sword-orbit","price":800,"exclusive":false},{"key":"cosmetic:qeeker-logo-float","price":800,"exclusive":false},{"key":"cosmetic:cabin-beanie","price":450,"exclusive":false},{"key":"cosmetic:cabin-earflap","price":450,"exclusive":false},{"key":"cosmetic:cranberry-beanie","price":450,"exclusive":false},{"key":"cosmetic:cranberry-earflap","price":450,"exclusive":false},{"key":"cosmetic:evergreen-beanie","price":450,"exclusive":false},{"key":"cosmetic:evergreen-earflap","price":450,"exclusive":false},{"key":"cosmetic:fjord-beanie","price":450,"exclusive":false},{"key":"cosmetic:fjord-earflap","price":450,"exclusive":false},{"key":"cosmetic:qeeker-beanie","price":450,"exclusive":false},{"key":"cosmetic:qeeker-earflap","price":450,"exclusive":false},{"key":"cosmetic:malachit-horns","price":800,"exclusive":false},{"key":"cosmetic:rhodonit-horns","price":800,"exclusive":false},{"key":"cosmetic:tansanit-horns","price":800,"exclusive":false},{"key":"cosmetic:saphir-horns","price":800,"exclusive":false},{"key":"cosmetic:snowstorm-halo","price":800,"exclusive":false},{"key":"cosmetic:bandana-rot","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-rot","price":250,"exclusive":false},{"key":"cosmetic:bandana-blau","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-blau","price":250,"exclusive":false},{"key":"cosmetic:bandana-schwarz","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-schwarz","price":250,"exclusive":false},{"key":"cosmetic:bandana-grün","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-grün","price":250,"exclusive":false},{"key":"cosmetic:bandana-qeeker","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-qeeker","price":250,"exclusive":false},{"key":"cosmetic:bandana-lila","price":250,"exclusive":false},{"key":"cosmetic:neck-bandana-lila","price":250,"exclusive":false},{"key":"cosmetic:shoe-sneaker","price":250,"exclusive":false},{"key":"cosmetic:shoe-sneaker-blau","price":250,"exclusive":false},{"key":"cosmetic:shoe-qeeker-sneaker","price":250,"exclusive":false},{"key":"cosmetic:shoe-neon-sneaker","price":250,"exclusive":false},{"key":"cosmetic:shoe-winterstiefel","price":450,"exclusive":false},{"key":"cosmetic:shoe-frost-stiefel","price":450,"exclusive":false},{"key":"cosmetic:shoe-kampfstiefel","price":450,"exclusive":false},{"key":"cosmetic:cabin-sweater","price":450,"exclusive":false},{"key":"cosmetic:cranberry-sweater","price":450,"exclusive":false},{"key":"cosmetic:evergreen-sweater","price":450,"exclusive":false},{"key":"cosmetic:fjord-sweater","price":450,"exclusive":false},{"key":"cosmetic:qeeker-sweater","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-cyan","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-pink","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-gold","price":450,"exclusive":false},{"key":"cosmetic:neon-suit-rot","price":450,"exclusive":false},{"key":"cosmetic:shield-ritterschild","price":450,"exclusive":false},{"key":"cosmetic:shield-kreuzritter","price":450,"exclusive":false},{"key":"cosmetic:shield-donnerschild","price":800,"exclusive":false},{"key":"cosmetic:shield-frostschild","price":800,"exclusive":false},{"key":"cosmetic:shield-glutschild","price":800,"exclusive":false},{"key":"cosmetic:shield-qeeker-schild","price":800,"exclusive":false},{"key":"cosmetic:overlay-neon-pink","price":800,"exclusive":false},{"key":"cosmetic:overlay-ocean","price":800,"exclusive":false},{"key":"cosmetic:overlay-sunset","price":800,"exclusive":false},{"key":"cosmetic:overlay-aurora","price":800,"exclusive":false},{"key":"cosmetic:overlay-toxic","price":800,"exclusive":false},{"key":"cosmetic:overlay-lava","price":800,"exclusive":false},{"key":"cosmetic:overlay-void","price":800,"exclusive":false},{"key":"cosmetic:overlay-sakura","price":800,"exclusive":false},{"key":"cosmetic:overlay-frost","price":800,"exclusive":false},{"key":"cosmetic:overlay-gold","price":800,"exclusive":false},{"key":"cosmetic:overlay-rainbow","price":800,"exclusive":false},{"key":"cosmetic:overlay-qeeker","price":800,"exclusive":false},{"key":"cosmetic:aura-first-snow","price":450,"exclusive":false},{"key":"cosmetic:aura-ice-butterflies","price":800,"exclusive":false},{"key":"cosmetic:aura-gold-butterflies","price":800,"exclusive":false},{"key":"cosmetic:aura-pink-butterflies","price":800,"exclusive":false},{"key":"cosmetic:aura-abyss-pearls","price":800,"exclusive":false},{"key":"cosmetic:aura-void-pearls","price":800,"exclusive":false},{"key":"cosmetic:aura-twins","price":800,"exclusive":false},{"key":"cosmetic:aura-binary-stars","price":800,"exclusive":false},{"key":"cosmetic:aura-blaze-rods","price":800,"exclusive":false},{"key":"cosmetic:aura-blue-chip","price":800,"exclusive":false},{"key":"cosmetic:aura-red-chip","price":800,"exclusive":false},{"key":"cosmetic:aura-bucks","price":800,"exclusive":false},{"key":"cosmetic:aura-bubblegum-bucks","price":800,"exclusive":false},{"key":"cosmetic:aura-hearts","price":450,"exclusive":false},{"key":"cosmetic:aura-notes","price":450,"exclusive":false},{"key":"cosmetic:aura-autumn","price":450,"exclusive":false},{"key":"cosmetic:aura-sakura","price":450,"exclusive":false},{"key":"cosmetic:aura-storm","price":800,"exclusive":false},{"key":"cosmetic:aura-gems","price":800,"exclusive":false},{"key":"cosmetic:aura-runes","price":800,"exclusive":false},{"key":"cosmetic:aura-fireflies","price":250,"exclusive":false},{"key":"cosmetic:aura-qeeker","price":800,"exclusive":false},{"key":"emote:wave","price":0,"exclusive":false},{"key":"emote:clap","price":0,"exclusive":false},{"key":"emote:point","price":0,"exclusive":false},{"key":"emote:salute","price":0,"exclusive":false},{"key":"emote:tpose","price":0,"exclusive":false},{"key":"emote:facepalm","price":200,"exclusive":false},{"key":"emote:dab","price":250,"exclusive":false},{"key":"emote:floss","price":450,"exclusive":false},{"key":"emote:disco","price":450,"exclusive":false},{"key":"emote:headbang","price":300,"exclusive":false},{"key":"emote:zombie","price":250,"exclusive":false},{"key":"emote:sit","price":200,"exclusive":false},{"key":"emote:bow","price":200,"exclusive":false},{"key":"emote:cheer","price":350,"exclusive":false},{"key":"emote:shrug","price":200,"exclusive":false},{"key":"emote:robot","price":400,"exclusive":false},{"key":"emote:hype","price":300,"exclusive":false},{"key":"emote:running-man","price":450,"exclusive":false},{"key":"emote:victory","price":600,"exclusive":false},{"key":"emote:penguin","price":400,"exclusive":false},{"key":"emote:ymca","price":350,"exclusive":false}],"bundles":[{"id":"set-qeeker","items":["cosmetic:qeeker-mech-wings","cosmetic:qeeker-crown","cosmetic:qeeker-sword","cosmetic:pet-qeeker-drone","cosmetic:shoe-qeeker-sneaker","cosmetic:aura-qeeker"],"price":3200,"fullPrice":4250},{"id":"set-himmel","items":["cosmetic:angel-wings","cosmetic:gold-halo","cosmetic:magic-wand","cosmetic:gold-rune-circle","cosmetic:aura-binary-stars"],"price":2500,"fullPrice":3300},{"id":"set-inferno","items":["cosmetic:demon-wings","cosmetic:devil-horns","cosmetic:ember-sword","cosmetic:pet-mini-dragon","cosmetic:blood-rune-circle"],"price":2750,"fullPrice":3650},{"id":"set-froststurm","items":["cosmetic:frost-dragon-wings","cosmetic:frost-sword","cosmetic:pet-frost-mini-dragon","cosmetic:snowstorm-halo","cosmetic:shoe-frost-stiefel","cosmetic:aura-first-snow"],"price":3100,"fullPrice":4100},{"id":"set-void","items":["cosmetic:void-dragon-wings","cosmetic:void-crown","cosmetic:void-sword","cosmetic:pet-void-mini-dragon","cosmetic:aura-void-pearls"],"price":3000,"fullPrice":4000},{"id":"set-winterzauber","items":["cosmetic:pet-orange-cat-buddy","cosmetic:cranberry-beanie","cosmetic:shoe-winterstiefel","cosmetic:cranberry-sweater"],"price":1200,"fullPrice":1600}]};
const TEBEX_PACKAGES = {"7893120":{"coins":500},"7893122":{"coins":1100},"7893124":{"coins":2400},"7893126":{"coins":5000},"7893128":{"coins":11000},"7893129":{"coins":1000,"items":["cape:qeeker"]}};
// Admins: diese Minecraft-Accounts dürfen Coins geben/abziehen und Items verschenken (zusätzlich Variable ADMIN_UUIDS)
const ADMINS = ["6ff570e199e24eeeb81776ea711420b0"];

const MAX_BYTES = 3 * 1024 * 1024;
const DAY_MS = 7 * 24 * 60 * 60 * 1000; // Belohnung: einmal pro Woche
const PROFILE_URL = 'https://api.minecraftservices.com/minecraft/profile';
const CORS = { 'Access-Control-Allow-Origin': '*' };
const tokenCache = new Map();

// ---------- Hilfen ----------
const send = (status, body, headers = {}) => new Response(body, { status, headers: { ...CORS, ...headers } });
const json = (status, obj) => send(status, JSON.stringify(obj), { 'Content-Type': 'application/json' });
const normUuid = (raw) => {
  const id = String(raw || '').replace(/-/g, '').toLowerCase();
  return /^[0-9a-f]{32}$/.test(id) ? id : null;
};
const itemOf = (key) => SHOP.items.find((i) => i.key === key);
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');

// ---------- Tages-Shop (gleich wie launcher/src/shopdaily.js) ----------
function rng(seed) {
  return () => {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const dayKey = (d = new Date()) => d.getUTCFullYear() * 10000 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate();
function dailyPicks(date = new Date()) {
  const pool = SHOP.items.filter((i) => i.price && !i.exclusive).sort((a, b) => (a.key < b.key ? -1 : 1));
  const rand = rng(dayKey(date));
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(rand() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  const { count, discounted, discount } = SHOP.daily;
  return pool.slice(0, count).map((it, idx) => ({
    key: it.key,
    price: idx < discounted ? Math.round((it.price * (1 - discount)) / 10) * 10 : it.price,
  }));
}
function priceOf(key) {
  const d = dailyPicks().find((x) => x.key === key);
  if (d) return d.price;
  const it = itemOf(key);
  return it ? it.price : null;
}

// ---------- Konten ----------
async function loadAccount(env, uuid) {
  const acc = await env.QK.get(`acc:${uuid}`, 'json');
  return acc || { coins: SHOP.currency.start || 0, owned: [], lastDaily: 0 };
}
const saveAccount = (env, uuid, acc) => env.QK.put(`acc:${uuid}`, JSON.stringify(acc));
function owns(acc, key) {
  const it = itemOf(key);
  if (!it) return false;
  if (it.price === 0 && !it.exclusive) return true;
  return acc.owned.includes(key);
}
const accountView = (acc) => ({
  coins: acc.coins, owned: acc.owned,
  dailyReady: Date.now() - (acc.lastDaily || 0) >= DAY_MS,
  nextDaily: (acc.lastDaily || 0) + DAY_MS,
});

// ---------- Minecraft-Login prüfen ----------
// Mojang blockt Anfragen von Cloudflare-Servern (HTTP 403). Deshalb prüft der Worker den Login ohne Mojang:
// Der Launcher holt sich bei Mojang sein Spieler-Zertifikat (Schlüsselpaar, von Mojang signiert) und schickt
//   Header  Authorization: QK1 <base64(JSON {u, n, e, k, s, t, m, p, x})>
//   u = UUID, n = Name, e = Ablauf (ms), k = öffentlicher Schlüssel (DER, base64), s = Mojang-Signatur (V2),
//   t = Zeit (ms), m/p = Methode/Pfad, x = Signatur von "t|m|p" mit dem privaten Schlüssel (SHA256withRSA).
// Geprüft wird: Mojang hat Schlüssel + UUID signiert (SHA1withRSA, wie in Minecraft) und der Absender besitzt den Schlüssel.
const MOJANG_CERT_KEYS = [
  'MIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEAylB4B6m5lz7jwrcFz6Fd/fnfUhcvlxsTSn5kIK/2aGG1C3kMy4VjhwlxF6BFUSnfxhNswPjh3ZitkBxEAFY25uzkJFRwHwVA9mdwjashXILtR6OqdLXXFVyUPIURLOSWqGNBtb08EN5fMnG8iFLgEJIBMxs9BvF3s3/FhuHyPKiVTZmXY0WY4ZyYqvoKR+XjaTRPPvBsDa4WI2u1zxXMeHlodT3lnCzVvyOYBLXL6CJgByuOxccJ8hnXfF9yY4F0aeL080Jz/3+EBNG8RO4ByhtBf4Ny8NQ6stWsjfeUIvH7bU/4zCYcYOq4WrInXHqS8qruDmIl7P5XXGcabuzQstPf/h2CRAUpP/PlHXcMlvewjmGU6MfDK+lifScNYwjPxRo4nKTGFZf/0aqHCh/EAsQyLKrOIYRE0lDG3bzBh8ogIMLAugsAfBb6M3mqCqKaTMAf/VAjh5FFJnjS+7bE+bZEV0qwax1CEoPPJL1fIQjOS8zj086gjpGRCtSy9+bTPTfTR/SJ+VUB5G2IeCItkNHpJX2ygojFZ9n5Fnj7R9ZnOM+L8nyIjPu3aePvtcrXlyLhH/hvOfIOjPxOlqW+O5QwSFP4OEcyLAUgDdUgyW36Z5mB285uKW/ighzZsOTevVUG2QwDItObIV6i8RCxFbN2oDHyPaO5j1tTaBNyVt8CAwEAAQ==',
  'MIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEAt4t9NPuu7cktclnaH7eZj0omkLcJHeLz5MKsyJEntHZ0INtuBjSSul3Pp3pBeJN8k3ADdcdBLUN90bcAi7WsQqTx3Ft363q3W7TbM8j2iTEdp/0uVspoRt/DP1tkaWFs/w2WwUv9jbVoBUzfUc4pSTIxRwdjmqjZQfvjwKNDbOx3IhP2H0WXodbISejPi1wBZqNW4m1rnZAXp/EpUguxA8mobCa4vUCBkyFDyXdl69/wUSJHyCPmgcMJ364OlAhIqtwVPShBZObvrK/f0BYk6ShJD3N7TFDatSYsIIdcTKRknaIm91s+EsMrdB9U4Yw+ZJ/pyCB4S3vk8zfDCnb0DWIxYH3/EMzaxl77djmTmMzi/JDITup5z3jfWtRZmrAhU2/+W5IO5hEpo3/bCS9PXIY5xb41Lmp2ZO8dXKtyD66Chchy0W129n8vPl2GIruOdrxsjZAHnneyAb9jm0uaGaphwnEnuecX/qgHY6ZMtayvLLsPst8PO6R1vufMy8WqjK+j7LnC1krL7CPDg0NEhyQTmw5l+NCNjSlvB1juM9V4PARg0bYCOkGXm7ydRCjSSH8CJXZpwnd5cBB5WKAX3KPzutRgMi/LFwNSMZzFuUyXaYOZPpD259yqph1LmGqegEdDriACVU+dVEONFMm8eIuBofe7ljmsAFKW9BINwK0CAwEAAQ==',
];
const b64bytes = (b) => Uint8Array.from(atob(b), (c) => c.charCodeAt(0));
let mojangKeys = null;
async function mojangCertKeys() {
  if (!mojangKeys) mojangKeys = await Promise.all(MOJANG_CERT_KEYS.map((k) => crypto.subtle.importKey('spki', b64bytes(k), { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-1' }, false, ['verify'])));
  return mojangKeys;
}
const certOk = new Map(); // bereits geprüfte Zertifikate

async function authenticate(req) {
  const header = req.headers.get('Authorization') || '';
  if (header.startsWith('QK1 ')) {
    let d;
    try { d = JSON.parse(new TextDecoder().decode(b64bytes(header.slice(4).trim()))); } catch { return null; }
    const uuid = normUuid(d.u);
    const url = new URL(req.url);
    if (!uuid || typeof d.k !== 'string' || typeof d.s !== 'string' || typeof d.x !== 'string') return null;
    if (!(d.e > Date.now()) || Math.abs(Date.now() - Number(d.t)) > 5 * 60 * 1000) return null;
    if (d.m !== req.method || d.p !== url.pathname) return null;
    let keyDer;
    try { keyDer = b64bytes(d.k); } catch { return null; }
    const ck = `${uuid}|${d.e}|${d.s}`;
    if (!certOk.has(ck)) {
      // Mojang-Signatur über UUID (16 Byte) + Ablauf (8 Byte, ms) + Schlüssel (DER)
      const payload = new Uint8Array(24 + keyDer.length);
      const dv = new DataView(payload.buffer);
      dv.setBigUint64(0, BigInt('0x' + uuid.slice(0, 16)));
      dv.setBigUint64(8, BigInt('0x' + uuid.slice(16)));
      dv.setBigUint64(16, BigInt(Math.floor(d.e)));
      payload.set(keyDer, 24);
      let sig;
      try { sig = b64bytes(d.s); } catch { return null; }
      let valid = false;
      for (const k of await mojangCertKeys()) if (await crypto.subtle.verify('RSASSA-PKCS1-v1_5', k, sig, payload)) { valid = true; break; }
      if (!valid) return null;
      if (certOk.size > 2000) certOk.clear();
      certOk.set(ck, true);
    }
    // Besitz des privaten Schlüssels
    try {
      const pk = await crypto.subtle.importKey('spki', keyDer, { name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256' }, false, ['verify']);
      const ok = await crypto.subtle.verify('RSASSA-PKCS1-v1_5', pk, b64bytes(d.x), new TextEncoder().encode(`${d.t}|${d.m}|${d.p}`));
      if (!ok) return null;
    } catch { return null; }
    const name = typeof d.n === 'string' && /^[A-Za-z0-9_]{1,16}$/.test(d.n) ? d.n : uuid;
    return { uuid, name };
  }
  // alter Weg (nur, falls Mojang den Worker durchlässt)
  const token = header.startsWith('Bearer ') ? header.slice(7).trim() : '';
  if (!token) return null;
  const key = hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(token)));
  const cached = tokenCache.get(key);
  if (cached && cached.expires > Date.now()) return cached;
  const r = await fetch(PROFILE_URL, { headers: { Authorization: `Bearer ${token}` } });
  if (!r.ok) return null;
  const profile = await r.json();
  const uuid = normUuid(profile.id);
  if (!uuid) return null;
  const entry = { uuid, name: profile.name, expires: Date.now() + 10 * 60 * 1000 };
  tokenCache.set(key, entry);
  return entry;
}

// ---------- PNG prüfen ----------
function pngSize(bytes) {
  const sig = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
  if (bytes.length < 24 || sig.some((b, i) => bytes[i] !== b)) return null;
  if (String.fromCharCode(...bytes.slice(12, 16)) !== 'IHDR') return null;
  const dv = new DataView(bytes.buffer, bytes.byteOffset);
  return { width: dv.getUint32(16), height: dv.getUint32(20) };
}
function validCapeSize({ width, height }) {
  if (width > 4096 || width < 22) return false;
  const fh = width / 2;
  if (width % 64 === 0 && height % fh === 0 && height / fh <= 64 && height <= 16384) return true;
  if (height % 22 === 0 && width === (height / 22) * 46) return true;
  return false;
}
async function readBody(req) {
  const len = Number(req.headers.get('Content-Length') || 0);
  if (len > MAX_BYTES) throw new Error('too_large');
  const buf = new Uint8Array(await req.arrayBuffer());
  if (buf.length > MAX_BYTES) throw new Error('too_large');
  return buf;
}
const readJson = async (req) => JSON.parse(new TextDecoder().decode(await readBody(req)) || '{}');

// ---------- Tebex ----------
async function tebexSignatureOk(env, raw, signature) {
  if (!env.TEBEX_SECRET || !signature) return false;
  const bodyHash = hex(await crypto.subtle.digest('SHA-256', raw));
  const key = await crypto.subtle.importKey('raw', new TextEncoder().encode(env.TEBEX_SECRET), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']);
  const expected = hex(await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(bodyHash)));
  if (expected.length !== signature.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) diff |= expected.charCodeAt(i) ^ signature.charCodeAt(i);
  return diff === 0;
}
async function tebexCredit(env, subject, sign) {
  const txn = String(subject.transaction_id || '');
  if (!txn) return [];
  const mark = `tebex:${txn}:${sign > 0 ? 'paid' : 'refund'}`;
  if (await env.QK.get(mark)) return [];
  const done = [];
  for (const p of subject.products || []) {
    const pkg = TEBEX_PACKAGES[String(p.id)];
    if (!pkg) continue;
    const uuid = normUuid((p.username && p.username.id) || (subject.customer && subject.customer.username && subject.customer.username.id));
    if (!uuid) continue;
    const qty = Math.max(1, Number(p.quantity) || 1);
    const acc = await loadAccount(env, uuid);
    acc.coins = Math.max(0, acc.coins + sign * (pkg.coins || 0) * qty);
    if (sign > 0) acc.owned = [...new Set([...acc.owned, ...(pkg.items || []).filter((k) => itemOf(k))])];
    else acc.owned = acc.owned.filter((k) => !(pkg.items || []).includes(k));
    await saveAccount(env, uuid, acc);
    done.push(`${uuid}: ${sign > 0 ? '+' : '-'}${(pkg.coins || 0) * qty} Coins`);
  }
  await env.QK.put(mark, '1');
  return done;
}

// ---------- Admin ----------
function isAdmin(env, uuid) {
  const extra = String(env.ADMIN_UUIDS || '').split(',').map(normUuid).filter(Boolean);
  return ADMINS.includes(uuid) || extra.includes(uuid);
}
async function adminAuth(req, env) {
  if (env.ADMIN_KEY && req.headers.get('X-Admin-Key') === env.ADMIN_KEY) return { uuid: null, name: 'Admin-Schlüssel' };
  const user = await authenticate(req);
  return user && isAdmin(env, user.uuid) ? user : null;
}
// Spieler per Name oder UUID finden (über playerdb.co – Mojang selbst blockt Cloudflare)
async function resolvePlayer(q) {
  q = String(q || '').trim();
  if (!q) return null;
  const asUuid = normUuid(q);
  if (!asUuid && !/^[A-Za-z0-9_]{2,16}$/.test(q)) return null;
  try {
    const r = await fetch(`https://playerdb.co/api/player/minecraft/${encodeURIComponent(asUuid || q)}`, { headers: { 'User-Agent': 'QeekersClient/1.0 (thunder-smp@gmx.de)' } });
    const j = r.ok ? await r.json() : null;
    const p = j && j.success && j.data && j.data.player;
    if (p) { const uuid = normUuid(p.raw_id || p.id); if (uuid) return { uuid, name: p.username || uuid }; }
  } catch { /* nicht erreichbar */ }
  return asUuid ? { uuid: asUuid, name: asUuid } : null;
}

// ---------- Anfragen ----------
async function handle(req, env) {
  const url = new URL(req.url);
  const path = url.pathname;
  const method = req.method;

  if (method === 'OPTIONS') {
    return send(204, null, {
      'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
      'Access-Control-Allow-Headers': 'Authorization, Content-Type, X-Admin-Key',
    });
  }
  if (method === 'GET' && (path === '/health' || path === '/')) return send(200, 'ok');
  // Prüft, ob die Mojang-Server vom Worker aus erreichbar sind (ohne echte Zugangsdaten)
  if (method === 'GET' && path === '/health/mojang') {
    const probe = async (url, opts) => { try { const r = await fetch(url, opts); return `${r.status} ${(await r.text()).slice(0, 80)}`; } catch (e) { return 'ERR ' + e.message; } };
    return json(200, {
      profile: await probe(PROFILE_URL, { headers: { Authorization: 'Bearer x' } }),
      session: await probe('https://sessionserver.mojang.com/session/minecraft/hasJoined?username=qeeker&serverId=test'),
      lookup: await probe('https://api.mojang.com/users/profiles/minecraft/qeeker'),
      playerdb: await probe('https://playerdb.co/api/player/minecraft/qeeker', { headers: { 'User-Agent': 'QeekersClient/1.0' } }),
    });
  }

  // Cape eines Spielers
  const m = path.match(/^\/capes\/([0-9a-fA-F-]{32,36})\.png$/);
  if (method === 'GET' && m) {
    const uuid = normUuid(m[1]);
    if (!uuid) return send(404, 'no cape');
    const { value, metadata } = await env.QK.getWithMetadata(`cape:${uuid}`, 'arrayBuffer');
    if (metadata && metadata.preset) {
      if (!env.PRESET_BASE) return send(404, 'no preset base');
      return send(302, null, { Location: `${env.PRESET_BASE.replace(/\/$/, '')}/${metadata.preset}.png`, 'Cache-Control': 'public, max-age=60' });
    }
    if (!value) return send(404, 'no cape');
    return send(200, value, { 'Content-Type': 'image/png', 'Cache-Control': 'public, max-age=60' });
  }

  // Tebex-Webhook
  if (method === 'POST' && path === '/tebex/webhook') {
    let raw;
    try { raw = await readBody(req); } catch { return send(413, 'too large'); }
    if (!(await tebexSignatureOk(env, raw, req.headers.get('X-Signature') || ''))) return json(403, { error: 'Ungültige Signatur' });
    let hook;
    try { hook = JSON.parse(new TextDecoder().decode(raw)); } catch { return json(400, { error: 'Ungültige Daten' }); }
    if (hook.type === 'validation.webhook') return json(200, { id: hook.id });
    if (hook.type === 'payment.completed') await tebexCredit(env, hook.subject || {}, 1);
    if (hook.type === 'payment.refunded' || hook.type === 'payment.dispute.opened') await tebexCredit(env, hook.subject || {}, -1);
    return json(200, { ok: true });
  }

  // Shop
  if (path.startsWith('/shop/')) {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    const acc = await loadAccount(env, user.uuid);

    if (method === 'GET' && path === '/shop/me') return json(200, accountView(acc));

    if (method === 'POST' && path === '/shop/daily') {
      if (Date.now() - (acc.lastDaily || 0) < DAY_MS) return json(400, { error: 'Die wöchentliche Belohnung ist noch nicht bereit.' });
      const reward = SHOP.currency.daily || 50;
      acc.coins += reward;
      acc.lastDaily = Date.now();
      await saveAccount(env, user.uuid, acc);
      return json(200, { ...accountView(acc), reward });
    }

    if (method === 'POST' && path === '/shop/buy') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      let keys, price;
      if (body.bundle) {
        const b = SHOP.bundles.find((x) => x.id === body.bundle);
        if (!b) return json(404, { error: 'Bundle nicht gefunden' });
        keys = b.items.filter((k) => !acc.owned.includes(k));
        if (!keys.length) return json(400, { error: 'Du besitzt schon alles aus diesem Set.' });
        const ownedValue = b.items.filter((k) => acc.owned.includes(k)).reduce((s, k) => s + ((itemOf(k) || {}).price || 0), 0);
        price = Math.max(0, Math.round((b.price * (1 - ownedValue / b.fullPrice)) / 10) * 10);
      } else {
        const it = itemOf(String(body.key || ''));
        if (!it) return json(404, { error: 'Item nicht gefunden' });
        if (it.exclusive) return json(403, { error: 'Dieses Item ist exklusiv und nicht käuflich.' });
        if (owns(acc, it.key)) return json(400, { error: 'Du besitzt dieses Item schon.' });
        keys = [it.key];
        price = priceOf(it.key);
      }
      if (acc.coins < price) return json(402, { error: `Nicht genug Q-Coins (${acc.coins}/${price}).` });
      acc.coins -= price;
      acc.owned = [...new Set([...acc.owned, ...keys])];
      await saveAccount(env, user.uuid, acc);
      return json(200, { ...accountView(acc), bought: keys, price });
    }
    return send(404, 'not found');
  }

  // ---------- Admin ----------
  if (path.startsWith('/admin/')) {
    const admin = await adminAuth(req, env);
    if (method === 'GET' && path === '/admin/me') return json(200, { admin: !!admin });
    if (!admin) return json(403, { error: 'Kein Admin-Zugriff' });

    if (method === 'GET' && path === '/admin/player') {
      const player = await resolvePlayer(url.searchParams.get('q'));
      if (!player) return json(404, { error: 'Spieler nicht gefunden' });
      return json(200, { ...player, ...accountView(await loadAccount(env, player.uuid)) });
    }
    if (method === 'POST' && path === '/admin/grant') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const player = await resolvePlayer(body.uuid || body.name || body.q);
      if (!player) return json(404, { error: 'Spieler nicht gefunden' });
      const acc = await loadAccount(env, player.uuid);
      const delta = Math.trunc(Number(body.coins) || 0);
      if (Math.abs(delta) > 10000000) return json(400, { error: 'Zu viele Coins auf einmal' });
      acc.coins = Math.max(0, acc.coins + delta);
      const add = (Array.isArray(body.items) ? body.items : []).filter((k) => itemOf(k));
      for (const id of Array.isArray(body.bundles) ? body.bundles : []) {
        const b = SHOP.bundles.find((x) => x.id === id);
        if (b) add.push(...b.items);
      }
      const remove = Array.isArray(body.removeItems) ? body.removeItems : [];
      acc.owned = [...new Set([...acc.owned, ...add])].filter((k) => !remove.includes(k));
      await saveAccount(env, player.uuid, acc);
      const log = (await env.QK.get('adminlog', 'json')) || [];
      log.push({ t: Date.now(), by: admin.name, to: player.name, coins: delta, add, remove });
      await env.QK.put('adminlog', JSON.stringify(log.slice(-200)));
      return json(200, { ...player, ...accountView(acc) });
    }
    if (method === 'GET' && path === '/admin/log') return json(200, ((await env.QK.get('adminlog', 'json')) || []).slice(-50).reverse());
    return send(404, 'not found');
  }

  // Shop-Cape anlegen (nur wenn kostenlos oder gekauft)
  const pm = path.match(/^\/capes\/preset\/([a-z0-9-]{1,40})$/);
  if (method === 'PUT' && pm) {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    const key = `cape:${pm[1]}`;
    if (!itemOf(key)) return json(404, { error: 'Cape nicht gefunden' });
    if (!owns(await loadAccount(env, user.uuid), key)) return json(402, { error: 'Dieses Cape musst du erst im Shop kaufen.' });
    await env.QK.put(`cape:${user.uuid}`, '', { metadata: { preset: pm[1] } });
    return json(200, { ok: true });
  }

  // Cosmetics
  const cm = path.match(/^\/cosmetics\/([0-9a-fA-F-]{32,36})\.json$/);
  if (method === 'GET' && cm) {
    const uuid = normUuid(cm[1]);
    const data = uuid && (await env.QK.get(`cos:${uuid}`));
    if (!data) return send(404, 'none');
    return send(200, data, { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=60' });
  }
  if (path === '/cosmetics' && method === 'PUT') {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    let body;
    try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
    const list = Array.isArray(body.equipped) ? body.equipped : null;
    if (!list || list.length > 8 || !list.every((id) => typeof id === 'string' && /^[a-z0-9-]{1,32}$/.test(id))) {
      return json(400, { error: 'Ungültige Cosmetics-Liste' });
    }
    const acc = await loadAccount(env, user.uuid);
    const locked = list.filter((id) => itemOf(`cosmetic:${id}`) && !owns(acc, `cosmetic:${id}`));
    if (locked.length) return json(402, { error: `Noch nicht gekauft: ${locked.join(', ')}` });
    // Höhe je Cosmetic (z. B. Brille), -4 bis 4 Pixel in halben Schritten
    const adjust = {};
    if (body.adjust && typeof body.adjust === 'object') {
      for (const [id, v] of Object.entries(body.adjust)) {
        if (!list.includes(id) || typeof v !== 'number' || !isFinite(v)) continue;
        const y = Math.round(Math.max(-4, Math.min(4, v)) * 2) / 2;
        if (y) adjust[id] = y;
      }
    }
    if (list.length) await env.QK.put(`cos:${user.uuid}`, JSON.stringify(Object.keys(adjust).length ? { equipped: list, adjust } : { equipped: list }));
    else await env.QK.delete(`cos:${user.uuid}`);
    return json(200, { ok: true, equipped: list, adjust });
  }

  // Eigenes Cape hochladen / entfernen
  if (path === '/capes' && (method === 'PUT' || method === 'DELETE')) {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    if (method === 'DELETE') {
      await env.QK.delete(`cape:${user.uuid}`);
      return json(200, { ok: true });
    }
    let body;
    try { body = await readBody(req); } catch { return json(413, { error: 'Datei zu groß (max. 3 MB)' }); }
    const size = pngSize(body);
    if (!size) return json(400, { error: 'Keine gültige PNG-Datei' });
    if (!validCapeSize(size)) return json(400, { error: `Ungültige Größe ${size.width}x${size.height} – erlaubt sind 64x32 (oder Vielfache), animiert oder 46x22` });
    await env.QK.put(`cape:${user.uuid}`, body, { metadata: { w: size.width, h: size.height } });
    return json(200, { ok: true, uuid: user.uuid });
  }

  return send(404, 'not found');
}

export default {
  async fetch(req, env) {
    try {
      if (!env.QK) return json(500, { error: 'KV-Binding QK fehlt (Worker -> Settings -> Bindings)' });
      return await handle(req, env);
    } catch (err) {
      console.error(err);
      return json(500, { error: 'Serverfehler' });
    }
  },
};
