// UI-Logik des Qeekers Launchers
const api = window.qeekers;
const $ = (id) => document.getElementById(id);

let config = null;
let user = null;
let presets = [];
let selected = null; // { preset } oder { image, name }
let currentCapeImage = null;

// ---------- Logo & Akzentfarbe ----------

const BOLT = '63,50 84,50 74,65 89,65 59,95 67,76 53,76';
let logoId = 0;
function logoSvg() {
  const id = `qgap${logoId++}`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" aria-hidden="true">
    <defs><mask id="${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="100" height="100">
      <rect width="100" height="100" fill="#fff"/>
      <polygon points="${BOLT}" fill="#000" stroke="#000" stroke-width="9" stroke-linejoin="round"/>
    </mask></defs>
    <circle class="ring" cx="46" cy="45" r="29" fill="none" stroke-width="12.5" mask="url(#${id})"/>
    <polygon class="bolt" points="${BOLT}" stroke-width="2.5" stroke-linejoin="round"/>
  </svg>`;
}

const ACCENTS = [
  { name: 'Weiß', hex: '#ffffff' },
  { name: 'Silber', hex: '#b8bcc6' },
  { name: 'Gelb', hex: '#ffd228' },
  { name: 'Orange', hex: '#ff8a3d' },
  { name: 'Rot', hex: '#ff4d5e' },
  { name: 'Pink', hex: '#ff5fc8' },
  { name: 'Lila', hex: '#9b6bff' },
  { name: 'Blau', hex: '#3aa0ff' },
  { name: 'Türkis', hex: '#2ed3c6' },
  { name: 'Grün', hex: '#3ad06b' },
];

function applyAccent(hex) {
  const root = document.documentElement.style;
  root.setProperty('--accent', hex);
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lum = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  root.setProperty('--accent-ink', lum > 0.55 ? '#111114' : '#ffffff');
}

function renderSwatches() {
  const box = $('swatches');
  box.innerHTML = '';
  const current = (config.accent || '#ffffff').toLowerCase();
  const isPreset = ACCENTS.some((a) => a.hex === current);
  for (const a of ACCENTS) {
    const b = document.createElement('button');
    b.className = `swatch${a.hex === current ? ' active' : ''}`;
    b.style.background = a.hex;
    b.title = a.name;
    b.addEventListener('click', () => setAccent(a.hex));
    box.appendChild(b);
  }
  const custom = document.createElement('label');
  custom.className = `swatch custom${isPreset ? '' : ' active'}`;
  custom.title = 'Eigene Farbe';
  if (!isPreset) custom.style.background = current;
  custom.innerHTML = '<input type="color">';
  const input = custom.querySelector('input');
  input.value = current;
  input.addEventListener('input', (e) => applyAccent(e.target.value));
  input.addEventListener('change', (e) => setAccent(e.target.value));
  box.appendChild(custom);
}

async function setAccent(hex) {
  applyAccent(hex);
  config = await api.setConfig({ accent: hex.toLowerCase() });
  renderSwatches();
}

// ---------- Allgemein ----------

function toast(msg, type = '') {
  const t = $('toast');
  t.textContent = msg;
  t.className = 'toast hidden';
  void t.offsetWidth; // Animation neu starten
  t.className = `toast ${type}`;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.add('hidden'), 4200);
}

function errMsg(err) {
  // Electron hängt "Error invoking remote method ..." davor
  return String(err && err.message ? err.message : err).replace(/^Error invoking remote method '[^']+': (Error: )?/, '');
}

function moveNavPill() {
  const active = document.querySelector('.nav.active');
  const pill = $('nav-pill');
  if (!active || !pill) return;
  pill.style.transform = `translateY(${active.offsetTop}px)`;
  pill.style.height = `${active.offsetHeight}px`;
}
addEventListener('resize', moveNavPill);

function showPage(name) {
  document.querySelectorAll('.nav').forEach((b) => b.classList.toggle('active', b.dataset.page === name));
  moveNavPill();
  document.querySelectorAll('.page').forEach((p) => p.classList.toggle('active', p.id === `page-${name}`));
  document.querySelector('main').classList.toggle('subpage', name !== 'home');
  if (name === 'capes') loadCurrentCape();
}

// Zeichnet die Vorderseite eines Capes (Bereich 1,1 – 10x16) groß auf ein Canvas
function drawCape(canvas, src) {
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (!src) return;
  const img = new Image();
  img.onload = () => {
    const s = img.width === img.height * 2 ? img.width / 64 : img.width / 46;
    // HD-Capes weich skalieren, kleine 64x32-Capes scharf lassen
    ctx.imageSmoothingEnabled = s >= 4;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(img, s, s, 10 * s, 16 * s, 0, 0, canvas.width, canvas.height);
  };
  img.src = src;
}

// ---------- Account & Anmeldung ----------

function showLogin(state) {
  // state: 'checking' | 'ready' | 'busy' | null (versteckt)
  const screen = $('login-screen');
  if (state === null) {
    if (!screen.classList.contains('hidden') && !screen.classList.contains('leaving')) {
      screen.classList.add('leaving'); // weich ausblenden
      setTimeout(() => { screen.classList.add('hidden'); screen.classList.remove('leaving'); }, 450);
    }
    return;
  }
  screen.classList.remove('hidden', 'leaving');
  const loading = state === 'checking' || state === 'busy';
  $('btn-ms-login').classList.toggle('hidden', loading);
  $('login-loading').classList.toggle('hidden', !loading);
  $('login-loading-text').textContent = state === 'busy'
    ? 'Microsoft-Fenster ist offen – bitte dort anmelden …'
    : 'Anmeldung wird geprüft …';
}

function renderAccount() {
  $('account-name').textContent = user ? user.name : 'Einloggen';
  $('avatar').src = user ? `https://mc-heads.net/avatar/${user.uuid}/64` : 'assets/icon.png';
  $('status-dot').classList.toggle('on', !!user);
  $('status-text').textContent = user ? 'Online' : 'Nicht eingeloggt';
  showLogin(user ? null : 'ready');
}

