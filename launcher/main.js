const { app, BrowserWindow, ipcMain, dialog, safeStorage, shell } = require('electron');
const path = require('node:path');
const fs = require('node:fs');
const { spawn } = require('node:child_process');
const { Client } = require('minecraft-launcher-core');
const { Auth } = require('msmc');
const fabric = require('./src/fabric');

const MC_VERSION = '1.20.4';
const GAME_DIR = path.join(app.getPath('appData'), '.qeekers');
const DATA_DIR = app.getPath('userData');
const RES = app.isPackaged ? path.join(process.resourcesPath, 'resources') : path.join(__dirname, 'resources');
const CONFIG_FILE = path.join(DATA_DIR, 'config.json');
const TOKEN_FILE = path.join(DATA_DIR, 'session.bin');
const LOG_FILE = path.join(GAME_DIR, 'launcher.log');

const CAPE_NAMES = {
  'qeeker-white': 'qeeker White',
  'qeeker': 'qeeker',
  'qeeker-thunder': 'qeeker Thunder',
  'qeeker-galaxy': 'qeeker Galaxy',
  'qeeker-gold': 'qeeker Gold',
  'thunder': 'Thunder',
  'ember': 'Ember',
  'ocean': 'Ocean',
  'mint': 'Mint',
};

const DEFAULT_CONFIG = {
  memory: 4,
  javaPath: '',
  capeApi: 'http://localhost:8080',
  closeOnLaunch: false,
  accent: '#ffffff',
  servers: [{ name: 'ThunderSMP', address: 'thundersmp.my-mc.net' }],
  lastServer: 'thundersmp.my-mc.net',
};

let win;
let mc = null; // msmc Minecraft-Objekt (eingeloggter Account)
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
  try { return { ...DEFAULT_CONFIG, ...JSON.parse(fs.readFileSync(CONFIG_FILE, 'utf8')) }; }
  catch { return { ...DEFAULT_CONFIG }; }
}

function saveConfig(cfg) {
  fs.mkdirSync(DATA_DIR, { recursive: true });
  fs.writeFileSync(CONFIG_FILE, JSON.stringify(cfg, null, 2));
}

let config = loadConfig();

function send(channel, data) {
  if (win && !win.isDestroyed()) win.webContents.send(channel, data);
}

// Refresh-Token verschlüsselt speichern, damit man eingeloggt bleibt
function saveSession(xbox) {
  const raw = xbox.save();
  const data = safeStorage.isEncryptionAvailable() ? safeStorage.encryptString(raw) : Buffer.from(raw);
  fs.mkdirSync(DATA_DIR, { recursive: true });
  fs.writeFileSync(TOKEN_FILE, data);
}

function readSession() {
  if (!fs.existsSync(TOKEN_FILE)) return null;
  const data = fs.readFileSync(TOKEN_FILE);
  try { return safeStorage.isEncryptionAvailable() ? safeStorage.decryptString(data) : data.toString(); }
  catch { return null; }
}

function profile() {
  return mc && mc.profile ? { name: mc.profile.name, uuid: mc.profile.id } : null;
}

async function accessToken() {
  if (!mc) throw new Error('Bitte zuerst mit Microsoft einloggen.');
  if (!mc.validate()) await mc.refresh(true);
  return mc.mcToken;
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
      const major = m[1] === '1' ? Number(m[2]) : Number(m[1]);
      resolve({ ok: major >= 17, major });
    });
  });
}

function installMods() {
  const src = path.join(RES, 'mods');
  const dst = path.join(GAME_DIR, 'mods');
  fs.mkdirSync(dst, { recursive: true });
  // alte Versionen der eigenen Mod entfernen
  for (const f of fs.readdirSync(dst)) {
    if (f.startsWith('qeekers-client')) fs.rmSync(path.join(dst, f));
  }
  const jars = fs.existsSync(src) ? fs.readdirSync(src).filter((f) => f.endsWith('.jar')) : [];
  for (const f of jars) fs.copyFileSync(path.join(src, f), path.join(dst, f));
  return jars.length;
}

