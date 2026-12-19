// Installiert das Fabric-Profil für eine Minecraft-Version in den Spielordner.
const fs = require('node:fs');
const path = require('node:path');

const META = 'https://meta.fabricmc.net/v2';

function findInstalled(root, mcVersion) {
  const dir = path.join(root, 'versions');
  if (!fs.existsSync(dir)) return null;
  const hit = fs.readdirSync(dir).find((d) =>
    d.startsWith('fabric-loader-') && d.endsWith(`-${mcVersion}`) &&
    fs.existsSync(path.join(dir, d, `${d}.json`)));
  return hit || null;
}

async function ensure(root, mcVersion) {
  let loader;
  try {
    const res = await fetch(`${META}/versions/loader/${mcVersion}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const list = await res.json();
    loader = (list.find((l) => l.loader.stable) || list[0]).loader.version;
  } catch (err) {
    // Offline? Dann eine bereits installierte Version nehmen.
    const installed = findInstalled(root, mcVersion);
    if (installed) return installed;
    throw new Error(`Fabric konnte nicht geladen werden (${err.message}). Bist du online?`);
  }

  const id = `fabric-loader-${loader}-${mcVersion}`;
  const dir = path.join(root, 'versions', id);
  const file = path.join(dir, `${id}.json`);
  if (fs.existsSync(file)) return id;

  const res = await fetch(`${META}/versions/loader/${mcVersion}/${loader}/profile/json`);
  if (!res.ok) throw new Error(`Fabric-Profil konnte nicht geladen werden (HTTP ${res.status})`);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(file, JSON.stringify(await res.json(), null, 2));
  return id;
}

module.exports = { ensure };
