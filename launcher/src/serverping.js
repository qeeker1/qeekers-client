// Minecraft Server List Ping: holt Logo (Favicon), MOTD, Spielerzahl und Ping eines Servers.
const net = require('node:net');
const dns = require('node:dns').promises;

function varint(n) {
  const out = [];
  do {
    let b = n & 0x7f;
    n >>>= 7;
    if (n) b |= 0x80;
    out.push(b);
  } while (n);
  return Buffer.from(out);
}

function readVarint(buf, off) {
  let n = 0, shift = 0, b;
  do {
    if (off >= buf.length) return null;
    b = buf[off++];
    n |= (b & 0x7f) << shift;
    shift += 7;
  } while (b & 0x80);
  return [n, off];
}

const mcString = (s) => { const b = Buffer.from(s, 'utf8'); return Buffer.concat([varint(b.length), b]); };
const packet = (id, ...parts) => { const body = Buffer.concat([varint(id), ...parts]); return Buffer.concat([varint(body.length), body]); };

// Chat-Komponente -> reiner Text
function flatten(c) {
  if (!c) return '';
  if (typeof c === 'string') return c;
  let s = c.text || c.translate || '';
  if (Array.isArray(c.extra)) s += c.extra.map(flatten).join('');
  return s;
}

async function ping(address, timeoutMs = 5000) {
  const [hostPart, portPart] = String(address).trim().split(':');
  const host = hostPart;
  let target = host;
  let port = Number(portPart) || 25565;
  if (!portPart) {
    try {
      const srv = await dns.resolveSrv(`_minecraft._tcp.${host}`);
      if (srv[0]) { target = srv[0].name; port = srv[0].port; }
    } catch { /* kein SRV-Eintrag */ }
  }

  return new Promise((resolve, reject) => {
    const started = Date.now();
    const sock = net.connect({ host: target, port });
    let buf = Buffer.alloc(0);
    const timer = setTimeout(() => { sock.destroy(); reject(new Error('Zeitüberschreitung')); }, timeoutMs);

    sock.on('connect', () => {
      const p = Buffer.alloc(2);
      p.writeUInt16BE(port);
      sock.write(packet(0x00, varint(765), mcString(host), p, varint(1))); // Handshake -> Status
      sock.write(packet(0x00)); // Status-Anfrage
    });

    sock.on('data', (d) => {
      buf = Buffer.concat([buf, d]);
      const len = readVarint(buf, 0);
      if (!len || buf.length < len[1] + len[0]) return; // Paket noch nicht komplett
      const id = readVarint(buf, len[1]);
      const strLen = readVarint(buf, id[1]);
      const text = buf.subarray(strLen[1], strLen[1] + strLen[0]).toString('utf8');
      clearTimeout(timer);
      sock.destroy();
      try {
        const j = JSON.parse(text);
        resolve({
          online: true,
          ping: Date.now() - started,
          motd: flatten(j.description).replace(/§./g, '').trim(),
          favicon: typeof j.favicon === 'string' && j.favicon.startsWith('data:image/') ? j.favicon : null,
          players: { online: j.players?.online ?? 0, max: j.players?.max ?? 0 },
          version: j.version?.name || '',
        });
      } catch (e) { reject(e); }
    });

    sock.on('error', (e) => { clearTimeout(timer); reject(e); });
  });
}

module.exports = { ping };
