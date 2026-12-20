// Qeekers Cape-Server – keine externen Abhängigkeiten, nur Node 18+.
//
//   GET    /capes/<uuid>.png   -> Cape-Bild des Spielers (404 wenn keins)
//   PUT    /capes              -> eigenes Cape hochladen (Body = PNG, Header: Authorization: Bearer <MC-Token>)
//   DELETE /capes              -> eigenes Cape entfernen (gleicher Header)
//   GET    /cosmetics/<uuid>.json -> {"equipped": [...]} angelegte Cosmetics
//   PUT    /cosmetics          -> eigene Cosmetics speichern (JSON {"equipped": [...]}, gleicher Header)
//   GET    /shop/me            -> {coins, owned, dailyReady} (Auth)
//   POST   /shop/daily         -> wöchentliche Coins abholen (Auth)
//   POST   /shop/buy           -> {key} oder {bundle} kaufen (Auth)
//   PUT    /capes/preset/<id>  -> Shop-Cape anlegen (nur wenn kostenlos oder gekauft)
//   GET    /admin/me           -> {admin} ist der Account Admin?
//   GET    /admin/player?q=    -> Spieler + Coins/Items (Admin)
//   POST   /admin/grant        -> {name|uuid, coins(±), items[], bundles[], removeItems[]} (Admin)
//   POST   /tebex/webhook      -> Tebex-Kauf: Coins/Items automatisch gutschreiben (Signatur-geprüft)
//   GET    /health             -> "ok"
//
// Wer ein Cape hochlädt, wird über den echten Minecraft-Token bei Mojang geprüft.
// So kann niemand ein Cape für einen fremden Account setzen.

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');

const PORT = Number(process.env.PORT || 8080);
const CAPE_DIR = path.resolve(process.env.CAPE_DIR || path.join(__dirname, 'capes'));
const COSMETIC_DIR = path.resolve(process.env.COSMETIC_DIR || path.join(__dirname, 'cosmetics'));
const ACCOUNT_DIR = path.resolve(process.env.ACCOUNT_DIR || path.join(__dirname, 'accounts'));
const SHOP_FILE = path.resolve(process.env.SHOP_FILE || path.join(__dirname, '..', 'launcher', 'resources', 'shop.json'));
const PRESET_DIR = path.resolve(process.env.CAPE_PRESETS_DIR || path.join(__dirname, '..', 'launcher', 'resources', 'capes'));
const ADMIN_KEY = process.env.ADMIN_KEY || '';
// Admin-Accounts (Minecraft-UUIDs, kommagetrennt). qeeker ist immer Admin.
const ADMINS = ['6ff570e199e24eeeb81776ea711420b0', ...(process.env.ADMIN_UUIDS || '').split(',').map((s) => s.trim().replace(/-/g, '').toLowerCase()).filter(Boolean)];
const TEBEX_SECRET = process.env.TEBEX_SECRET || '';
const TEBEX_FILE = path.resolve(process.env.TEBEX_FILE || path.join(__dirname, 'tebex.json'));
const TEBEX_IPS = ['18.209.80.3', '54.87.231.232'];
const { dailyPicks, priceOf } = require('./shopdaily');
const SHOP = fs.existsSync(SHOP_FILE) ? JSON.parse(fs.readFileSync(SHOP_FILE, 'utf8')) : { currency: { daily: 50, start: 200 }, daily: { count: 6, discounted: 2, discount: 0.3 }, items: [], bundles: [] };
const MAX_BYTES = 3 * 1024 * 1024; // 3 MB (animierte Capes)
const PROFILE_URL = process.env.PROFILE_URL || 'https://api.minecraftservices.com/minecraft/profile';
// Optional: Nur diese UUIDs dürfen Capes setzen (kommagetrennt, leer = alle)
const ALLOWLIST = (process.env.ALLOWED_UUIDS || '')
  .split(',').map((s) => s.trim().replace(/-/g, '').toLowerCase()).filter(Boolean);

