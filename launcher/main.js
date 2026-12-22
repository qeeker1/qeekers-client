const { app, BrowserWindow, ipcMain, dialog, safeStorage, shell } = require('electron');
const path = require('node:path');
const fs = require('node:fs');
const crypto = require('node:crypto');
const { spawn } = require('node:child_process');
const { Client } = require('minecraft-launcher-core');
const { Auth } = require('msmc');
const fabric = require('./src/fabric');
const javaRt = require('./src/java');
const qkauth = require('./src/qkauth');
const serverPing = require('./src/serverping');
const { dailyPicks } = require('./src/shopdaily');

// ---------- Pfade & Konstanten ----------
const QEEKERS_VERSION = '1.20.4'; // Version, für die es die Qeekers-Mod (Capes, Cosmetics) gibt
const GAME_DIR = path.join(app.getPath('appData'), '.qeekers');
const DATA_DIR = app.getPath('userData');
const RES = app.isPackaged ? path.join(process.resourcesPath, 'resources') : path.join(__dirname, 'resources');
const CONFIG_FILE = path.join(DATA_DIR, 'config.json');
const TOKEN_FILE = path.join(DATA_DIR, 'session.bin');
const SKIN_DIR = path.join(DATA_DIR, 'skins');
const MYCAPE_DIR = path.join(DATA_DIR, 'capes');
const LOG_FILE = path.join(GAME_DIR, 'launcher.log');
const MC_API = 'https://api.minecraftservices.com/minecraft/profile';
const { mergeZips } = require('./src/zipmerge');
const MODRINTH = 'https://api.modrinth.com/v2';
const UA = 'Qeekers/QeekersClient/1.0';

const DEFAULT_CONFIG = {
  // Design
  accent: '#ffffff',
  animations: true,
  // Spiel
  memory: 4,
  javaPath: '',
  jvmArgs: '',
  width: 1280,
  height: 720,
  fullscreen: false,
  thinCape: true,
  fpsBoost: true, // Leistungs-Mods beim ersten Start eines Profils automatisch dazuladen
  emoteWheel: ['wave', 'clap', 'point', 'salute', 'tpose', '', '', ''],
  // Launcher
  afterLaunch: 'keep', // keep | minimize | close
  showSnapshots: false,
  capeApi: 'https://qeekers-api.qeekers.workers.dev', // Cloudflare Worker (cape-server/worker)
  shopUrl: 'https://qeekers-client-store.tebex.io', // Tebex-Store zum Q-Coins kaufen
  // Inhalte
  servers: [{ name: 'ThunderSMP', address: 'thundersmp.my-mc.net' }],
  lastServer: 'thundersmp.my-mc.net',
  profiles: [{ id: 'qeekers', name: 'Qeekers', version: QEEKERS_VERSION, loader: 'fabric', builtin: true }],
  selectedProfile: 'qeekers',
  favorites: [],
  wishlist: [], // Merkliste im Shop
  outfits: [],
  equipped: [],
  sounds: true, soundVolume: 60,
  discordUrl: 'https://discord.gg/9HDn4vv8NG', // Qeekers-Discord (Tickets für Bugs & Vorschläge)
  cosAdjust: {}, // Höhe je Cosmetic in Pixeln (Brillen, Hüte, Bandanas)
};

let win;
let mc = null; // msmc Minecraft-Objekt
let gameRunning = false;
const authManager = new Auth('select_account');

// ---------- Hilfsfunktionen ----------

function log(...parts) {
  try {
    fs.mkdirSync(GAME_DIR, { recursive: true });
    fs.appendFileSync(LOG_FILE, `[${new Date().toISOString()}] ${parts.join(' ')}\n`);
  } catch { /* egal */ }
}

function loadConfig() {
  let cfg;
  try { cfg = { ...DEFAULT_CONFIG, ...JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf8')) }; } catch { cfg = { ...DEFAULT_CONFIG }; }
  if ('closeOnLaunch' in cfg) { cfg.afterLaunch = cfg.closeOnLaunch ? 'close' : 'keep'; delete cfg.closeOnLaunch; }
  if (!cfg.profiles.some((p) => p.builtin)) cfg.profiles.unshift(DEFAULT_CONFIG.profiles[0]);
  if (!cfg.capeApi || cfg.capeApi === 'http://localhost:8080') cfg.capeApi = DEFAULT_CONFIG.capeApi; // alte Standard-Adresse ersetzen
  if (!cfg.shopUrl) cfg.shopUrl = DEFAULT_CONFIG.shopUrl; // Tebex-Store ist live
  if (!cfg.discordUrl) cfg.discordUrl = DEFAULT_CONFIG.discordUrl;
  return cfg;
}

function saveConfig() {
  fs.mkdirSync(DATA_DIR, { recursive: true });
  fs.writeFileSync(CONFIG_FILE, JSON.stringify(config, null, 2));
}

let config = loadConfig();

const send = (channel, data) => { if (win && !win.isDestroyed()) win.webContents.send(channel, data); };
const toDataUrl = (buf) => `data:image/png;base64,${Buffer.from(buf).toString('base64')}`;
const fromDataUrl = (url) => {
  if (typeof url !== 'string' || !url.startsWith('data:image/png;base64,')) throw new Error('Nur PNG-Bilder sind erlaubt.');
  return Buffer.from(url.split(',')[1], 'base64');
};
const newId = () => crypto.randomBytes(6).toString('hex');
const safeName = (s) => String(s || '').replace(/[^\w .\-äöüÄÖÜß()]/g, '').trim().slice(0, 40);

function pngSize(buf) {
  if (buf.length < 24 || buf.toString('ascii', 1, 4) !== 'PNG') return null;
  return { width: buf.readUInt32BE(16), height: buf.readUInt32BE(20) };
}

function readJson(file, fallback) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return fallback; }
}

async function download(url, file) {
  const res = await fetch(url, { headers: { 'User-Agent': UA } });
  if (!res.ok) throw new Error(`Download fehlgeschlagen (HTTP ${res.status})`);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, Buffer.from(await res.arrayBuffer()));
}

// ---------- Account ----------

function saveSession(xbox) {
  const raw = xbox.save();
  const data = safeStorage.isEncryptionAvailable() ? safeStorage.encryptString(raw) : Buffer.from(raw);
  fs.mkdirSync(DATA_DIR, { recursive: true });
  fs.writeFileSync(TOKEN_FILE, data);
}

