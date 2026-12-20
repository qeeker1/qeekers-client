// Qeekers Cape-Server – keine externen Abhängigkeiten, nur Node 18+.
//
//   GET    /capes/<uuid>.png   -> Cape-Bild des Spielers (404 wenn keins)
//   PUT    /capes              -> eigenes Cape hochladen (Body = PNG, Header: Authorization: Bearer <MC-Token>)
//   DELETE /capes              -> eigenes Cape entfernen (gleicher Header)
//   GET    /cosmetics/<uuid>.json -> {"equipped": [...]} angelegte Cosmetics
//   PUT    /cosmetics          -> eigene Cosmetics speichern (JSON {"equipped": [...]}, gleicher Header)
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
const MAX_BYTES = 3 * 1024 * 1024; // 3 MB (animierte Capes)
const PROFILE_URL = process.env.PROFILE_URL || 'https://api.minecraftservices.com/minecraft/profile';
// Optional: Nur diese UUIDs dürfen Capes setzen (kommagetrennt, leer = alle)
const ALLOWLIST = (process.env.ALLOWED_UUIDS || '')
  .split(',').map((s) => s.trim().replace(/-/g, '').toLowerCase()).filter(Boolean);

fs.mkdirSync(CAPE_DIR, { recursive: true });
fs.mkdirSync(COSMETIC_DIR, { recursive: true });

const tokenCache = new Map(); // token-hash -> { uuid, name, expires }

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

async function authenticate(req) {
  const header = req.headers.authorization || '';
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
        'Access-Control-Allow-Methods': 'GET, PUT, DELETE, OPTIONS',
        'Access-Control-Allow-Headers': 'Authorization, Content-Type',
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
      const file = path.join(COSMETIC_DIR, `${user.uuid}.json`);
      if (list.length) fs.writeFileSync(file, JSON.stringify({ equipped: list }));
      else fs.rmSync(file, { force: true });
      console.log(`[cosmetics] ${user.name}: ${list.join(', ') || '(keine)'}`);
      return json(res, 200, { ok: true, equipped: list });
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