fs.mkdirSync(CAPE_DIR, { recursive: true });
fs.mkdirSync(COSMETIC_DIR, { recursive: true });
fs.mkdirSync(ACCOUNT_DIR, { recursive: true });

const tokenCache = new Map(); // token-hash -> { uuid, name, expires }

// ---------- Konten (Coins + gekaufte Items) ----------
const itemOf = (key) => SHOP.items.find((i) => i.key === key);
function loadAccount(uuid) {
  const file = path.join(ACCOUNT_DIR, `${uuid}.json`);
  if (fs.existsSync(file)) return JSON.parse(fs.readFileSync(file, 'utf8'));
  return { coins: SHOP.currency.start || 0, owned: [], lastDaily: 0 };
}
function saveAccount(uuid, acc) {
  fs.writeFileSync(path.join(ACCOUNT_DIR, `${uuid}.json`), JSON.stringify(acc));
}
// Besitzt der Spieler das Item? (kostenlose Items gehören allen)
function owns(acc, key) {
  const it = itemOf(key);
  if (!it) return false;
  if (it.price === 0 && !it.exclusive) return true;
  return acc.owned.includes(key);
}
// ---------- Tebex ----------
function tebexConfig() {
  try { return JSON.parse(fs.readFileSync(TEBEX_FILE, 'utf8')); } catch { return { packages: {}, processed: [] }; }
}
function tebexSignatureOk(raw, signature) {
  if (!TEBEX_SECRET || !signature) return false;
  const bodyHash = crypto.createHash('sha256').update(raw).digest('hex');
  const expected = crypto.createHmac('sha256', TEBEX_SECRET).update(bodyHash).digest('hex');
  return expected.length === signature.length && crypto.timingSafeEqual(Buffer.from(expected), Buffer.from(signature));
}
function tebexCredit(subject, sign) {
  const cfg = tebexConfig();
  const txn = String(subject.transaction_id || '');
  const mark = `${txn}:${sign > 0 ? 'paid' : 'refund'}`;
  if (!txn || cfg.processed.includes(mark)) return { skipped: true };
  const done = [];
  for (const p of subject.products || []) {
    const pkg = cfg.packages[String(p.id)];
    if (!pkg) continue;
    const uuid = normUuid((p.username && p.username.id) || (subject.customer && subject.customer.username && subject.customer.username.id));
    if (!uuid) continue;
    const qty = Math.max(1, Number(p.quantity) || 1);
    const acc = loadAccount(uuid);
    acc.coins = Math.max(0, acc.coins + sign * (pkg.coins || 0) * qty);
    if (sign > 0) acc.owned = [...new Set([...acc.owned, ...(pkg.items || []).filter((k) => itemOf(k))])];
    else acc.owned = acc.owned.filter((k) => !(pkg.items || []).includes(k));
    saveAccount(uuid, acc);
    done.push(`${uuid}: ${sign > 0 ? '+' : '-'}${(pkg.coins || 0) * qty} Coins${(pkg.items || []).length ? ` + ${pkg.items.join(', ')}` : ''}`);
  }
  cfg.processed = [...cfg.processed.slice(-5000), mark];
  fs.writeFileSync(TEBEX_FILE, JSON.stringify(cfg, null, 2));
  return { done };
}

const DAY_MS = 7 * 24 * 60 * 60 * 1000; // Belohnung einmal pro Woche
const accountView = (acc) => ({ coins: acc.coins, owned: acc.owned, dailyReady: Date.now() - (acc.lastDaily || 0) >= DAY_MS, nextDaily: (acc.lastDaily || 0) + DAY_MS });

function normUuid(raw) {
  const id = String(raw || '').replace(/-/g, '').toLowerCase();
  return /^[0-9a-f]{32}$/.test(id) ? id : null;
}

function send(res, status, body, headers = {}) {
  res.writeHead(status, { 'Access-Control-Allow-Origin': '*', ...headers });
  res.end(body);
}