function readSession() {
  if (!fs.existsSync(TOKEN_FILE)) return null;
  const data = fs.readFileSync(TOKEN_FILE);
  try { return safeStorage.isEncryptionAvailable() ? safeStorage.decryptString(data) : data.toString(); } catch { return null; }
}

const profile = () => (mc && mc.profile ? { name: mc.profile.name, uuid: mc.profile.id } : null);

async function accessToken() {
  if (!mc) throw new Error('Bitte zuerst mit Microsoft einloggen.');
  if (!mc.validate()) await mc.refresh(true);
  return mc.mcToken;
}

async function mojang(method, url, body, isForm) {
  const token = await accessToken();
  const headers = { Authorization: `Bearer ${token}` };
  if (body && !isForm) headers['Content-Type'] = 'application/json';
  const res = await fetch(url, { method, headers, body: body ? (isForm ? body : JSON.stringify(body)) : undefined });
  if (!res.ok) {
    const txt = await res.text().catch(() => '');
    log('Mojang-API', method, url, res.status, txt);
    if (res.status === 429) throw new Error('Zu viele Anfragen an Mojang – warte kurz und versuch es nochmal.');
    throw new Error(`Mojang hat abgelehnt (HTTP ${res.status}).`);
  }
  return res.status === 204 ? null : res.json().catch(() => null);
}

// ---------- Java ----------

// Welche Java-Version braucht diese Minecraft-Version? (steht in der Versions-Datei von Mojang)
const javaInfoCache = {};
async function versionJava(id) {
  if (javaInfoCache[id]) return javaInfoCache[id];
  let info = null;
  try {
    const v = (await versionList()).find((x) => x.id === id);
    if (v && v.url) {
      const j = await (await fetch(v.url)).json();
      if (j.javaVersion) info = { component: j.javaVersion.component, major: j.javaVersion.majorVersion };
    }
  } catch { /* offline */ }
  if (!info) {
    const major = requiredJava(id);
    info = { component: major === 8 ? 'jre-legacy' : major === 17 ? 'java-runtime-gamma' : major >= 25 ? 'java-runtime-epsilon' : 'java-runtime-delta', major };
  }
  return (javaInfoCache[id] = info);
}

function requiredJava(version) {
  const m = String(version).match(/^1\.(\d+)(?:\.(\d+))?/);
  if (!m) return 25; // ab 26.1 und Snapshots: Java 25
  const minor = Number(m[1]), patch = Number(m[2] || 0);
  if (minor > 20 || (minor === 20 && patch >= 5)) return 21;
  if (minor >= 17) return 17;
  return 8;
}

function checkJava(javaPath) {
  return new Promise((resolve) => {
    let out = '';
    const p = spawn(javaPath || 'java', ['-version']);
    p.stderr.on('data', (d) => { out += d; });
    p.stdout.on('data', (d) => { out += d; });
    p.on('error', () => resolve({ ok: false }));
    p.on('close', () => {
      const m = out.match(/version "(\d+)(?:\.(\d+))?/);
      if (!m) return resolve({ ok: false });
      resolve({ ok: true, major: m[1] === '1' ? Number(m[2]) : Number(m[1]) });
    });
  });
}

// ---------- Profile & Mods ----------

const getProfile = (id) => config.profiles.find((p) => p.id === id) || config.profiles[0];
const profileDir = (p) => path.join(GAME_DIR, 'profiles', p.id);
const modsDir = (p) => path.join(profileDir(p), 'mods');
// Qeekers-Mods liegen als qeekers-client-<Mod-Version>+mc<Minecraft-Version>.jar in resources/mods
const bundledMods = () => {
  const dir = path.join(RES, 'mods');
  return fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => f.endsWith('.jar')) : [];
};
const modVersion = (f) => (f.match(/\+mc([\w.]+)\.jar$/) || [null, QEEKERS_VERSION])[1];
const qeekersVersions = () => [...new Set(bundledMods().map(modVersion))];
const hasQeekersMod = (p) => p.loader === 'fabric' && qeekersVersions().includes(p.version);

function installQeekersMod(p) {
  const dst = modsDir(p);
  fs.mkdirSync(dst, { recursive: true });
  for (const f of fs.readdirSync(dst)) if (f.startsWith('qeekers-client')) fs.rmSync(path.join(dst, f));
  if (!hasQeekersMod(p)) return 0;
  const jars = bundledMods().filter((f) => modVersion(f) === p.version);
  const shared = path.join(RES, 'mods', 'gemeinsam.zip'); // Bilder und Sounds, die in jeder Version gleich sind
  for (const f of jars) {
    const src = path.join(RES, 'mods', f), out = path.join(dst, f);
    if (fs.existsSync(shared)) mergeZips(src, shared, out); else fs.copyFileSync(src, out);
  }
  return jars.length;
}

let manifestCache = null;
async function versionList() {
  if (!manifestCache) {
    const [m, f] = await Promise.all([
      fetch('https://piston-meta.mojang.com/mc/game/version_manifest_v2.json').then((r) => r.json()),
      fetch('https://meta.fabricmc.net/v2/versions/game').then((r) => r.json()).catch(() => []),
    ]);
    const fabricSet = new Set(f.map((v) => v.version));
    manifestCache = m.versions.map((v) => ({ id: v.id, type: v.type, date: v.releaseTime, url: v.url, fabric: fabricSet.has(v.id) }));
  }
  return manifestCache;
}

// ---------- Fenster ----------

function createWindow() {
  win = new BrowserWindow({
    width: 1240, height: 760, minWidth: 1020, minHeight: 640,
    frame: false, backgroundColor: '#0e0e10', show: false,
    icon: path.join(__dirname, 'build', 'icon.png'),
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, nodeIntegration: false, sandbox: true },
  });
  win.loadFile(path.join(__dirname, 'renderer', 'index.html'));
  win.once('ready-to-show', () => win.show());
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('https://')) shell.openExternal(url);
    return { action: 'deny' };
  });
}

app.whenReady().then(() => {
  createWindow();
  setupAutoUpdate();
});
app.on('window-all-closed', () => app.quit());