function toDataUrl(buf) {
  return `data:image/png;base64,${Buffer.from(buf).toString('base64')}`;
}

// ---------- Fenster ----------

function createWindow() {
  win = new BrowserWindow({
    width: 1200,
    height: 720,
    minWidth: 980,
    minHeight: 620,
    frame: false,
    backgroundColor: '#0e0e10',
    icon: path.join(__dirname, 'build', 'icon.png'),
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  win.loadFile(path.join(__dirname, 'renderer', 'index.html'));
  win.once('ready-to-show', () => win.show());
  // Externe Links im Browser öffnen
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith('https://')) shell.openExternal(url);
    return { action: 'deny' };
  });
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => app.quit());

// ---------- IPC: Fenster ----------

ipcMain.on('win:minimize', () => win.minimize());
ipcMain.on('win:maximize', () => (win.isMaximized() ? win.unmaximize() : win.maximize()));
ipcMain.on('win:close', () => win.close());
ipcMain.on('open:external', (_e, url) => { if (/^https:\/\//.test(url)) shell.openExternal(url); });
ipcMain.on('open:gamedir', () => { fs.mkdirSync(GAME_DIR, { recursive: true }); shell.openPath(GAME_DIR); });

// ---------- IPC: Config ----------

ipcMain.handle('config:get', () => ({ ...config, mcVersion: MC_VERSION, gameDir: GAME_DIR }));
ipcMain.handle('config:set', (_e, patch) => {
  const allowed = ['memory', 'javaPath', 'capeApi', 'closeOnLaunch', 'servers', 'lastServer', 'accent'];
  if ('accent' in patch && !/^#[0-9a-fA-F]{6}$/.test(patch.accent)) delete patch.accent;
  for (const k of allowed) if (k in patch) config[k] = patch[k];
  saveConfig(config);
  return config;
});

// ---------- IPC: Account ----------

ipcMain.handle('auth:restore', async () => {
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

ipcMain.handle('auth:login', async () => {
  try {
    const xbox = await authManager.launch('electron', { width: 520, height: 660, resizable: false, title: 'Mit Microsoft anmelden' });
    mc = await xbox.getMinecraft();
    saveSession(xbox);
    return profile();
  } catch (err) {
    log('Login fehlgeschlagen:', JSON.stringify(err));
    // msmc wirft Fehlercodes wie "error.gui.closed" oder "error.auth.minecraft.entitlements"
    const code = typeof err === 'string' ? err : (err && err.message) || '';
    if (code.includes('gui.closed')) throw new Error('Login abgebrochen.');
    if (code.includes('entitlements') || code.includes('profile')) {
      throw new Error('Dieser Microsoft-Account besitzt kein Minecraft Java Edition.');
    }
    throw new Error('Login fehlgeschlagen. Details stehen in launcher.log.');
  }
});

ipcMain.handle('auth:logout', () => {
  mc = null;
  fs.rmSync(TOKEN_FILE, { force: true });
  return true;
});

// ---------- IPC: Spielstart ----------

ipcMain.handle('game:launch', async (_e, { server }) => {
  if (gameRunning) throw new Error('Minecraft läuft bereits.');
  await accessToken();

  const java = await checkJava(config.javaPath);
  if (!java.ok) {
    throw new Error(java.major
      ? `Java ${java.major} ist zu alt – Minecraft ${MC_VERSION} braucht Java 17 oder neuer.`
      : 'Java wurde nicht gefunden. Installiere Java 17+ (z. B. Adoptium Temurin) oder trag den Pfad in den Einstellungen ein.');
  }

  gameRunning = true;
  try {
    send('launch:status', 'Fabric wird vorbereitet …');
    const custom = await fabric.ensure(GAME_DIR, MC_VERSION);
    const modCount = installMods();
    if (!modCount) send('launch:status', 'Hinweis: Qeekers-Mod fehlt – Capes sind deaktiviert');

    const mem = Math.max(2, Number(config.memory) || 4);
    const options = {
      root: GAME_DIR,
      authorization: mc.mclc(),
      version: { number: MC_VERSION, type: 'release', custom },
      memory: { max: `${mem}G`, min: '1G' },
      customArgs: [`-Dqeekers.capeApi=${config.capeApi}`],
      overrides: { maxSockets: 8 },
    };
    if (config.javaPath) options.javaPath = config.javaPath;
    if (server) options.quickPlay = { type: 'multiplayer', identifier: server };

    const launcher = new Client();
    let started = false;
    launcher.on('debug', (m) => log(m));
    launcher.on('progress', (p) => send('launch:progress', p));
    launcher.on('download-status', (s) => send('launch:download', s));
    launcher.on('data', (d) => {
      log('[MC]', String(d).trim());
      if (!started) {
        started = true;
        send('launch:started');
        if (config.closeOnLaunch) setTimeout(() => app.quit(), 1500);
      }
    });
    launcher.on('close', (code) => {
      gameRunning = false;
      send('launch:closed', code);
    });

    send('launch:status', 'Minecraft wird heruntergeladen …');
    const proc = await launcher.launch(options);
    if (!proc) throw new Error('Minecraft konnte nicht gestartet werden (siehe launcher.log).');
    return true;
  } catch (err) {
    gameRunning = false;
    log('Start fehlgeschlagen:', err.stack || err);
    throw err;
  }
});

// ---------- IPC: Capes ----------

ipcMain.handle('cape:presets', () => {
  const dir = path.join(RES, 'capes');
  return Object.keys(CAPE_NAMES)
    .filter((id) => fs.existsSync(path.join(dir, `${id}.png`)))
    .map((id) => ({ id, name: CAPE_NAMES[id], image: toDataUrl(fs.readFileSync(path.join(dir, `${id}.png`))) }));
});

ipcMain.handle('cape:current', async () => {
  const p = profile();
  if (!p) return null;
  try {
    const res = await fetch(`${config.capeApi}/capes/${p.uuid}.png`, { cache: 'no-store' });
    if (!res.ok) return null;
    return toDataUrl(Buffer.from(await res.arrayBuffer()));
  } catch {
    throw new Error('Cape-Server nicht erreichbar.');
  }
});

ipcMain.handle('cape:pick', async () => {
  const r = await dialog.showOpenDialog(win, {
    title: 'Cape-Bild auswählen (PNG, 64x32)',
    filters: [{ name: 'PNG-Bild', extensions: ['png'] }],
    properties: ['openFile'],
  });
  if (r.canceled || !r.filePaths[0]) return null;
  const buf = fs.readFileSync(r.filePaths[0]);
  if (buf.length > 1024 * 1024) throw new Error('Datei ist größer als 1 MB.');
  return { name: path.basename(r.filePaths[0]), image: toDataUrl(buf) };
});

ipcMain.handle('cape:apply', async (_e, { preset, image }) => {
  let buf;
  if (preset) {
    if (!CAPE_NAMES[preset]) throw new Error('Unbekanntes Cape.');
    buf = fs.readFileSync(path.join(RES, 'capes', `${preset}.png`));
  } else if (typeof image === 'string' && image.startsWith('data:image/png;base64,')) {
    buf = Buffer.from(image.split(',')[1], 'base64');
  } else {
    throw new Error('Kein Cape ausgewählt.');
  }
  const token = await accessToken();
  let res;
  try {
    res = await fetch(`${config.capeApi}/capes`, {
      method: 'PUT',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'image/png' },
      body: buf,
    });
  } catch {
    throw new Error('Cape-Server nicht erreichbar. Prüfe die Adresse in den Einstellungen.');
  }
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || `Upload fehlgeschlagen (HTTP ${res.status})`);
  return true;
});

ipcMain.handle('cape:remove', async () => {
  const token = await accessToken();
  const res = await fetch(`${config.capeApi}/capes`, { method: 'DELETE', headers: { Authorization: `Bearer ${token}` } });
  if (!res.ok) throw new Error('Cape konnte nicht entfernt werden.');
  return true;
});
