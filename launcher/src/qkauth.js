// Anmeldung beim Qeekers-Server ohne den Minecraft-Token weiterzugeben.
// Mojang blockt Anfragen von Cloudflare – deshalb beweist der Launcher seine Identität mit dem
// Spieler-Zertifikat von Mojang (dasselbe, das Minecraft für signierte Chatnachrichten nutzt):
// Mojang hat UUID + öffentlichen Schlüssel signiert, und jede Anfrage wird mit dem privaten Schlüssel signiert.
const crypto = require('crypto');

const CERT_URL = 'https://api.minecraftservices.com/player/certificates';
const pemToDer = (pem) => Buffer.from(String(pem).replace(/-----[^-]+-----/g, '').replace(/\s+/g, ''), 'base64');

let cache = null; // { uuid, cert }

/** Zertifikat bei Mojang holen (mit dem Minecraft-Token, direkt vom PC des Spielers). */
async function fetchCert(token) {
  const r = await fetch(CERT_URL, { method: 'POST', headers: { Authorization: `Bearer ${token}` } });
  if (!r.ok) throw new Error(`Mojang-Zertifikat nicht verfügbar (HTTP ${r.status}).`);
  return parseCert(await r.json());
}

function parseCert(j) {
  return {
    priv: crypto.createPrivateKey({ key: pemToDer(j.keyPair.privateKey), format: 'der', type: 'pkcs8' }),
    pub: pemToDer(j.keyPair.publicKey).toString('base64'),
    sig: j.publicKeySignatureV2,
    expiresAt: Date.parse(j.expiresAt),
    refreshAt: j.refreshedAfter ? Date.parse(j.refreshedAfter) : Date.parse(j.expiresAt) - 3600e3,
  };
}

async function getCert(uuid, getToken) {
  if (cache && cache.uuid === uuid && cache.cert.refreshAt > Date.now() + 60e3) return cache.cert;
  const cert = await fetchCert(await getToken());
  cache = { uuid, cert };
  return cert;
}

/** Wert für den Authorization-Header einer Anfrage (method + Pfad ohne ?Query). */
function header(cert, uuid, name, method, pathname) {
  const p = String(pathname).split('?')[0];
  const t = Date.now();
  const x = crypto.sign('sha256', Buffer.from(`${t}|${method}|${p}`), cert.priv).toString('base64');
  const data = { u: uuid, n: name, e: cert.expiresAt, k: cert.pub, s: cert.sig, t, m: method, p, x };
  return 'QK1 ' + Buffer.from(JSON.stringify(data)).toString('base64');
}

const reset = () => { cache = null; };

module.exports = { getCert, header, parseCert, reset };
