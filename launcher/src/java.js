// Lädt automatisch die richtige Java-Version für jede Minecraft-Version (1.8 → Java 8, 1.18 → 17, 1.20.5 → 21, 26.x → neuestes).
// Quelle: die offiziellen Java-Laufzeiten von Mojang (dieselben wie im Minecraft Launcher).
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ALL = 'https://launchermeta.mojang.com/v1/products/java-runtime/2ec0cc96c44e5a76b9c8b7c39df7210883d12871/all.json';
const UA = 'QeekersClient/1.0';

function platformKey() {
  const a = process.arch;
  if (process.platform === 'win32') return a === 'arm64' ? 'windows-arm64' : a === 'ia32' ? 'windows-x86' : 'windows-x64';
  if (process.platform === 'darwin') return a === 'arm64' ? 'mac-os-arm64' : 'mac-os';
  return a === 'ia32' ? 'linux-i386' : 'linux';
}

function javaExe(dir) {
  if (process.platform === 'win32') return path.join(dir, 'bin', 'javaw.exe');
  if (process.platform === 'darwin') return path.join(dir, 'jre.bundle', 'Contents', 'Home', 'bin', 'java');
  return path.join(dir, 'bin', 'java');
}

async function getJson(url) {
  const r = await fetch(url, { headers: { 'User-Agent': UA } });
  if (!r.ok) throw new Error(`Java-Liste nicht erreichbar (HTTP ${r.status})`);
  return r.json();
}

async function fetchFile(url, file, sha1, tries = 3) {
  for (let i = 0; ; i++) {
    try {
      const r = await fetch(url, { headers: { 'User-Agent': UA } });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const buf = Buffer.from(await r.arrayBuffer());
      if (sha1 && crypto.createHash('sha1').update(buf).digest('hex') !== sha1) throw new Error('Prüfsumme falsch');
      fs.mkdirSync(path.dirname(file), { recursive: true });
      fs.writeFileSync(file, buf);
      return;
    } catch (e) {
      if (i + 1 >= tries) throw new Error(`Java-Datei konnte nicht geladen werden: ${path.basename(file)} (${e.message})`);
    }
  }
}

/**
 * Stellt sicher, dass die Java-Laufzeit "component" (z. B. jre-legacy, java-runtime-delta) unter
 * <dataDir>/runtime/<component> liegt. Gibt den Pfad zur java(w)-Datei zurück.
 * onProgress(fertig, gesamt) für die Fortschrittsanzeige.
 */
async function ensureRuntime(dataDir, component, onProgress = () => {}) {
  const dir = path.join(dataDir, 'runtime', component);
  const marker = path.join(dir, '.qeekers-ok');
  const exe = javaExe(dir);
  if (fs.existsSync(marker) && fs.existsSync(exe)) return exe;

  const all = await getJson(ALL);
  const plat = all[platformKey()] || {};
  const entry = (plat[component] || [])[0];
  if (!entry) throw new Error(`Für dein System gibt es keine Java-Laufzeit "${component}". Trag in den Einstellungen einen Java-Pfad ein.`);
  const manifest = await getJson(entry.manifest.url);
  const files = Object.entries(manifest.files);

  for (const [rel, f] of files) if (f.type === 'directory') fs.mkdirSync(path.join(dir, rel), { recursive: true });
  const todo = files.filter(([, f]) => f.type === 'file');
  let done = 0;
  const queue = [...todo];
  const worker = async () => {
    while (queue.length) {
      const [rel, f] = queue.shift();
      const dst = path.join(dir, rel);
      const raw = f.downloads && f.downloads.raw;
      if (raw && !(fs.existsSync(dst) && fs.statSync(dst).size === raw.size)) await fetchFile(raw.url, dst, raw.sha1);
      if (f.executable && process.platform !== 'win32') fs.chmodSync(dst, 0o755);
      onProgress(++done, todo.length);
    }
  };
  await Promise.all(Array.from({ length: 24 }, worker));
  if (process.platform !== 'win32') {
    for (const [rel, f] of files) {
      if (f.type !== 'link') continue;
      const dst = path.join(dir, rel);
      try { fs.rmSync(dst, { force: true }); fs.symlinkSync(f.target, dst); } catch { /* egal */ }
    }
  }
  fs.writeFileSync(marker, JSON.stringify({ component, version: entry.version && entry.version.name, at: Date.now() }));
  return exe;
}

module.exports = { ensureRuntime, platformKey };