async function login() {
  showLogin('busy');
  try {
    user = await api.login();
    renderAccount();
    toast(`Willkommen, ${user.name}!`, 'ok');
    if (document.querySelector('#page-capes.active')) loadCurrentCape();
  } catch (err) {
    showLogin('ready');
    toast(errMsg(err), 'error');
  }
}

$('btn-ms-login').addEventListener('click', login);
$('account-btn').addEventListener('click', (e) => {
  e.stopPropagation();
  $('account-menu').classList.toggle('hidden');
});
document.addEventListener('click', () => $('account-menu').classList.add('hidden'));
$('btn-logout').addEventListener('click', async () => {
  await api.logout();
  user = null;
  currentCapeImage = null;
  showPage('home');
  renderAccount();
  toast('Ausgeloggt');
});

// ---------- Server ----------

function renderServers() {
  const sel = $('server-select');
  sel.innerHTML = '';
  const menu = new Option('Hauptmenü', '');
  sel.add(menu);
  for (const s of config.servers) sel.add(new Option(`${s.name} – ${s.address}`, s.address));
  sel.value = config.servers.some((s) => s.address === config.lastServer) ? config.lastServer : '';

  const list = $('server-list');
  list.innerHTML = '';
  if (!config.servers.length) list.innerHTML = '<p class="muted">Noch keine Server gespeichert.</p>';
  config.servers.forEach((s, i) => {
    const row = document.createElement('div');
    row.className = 'server';
    row.style.animationDelay = `${i * 50}ms`;
    row.innerHTML = `
      <div class="server-icon"></div>
      <div class="server-info"><div class="server-name"></div><div class="server-addr"></div></div>
      <button class="btn primary">Beitreten</button>
      <button class="btn ghost danger" title="Entfernen">&#x2715;</button>`;
    row.querySelector('.server-icon').textContent = s.name.charAt(0).toUpperCase();
    row.querySelector('.server-name').textContent = s.name;
    row.querySelector('.server-addr').textContent = s.address;
    const [join, del] = row.querySelectorAll('button');
    join.addEventListener('click', () => { showPage('home'); startGame(s.address); });
    del.addEventListener('click', async () => {
      config.servers.splice(i, 1);
      config = await api.setConfig({ servers: config.servers });
      renderServers();
    });
    list.appendChild(row);
  });
}

