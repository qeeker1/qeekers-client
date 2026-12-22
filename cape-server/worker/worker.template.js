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

const SHOP = __SHOP__;
const TEBEX_PACKAGES = __TEBEX__;
// Admins: diese Minecraft-Accounts dürfen Coins geben/abziehen und Items verschenken (zusätzlich Variable ADMIN_UUIDS)
const ADMINS = __ADMINS__;
const CATALOG = __CATALOG__;   // Namen der Capes/Cosmetics/Sets für das Owner-Menü
const PANEL = __PANEL__;       // Owner-Menü (HTML-Seite unter /admin)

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

// ---------- Nutzer-Verzeichnis & Bans (für Moderation) ----------
// Alles in einem KV-Schlüssel "users" (uuid -> {name, first, last, country, ip, n, banned, reason}),
// damit es wenig Nutzungsvolumen kostet: pro Login nur 1 Lesezugriff, geschrieben wird höchstens alle 6 Std.
const USER_TTL = 6 * 3600 * 1000;
const loadUsers = async (env) => (await env.QK.get('users', 'json')) || {};
const saveUsers = (env, u) => env.QK.put('users', JSON.stringify(u));

// Datensatz des Spielers zurückgeben und (sparsam) aktualisieren. Gibt null zurück, wenn gebannt.
async function touchUser(env, req, user) {
  const users = await loadUsers(env);
  let e = users[user.uuid];
  const country = (req.cf && req.cf.country) || req.headers.get('cf-ipcountry') || '??';
  const ip = req.headers.get('cf-connecting-ip') || '';
  if (e && e.banned) return { banned: true, reason: e.reason || '' };
  const now = Date.now();
  if (!e) { e = users[user.uuid] = { name: user.name, first: now, last: now, country, ip, n: 1 }; await trimAndSave(env, users); }
  else if (now - (e.last || 0) > USER_TTL || e.ip !== ip || e.name !== user.name) {
    e.last = now; e.name = user.name; e.country = country; e.ip = ip; e.n = (e.n || 0) + 1;
    await trimAndSave(env, users);
  }
  return { banned: false };
}
async function trimAndSave(env, users) {
  const ids = Object.keys(users);
  if (ids.length > 1000) { // nur die zuletzt aktiven behalten
    ids.sort((a, b) => (users[b].last || 0) - (users[a].last || 0));
    for (const id of ids.slice(1000)) if (!users[id].banned) delete users[id];
  }
  await saveUsers(env, users);
}
async function bannedReason(env, uuid) {
  const u = (await loadUsers(env))[uuid];
  return u && u.banned ? (u.reason || '') : false;
}
async function isBannedIp(env, req) {
  const ip = req.headers.get('cf-connecting-ip') || '';
  if (!ip) return false;
  const users = await loadUsers(env);
  return Object.values(users).some((e) => e.banned && e.ip && e.ip === ip);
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
  if (method === 'GET' && path === '/health') return send(200, 'ok');
  // Owner-Menü (geschützt durch den Admin-Schlüssel, den man auf der Seite eingibt)
  if (method === 'GET' && path === '/admin') return send(200, PANEL, { 'Content-Type': 'text/html; charset=utf-8' });
  // Live-Einstellungen des Clients (News-Text, Links) – der Launcher liest das beim Start
  if (method === 'GET' && path === '/config') {
    const cfg = (await env.QK.get('clientconfig')) || '{}';
    return send(200, cfg, { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=30' });
  }
  if (method === 'GET' && path === '/') return send(200, `<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Qeekers Client API</title><style>:root{color-scheme:dark}body{margin:0;min-height:100vh;display:grid;place-items:center;background:radial-gradient(120% 90% at 50% -10%,#1a1327,#0b0b0e);color:#eee;font:16px/1.5 system-ui,Segoe UI,sans-serif;text-align:center}.c{padding:40px}h1{margin:.2em 0;font-size:28px}.q{font-size:52px;font-weight:800;background:linear-gradient(90deg,#ffd228,#ff8a3d);-webkit-background-clip:text;background-clip:text;color:transparent}.ok{display:inline-block;margin-top:10px;padding:6px 14px;border-radius:999px;background:rgba(58,208,107,.15);color:#3ad06b;font-weight:600}.m{color:#9a9aa6;font-size:14px;margin-top:18px}</style></head><body><div class="c"><div class="q">Qeekers</div><h1>Client-Server läuft</h1><span class="ok">● Online</span><p class="m">Das ist der Server für Capes, Cosmetics und Q-Coins.<br>Hier gibt es nichts zu sehen – öffne den <b>Qeekers Client</b>.</p></div></body></html>`, { 'Content-Type': 'text/html; charset=utf-8' });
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

  // Vom Owner erstellte Capes (öffentlich sichtbar, von allen tragbar)
  if (method === 'GET' && path === '/capes/customlist') return json(200, (await env.QK.get('customcapes', 'json')) || []);
  const ccm = path.match(/^\/capes\/custom\/([a-z0-9]{1,16})\.png$/);
  if (method === 'GET' && ccm) {
    const v = await env.QK.get(`customcape:${ccm[1]}`, 'arrayBuffer');
    if (!v) return send(404, 'no cape');
    return send(200, v, { 'Content-Type': 'image/png', 'Cache-Control': 'public, max-age=300' });
  }
  const cem = path.match(/^\/capes\/custom\/([a-z0-9]{1,16})$/);
  if (method === 'PUT' && cem) { // Owner-Cape anziehen (kopiert es als eigenes Cape)
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    if (await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
    const { value, metadata } = await env.QK.getWithMetadata(`customcape:${cem[1]}`, 'arrayBuffer');
    if (!value) return json(404, { error: 'Cape nicht gefunden' });
    await env.QK.put(`cape:${user.uuid}`, value, { metadata: { w: metadata && metadata.w, h: metadata && metadata.h } });
    return json(200, { ok: true });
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
    const mod = await touchUser(env, req, user); // Nutzer merken + Bann prüfen
    if (mod.banned) return json(403, { error: 'Du bist gebannt.' + (mod.reason ? ' Grund: ' + mod.reason : ''), banned: true });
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
      const banned = await bannedReason(env, player.uuid) !== false;
      return json(200, { ...player, ...accountView(await loadAccount(env, player.uuid)), banned });
    }
    if (method === 'POST' && path === '/admin/grant') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const player = await resolvePlayer(body.uuid || body.name || body.q);
      if (!player) return json(404, { error: 'Spieler nicht gefunden' });
      const acc = await loadAccount(env, player.uuid);
      const delta = Math.trunc(Number(body.coins) || 0);
      if (Math.abs(delta) > 1000000000) return json(400, { error: 'Höchstens 1 Milliarde Coins auf einmal' });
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
    if (method === 'GET' && path === '/admin/catalog') return json(200, CATALOG); // Capes/Cosmetics/Sets fürs Verschenken
    // Live-Client-Einstellungen lesen/speichern (News-Text, Discord-/Shop-Link)
    if (method === 'GET' && path === '/admin/config') return json(200, (await env.QK.get('clientconfig', 'json')) || {});
    if (method === 'POST' && path === '/admin/config') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const clean = {
        news: String(body.news || '').slice(0, 500),
        discordUrl: /^https:\/\//.test(body.discordUrl || '') ? String(body.discordUrl).slice(0, 200) : '',
        shopUrl: /^https:\/\//.test(body.shopUrl || '') ? String(body.shopUrl).slice(0, 200) : '',
      };
      const old = (await env.QK.get('clientconfig', 'json')) || {};
      if (old.release) clean.release = old.release; // Freischaltung bleibt beim Speichern der Texte erhalten
      await env.QK.put('clientconfig', JSON.stringify(clean));
      return json(200, clean);
    }
    // Update für alle Spieler freischalten: Launcher laden nur Versionen bis zu dieser Nummer
    if (method === 'POST' && path === '/admin/release') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const version = String(body.version || '').replace(/^v/, '');
      if (!/^\d{1,4}\.\d{1,4}\.\d{1,4}(-[a-z]{1,10}\.\d{1,4})?$/.test(version)) return json(400, { error: 'Ungültige Version' });
      const cfg = (await env.QK.get('clientconfig', 'json')) || {};
      cfg.release = { version, at: Date.now() };
      await env.QK.put('clientconfig', JSON.stringify(cfg));
      const log = (await env.QK.get('adminlog', 'json')) || [];
      log.push({ t: Date.now(), by: admin.name, to: `Update ${version} für alle`, coins: 0, add: [], remove: [] });
      await env.QK.put('adminlog', JSON.stringify(log.slice(-200)));
      return json(200, cfg.release);
    }
    // Eigenes Cape erstellen (Bild hochladen) / löschen
    if (method === 'POST' && path === '/admin/cape') {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const b64 = String(body.png || '').replace(/^data:image\/png;base64,/, '');
      let bytes;
      try { bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0)); } catch { return json(400, { error: 'Bild konnte nicht gelesen werden' }); }
      const size = pngSize(bytes);
      if (!size) return json(400, { error: 'Keine gültige PNG-Datei' });
      if (!validCapeSize(size)) return json(400, { error: `Ungültige Größe ${size.width}x${size.height} – ein Minecraft-Cape ist 64x32 (oder ein Vielfaches davon).` });
      if (bytes.length > 500000) return json(400, { error: 'Bild zu groß (max. 500 KB)' });
      const name = String(body.name || 'Cape').slice(0, 40);
      const id = 'c' + Math.random().toString(36).slice(2, 8);
      const list = (await env.QK.get('customcapes', 'json')) || [];
      list.push({ id, name });
      await env.QK.put(`customcape:${id}`, bytes, { metadata: { w: size.width, h: size.height, name } });
      await env.QK.put('customcapes', JSON.stringify(list.slice(-60)));
      return json(200, { id, name, list });
    }
    if (method === 'DELETE' && path.startsWith('/admin/cape/')) {
      const id = path.slice('/admin/cape/'.length);
      const list = ((await env.QK.get('customcapes', 'json')) || []).filter((c) => c.id !== id);
      await env.QK.delete(`customcape:${id}`);
      await env.QK.put('customcapes', JSON.stringify(list));
      return json(200, { ok: true, list });
    }

    // Wer nutzt den Client? (Name, Land, zuletzt gesehen, Bann-Status) – IP nur hier für Moderation
    if (method === 'GET' && path === '/admin/users') {
      const users = await loadUsers(env);
      const list = Object.entries(users).map(([uuid, e]) => ({ uuid, name: e.name, country: e.country, last: e.last, first: e.first, visits: e.n, banned: !!e.banned, reason: e.reason || '', ip: e.ip || '' }))
        .sort((a, b) => (b.last || 0) - (a.last || 0)).slice(0, 500);
      return json(200, { count: Object.keys(users).length, users: list });
    }
    // Spieler bannen / entbannen (sperrt Coins, Shop, Capes & Cosmetics; IP wird mitgesperrt)
    if (method === 'POST' && (path === '/admin/ban' || path === '/admin/unban')) {
      let body;
      try { body = await readJson(req); } catch { return json(400, { error: 'Ungültige Daten' }); }
      const player = await resolvePlayer(body.uuid || body.name || body.q);
      if (!player) return json(404, { error: 'Spieler nicht gefunden' });
      const users = await loadUsers(env);
      const e = users[player.uuid] || (users[player.uuid] = { name: player.name, first: Date.now(), last: Date.now(), country: '??', ip: '', n: 0 });
      if (path === '/admin/ban') { e.banned = true; e.reason = String(body.reason || '').slice(0, 200); e.bannedAt = Date.now(); e.bannedBy = admin.name; }
      else { e.banned = false; delete e.reason; }
      await saveUsers(env, users);
      const log = (await env.QK.get('adminlog', 'json')) || [];
      log.push({ t: Date.now(), by: admin.name, to: player.name, action: path === '/admin/ban' ? 'ban' : 'unban', reason: e.reason || '' });
      await env.QK.put('adminlog', JSON.stringify(log.slice(-200)));
      return json(200, { ok: true, uuid: player.uuid, name: player.name, banned: !!e.banned });
    }
    return send(404, 'not found');
  }

  // Shop-Cape anlegen (nur wenn kostenlos oder gekauft)
  const pm = path.match(/^\/capes\/preset\/([a-z0-9-]{1,40})$/);
  if (method === 'PUT' && pm) {
    const user = await authenticate(req);
    if (!user) return json(401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
    if (await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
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
    if (await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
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
    if (method === 'PUT' && await bannedReason(env, user.uuid) !== false) return json(403, { error: 'Du bist gebannt.' });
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