function json(res, status, obj) {
  send(res, status, JSON.stringify(obj), { 'Content-Type': 'application/json' });
}

// Liest Breite/Höhe direkt aus dem PNG-Header (IHDR)
function pngSize(buf) {
  const sig = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (buf.length < 24 || !buf.subarray(0, 8).equals(sig)) return null;
  if (buf.toString('ascii', 12, 16) !== 'IHDR') return null;
  return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
}

// Erlaubt: 64x32-Layout (Verhältnis 2:1) oder OptiFine-Layout 46x22, jeweils auch in HD-Vielfachen
function validCapeSize({ width, height }) {
  if (width > 4096 || width < 22) return false;
  const fh = width / 2; // animiert: Einzelbilder (Breite x Breite/2) untereinander, max. 64
  if (width % 64 === 0 && height % fh === 0 && height / fh <= 64 && height <= 16384) return true;
  if (height % 22 === 0 && width === (height / 22) * 46) return true;
  return false;
}

async function resolvePlayer(q) {
  q = String(q || '').trim();
  const asUuid = normUuid(q);
  if (asUuid) return { uuid: asUuid, name: asUuid };
  if (!/^[A-Za-z0-9_]{2,16}$/.test(q)) return null;
  const r = await fetch(`https://api.mojang.com/users/profiles/minecraft/${encodeURIComponent(q)}`).catch(() => null);
  if (!r || !r.ok || r.status === 204) return null;
  const p = await r.json();
  const uuid = normUuid(p.id);
  return uuid ? { uuid, name: p.name } : null;
}