$('add-server').addEventListener('submit', async (e) => {
  e.preventDefault();
  const name = $('srv-name').value.trim();
  const address = $('srv-address').value.trim().replace(/\s/g, '');
  if (!name || !address) return;
  config.servers.push({ name, address });
  config = await api.setConfig({ servers: config.servers });
  $('srv-name').value = '';
  $('srv-address').value = '';
  renderServers();
  toast(`${name} hinzugefügt`, 'ok');
});

$('server-select').addEventListener('change', (e) => api.setConfig({ lastServer: e.target.value }));

// ---------- Spielstart ----------

function setProgress(text, pct) {
  $('progress').classList.remove('hidden');
  if (text) $('progress-text').textContent = text;
  if (pct !== undefined) $('progress-fill').style.width = `${pct}%`;
}

const STEP_NAMES = {
  assets: 'Assets', natives: 'Natives', classes: 'Bibliotheken', 'classes-custom': 'Fabric',
  'classes-maven-custom': 'Fabric', 'version-jar': 'Minecraft',
};

api.onStatus((t) => setProgress(t));
api.onProgress((p) => {
  const pct = p.total ? Math.round((p.task / p.total) * 100) : 0;
  setProgress(`Lade ${STEP_NAMES[p.type] || p.type} … ${p.task}/${p.total}`, pct);
});
api.onStarted(() => {
  $('btn-play').classList.remove('launching');
  setProgress('Minecraft läuft – viel Spaß!', 100);
  $('btn-play').disabled = true;
});
api.onClosed((code) => {
  $('btn-play').disabled = false;
  $('progress').classList.add('hidden');
  if (code && code !== 0) toast(`Minecraft wurde mit Code ${code} beendet. Details im launcher.log.`, 'error');
});

async function startGame(server) {
  if (!user) return showLogin('ready');
  $('btn-play').disabled = true;
  $('btn-play').classList.add('launching');
  setProgress(server ? `Starte und verbinde mit ${server} …` : 'Starte …', 0);
  try {
    await api.launch(server || null);
  } catch (err) {
    $('btn-play').disabled = false;
    $('btn-play').classList.remove('launching');
    $('progress').classList.add('hidden');
    toast(errMsg(err), 'error');
  }
}

$('btn-play').addEventListener('click', () => startGame($('server-select').value));

// ---------- Capes ----------

function renderCapeGrid() {
  const grid = $('cape-grid');
  grid.innerHTML = '';
  const items = presets.map((p) => ({ key: p.id, name: p.name, image: p.image, sel: { preset: p.id } }));
  if (selected && selected.image) items.unshift({ key: 'custom', name: selected.name || 'Eigenes', image: selected.image, sel: selected });

  items.forEach((item, i) => {
    const card = document.createElement('button');
    card.className = 'cape-card';
    card.style.animationDelay = `${i * 35}ms`;
    const isSel = selected && ((selected.preset && selected.preset === item.key) || (item.key === 'custom' && selected.image));
    if (isSel) card.classList.add('selected');
    const isCurrent = currentCapeImage && currentCapeImage === item.image;
    card.innerHTML = '<canvas width="120" height="192"></canvas><div class="name"></div><div class="badge"></div>';
    card.querySelector('.name').textContent = item.name;
    card.querySelector('.badge').textContent = isCurrent ? 'Aktiv' : '';
    drawCape(card.querySelector('canvas'), item.image);
    card.addEventListener('click', () => {
      selected = item.sel;
      drawCape($('cape-canvas'), item.image);
      $('cape-label').textContent = item.name;
      $('btn-apply').disabled = false;
      renderCapeGrid();
    });
    grid.appendChild(card);
  });
}