// Auto-Update: beim Start prüfen, im Hintergrund laden, beim Schließen installieren.
// Updates kommen erst zu den Spielern, wenn der Owner die Version freischaltet (/config → release.version).
const upd = { current: app.getVersion(), available: null, approved: null, state: 'idle', percent: 0 };
let updater = null, updForce = false;
const pushUpd = (patch) => { Object.assign(upd, patch); send('update:status', { ...upd }); };
/** Vergleicht Versionen wie 1.0.0-beta.4 (Vorabversion < fertige Version). */
function cmpVersion(a, b) {
  const split = (v) => { const [m, p] = String(v).replace(/^v/, '').split('-'); return [...m.split('.').map(Number), p ? Number(p.split('.')[1] || 0) : Infinity]; };
  const x = split(a), y = split(b);
  for (let i = 0; i < 4; i++) if (x[i] !== y[i]) return x[i] > y[i] ? 1 : -1;
  return 0;
}
async function checkUpdate() {
  if (!updater || upd.state === 'downloading' || upd.state === 'ready') return { ...upd };
  try {
    const cfg = await fetch(`${config.capeApi}/config?t=${Date.now()}`, { signal: AbortSignal.timeout(8000) }).then((r) => (r.ok ? r.json() : null));
    if (cfg) upd.approved = (cfg.release && cfg.release.version) || null;
  } catch { /* Server nicht erreichbar: letzter bekannter Stand gilt weiter */ }
  try {
    const r = await updater.checkForUpdates();
    const v = r && r.updateInfo && r.updateInfo.version;
    upd.available = v && cmpVersion(v, upd.current) > 0 ? v : null;
  } catch (e) { log('Update-Prüfung fehlgeschlagen: ' + (e && e.message)); }
  const allowed = upd.available && (updForce || (upd.approved && cmpVersion(upd.available, upd.approved) <= 0));
  if (allowed) {
    pushUpd({ state: 'downloading', percent: 0 });
    updater.downloadUpdate().catch((e) => { log('Update-Download fehlgeschlagen: ' + (e && e.message)); pushUpd({ state: 'error' }); });
  } else pushUpd({ state: 'idle' });
  return { ...upd };
}
function setupAutoUpdate() {
  if (!app.isPackaged) return; // im Entwicklungsmodus gibt es nichts zu aktualisieren
  try { ({ autoUpdater: updater } = require('electron-updater')); } catch { return; }
  updater.autoDownload = false;
  updater.autoInstallOnAppQuit = true; // installiert die neue Version beim nächsten Schließen/Öffnen
  updater.allowPrerelease = true; // Beta-Versionen auch als Update anbieten
  updater.on('download-progress', (p) => pushUpd({ state: 'downloading', percent: Math.round(p.percent) }));
  updater.on('update-downloaded', (info) => pushUpd({ state: 'ready', percent: 100, available: (info && info.version) || upd.available }));
  updater.on('error', (e) => log('Auto-Update-Fehler: ' + (e && e.message)));
  checkUpdate();
  setInterval(checkUpdate, 10 * 60 * 1000); // freigeschaltete Updates kommen so auch bei offenem Launcher an
}

const handle = (ch, fn) => ipcMain.handle(ch, (_e, arg) => fn(arg || {}));