// Mojang-Spielerzertifikat prüfen (gleich wie im Cloudflare-Worker, siehe launcher/src/qkauth.js)
const MOJANG_CERT_KEYS = [
  'MIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEAylB4B6m5lz7jwrcFz6Fd/fnfUhcvlxsTSn5kIK/2aGG1C3kMy4VjhwlxF6BFUSnfxhNswPjh3ZitkBxEAFY25uzkJFRwHwVA9mdwjashXILtR6OqdLXXFVyUPIURLOSWqGNBtb08EN5fMnG8iFLgEJIBMxs9BvF3s3/FhuHyPKiVTZmXY0WY4ZyYqvoKR+XjaTRPPvBsDa4WI2u1zxXMeHlodT3lnCzVvyOYBLXL6CJgByuOxccJ8hnXfF9yY4F0aeL080Jz/3+EBNG8RO4ByhtBf4Ny8NQ6stWsjfeUIvH7bU/4zCYcYOq4WrInXHqS8qruDmIl7P5XXGcabuzQstPf/h2CRAUpP/PlHXcMlvewjmGU6MfDK+lifScNYwjPxRo4nKTGFZf/0aqHCh/EAsQyLKrOIYRE0lDG3bzBh8ogIMLAugsAfBb6M3mqCqKaTMAf/VAjh5FFJnjS+7bE+bZEV0qwax1CEoPPJL1fIQjOS8zj086gjpGRCtSy9+bTPTfTR/SJ+VUB5G2IeCItkNHpJX2ygojFZ9n5Fnj7R9ZnOM+L8nyIjPu3aePvtcrXlyLhH/hvOfIOjPxOlqW+O5QwSFP4OEcyLAUgDdUgyW36Z5mB285uKW/ighzZsOTevVUG2QwDItObIV6i8RCxFbN2oDHyPaO5j1tTaBNyVt8CAwEAAQ==',
  'MIICIjANBgkqhkiG9w0BAQEFAAOCAg8AMIICCgKCAgEAt4t9NPuu7cktclnaH7eZj0omkLcJHeLz5MKsyJEntHZ0INtuBjSSul3Pp3pBeJN8k3ADdcdBLUN90bcAi7WsQqTx3Ft363q3W7TbM8j2iTEdp/0uVspoRt/DP1tkaWFs/w2WwUv9jbVoBUzfUc4pSTIxRwdjmqjZQfvjwKNDbOx3IhP2H0WXodbISejPi1wBZqNW4m1rnZAXp/EpUguxA8mobCa4vUCBkyFDyXdl69/wUSJHyCPmgcMJ364OlAhIqtwVPShBZObvrK/f0BYk6ShJD3N7TFDatSYsIIdcTKRknaIm91s+EsMrdB9U4Yw+ZJ/pyCB4S3vk8zfDCnb0DWIxYH3/EMzaxl77djmTmMzi/JDITup5z3jfWtRZmrAhU2/+W5IO5hEpo3/bCS9PXIY5xb41Lmp2ZO8dXKtyD66Chchy0W129n8vPl2GIruOdrxsjZAHnneyAb9jm0uaGaphwnEnuecX/qgHY6ZMtayvLLsPst8PO6R1vufMy8WqjK+j7LnC1krL7CPDg0NEhyQTmw5l+NCNjSlvB1juM9V4PARg0bYCOkGXm7ydRCjSSH8CJXZpwnd5cBB5WKAX3KPzutRgMi/LFwNSMZzFuUyXaYOZPpD259yqph1LmGqegEdDriACVU+dVEONFMm8eIuBofe7ljmsAFKW9BINwK0CAwEAAQ==',
].map((k) => crypto.createPublicKey({ key: Buffer.from(k, 'base64'), format: 'der', type: 'spki' }));
function certUser(req, header) {
  let d;
  try { d = JSON.parse(Buffer.from(header.slice(4).trim(), 'base64').toString('utf8')); } catch { return null; }
  const uuid = normUuid(d.u);
  const p = new URL(req.url, 'http://x').pathname;
  if (!uuid || !(d.e > Date.now()) || Math.abs(Date.now() - Number(d.t)) > 5 * 60 * 1000 || d.m !== req.method || d.p !== p) return null;
  try {
    const keyDer = Buffer.from(d.k, 'base64');
    const payload = Buffer.alloc(24 + keyDer.length);
    payload.writeBigUInt64BE(BigInt('0x' + uuid.slice(0, 16)), 0);
    payload.writeBigUInt64BE(BigInt('0x' + uuid.slice(16)), 8);
    payload.writeBigUInt64BE(BigInt(Math.floor(d.e)), 16);
    keyDer.copy(payload, 24);
    const sig = Buffer.from(d.s, 'base64');
    if (!MOJANG_CERT_KEYS.some((k) => crypto.verify('sha1', payload, k, sig))) return null;
    const pk = crypto.createPublicKey({ key: keyDer, format: 'der', type: 'spki' });
    if (!crypto.verify('sha256', Buffer.from(`${d.t}|${d.m}|${d.p}`), pk, Buffer.from(d.x, 'base64'))) return null;
  } catch { return null; }
  return { uuid, name: /^[A-Za-z0-9_]{1,16}$/.test(d.n || '') ? d.n : uuid };
}