async function loadCurrentCape() {
  if (!user) {
    $('cape-label').textContent = 'Einloggen, um Capes zu setzen';
    return;
  }
  try {
    currentCapeImage = await api.currentCape();
  } catch (err) {
    currentCapeImage = null;
    toast(errMsg(err), 'error');
  }
  if (!selected) {
    drawCape($('cape-canvas'), currentCapeImage);
    const match = presets.find((p) => p.image === currentCapeImage);
    $('cape-label').textContent = currentCapeImage ? `Aktiv: ${match ? match.name : 'Eigenes Cape'}` : 'Kein Cape';
  }
  renderCapeGrid();
}

$('btn-upload').addEventListener('click', async () => {
  try {
    const file = await api.pickCape();
    if (!file) return;
    selected = { image: file.image, name: file.name.replace(/\.png$/i, '') };
    drawCape($('cape-canvas'), file.image);
    $('cape-label').textContent = selected.name;
    $('btn-apply').disabled = false;
    renderCapeGrid();
  } catch (err) {
    toast(errMsg(err), 'error');
  }
});

$('btn-apply').addEventListener('click', async () => {
  if (!selected) return;
  if (!user) return login();
  $('btn-apply').disabled = true;
  try {
    await api.applyCape(selected);
    toast('Cape gesetzt! Im Spiel taucht es nach spätestens 5 Minuten auf (oder neu joinen).', 'ok');
    selected = null;
    await loadCurrentCape();
  } catch (err) {
    toast(errMsg(err), 'error');
    $('btn-apply').disabled = false;
  }
});

$('btn-remove').addEventListener('click', async () => {
  if (!user) return login();
  try {
    await api.removeCape();
    selected = null;
    $('btn-apply').disabled = true;
    toast('Cape entfernt', 'ok');
    await loadCurrentCape();
  } catch (err) {
    toast(errMsg(err), 'error');
  }
});

// ---------- Einstellungen ----------

function renderSettings() {
  $('set-memory').value = config.memory;
  $('mem-value').textContent = `${config.memory} GB`;
  $('set-java').value = config.javaPath;
  $('set-capeapi').value = config.capeApi;
  $('set-close').checked = config.closeOnLaunch;
  $('v-title').textContent = `Minecraft ${config.mcVersion}`;
}

$('set-memory').addEventListener('input', (e) => { $('mem-value').textContent = `${e.target.value} GB`; });
$('btn-save').addEventListener('click', async () => {
  const capeApi = $('set-capeapi').value.trim().replace(/\/+$/, '');
  if (capeApi && !/^https?:\/\//.test(capeApi)) return toast('Cape-Server muss mit http:// oder https:// anfangen.', 'error');
  config = await api.setConfig({
    memory: Number($('set-memory').value),
    javaPath: $('set-java').value.trim(),
    capeApi: capeApi || 'http://localhost:8080',
    closeOnLaunch: $('set-close').checked,
  });
  renderSettings();
  toast('Gespeichert', 'ok');
});
$('btn-gamedir').addEventListener('click', () => api.openGameDir());

// ---------- Fenster & Navigation ----------

$('btn-min').addEventListener('click', () => api.window.minimize());
$('btn-max').addEventListener('click', () => api.window.maximize());
$('btn-close').addEventListener('click', () => api.window.close());
document.querySelectorAll('.nav').forEach((b) => b.addEventListener('click', () => showPage(b.dataset.page)));

// ---------- Start ----------

(async function init() {
  document.querySelectorAll('.qlogo').forEach((el) => { el.innerHTML = logoSvg(); });
  moveNavPill();
  config = await api.getConfig();
  applyAccent(config.accent || '#ffffff');
  renderSwatches();
  renderSettings();
  renderServers();
  presets = await api.capePresets();
  const news = presets.find((p) => p.id === 'qeeker') || presets[0];
  if (news) drawCape($('news-cape'), news.image);
  renderCapeGrid();
  showLogin('checking');
  $('status-text').textContent = 'Verbinde …';
  user = await api.restoreLogin().catch(() => null);
  renderAccount();
})();