// ---------- IPC: Fenster & Ordner ----------
ipcMain.on('win:minimize', () => win.minimize());
ipcMain.on('win:maximize', () => (win.isMaximized() ? win.unmaximize() : win.maximize()));
ipcMain.on('win:close', () => win.close());
ipcMain.on('open:external', (_e, url) => { if (/^https:\/\//.test(url)) shell.openExternal(url); });
ipcMain.on('open:gamedir', () => { fs.mkdirSync(GAME_DIR, { recursive: true }); shell.openPath(GAME_DIR); });
ipcMain.on('open:logs', () => { if (fs.existsSync(LOG_FILE)) shell.showItemInFolder(LOG_FILE); else shell.openPath(GAME_DIR); });
ipcMain.on('open:mods', (_e, id) => { const d = modsDir(getProfile(id)); fs.mkdirSync(d, { recursive: true }); shell.openPath(d); });

// ---------- IPC: Config ----------
const CONFIG_KEYS = Object.keys(DEFAULT_CONFIG);
handle('config:get', () => ({ ...config, qeekersVersion: QEEKERS_VERSION, qeekersVersions: qeekersVersions(), gameDir: GAME_DIR, hasMod: bundledMods().length > 0 }));
handle('config:set', (patch) => {
  for (const k of CONFIG_KEYS) if (k in patch) config[k] = patch[k];
  if (!/^#[0-9a-fA-F]{6}$/.test(config.accent)) config.accent = DEFAULT_CONFIG.accent;
  config.memory = Math.min(32, Math.max(1, Number(config.memory) || 4));
  config.width = Math.max(640, Number(config.width) || 1280);
  config.height = Math.max(480, Number(config.height) || 720);
  saveConfig();
  return config;
});

// ---------- IPC: Account ----------
handle('auth:restore', async () => {
  const raw = readSession();
  if (!raw) return null;
  try {
    const xbox = await authManager.refresh(raw);
    mc = await xbox.getMinecraft();
    saveSession(xbox);
    return profile();
  } catch (err) {
    log('Session-Refresh fehlgeschlagen:', err && err.message);
    return null;
  }
});

handle('auth:login', async () => {
  try {
    const xbox = await authManager.launch('electron', { width: 520, height: 660, resizable: false, title: 'Mit Microsoft anmelden' });
    mc = await xbox.getMinecraft();
    saveSession(xbox);
    return profile();
  } catch (err) {
    log('Login fehlgeschlagen:', JSON.stringify(err));
    const code = typeof err === 'string' ? err : (err && err.message) || '';
    if (code.includes('gui.closed')) throw new Error('Login abgebrochen.');
    if (code.includes('entitlements') || code.includes('profile')) throw new Error('Dieser Microsoft-Account besitzt kein Minecraft Java Edition.');
    throw new Error('Login fehlgeschlagen. Details stehen in launcher.log.');
  }
});

handle('auth:logout', () => { mc = null; fs.rmSync(TOKEN_FILE, { force: true }); return true; });

// Aktueller Skin + offizielle Minecraft-Capes des Accounts
handle('account:info', async () => {
  const p = await mojang('GET', MC_API);
  const skin = (p.skins || []).find((s) => s.state === 'ACTIVE');
  const textures = async (url) => {
    const r = await fetch(url.replace(/^http:/, 'https:'));
    return toDataUrl(Buffer.from(await r.arrayBuffer()));
  };
  return {
    name: p.name,
    uuid: p.id,
    skin: skin ? await textures(skin.url) : null,
    slim: skin ? skin.variant === 'SLIM' : false,
    capes: await Promise.all((p.capes || []).map(async (c) => ({
      id: c.id, name: c.alias, active: c.state === 'ACTIVE', image: await textures(c.url).catch(() => null),
    }))),
  };
});

// ---------- IPC: Skins ----------
const SKIN_INDEX = path.join(SKIN_DIR, 'index.json');
const skinIndex = () => readJson(SKIN_INDEX, []);

handle('skins:list', () => {
  const list = [{ id: 'default', name: 'Qeekers Standard', slim: false, builtin: true, image: toDataUrl(fs.readFileSync(path.join(RES, 'skins', 'default.png'))) }];
  for (const s of skinIndex()) {
    const f = path.join(SKIN_DIR, `${s.id}.png`);
    if (fs.existsSync(f)) list.push({ ...s, image: toDataUrl(fs.readFileSync(f)) });
  }
  return list;
});

handle('skins:pick', async () => {
  const r = await dialog.showOpenDialog(win, { title: 'Skin auswählen (PNG, 64x64)', filters: [{ name: 'PNG-Bild', extensions: ['png'] }], properties: ['openFile'] });
  if (r.canceled || !r.filePaths[0]) return null;
  const buf = fs.readFileSync(r.filePaths[0]);
  const size = pngSize(buf);
  if (!size || size.width !== 64 || (size.height !== 64 && size.height !== 32)) throw new Error('Ein Skin muss 64×64 (oder 64×32) Pixel groß sein.');
  return { name: path.basename(r.filePaths[0], '.png'), image: toDataUrl(buf) };
});

handle('skins:save', ({ name, slim, image }) => {
  const buf = fromDataUrl(image);
  fs.mkdirSync(SKIN_DIR, { recursive: true });
  const id = newId();
  fs.writeFileSync(path.join(SKIN_DIR, `${id}.png`), buf);
  const list = skinIndex();
  list.push({ id, name: safeName(name) || 'Mein Skin', slim: !!slim, added: Date.now() });
  fs.writeFileSync(SKIN_INDEX, JSON.stringify(list, null, 2));
  return id;
});

handle('skins:remove', ({ id }) => {
  fs.rmSync(path.join(SKIN_DIR, `${id}.png`), { force: true });
  fs.writeFileSync(SKIN_INDEX, JSON.stringify(skinIndex().filter((s) => s.id !== id), null, 2));
  return true;
});

// Skin wirklich bei Minecraft setzen
handle('skins:apply', async ({ image, slim }) => {
  const form = new FormData();
  form.append('variant', slim ? 'slim' : 'classic');
  form.append('file', new Blob([fromDataUrl(image)], { type: 'image/png' }), 'skin.png');
  await mojang('POST', `${MC_API}/skins`, form, true);
  return true;
});

// ---------- IPC: Capes ----------
const capeManifest = () => readJson(path.join(RES, 'capes', 'capes.json'), { capes: [] }).capes;
const MYCAPE_INDEX = path.join(MYCAPE_DIR, 'index.json');
const myCapeIndex = () => readJson(MYCAPE_INDEX, []);

handle('capes:presets', () => capeManifest()
  .filter((c) => fs.existsSync(path.join(RES, 'capes', `${c.id}.png`)))
  .map((c) => ({ ...c, image: toDataUrl(fs.readFileSync(path.join(RES, 'capes', `${c.id}.png`))) })));

handle('capes:mine', () => myCapeIndex()
  .filter((c) => fs.existsSync(path.join(MYCAPE_DIR, `${c.id}.png`)))
  .map((c) => ({ ...c, image: toDataUrl(fs.readFileSync(path.join(MYCAPE_DIR, `${c.id}.png`))) })));

handle('capes:pick', async () => {
  const r = await dialog.showOpenDialog(win, { title: 'Cape-Bild auswählen (PNG, 64x32 oder HD)', filters: [{ name: 'PNG-Bild', extensions: ['png'] }], properties: ['openFile'] });
  if (r.canceled || !r.filePaths[0]) return null;
  const buf = fs.readFileSync(r.filePaths[0]);
  if (buf.length > 3 * 1024 * 1024) throw new Error('Datei ist größer als 3 MB.');
  const size = pngSize(buf);
  const fh = size ? size.width / 2 : 0;
  const ok = size && size.width % 64 === 0 && ((size.height % fh === 0 && size.height / fh <= 64) || (size.height % 22 === 0 && size.width === (size.height / 22) * 46));
  if (!ok) throw new Error('Capes müssen 64×32 (oder HD-Vielfache), animiert (Bilder untereinander) oder 46×22 groß sein.');
  fs.mkdirSync(MYCAPE_DIR, { recursive: true });
  const id = newId();
  fs.writeFileSync(path.join(MYCAPE_DIR, `${id}.png`), buf);
  const list = myCapeIndex();
  list.push({ id, name: safeName(path.basename(r.filePaths[0], '.png')) || 'Mein Cape', added: Date.now() });
  fs.writeFileSync(MYCAPE_INDEX, JSON.stringify(list, null, 2));
  return { id, name: list[list.length - 1].name, image: toDataUrl(buf) };
});

handle('capes:removeMine', ({ id }) => {
  fs.rmSync(path.join(MYCAPE_DIR, `${id}.png`), { force: true });
  fs.writeFileSync(MYCAPE_INDEX, JSON.stringify(myCapeIndex().filter((c) => c.id !== id), null, 2));
  return true;
});

handle('cape:current', async () => {
  const p = profile();
  if (!p) return null;
  try {
    const res = await fetch(`${config.capeApi}/capes/${p.uuid}.png`, { cache: 'no-store' });
    return res.ok ? toDataUrl(Buffer.from(await res.arrayBuffer())) : null;
  } catch { throw new Error('Cape-Server nicht erreichbar.'); }
});

async function capeServer(method, pathname, body, type) {
  const p = profile();
  if (!p) throw new Error('Bitte zuerst mit Microsoft einloggen.');
  // Anmeldung mit dem Mojang-Spielerzertifikat (der Minecraft-Token bleibt auf diesem PC)
  const cert = await qkauth.getCert(p.uuid, accessToken);
  let res;
  try {
    res = await fetch(`${config.capeApi}${pathname}`, { method, headers: { Authorization: qkauth.header(cert, p.uuid, p.name, method, pathname), ...(type ? { 'Content-Type': type } : {}) }, body });
  } catch { throw new Error('Cape-Server nicht erreichbar. Prüfe die Adresse in den Einstellungen.'); }
  if (res.status === 401) qkauth.reset(); // beim nächsten Mal neues Zertifikat holen
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Fehler vom Cape-Server (HTTP ${res.status})`);
  return data;
}

// Qeekers-Cape setzen (Vorlage, eigenes Cape oder Bild)
handle('cape:apply', async ({ preset, mine, image }) => {
  let buf;
  if (preset) {
    if (!capeManifest().some((c) => c.id === preset)) throw new Error('Unbekanntes Cape.');
    await capeServer('PUT', `/capes/preset/${encodeURIComponent(preset)}`); // Server prüft, ob du es besitzt
    return true;
  } else if (mine) {
    buf = fs.readFileSync(path.join(MYCAPE_DIR, `${String(mine).replace(/\W/g, '')}.png`));
  } else {
    buf = fromDataUrl(image);
  }
  await capeServer('PUT', '/capes', buf, 'image/png');
  return true;
});

handle('cape:remove', () => capeServer('DELETE', '/capes'));

// Offizielles Minecraft-Cape setzen bzw. ausblenden (id = null)
handle('cape:mojang', async ({ id }) => {
  if (id) {
    await mojang('PUT', `${MC_API}/capes/active`, { capeId: id });
    await capeServer('DELETE', '/capes').catch(() => {}); // Qeekers-Cape weg, damit das Minecraft-Cape sichtbar ist
  } else {
    await mojang('DELETE', `${MC_API}/capes/active`);
  }
  return true;
});

// ---------- IPC: Cosmetics ----------
// Cosmetics inkl. Texturen (als data-URL, damit der Viewer keine Dateipfade braucht)
let defsCache = null;
handle('cosmetics:defs', () => {
  if (defsCache) return defsCache;
  const defs = readJson(path.join(RES, 'cosmetics.json'), { cosmetics: [] }).cosmetics;
  const texDir = path.join(RES, 'cosmetics', 'tex');
  const url = (f) => { try { return 'data:image/png;base64,' + fs.readFileSync(path.join(texDir, f)).toString('base64'); } catch { return null; } };
  for (const d of defs) {
    if (!d.tex) continue;
    d.texImg = url(`${d.tex}.png`);
    if (d.emissive) d.texEmi = url(`${d.tex}_e.png`);
  }
  defsCache = defs;
  return defs;
});
// Vorab erzeugte Kartenbilder (tools/make_cards.py): sofort da, kein Zeichnen im Launcher
let cardsCache = null;
handle('cards:get', () => {
  if (cardsCache) return cardsCache;
  const out = { cosmetic: {}, emote: {}, set: {} };
  for (const kind of Object.keys(out)) {
    const dir = path.join(RES, 'cards', kind);
    try {
      for (const f of fs.readdirSync(dir)) {
        if (f.endsWith('.webp')) out[kind][f.slice(0, -5)] = 'data:image/webp;base64,' + fs.readFileSync(path.join(dir, f)).toString('base64');
      }
    } catch { /* noch keine Bilder */ }
  }
  cardsCache = out;
  return out;
});
handle('emotes:defs', () => readJson(path.join(RES, 'emotes.json'), { emotes: [] }).emotes);

// Emote-Rad für die Mod: <Spielordner>/config/qeekers-emotes.json
function writeEmoteWheel(dir) {
  try {
    fs.mkdirSync(path.join(dir, 'config'), { recursive: true });
    fs.writeFileSync(path.join(dir, 'config', 'qeekers-emotes.json'), JSON.stringify({ wheel: (config.emoteWheel || []).slice(0, 8) }, null, 1));
  } catch (e) { log('Emote-Rad konnte nicht gespeichert werden: ' + e.message); }
}

// Vollbild & Auflösung schreibt Minecraft in options.txt – nur über den Startbefehl greift es seit 1.13 nicht mehr.
function applyGameOptions(p) {
  try {
    const file = path.join(profileDir(p), 'options.txt');
    const want = { fullscreen: config.fullscreen ? 'true' : 'false' };
    if (config.width) want.overrideWidth = String(config.width);
    if (config.height) want.overrideHeight = String(config.height);
    const lines = fs.existsSync(file) ? fs.readFileSync(file, 'utf8').split('\n') : [];
    const seen = new Set();
    const out = lines.map((ln) => {
      const k = ln.split(':')[0];
      if (k in want) { seen.add(k); return `${k}:${want[k]}`; }
      return ln;
    });
    for (const k of Object.keys(want)) if (!seen.has(k)) out.push(`${k}:${want[k]}`);
    fs.writeFileSync(file, out.filter((l, i) => l !== '' || i < out.length - 1).join('\n'));
  } catch (e) { log('options.txt konnte nicht gesetzt werden: ' + e.message); }
}

handle('cosmetics:get', async () => {
  const p = profile();
  if (!p) return config.equipped;
  try {
    const res = await fetch(`${config.capeApi}/cosmetics/${p.uuid}.json`, { cache: 'no-store' });
    if (res.ok) {
      const data = await res.json();
      if (Array.isArray(data.equipped)) { config.equipped = data.equipped; saveConfig(); }
      if (data.adjust && typeof data.adjust === 'object') { config.cosAdjust = { ...(config.cosAdjust || {}), ...data.adjust }; saveConfig(); }
    }
  } catch { /* offline: lokale Auswahl */ }
  return config.equipped;
});

handle('cosmetics:set', async ({ equipped, adjust }) => {
  const list = (Array.isArray(equipped) ? equipped : []).filter((id) => /^[a-z0-9-]{1,32}$/.test(id)).slice(0, 8);
  config.equipped = list;
  if (adjust && typeof adjust === 'object') {
    const clean = {};
    for (const [id, v] of Object.entries(adjust)) {
      if (/^[a-z0-9-]{1,32}$/.test(id) && typeof v === 'number' && isFinite(v) && v) clean[id] = Math.round(Math.max(-4, Math.min(4, v)) * 2) / 2;
    }
    config.cosAdjust = clean;
  }
  saveConfig();
  const send = {};
  for (const id of list) if (config.cosAdjust && config.cosAdjust[id]) send[id] = config.cosAdjust[id];
  await capeServer('PUT', '/cosmetics', JSON.stringify({ equipped: list, adjust: send }), 'application/json');
  return list;
});
handle('cosmetics:adjust', () => config.cosAdjust || {});

// ---------- IPC: Shop ----------
const shopData = () => readJson(path.join(RES, 'shop.json'), { currency: { name: 'Q-Coins', daily: 50 }, items: [], bundles: [], featured: [], daily: { count: 6 } });
handle('shop:catalog', () => {
  const shop = shopData();
  const now = new Date();
  const reset = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1);
  return { ...shop, today: dailyPicks(shop, now), resetAt: reset };
});
handle('shop:me', () => capeServer('GET', '/shop/me'));
handle('shop:daily', () => capeServer('POST', '/shop/daily'));
handle('shop:buy', ({ key, bundle }) => capeServer('POST', '/shop/buy', JSON.stringify(bundle ? { bundle } : { key }), 'application/json'));

// ---------- IPC: Admin (nur für Admin-Accounts, prüft der Cape-Server) ----------
handle('update:get', () => ({ ...upd }));
handle('update:check', () => checkUpdate());
handle('update:install', () => { if (updater && upd.state === 'ready') setImmediate(() => updater.quitAndInstall(true, true)); return upd.state === 'ready'; });
// Owner: neue Version zuerst nur auf dem eigenen PC ausprobieren
handle('update:force', () => { updForce = true; return checkUpdate(); });
handle('admin:release', async ({ version }) => {
  const r = await capeServer('POST', '/admin/release', JSON.stringify({ version: String(version || '') }), 'application/json');
  if (r && r.version) pushUpd({ approved: r.version });
  return r;
});
handle('admin:me', () => capeServer('GET', '/admin/me').then((r) => !!r.admin).catch(() => false));
handle('admin:player', ({ q }) => capeServer('GET', `/admin/player?q=${encodeURIComponent(String(q || '').trim())}`));
handle('admin:grant', (payload) => {
  const body = {
    name: String(payload.name || ''),
    coins: Math.trunc(Number(payload.coins) || 0),
    items: Array.isArray(payload.items) ? payload.items.map(String) : [],
    bundles: Array.isArray(payload.bundles) ? payload.bundles.map(String) : [],
    removeItems: Array.isArray(payload.removeItems) ? payload.removeItems.map(String) : [],
  };
  return capeServer('POST', '/admin/grant', JSON.stringify(body), 'application/json');
});
handle('admin:log', () => capeServer('GET', '/admin/log'));
handle('admin:users', () => capeServer('GET', '/admin/users'));
handle('admin:ban', ({ name, reason }) => capeServer('POST', '/admin/ban', JSON.stringify({ name: String(name || ''), reason: String(reason || '') }), 'application/json'));
handle('admin:unban', ({ name }) => capeServer('POST', '/admin/unban', JSON.stringify({ name: String(name || '') }), 'application/json'));

// ---------- IPC: Profile & Versionen ----------
handle('versions:list', async () => {
  try { return await versionList(); } catch { throw new Error('Versionsliste konnte nicht geladen werden. Bist du online?'); }
});

// ---------- IPC: Mods ----------
// Shader und Texturenpakete: an/aus läuft über die Einstellungen von Iris bzw. Minecraft
const readText = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch { return ''; } };
const irisFile = (p) => path.join(profileDir(p), 'config', 'iris.properties');
const optionsFile = (p) => path.join(profileDir(p), 'options.txt');
function activeShader(p) {
  const t = readText(irisFile(p));
  if (/^enableShaders=false/m.test(t)) return '';
  const m = t.match(/^shaderPack=(.*)$/m);
  return m ? m[1].trim().replace(/\\(.)/g, '$1') : '';
}
function setProps(file, props, sep) {
  let lines = readText(file).split(/\r?\n/).filter(Boolean);
  for (const [k, v] of Object.entries(props)) { lines = lines.filter((l) => !l.startsWith(k + sep)); lines.push(k + sep + v); }
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, lines.join('\n') + '\n');
}
function activePacks(p) {
  const m = readText(optionsFile(p)).match(/^resourcePacks:(.*)$/m);
  try { return m ? JSON.parse(m[1]) : []; } catch { return []; }
}
function packList(p, type) {
  const dir = path.join(profileDir(p), PACK_DIR[type]);
  if (!fs.existsSync(dir)) return [];
  const shader = type === 'shader' ? activeShader(p) : '', packs = type === 'resourcepack' ? activePacks(p) : [];
  return fs.readdirSync(dir, { withFileTypes: true }).filter((d) => d.isDirectory() || d.name.toLowerCase().endsWith('.zip')).map((d) => ({
    file: d.name, name: d.name.replace(/\.zip$/i, ''), size: d.isDirectory() ? 0 : fs.statSync(path.join(dir, d.name)).size,
    enabled: type === 'shader' ? shader === d.name : packs.includes('file/' + d.name),
  }));
}
const packFile = (p, type, f) => {
  const name = path.basename(String(f));
  if (type === 'mod' || !PACK_DIR[type] || !name || name === '.' || name === '..') throw new Error('Ungültige Datei.');
  return path.join(profileDir(p), PACK_DIR[type], name);
};

handle('mods:list', ({ profileId, type = 'mod' }) => {
  const p = getProfile(profileId);
  if (type !== 'mod') { if (!PACK_DIR[type]) throw new Error('Unbekannter Typ.'); return packList(p, type); }
  const dir = modsDir(p);
  const files = fs.existsSync(dir) ? fs.readdirSync(dir).filter((f) => /\.jar(\.disabled)?$/.test(f)) : [];
  const list = files.filter((f) => !f.startsWith('qeekers-client')).map((f) => ({
    file: f,
    name: f.replace(/\.disabled$/, '').replace(/\.jar$/, ''),
    enabled: !f.endsWith('.disabled'),
    size: fs.statSync(path.join(dir, f)).size,
  }));
  if (hasQeekersMod(p) && bundledMods().length) list.unshift({ file: 'qeekers', name: 'Qeekers Client (Capes & Cosmetics)', enabled: true, builtin: true });
  return list;
});

const modFile = (p, f) => {
  const name = path.basename(String(f));
  if (!/\.jar(\.disabled)?$/.test(name)) throw new Error('Ungültige Datei.');
  return path.join(modsDir(p), name);
};

handle('mods:toggle', ({ profileId, file, type = 'mod' }) => {
  const p = getProfile(profileId);
  if (type === 'shader') {
    const name = path.basename(packFile(p, type, file)), on = activeShader(p) !== name;
    setProps(irisFile(p), on ? { enableShaders: 'true', shaderPack: name } : { enableShaders: 'false' }, '=');
    return true;
  }
  if (type === 'resourcepack') {
    const key = 'file/' + path.basename(packFile(p, type, file));
    let list = activePacks(p);
    if (list.includes(key)) list = list.filter((x) => x !== key); else list = [...(list.length ? list : ['vanilla']), key];
    setProps(optionsFile(p), { resourcePacks: JSON.stringify(list) }, ':');
    return true;
  }
  const src = modFile(p, file);
  const dst = file.endsWith('.disabled') ? src.replace(/\.disabled$/, '') : `${src}.disabled`;
  fs.renameSync(src, dst);
  return true;
});

handle('mods:remove', ({ profileId, file, type = 'mod' }) => {
  const p = getProfile(profileId);
  fs.rmSync(type === 'mod' ? modFile(p, file) : packFile(p, type, file), { force: true, recursive: type !== 'mod' });
  return true;
});

handle('mods:add', async ({ profileId, type = 'mod' }) => {
  const p = getProfile(profileId);
  if (!PACK_DIR[type]) throw new Error('Unbekannter Typ.');
  const [title, ext] = { mod: ['Mods hinzufügen (.jar)', 'jar'], shader: ['Shader hinzufügen (.zip)', 'zip'], resourcepack: ['Texturenpaket hinzufügen (.zip)', 'zip'] }[type];
  const r = await dialog.showOpenDialog(win, { title, filters: [{ name: ext, extensions: [ext] }], properties: ['openFile', 'multiSelections'] });
  if (r.canceled) return 0;
  const dir = path.join(profileDir(p), PACK_DIR[type]);
  fs.mkdirSync(dir, { recursive: true });
  for (const f of r.filePaths) fs.copyFileSync(f, path.join(dir, path.basename(f)));
  return r.filePaths.length;
});

// Modrinth: Mods, Shader und Ressourcenpakete – passend zur Version des Profils
const PACK_DIR = { mod: 'mods', shader: 'shaderpacks', resourcepack: 'resourcepacks' };
const LOADERS = { mod: ['fabric'], shader: ['iris'], resourcepack: ['minecraft'] };
handle('mods:search', async ({ profileId, query, type = 'mod', category = '', sort = 'relevance', offset = 0 }) => {
  const p = getProfile(profileId);
  if (!PACK_DIR[type]) throw new Error('Unbekannter Typ.');
  const facets = [[`project_type:${type}`], [`versions:${p.version}`]];
  if (type === 'mod') facets.push(['categories:fabric']);
  if (category) facets.push([`categories:${category}`]);
  const index = ['relevance', 'downloads', 'follows', 'newest', 'updated'].includes(sort) ? sort : 'relevance';
  const url = `${MODRINTH}/search?limit=30&offset=${Math.max(0, Number(offset) || 0)}&index=${index}&query=${encodeURIComponent(query || '')}&facets=${encodeURIComponent(JSON.stringify(facets))}`;
  const res = await fetch(url, { headers: { 'User-Agent': UA } });
  if (!res.ok) throw new Error('Modrinth ist gerade nicht erreichbar.');
  const data = await res.json();
  const have = new Set(fs.existsSync(path.join(profileDir(p), PACK_DIR[type])) ? fs.readdirSync(path.join(profileDir(p), PACK_DIR[type])) : []);
  return {
    total: data.total_hits,
    hits: data.hits.map((h) => ({ id: h.project_id, slug: h.slug, title: h.title, description: h.description, icon: h.icon_url,
      downloads: h.downloads, follows: h.follows, author: h.author, categories: h.display_categories || h.categories || [],
      installed: [...have].some((f) => f.toLowerCase().includes(String(h.slug || '').toLowerCase())) })),
  };
});

async function installFromModrinth(p, projectId, type = 'mod', seen = new Set()) {
  if (seen.has(projectId)) return 0;
  seen.add(projectId);
  const url = `${MODRINTH}/project/${encodeURIComponent(projectId)}/version?loaders=${encodeURIComponent(JSON.stringify(LOADERS[type]))}&game_versions=${encodeURIComponent(JSON.stringify([p.version]))}`;
  const versions = await (await fetch(url, { headers: { 'User-Agent': UA } })).json();
  if (!Array.isArray(versions) || !versions.length) throw new Error(`Keine passende Version für ${p.version} gefunden.`);
  const v = versions.find((x) => x.version_type === 'release') || versions[0];
  const file = v.files.find((f) => f.primary) || v.files[0];
  await download(file.url, path.join(profileDir(p), PACK_DIR[type], path.basename(file.filename)));
  let count = 1;
  for (const dep of v.dependencies || []) {
    if (dep.dependency_type === 'required' && dep.project_id) count += await installFromModrinth(p, dep.project_id, 'mod', seen).catch(() => 0);
  }
  // Shader brauchen Iris (+ Sodium) im Fabric-Profil
  if (type === 'shader' && p.loader === 'fabric') count += await installFromModrinth(p, 'YL57xq9U', 'mod', seen).catch(() => 0);
  return count;
}

handle('mods:install', async ({ profileId, projectId, type = 'mod' }) => {
  const p = getProfile(profileId);
  if (!PACK_DIR[type]) throw new Error('Unbekannter Typ.');
  if (type !== 'resourcepack' && p.loader !== 'fabric') throw new Error(type === 'shader' ? 'Shader brauchen ein Fabric-Profil (mit Iris).' : 'Mods brauchen ein Fabric-Profil.');
  return installFromModrinth(p, projectId, type);
});

// ---------- FPS-Boost: bekannte Leistungs-Mods, passend zur Version ----------
const BOOST = [ // Modrinth-Name, Anzeige, woran man die Datei erkennt
  ['sodium', 'Sodium', /^sodium-(?!extra|options|dynamic)/i], ['lithium', 'Lithium', /^lithium/i], ['ferrite-core', 'FerriteCore', /^ferrite-?core/i],
  ['immediatelyfast', 'ImmediatelyFast', /^immediatelyfast/i], ['entityculling', 'EntityCulling', /^entity-?culling/i],
];
const boostState = (p) => {
  const dir = modsDir(p), files = fs.existsSync(dir) ? fs.readdirSync(dir) : [];
  return BOOST.map(([slug, name, re]) => ({ slug, name, on: files.some((f) => re.test(f) && f.endsWith('.jar')), off: files.some((f) => re.test(f) && f.endsWith('.disabled')) }));
};
/** Lädt, was fehlt. Was du selbst ausgeschaltet hast, bleibt aus. */
async function installBoost(p) {
  const done = [], failed = [], seen = new Set();
  for (const m of boostState(p)) {
    if (m.on || m.off) continue;
    try { await installFromModrinth(p, m.slug, 'mod', seen); done.push(m.name); } catch (e) { failed.push(m.name); log(`FPS-Boost: ${m.name} geht nicht für ${p.version}: ${e.message}`); }
  }
  return { done, failed };
}
handle('mods:boost', async ({ profileId, install }) => {
  const p = getProfile(profileId);
  if (p.loader !== 'fabric') return { fabric: false, mods: [] };
  if (!install) return { fabric: true, mods: boostState(p) };
  if (gameRunning) throw new Error('Bitte erst Minecraft schließen.');
  const res = await installBoost(p);
  setProps(optionsFile(p), { enableVsync: 'false', maxFps: '260' }, ':'); // keine künstliche FPS-Grenze
  p.boosted = true; saveConfig();
  return { fabric: true, mods: boostState(p), ...res };
});

// ---------- IPC: Server ----------
handle('server:ping', async ({ address }) => {
  try { return await serverPing.ping(address); } catch (e) { return { online: false, error: e.message }; }
});

// ---------- IPC: Spielstart ----------
handle('game:launch', async ({ profileId, server }) => {
  if (gameRunning) throw new Error('Minecraft läuft bereits.');
  await accessToken();
  const p = getProfile(profileId);

  gameRunning = true;
  try {
    // Java: eigener Pfad nur, wenn er passt – sonst lädt der Launcher die richtige Version selbst (1.8 → Java 8 usw.)
    const jv = await versionJava(p.version);
    let javaPath = '';
    if (config.javaPath) {
      const j = await checkJava(config.javaPath);
      if (j.ok && (jv.major === 8 ? j.major === 8 : j.major >= jv.major)) javaPath = config.javaPath;
    }
    if (!javaPath) {
      send('launch:status', `Java ${jv.major} wird vorbereitet …`);
      javaPath = await javaRt.ensureRuntime(DATA_DIR, jv.component, (d, n) => {
        if (d === n || d % 25 === 0) send('launch:status', `Java ${jv.major} wird geladen … ${Math.round((d / n) * 100)} %`);
      });
    }

    let custom;
    if (p.loader === 'fabric') {
      send('launch:status', 'Fabric wird vorbereitet …');
      custom = await fabric.ensure(GAME_DIR, p.version);
    }
    fs.mkdirSync(profileDir(p), { recursive: true });
    const modCount = installQeekersMod(p);
    if (config.fpsBoost !== false && p.builtin && p.loader === 'fabric' && !p.boosted) { // nur beim ersten Start, danach entscheidest du
      send('launch:status', 'FPS-Boost wird eingerichtet …');
      const b = await installBoost(p).catch(() => ({ done: [], failed: ['?'] }));
      if (b.done.length || !b.failed.length) { p.boosted = true; saveConfig(); }
    }
    writeEmoteWheel(profileDir(p));
    applyGameOptions(p); // Vollbild & Auflösung zuverlässig über options.txt setzen
    if (hasQeekersMod(p) && !modCount) send('launch:status', 'Hinweis: Qeekers-Mod fehlt – Capes & Cosmetics sind deaktiviert');

    const mem = Math.max(1, Number(config.memory) || 4);
    const extra = String(config.jvmArgs || '').split(/\s+/).filter(Boolean);
    // Gleiche Speicher-Einstellungen wie im offiziellen Launcher: weniger Ruckler. Eigene JVM-Argumente gehen vor.
    const gc = jv.major >= 17 && !extra.some((a) => /^-XX:\+Use\w*GC$/.test(a)) ? ['-XX:+UnlockExperimentalVMOptions', '-XX:+UseG1GC', '-XX:G1NewSizePercent=20', '-XX:G1ReservePercent=20', '-XX:MaxGCPauseMillis=50', '-XX:G1HeapRegionSize=32M'] : [];
    const options = {
      root: GAME_DIR,
      authorization: mc.mclc(),
      version: { number: p.version, type: 'release', ...(custom ? { custom } : {}) },
      memory: { max: `${mem}G`, min: '1G' },
      window: { width: config.width, height: config.height, fullscreen: !!config.fullscreen },
      customArgs: [`-Dqeekers.capeApi=${config.capeApi}`, `-Dqeekers.thinCape=${config.thinCape !== false}`, ...gc, ...extra],
      overrides: { maxSockets: 48, gameDirectory: profileDir(p) }, // viele Dateien gleichzeitig laden = schnellerer erster Start
    };
    options.javaPath = javaPath;
    if (server) options.quickPlay = { type: 'multiplayer', identifier: server };

    const launcher = new Client();
    let started = false;
    launcher.on('debug', (m) => log(m));
    launcher.on('progress', (e) => send('launch:progress', e));
    launcher.on('data', (d) => {
      log('[MC]', String(d).trim());
      if (started) return;
      started = true;
      send('launch:started');
      if (config.afterLaunch === 'close') setTimeout(() => app.quit(), 1500);
      if (config.afterLaunch === 'minimize') win.minimize();
    });
    launcher.on('close', (code) => {
      gameRunning = false;
      send('launch:closed', code);
      if (config.afterLaunch === 'minimize' && win && !win.isDestroyed()) win.restore();
    });

    const firstRun = !fs.existsSync(path.join(GAME_DIR, 'versions', p.version));
    send('launch:status', firstRun ? `Erster Start mit ${p.version}: wird einmalig heruntergeladen, danach geht's schnell …` : `Minecraft ${p.version} wird vorbereitet …`);
    const proc = await launcher.launch(options);
    if (!proc) throw new Error('Minecraft konnte nicht gestartet werden (siehe launcher.log).');
    return true;
  } catch (err) {
    gameRunning = false;
    log('Start fehlgeschlagen:', err.stack || err);
    throw err;
  }
});