async function authenticate(req) {
  const header = req.headers.authorization || '';
  if (header.startsWith('QK1 ')) return certUser(req, header);
  const token = header.startsWith('Bearer ') ? header.slice(7).trim() : '';
  if (!token) return null;
  const key = crypto.createHash('sha256').update(token).digest('hex');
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

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (c) => {
      size += c.length;
      if (size > MAX_BYTES) { reject(new Error('too_large')); req.destroy(); return; }
      chunks.push(c);
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, 'http://localhost');

    if (req.method === 'OPTIONS') {
      return send(res, 204, '', {
        'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
        'Access-Control-Allow-Headers': 'Authorization, Content-Type, X-Admin-Key',
      });
    }

    if (req.method === 'GET' && url.pathname === '/health') return send(res, 200, 'ok');

    const m = url.pathname.match(/^\/capes\/([0-9a-fA-F-]{32,36})\.png$/);
    if (req.method === 'GET' && m) {
      const uuid = normUuid(m[1]);
      const file = uuid && path.join(CAPE_DIR, `${uuid}.png`);
      if (!file || !fs.existsSync(file)) return send(res, 404, 'no cape');
      return send(res, 200, fs.readFileSync(file), {
        'Content-Type': 'image/png',
        'Cache-Control': 'public, max-age=60',
      });
    }


    // ---------- Tebex-Webhook ----------
    if (req.method === 'POST' && url.pathname === '/tebex/webhook') {
      const ip = String((process.env.TRUST_PROXY ? req.headers['x-forwarded-for'] : '') || req.socket.remoteAddress || '').split(',')[0].trim().replace('::ffff:', '');
      if (process.env.TEBEX_IPS_ONLY === '1' && !TEBEX_IPS.includes(ip)) return send(res, 404, 'not found');
      let raw;
      try { raw = await readBody(req); } catch { return send(res, 413, 'too large'); }
      if (!tebexSignatureOk(raw, String(req.headers['x-signature'] || ''))) return json(res, 403, { error: 'Ungültige Signatur' });
      let hook;
      try { hook = JSON.parse(raw.toString('utf8')); } catch { return json(res, 400, { error: 'Ungültige Daten' }); }
      if (hook.type === 'validation.webhook') return json(res, 200, { id: hook.id });
      if (hook.type === 'payment.completed') {
        const r = tebexCredit(hook.subject || {}, 1);
        if (r.done) r.done.forEach((d) => console.log(`[tebex] Kauf ${hook.subject.transaction_id}: ${d}`));
      }
      if (hook.type === 'payment.refunded' || hook.type === 'payment.dispute.opened') {
        const r = tebexCredit(hook.subject || {}, -1);
        if (r.done) r.done.forEach((d) => console.log(`[tebex] Rückbuchung ${hook.subject.transaction_id}: ${d}`));
      }
      return json(res, 200, { ok: true });
    }

    // ---------- Shop ----------
    if (url.pathname.startsWith('/shop/')) {
      const user = await authenticate(req);
      if (!user) return json(res, 401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
      const acc = loadAccount(user.uuid);

      if (req.method === 'GET' && url.pathname === '/shop/me') return json(res, 200, accountView(acc));

      if (req.method === 'POST' && url.pathname === '/shop/daily') {
        if (Date.now() - (acc.lastDaily || 0) < DAY_MS) return json(res, 400, { error: 'Die wöchentliche Belohnung ist noch nicht bereit.' });
        acc.coins += SHOP.currency.daily || 50;
        acc.lastDaily = Date.now();
        saveAccount(user.uuid, acc);
        return json(res, 200, { ...accountView(acc), reward: SHOP.currency.daily || 50 });
      }

      if (req.method === 'POST' && url.pathname === '/shop/buy') {
        let body;
        try { body = JSON.parse((await readBody(req)).toString('utf8') || '{}'); } catch { return json(res, 400, { error: 'Ungültige Daten' }); }
        let keys, price;
        if (body.bundle) {
          const b = SHOP.bundles.find((x) => x.id === body.bundle);
          if (!b) return json(res, 404, { error: 'Bundle nicht gefunden' });
          keys = b.items.filter((k) => !acc.owned.includes(k));
          if (!keys.length) return json(res, 400, { error: 'Du besitzt schon alles aus diesem Set.' });
          // Preis anteilig, falls schon Teile gekauft wurden
          const ownedValue = b.items.filter((k) => acc.owned.includes(k)).reduce((s, k) => s + (itemOf(k)?.price || 0), 0);
          price = Math.max(0, Math.round((b.price * (1 - ownedValue / b.fullPrice)) / 10) * 10);
        } else {
          const it = itemOf(String(body.key || ''));
          if (!it) return json(res, 404, { error: 'Item nicht gefunden' });
          if (it.exclusive) return json(res, 403, { error: 'Dieses Item ist exklusiv und nicht käuflich.' });
          if (owns(acc, it.key)) return json(res, 400, { error: 'Du besitzt dieses Item schon.' });
          keys = [it.key];
          price = priceOf(SHOP, it.key);
        }
        if (acc.coins < price) return json(res, 402, { error: `Nicht genug Q-Coins (${acc.coins}/${price}).` });
        acc.coins -= price;
        acc.owned = [...new Set([...acc.owned, ...keys])];
        saveAccount(user.uuid, acc);
        console.log(`[shop] ${user.name} kauft ${keys.join(', ')} für ${price}`);
        return json(res, 200, { ...accountView(acc), bought: keys, price });
      }
      return send(res, 404, 'not found');
    }

    // ---------- Admin (Minecraft-Account in ADMIN_UUIDS oder Header X-Admin-Key) ----------
    if (url.pathname.startsWith('/admin/')) {
      let admin = null;
      if (ADMIN_KEY && req.headers['x-admin-key'] === ADMIN_KEY) admin = { name: 'Admin-Schlüssel' };
      else { const u = await authenticate(req); if (u && ADMINS.includes(u.uuid)) admin = u; }
      if (req.method === 'GET' && url.pathname === '/admin/me') return json(res, 200, { admin: !!admin });
      if (!admin) return json(res, 403, { error: 'Kein Admin-Zugriff' });
      if (req.method === 'GET' && url.pathname === '/admin/player') {
        const p = await resolvePlayer(url.searchParams.get('q'));
        if (!p) return json(res, 404, { error: 'Spieler nicht gefunden' });
        return json(res, 200, { ...p, ...accountView(loadAccount(p.uuid)) });
      }
      if (req.method === 'POST' && url.pathname === '/admin/grant') {
        let body;
        try { body = JSON.parse((await readBody(req)).toString('utf8')); } catch { return json(res, 400, { error: 'Ungültige Daten' }); }
        const p = await resolvePlayer(body.uuid || body.name || body.q);
        if (!p) return json(res, 404, { error: 'Spieler nicht gefunden' });
        const acc = loadAccount(p.uuid);
        const delta = Math.trunc(Number(body.coins) || 0);
        acc.coins = Math.max(0, acc.coins + delta);
        const add = (Array.isArray(body.items) ? body.items : []).filter((k) => itemOf(k));
        for (const id of Array.isArray(body.bundles) ? body.bundles : []) { const b = SHOP.bundles.find((x) => x.id === id); if (b) add.push(...b.items); }
        const remove = Array.isArray(body.removeItems) ? body.removeItems : [];
        acc.owned = [...new Set([...acc.owned, ...add])].filter((k) => !remove.includes(k));
        saveAccount(p.uuid, acc);
        console.log(`[admin] ${admin.name} -> ${p.name}: ${delta >= 0 ? '+' : ''}${delta} Coins, +${add.join(', ') || '-'}, -${remove.join(', ') || '-'}`);
        return json(res, 200, { ...p, ...accountView(acc) });
      }
      return send(res, 404, 'not found');
    }

    // Shop-Cape anlegen: Server kopiert das Bild selbst (nur wenn kostenlos/gekauft)
    const pm = url.pathname.match(/^\/capes\/preset\/([a-z0-9-]{1,40})$/);
    if (req.method === 'PUT' && pm) {
      const user = await authenticate(req);
      if (!user) return json(res, 401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
      const key = `cape:${pm[1]}`;
      if (!itemOf(key)) return json(res, 404, { error: 'Cape nicht gefunden' });
      if (!owns(loadAccount(user.uuid), key)) return json(res, 402, { error: 'Dieses Cape musst du erst im Shop kaufen.' });
      const src = path.join(PRESET_DIR, `${pm[1]}.png`);
      if (!fs.existsSync(src)) return json(res, 500, { error: 'Cape-Datei fehlt auf dem Server (CAPE_PRESETS_DIR)' });
      fs.copyFileSync(src, path.join(CAPE_DIR, `${user.uuid}.png`));
      console.log(`[cape] ${user.name} trägt jetzt ${pm[1]}`);
      return json(res, 200, { ok: true });
    }

    const cm = url.pathname.match(/^\/cosmetics\/([0-9a-fA-F-]{32,36})\.json$/);
    if (req.method === 'GET' && cm) {
      const uuid = normUuid(cm[1]);
      const file = uuid && path.join(COSMETIC_DIR, `${uuid}.json`);
      if (!file || !fs.existsSync(file)) return send(res, 404, 'none');
      return send(res, 200, fs.readFileSync(file), { 'Content-Type': 'application/json', 'Cache-Control': 'public, max-age=60' });
    }

    if (url.pathname === '/cosmetics' && req.method === 'PUT') {
      const user = await authenticate(req);
      if (!user) return json(res, 401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
      let body;
      try { body = JSON.parse((await readBody(req)).toString('utf8')); } catch { return json(res, 400, { error: 'Ungültige Daten' }); }
      const list = Array.isArray(body.equipped) ? body.equipped : null;
      if (!list || list.length > 8 || !list.every((id) => typeof id === 'string' && /^[a-z0-9-]{1,32}$/.test(id))) {
        return json(res, 400, { error: 'Ungültige Cosmetics-Liste' });
      }
      const acc = loadAccount(user.uuid);
      const locked = list.filter((id) => itemOf(`cosmetic:${id}`) && !owns(acc, `cosmetic:${id}`));
      if (locked.length) return json(res, 402, { error: `Noch nicht gekauft: ${locked.join(', ')}` });
      const file = path.join(COSMETIC_DIR, `${user.uuid}.json`);
      const adjust = {};
      if (body.adjust && typeof body.adjust === 'object') {
        for (const [id, v] of Object.entries(body.adjust)) {
          if (!list.includes(id) || typeof v !== 'number' || !isFinite(v)) continue;
          const y = Math.round(Math.max(-4, Math.min(4, v)) * 2) / 2;
          if (y) adjust[id] = y;
        }
      }
      if (list.length) fs.writeFileSync(file, JSON.stringify(Object.keys(adjust).length ? { equipped: list, adjust } : { equipped: list }));
      else fs.rmSync(file, { force: true });
      console.log(`[cosmetics] ${user.name}: ${list.join(', ') || '(keine)'}`);
      return json(res, 200, { ok: true, equipped: list, adjust });
    }

    if (url.pathname === '/capes' && (req.method === 'PUT' || req.method === 'DELETE')) {
      const user = await authenticate(req);
      if (!user) return json(res, 401, { error: 'Ungültiger oder abgelaufener Minecraft-Login' });
      if (ALLOWLIST.length && !ALLOWLIST.includes(user.uuid)) {
        return json(res, 403, { error: 'Dieser Account darf keine Capes setzen' });
      }
      const file = path.join(CAPE_DIR, `${user.uuid}.png`);

      if (req.method === 'DELETE') {
        fs.rmSync(file, { force: true });
        console.log(`[cape] ${user.name} hat sein Cape entfernt`);
        return json(res, 200, { ok: true });
      }

      let body;
      try { body = await readBody(req); } catch { return json(res, 413, { error: 'Datei zu groß (max. 3 MB)' }); }
      const size = pngSize(body);
      if (!size) return json(res, 400, { error: 'Keine gültige PNG-Datei' });
      if (!validCapeSize(size)) {
        return json(res, 400, { error: `Ungültige Größe ${size.width}x${size.height} – erlaubt sind 64x32 (oder Vielfache), animiert oder 46x22` });
      }
      fs.writeFileSync(file, body);
      console.log(`[cape] ${user.name} hat ein Cape hochgeladen (${size.width}x${size.height})`);
      return json(res, 200, { ok: true, uuid: user.uuid });
    }

    send(res, 404, 'not found');
  } catch (err) {
    console.error(err);
    json(res, 500, { error: 'Serverfehler' });
  }
});

server.listen(PORT, () => console.log(`Qeekers Cape-Server läuft auf Port ${PORT} (Capes in ${CAPE_DIR})`));
