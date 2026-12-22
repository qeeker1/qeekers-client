// UI-Logik des Qeekers Launchers
const api = window.qeekers;
const call = (ch, arg) => api.call(ch, arg);
const $ = (id) => document.getElementById(id);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

const S = {
  config: null, user: null, page: 'play',
  account: { skin: null, slim: false, capes: [] },
  skins: [], skinSel: null,
  presets: [], mine: [], current: null, capeSel: null, capeTab: 'all', capeCat: 'Alle', elytra: false,
  defs: [], equipped: [], draft: [], cosFilter: 'Alle', shots: {},
  versions: null, ping: {}, modsProfile: null,
  shop: null, me: null, shopTab: 'all', shopCat: 'Alle', heroIdx: 0, setShots: {}, emotes: [], emoteShots: {}, wheelSel: null,
};

// ---------- Logo & Akzentfarbe ----------
const BOLT = '63,50 84,50 74,65 89,65 59,95 67,76 53,76';
let logoId = 0;
function logoSvg() {
  const id = `qgap${logoId++}`;
  return `<svg viewBox="0 0 100 100" aria-hidden="true"><defs><mask id="${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="100" height="100">
    <rect width="100" height="100" fill="#fff"/><polygon points="${BOLT}" fill="#000" stroke="#000" stroke-width="9" stroke-linejoin="round"/></mask></defs>
    <circle class="ring" cx="46" cy="45" r="29" stroke-width="12.5" mask="url(#${id})"/>
    <polygon class="bolt" points="${BOLT}" stroke-width="2.5" stroke-linejoin="round"/></svg>`;
}

const ACCENTS = [
  ['Weiß', '#ffffff'], ['Silber', '#b8bcc6'], ['Gelb', '#ffd228'], ['Orange', '#ff8a3d'], ['Rot', '#ff4d5e'],
  ['Pink', '#ff5fc8'], ['Lila', '#9b6bff'], ['Blau', '#3aa0ff'], ['Türkis', '#2ed3c6'], ['Grün', '#3ad06b'],
];

function applyAccent(hex) {
  const root = document.documentElement.style;
  root.setProperty('--accent', hex);
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const lum = (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
  root.setProperty('--accent-ink', lum > 0.55 ? '#111114' : '#ffffff');
  // damit sich der ganze Client einfärbt: Akzent als RGB für Hintergründe, Ränder und Glow
  root.setProperty('--accent-rgb', `${r}, ${g}, ${b}`);
}

function renderSwatches() {
  const box = $('swatches');
  const cur = (S.config.accent || '#ffffff').toLowerCase();
  const preset = ACCENTS.some(([, h]) => h === cur);
  box.innerHTML = ACCENTS.map(([n, h]) => `<button class="swatch${h === cur ? ' active' : ''}" style="background:${h}" title="${n}" data-hex="${h}"></button>`).join('')
    + `<label class="swatch custom${preset ? '' : ' active'}" title="Eigene Farbe" ${preset ? '' : `style="background:${cur}"`}><input type="color" value="${cur}"></label>`;
  $$('.swatch[data-hex]', box).forEach((b) => b.addEventListener('click', () => setAccent(b.dataset.hex)));
  const input = box.querySelector('input');
  input.addEventListener('input', (e) => applyAccent(e.target.value));
  input.addEventListener('change', (e) => setAccent(e.target.value));
}

async function setAccent(hex) {
  applyAccent(hex);
  S.config = await call('config:set', { accent: hex.toLowerCase() });
  renderSwatches();
}

// ---------- Allgemein ----------
// ---------- Sounds (werden live erzeugt, keine Dateien nötig) ----------
let audioCtx = null;
function sfx(kind) {
  if (!S.config || S.config.sounds === false) return;
  try {
    audioCtx = audioCtx || new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === 'suspended') audioCtx.resume();
    const ac = audioCtx, now = ac.currentTime, vol = (S.config.soundVolume ?? 60) / 100 * 0.35;
    const out = ac.createGain(); out.gain.value = vol; out.connect(ac.destination);
    // Ton: Frequenz-Verlauf, Form, Start, Länge, Lautstärke
    const tone = (f0, f1, type, t0, len, g = 1) => {
      const o = ac.createOscillator(), e = ac.createGain();
      o.type = type; o.frequency.setValueAtTime(f0, now + t0); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), now + t0 + len);
      e.gain.setValueAtTime(0.0001, now + t0); e.gain.exponentialRampToValueAtTime(g, now + t0 + 0.012); e.gain.exponentialRampToValueAtTime(0.0001, now + t0 + len);
      o.connect(e); e.connect(out); o.start(now + t0); o.stop(now + t0 + len + 0.02);
    };
    const noise = (t0, len, freq, g = 0.6) => {
      const b = ac.createBuffer(1, Math.ceil(ac.sampleRate * len), ac.sampleRate), d = b.getChannelData(0);
      for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length);
      const src = ac.createBufferSource(), f = ac.createBiquadFilter(), e = ac.createGain();
      src.buffer = b; f.type = 'bandpass'; f.frequency.setValueAtTime(freq, now + t0); f.frequency.exponentialRampToValueAtTime(freq * 0.35, now + t0 + len); f.Q.value = 1.2;
      e.gain.value = g; src.connect(f); f.connect(e); e.connect(out); src.start(now + t0);
    };
    switch (kind) {
      case 'click': tone(900, 600, 'triangle', 0, 0.06, 0.5); break;
      case 'tick': tone(1400, 1200, 'sine', 0, 0.04, 0.35); break;
      case 'on': tone(520, 880, 'triangle', 0, 0.12, 0.7); tone(1040, 1320, 'sine', 0.05, 0.12, 0.35); break;
      case 'off': noise(0, 0.18, 2400, 0.5); tone(700, 380, 'sine', 0, 0.14, 0.4); break;
      case 'equip': [660, 880, 1320].forEach((f, i) => tone(f, f * 1.01, 'triangle', i * 0.07, 0.22, 0.55)); break;
      case 'buy': tone(1320, 1320, 'square', 0, 0.08, 0.18); tone(1760, 1760, 'square', 0.08, 0.3, 0.2); noise(0.02, 0.3, 6000, 0.25); break;
      case 'coins': [988, 1319, 1568, 1976, 2637].forEach((f, i) => tone(f, f, 'triangle', i * 0.06, 0.25, 0.45)); noise(0, 0.45, 5000, 0.2); break;
      case 'chest': noise(0, 0.35, 600, 0.6); tone(180, 90, 'sine', 0, 0.25, 0.6); break;
      case 'emote': tone(440, 660, 'sine', 0, 0.1, 0.4); tone(660, 990, 'sine', 0.08, 0.14, 0.35); break;
      case 'error': tone(220, 160, 'sawtooth', 0, 0.16, 0.25); tone(180, 120, 'sawtooth', 0.12, 0.2, 0.22); break;
      case 'page': noise(0, 0.12, 3200, 0.18); break;
      // Emote-Sounds (wie in der Mod)
      case 'e-clap': noise(0, 0.12, 2600, 1.4); noise(0.008, 0.08, 1800, 0.8); break;
      case 'e-slap': noise(0, 0.16, 1200, 1.2); tone(180, 90, 'sine', 0, 0.12, 0.5); break;
      case 'e-whoosh': noise(0, 0.38, 2600, 0.9); break;
      case 'e-pop': tone(520, 1180, 'triangle', 0, 0.12, 0.7); break;
      case 'e-fanfare': [523, 659, 784, 1047].forEach((f, i) => tone(f, f, 'triangle', i * 0.09, 0.45, 0.45)); break;
      case 'e-beat': tone(140, 45, 'sine', 0, 0.25, 0.9); noise(0, 0.05, 7000, 0.15); break;
      case 'e-beep': tone(880, 880, 'square', 0, 0.09, 0.2); break;
    }
  } catch { /* kein Audio verfügbar */ }
}
function toast(msg, type = '') {
  if (type === 'error') sfx('error');
  const t = $('toast');
  t.textContent = msg;
  t.className = 'toast hidden';
  void t.offsetWidth;
  t.className = `toast ${type}`;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => t.classList.add('hidden'), 4200);
}
const errMsg = (err) => String(err && err.message ? err.message : err).replace(/^Error invoking remote method '[^']+': (Error: )?/, '');
async function attempt(fn, okMsg) {
  try { const r = await fn(); if (okMsg) toast(okMsg, 'ok'); return r; } catch (err) { toast(errMsg(err), 'error'); return undefined; }
}

// Kleiner Dialog: html = Formularinhalt, gibt die Formularwerte zurück (oder null)
function dialog(title, html, okLabel = 'Speichern', onOpen) {
  return new Promise((resolve) => {
    const card = $('modal-card');
    card.innerHTML = `<h3>${esc(title)}</h3><form id="dlg">${html}<div class="row end"><button type="button" class="btn ghost" id="dlg-cancel">Abbrechen</button><button class="btn primary" type="submit">${esc(okLabel)}</button></div></form>`;
    $('modal').classList.remove('hidden');
    const form = $('dlg');
    form.style.display = 'flex'; form.style.flexDirection = 'column'; form.style.gap = '14px';
    const close = (v) => { $('modal').classList.add('hidden'); resolve(v); };
    $('dlg-cancel').onclick = () => close(null);
    form.onsubmit = (e) => { e.preventDefault(); close(Object.fromEntries(new FormData(form))); };
    if (onOpen) onOpen(form);
    const first = form.querySelector('input, select');
    if (first) first.focus();
  });
}
const confirmBox = (title, text, label = 'Löschen') => dialog(title, `<p class="muted">${esc(text)}</p>`, label).then((v) => v !== null);

// Cape-Vorderseite zeichnen (Bereich 1,1 – 10x16); animierte Capes laufen in der Karte mit
function drawCape(canvas, src) {
  const ctx = canvas.getContext('2d');
  clearInterval(canvas._anim);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (!src) return;
  const img = new Image();
  img.onload = () => {
    const fh = img.width / 2;
    const animated = img.height > fh && img.height % fh === 0;
    const s = animated || img.width === img.height * 2 ? img.width / 64 : img.width / 46;
    const frames = animated ? img.height / fh : 1;
    let i = 0;
    const draw = () => {
      if (!canvas.isConnected && animated && i > 0) return clearInterval(canvas._anim);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.imageSmoothingEnabled = s >= 4;
      ctx.imageSmoothingQuality = 'high';
      ctx.drawImage(img, s, i * fh + s, 10 * s, 16 * s, 0, 0, canvas.width, canvas.height);
      i = (i + 1) % frames;
    };
    draw();
    if (animated) canvas._anim = setInterval(draw, 100);
  };
  img.src = src;
}

// Kopf aus dem Skin zeichnen (Gesicht + Hut-Ebene)
function drawHead(canvas, src) {
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  if (!src) return;
  const img = new Image();
  img.onload = () => {
    ctx.imageSmoothingEnabled = false;
    const w = canvas.width;
    ctx.drawImage(img, 8, 8, 8, 8, w * 0.06, w * 0.06, w * 0.88, w * 0.88);
    ctx.drawImage(img, 40, 8, 8, 8, 0, 0, w, w);
  };
  img.src = src;
}

const activeSkin = () => S.account.skin || (S.skins[0] && S.skins[0].image) || null;
const activeMojangCape = () => S.account.capes.find((c) => c.active) || null;
const wornCape = () => S.current || (activeMojangCape() && activeMojangCape().image) || null;
const defOf = (id) => S.defs.find((d) => d.id === id);

// ---------- Navigation ----------
function movePill() {
  const pill = $('rail-pill');
  const btn = document.querySelector('#nav .rail-btn.active');
  pill.style.opacity = btn ? 1 : 0;
  if (btn) pill.style.transform = `translateY(${btn.offsetTop}px)`;
}
addEventListener('resize', movePill);

const PAGE_ORDER = ['play', 'shop', 'profiles', 'mods', 'skins', 'capes', 'cosmetics', 'admin', 'servers', 'settings'];
function showPage(name) {
  const back = PAGE_ORDER.indexOf(name) < PAGE_ORDER.indexOf(S.page);
  if (name !== 'shop') stopShopTimers();
  if (S.page && S.page !== name) sfx('page');
  S.page = name;
  $$('.rail-btn').forEach((b) => b.classList.toggle('active', b.dataset.page === name));
  $$('.page').forEach((p) => { p.classList.toggle('active', p.id === `page-${name}`); p.classList.toggle('from-left', back); });
  $('page-heading').textContent = $(`page-${name}`).dataset.title || '';
  $('main').classList.toggle('subpage', name !== 'play');
  movePill();
  const handlers = {
    play: openPlay, shop: openShop, profiles: renderProfiles, mods: openMods, skins: openSkins, capes: openCapes,
    cosmetics: openCosmetics, admin: openAdmin, servers: renderServers, settings: renderSettings,
  };
  if (handlers[name]) handlers[name]();
}
$$('.rail-btn').forEach((b) => b.addEventListener('click', () => showPage(b.dataset.page)));
$$('[data-send]').forEach((b) => b.addEventListener('click', () => api.send(b.dataset.send)));

// ---------- Startseite: eigener Skin in 3D ----------
function openPlay() {
  if (!S.user || !window.skinview3d) return;
  mountViewer('play');
  viewerFor('play');
  QViewer.setAnimation('idle');
  QViewer.setAutoRotate(false); // dreht nicht von selbst – nur wenn man zieht
  QViewer.setZoom(0.78);
  QViewer.turn(-0.4);
  QViewer.setControls({ zoom: false });
  const n = $('hero-name'); if (n) n.textContent = S.user.name;
}
// Klick auf den Skin: Emote aus dem Emote-Rad abspielen (Ziehen dreht nur)
(() => {
  const el = document.querySelector('.hero-skin');
  if (!el) return;
  let down = null;
  el.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY }; });
  el.addEventListener('pointerup', (e) => {
    if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 5) { down = null; return; }
    down = null;
    const wheel = (S.config.emoteWheel || []).filter((id) => id && emoteOf(id));
    const pick = wheel.length ? wheel[Math.floor(Math.random() * wheel.length)] : 'wave';
    const e2 = emoteOf(pick);
    if (e2) { sfx('emote'); QViewer.playEmote(e2); } // nach dem Emote bleibt der Skin stehen
  });
})();

// ---------- 3D-Vorschau ----------
function mountViewer(page) {
  QViewer.mount(document.querySelector(`#page-${page} .viewer-slot`));
  QViewer.setControls({ zoom: page !== 'play' });
}
function viewerFor(page) {
  const skin = page === 'skins' && S.skinSel ? S.skinSel.image : activeSkin();
  const slim = page === 'skins' && S.skinSel ? !!S.skinSel.slim : S.account.slim;
  let cape = wornCape();
  let cosmetics = S.equipped;
  if (page === 'capes') {
    cape = S.capeSel ? S.capeSel.image : wornCape();
    cosmetics = S.equipped.filter((id) => !BACK_SLOTS.includes((defOf(id) || {}).slot));
  }
  let adjust = S.adjust || {};
  if (page === 'cosmetics') {
    cosmetics = S.draft; adjust = S.adjDraft || {};
    if (S.draft.some((id) => ['wings', 'back'].includes((defOf(id) || {}).slot))) cape = null; // Flügel statt Cape zeigen
  }
  QViewer.update({ skin, slim, cape, elytra: page === 'capes' && S.elytra, defs: S.defs, cosmetics, adjust: { ...adjust }, thinCape: S.config.thinCape !== false });
}
$$('[data-anim]').forEach((seg) => seg.addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  $$('button', seg).forEach((x) => x.classList.toggle('on', x === b));
  QViewer.setAnimation(b.dataset.v);
}));
$$('[data-rotate]').forEach((b) => b.addEventListener('click', () => {
  b.classList.toggle('primary');
  QViewer.setAutoRotate(b.classList.contains('primary'));
}));

// ---------- Anmeldung ----------
function showLogin(state) {
  const screen = $('login-screen');
  if (state === null) {
    if (!screen.classList.contains('hidden') && !screen.classList.contains('leaving')) {
      screen.classList.add('leaving');
      setTimeout(() => { screen.classList.add('hidden'); screen.classList.remove('leaving'); }, 450);
    }
    return;
  }
  screen.classList.remove('hidden', 'leaving');
  const loading = state !== 'ready';
  $('btn-ms-login').classList.toggle('hidden', loading);
  $('login-loading').classList.toggle('hidden', !loading);
  $('login-loading-text').textContent = state === 'busy' ? 'Microsoft-Fenster ist offen – bitte dort anmelden …' : 'Anmeldung wird geprüft …';
}

async function afterLogin() {
  $('account-name').textContent = S.user.name;
  showLogin(null);
  const [info, skins, presets, mine, defs, equipped, current] = await Promise.all([
    call('account:info').catch(() => null), call('skins:list'), call('capes:presets'), call('capes:mine'),
    call('cosmetics:defs'), call('cosmetics:get').catch(() => []), call('cape:current').catch(() => null),
  ]);
  if (info) S.account = { skin: info.skin, slim: info.slim, capes: info.capes || [] };
  S.skins = skins; S.presets = presets; S.mine = mine; S.defs = defs; S.equipped = equipped || []; S.draft = [...S.equipped]; S.current = current;
  S.adjust = await call('cosmetics:adjust').catch(() => ({})) || {}; S.adjDraft = { ...S.adjust };
  drawHead($('avatar'), activeSkin());
  const news = presets.find((p) => p.id === 'qeeker') || presets[0];
  if (news) drawCape($('news-cape'), news.image);
  S.emotes = await call('emotes:defs').catch(() => []);
  const cards = await call('cards:get').catch(() => null);
  if (cards) { Object.assign(S.shots, cards.cosmetic); Object.assign(S.emoteShots, cards.emote); Object.assign(S.setShots, cards.set); }
  S.shop = await call('shop:catalog').catch(() => null);
  await refreshMe();
  S.admin = await call('admin:me').catch(() => false);
  $('nav-admin').classList.toggle('hidden', !S.admin);
  movePill();
  makeSnapshots();
  makeEmoteShots();
  if (['play', 'skins', 'capes', 'cosmetics', 'shop'].includes(S.page)) showPage(S.page);
}

async function login() {
  showLogin('busy');
  try {
    S.user = await call('auth:login');
    toast(`Willkommen, ${S.user.name}!`, 'ok');
    await afterLogin();
  } catch (err) {
    showLogin('ready');
    toast(errMsg(err), 'error');
  }
}
$('btn-ms-login').addEventListener('click', login);
$('account-btn').addEventListener('click', (e) => { e.stopPropagation(); $('account-menu').classList.toggle('hidden'); });
document.addEventListener('click', () => $('account-menu').classList.add('hidden'));
$('btn-logout').addEventListener('click', async () => {
  await call('auth:logout');
  S.user = null; S.current = null; S.account = { skin: null, slim: false, capes: [] };
  showPage('play');
  showLogin('ready');
  toast('Ausgeloggt');
});

// ---------- Play ----------
const profileById = (id) => S.config.profiles.find((p) => p.id === id) || S.config.profiles[0];
const qkVersions = () => (S.config.qeekersVersions && S.config.qeekersVersions.length ? S.config.qeekersVersions : [S.config.qeekersVersion]);
const hasQk = (v) => qkVersions().includes(v);
const profileSub = (p) => `${p.loader === 'fabric' ? 'Fabric' : 'Vanilla'} ${p.version}${p.loader === 'fabric' && hasQk(p.version) ? ' · Qeekers' : ''}`;


// ---------- Jede Minecraft-Version direkt auswählen (legt das Profil automatisch an) ----------
async function loadVersions() {
  if (!S.versions) S.versions = await call('versions:list').catch(() => null);
  return S.versions;
}
function versionGroup() {
  if (!S.versions) return '<optgroup label="Andere Version spielen"><option value="ver:load" disabled>Versionen werden geladen …</option></optgroup>';
  const have = new Set(S.config.profiles.filter((p) => !p.builtin).map((p) => p.version));
  const rel = S.versions.filter((v) => v.type === 'release' && (!v.date || v.date >= '2014-09-02') && !have.has(v.id));
  return `<optgroup label="Andere Version spielen (1.8 bis neueste)">${rel.map((v) => `<option value="ver:${esc(v.id)}">Minecraft ${esc(v.id)}${v.fabric ? '' : ' (Vanilla)'}</option>`).join('')}</optgroup>`;
}
async function profileForVersion(id) {
  await loadVersions();
  const v = (S.versions || []).find((x) => x.id === id);
  let p = S.config.profiles.find((x) => x.version === id && !x.builtin);
  if (!p) {
    p = { id: `v${id.replace(/\W/g, '_')}`, name: `Minecraft ${id}`, version: id, loader: v && v.fabric ? 'fabric' : 'vanilla' };
    S.config = await call('config:set', { profiles: [...S.config.profiles, p] });
    toast(`Minecraft ${id} hinzugefügt${p.loader === 'fabric' ? ' (mit Fabric für Mods)' : ''}`, 'ok');
  }
  return p;
}
function fillProfileSelect(sel, value) {
  sel.innerHTML = `<optgroup label="Deine Profile">${S.config.profiles.map((p) => `<option value="${esc(p.id)}">${esc(p.name)} – ${esc(profileSub(p))}</option>`).join('')}</optgroup>` + versionGroup();
  sel.value = value;
  if (!S.versions) loadVersions().then(() => { if (S.versions) { const cur = sel.value; fillProfileSelect(sel, cur); } });
}

function renderPlay() {
  const ps = $('play-profile');
  fillProfileSelect(ps, profileById(S.config.selectedProfile).id);
  const p = profileById(ps.value);
  $('play-profile-name').textContent = p.name;
  $('play-profile-sub').textContent = profileSub(p);

  const ss = $('play-server');
  ss.innerHTML = '<option value="">Hauptmenü</option>' + S.config.servers.map((s) => `<option value="${esc(s.address)}">${esc(s.name)}</option>`).join('');
  ss.value = S.config.servers.some((s) => s.address === S.config.lastServer) ? S.config.lastServer : '';
  const srv = S.config.servers.find((s) => s.address === ss.value);
  const ping = srv && S.ping[srv.address];
  $('play-server-name').textContent = srv ? srv.name : 'Hauptmenü';
  $('play-server-sub').textContent = !srv ? 'Kein Server – direkt ins Menü' : ping && ping.online ? `${ping.players.online}/${ping.players.max} online · ${ping.ping} ms` : srv.address;
  const icon = $('play-server-icon');
  icon.src = ping && ping.favicon ? ping.favicon : 'assets/icon.png';

  const first = S.config.servers[0];
  const fp = first && S.ping[first.address];
  $('news-server').innerHTML = first ? `<div class="srv-mini"><img src="${fp && fp.favicon ? fp.favicon : 'assets/icon.png'}" alt=""><div>
      <h3>${esc(first.name)}</h3><p class="muted small">${fp ? (fp.online ? `<span class="dot on" style="display:inline-block"></span> ${fp.players.online}/${fp.players.max} Spieler online` : fp.online === false ? 'Offline' : esc(fp.note || '')) : 'Status wird geladen …'}</p>
      <p class="small">${esc(fp && fp.motd ? fp.motd : first.address)}</p></div></div>` : '<p class="muted">Noch keine Server gespeichert.</p>';
}

// ---------- Auswahl-Fenster (ersetzt die Windows-Liste bei Version, Profil und Server) ----------
const picker = { el: null, sel: null, fam: '', q: '' };
function closePicker() { if (picker.el) { picker.el.remove(); picker.el = null; picker.sel.focus(); } }
const family = (id) => { const m = id.match(/^(\d+)\.(\d+)/); return !m ? id : Number(m[1]) >= 26 ? m[1] : `${m[1]}.${m[2]}`; };
function openPicker(sel) {
  closePicker();
  const versions = sel.id !== 'play-server';
  Object.assign(picker, { sel, fam: '', q: '' });
  const el = picker.el = document.createElement('div');
  el.className = `picker${versions ? '' : ' small'}`;
  el.innerHTML = versions ? '<div class="picker-top"><input id="picker-q" placeholder="Version suchen, z. B. 1.21.11" autocomplete="off" spellcheck="false"></div><div class="picker-body"></div>' : '<div class="picker-body"></div>';
  document.body.append(el);
  const r = (sel.closest('.pick') || sel).getBoundingClientRect(), w = versions ? Math.max(460, r.width) : Math.max(280, r.width);
  const up = r.top > window.innerHeight - r.bottom, room = (up ? r.top : window.innerHeight - r.bottom) - 52;
  Object.assign(el.style, { width: `${w}px`, left: `${Math.min(r.left, window.innerWidth - w - 12)}px`, maxHeight: `${Math.min(versions ? 520 : 360, room)}px`, [up ? 'bottom' : 'top']: `${(up ? window.innerHeight - r.top : r.bottom) + 8}px` });
  const pickValue = (v) => { closePicker(); if (v !== sel.value) { sel.value = v; sel.dispatchEvent(new Event('change')); sfx('click'); } };
  el.addEventListener('click', (e) => {
    const f = e.target.closest('[data-fam]'); if (f) { picker.fam = f.dataset.fam; draw(); return; }
    const b = e.target.closest('[data-v]'); if (b) pickValue(b.dataset.v);
  });
  el.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') { e.stopPropagation(); closePicker(); return; }
    const items = $$('[data-v]', el);
    if (e.key === 'Enter' && e.target.tagName === 'INPUT' && items.length) { e.preventDefault(); pickValue(items[0].dataset.v); }
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); const i = items.indexOf(document.activeElement); (items[(i + (e.key === 'ArrowDown' ? 1 : -1) + items.length) % items.length] || items[0])?.focus(); }
  });
  const row = (v, name, sub, icon, qk) => `<button class="picker-row${v === sel.value ? ' on' : ''}" data-v="${esc(v)}">${icon}<span><b>${esc(name)}</b><small>${esc(sub)}</small></span>${qk ? '<i class="qk-badge">Qeekers</i>' : ''}</button>`;
  function draw() {
    const body = el.querySelector('.picker-body');
    if (!versions) {
      body.innerHTML = row('', 'Hauptmenü', 'Kein Server', '<img class="pick-icon" src="assets/icon.png" alt="">') + S.config.servers.map((s) => { const p = S.ping[s.address]; return row(s.address, s.name, p && p.online ? `${p.players.online}/${p.players.max} online` : s.address, `<img class="pick-icon" src="${p && p.favicon ? p.favicon : 'assets/icon.png'}" alt="">`); }).join('');
      return;
    }
    const q = picker.q.toLowerCase();
    const prof = S.config.profiles.filter((p) => !q || `${p.name} ${p.version}`.toLowerCase().includes(q));
    const have = new Set(S.config.profiles.filter((p) => !p.builtin).map((p) => p.version));
    const all = (S.versions || []).filter((v) => v.type === 'release' && (!v.date || v.date >= '2014-09-02'));
    const fams = [...new Set(all.map((v) => family(v.id)))];
    const list = all.filter((v) => (q ? v.id.includes(q) : !picker.fam || family(v.id) === picker.fam));
    body.innerHTML = (prof.length ? `<h4>Deine Profile</h4>${prof.map((p) => row(p.id, p.name, `${p.loader === 'fabric' ? 'Fabric' : 'Vanilla'} ${p.version}`, '<span class="pick-icon grass"></span>', p.loader === 'fabric' && hasQk(p.version))).join('')}` : '')
      + '<h4>Alle Versionen</h4>'
      + (!S.versions ? '<div class="empty">Versionen werden geladen …</div>'
        : `${q ? '' : `<div class="picker-fams">${['', ...fams].map((f) => `<button data-fam="${esc(f)}" class="${f === picker.fam ? 'on' : ''}">${f ? (/^\d+$/.test(f) ? `${f}.x` : esc(f)) : 'Alle'}</button>`).join('')}</div>`}
          <div class="picker-grid">${list.map((v) => { const own = S.config.profiles.find((p) => !p.builtin && p.version === v.id); return `<button data-v="${esc(own ? own.id : `ver:${v.id}`)}" class="${own && own.id === sel.value ? 'on' : ''}${have.has(v.id) ? ' have' : ''}"><b>${esc(v.id)}</b><small>${v === all[0] ? 'Neueste' : hasQk(v.id) ? 'Qeekers' : v.fabric ? 'Fabric' : 'Vanilla'}</small></button>`; }).join('') || '<div class="empty">Keine Version gefunden.</div>'}</div>`);
  }
  draw();
  if (versions) {
    const inp = el.querySelector('input');
    inp.addEventListener('input', () => { picker.q = inp.value.trim(); draw(); });
    inp.focus();
    if (!S.versions) loadVersions().then(() => { if (picker.el === el) draw(); });
  } else el.querySelector('button').focus();
}
for (const id of ['play-profile', 'mods-profile', 'play-server']) {
  const sel = $(id);
  sel.addEventListener('mousedown', (e) => { e.preventDefault(); if (picker.el && picker.sel === sel) closePicker(); else openPicker(sel); });
  sel.addEventListener('keydown', (e) => { if (['Enter', ' ', 'ArrowDown', 'ArrowUp'].includes(e.key)) { e.preventDefault(); openPicker(sel); } });
}
document.addEventListener('mousedown', (e) => { if (picker.el && !picker.el.contains(e.target) && e.target !== picker.sel) closePicker(); });
window.addEventListener('resize', closePicker);

$('play-profile').addEventListener('change', async (e) => {
  let id = e.target.value;
  if (id.startsWith('ver:')) id = (await profileForVersion(id.slice(4))).id;
  S.config = await call('config:set', { selectedProfile: id }); renderPlay();
});
$('play-server').addEventListener('change', async (e) => { S.config = await call('config:set', { lastServer: e.target.value }); renderPlay(); });

const STEP = { assets: 'Assets', natives: 'Natives', classes: 'Bibliotheken', 'classes-custom': 'Fabric', 'classes-maven-custom': 'Fabric', 'version-jar': 'Minecraft' };
const STEP_KEY = { assets: 'assets', natives: 'libs', classes: 'libs', 'classes-custom': 'fabric', 'classes-maven-custom': 'fabric', 'version-jar': 'libs' };
const ORDER = ['prep', 'fabric', 'libs', 'assets', 'run'];
let shownPct = 0, targetPct = 0, pctTimer = null, stepIdx = 0;

function setStep(key) {
  const idx = key === 'done' ? ORDER.length : Math.max(stepIdx, ORDER.indexOf(key)); // nur vorwärts
  stepIdx = idx;
  $$('#launch-steps span').forEach((s) => {
    const i = ORDER.indexOf(s.dataset.s);
    s.classList.toggle('done', i < idx);
    s.classList.toggle('active', i === idx);
  });
}
function setProgress(text, pct, step) {
  $('launch').classList.remove('hidden', 'done');
  if (text) $('progress-text').textContent = text;
  if (step) setStep(step);
  if (pct !== undefined) {
    targetPct = Math.max(targetPct, Math.min(100, pct));
    $('progress-fill').style.width = `${targetPct}%`;
    if (!pctTimer) pctTimer = setInterval(() => {   // Prozentzahl zählt weich hoch
      if (shownPct < targetPct) shownPct += Math.max(1, Math.round((targetPct - shownPct) / 6));
      $('launch-pct').textContent = `${Math.min(shownPct, 100)}%`;
    }, 40);
  }
}
function resetLaunch() {
  shownPct = 0; targetPct = 0; stepIdx = 0; clearInterval(pctTimer); pctTimer = null;
  $('launch-pct').textContent = '0%'; $('progress-fill').style.width = '0%';
  $('launch-title').textContent = 'Minecraft startet';
}
api.on('launch:status', (t) => setProgress(t, undefined, /fabric/i.test(t) ? 'fabric' : undefined));
api.on('launch:progress', (p) => {
  const pct = p.total ? p.task / p.total : 0;
  const base = { fabric: 5, libs: 15, assets: 45 }[STEP_KEY[p.type]] || 15;
  const span = { fabric: 10, libs: 30, assets: 50 }[STEP_KEY[p.type]] || 30;
  setProgress(`Lade ${STEP[p.type] || p.type} … ${p.task}/${p.total}`, Math.round(base + pct * span), STEP_KEY[p.type] || 'libs');
});
api.on('launch:started', () => {
  $('btn-play').classList.remove('launching');
  setProgress('Viel Spaß!', 100, 'run');
  setStep('done');
  $('launch').classList.add('done');
  $('launch-title').textContent = 'Minecraft läuft';
});
api.on('launch:closed', (code) => {
  $('btn-play').disabled = false;
  $('launch').classList.add('hidden');
  resetLaunch();
  if (code && code !== 0) toast(`Minecraft wurde mit Code ${code} beendet. Details im launcher.log.`, 'error');
});

async function startGame(server, profileId) {
  if (!S.user) return showLogin('ready');
  const p = profileById(profileId || S.config.selectedProfile);
  showPage('play');
  $('btn-play').disabled = true;
  $('btn-play').classList.add('launching');
  resetLaunch();
  setProgress(`${p.name} (${p.version})${server ? ` → ${server}` : ''} wird vorbereitet …`, 2, 'prep');
  try {
    await call('game:launch', { profileId: p.id, server: server || null });
  } catch (err) {
    $('btn-play').disabled = false;
    $('btn-play').classList.remove('launching');
    $('launch').classList.add('hidden');
    resetLaunch();
    toast(errMsg(err), 'error');
  }
}
$('btn-play').addEventListener('click', () => startGame($('play-server').value));

// ---------- Profile ----------
function renderProfiles() {
  const grid = $('profile-grid');
  grid.innerHTML = S.config.profiles.map((p, i) => `
    <div class="glass profile-card${p.id === S.config.selectedProfile ? ' selected' : ''}" style="animation-delay:${i * 40}ms" data-id="${esc(p.id)}">
      <div class="profile-top"><span class="pick-icon grass"></span><div><b>${esc(p.name)}</b><span class="muted small">Minecraft ${esc(p.version)}</span></div></div>
      <div class="profile-badges"><span class="badge">${p.loader === 'fabric' ? 'Fabric' : 'Vanilla'}</span>
        ${p.loader === 'fabric' && hasQk(p.version) ? '<span class="badge accent">Capes & Cosmetics</span>' : ''}
        ${p.builtin ? '<span class="badge">Standard</span>' : ''}</div>
      <div class="row wrap"><button class="btn primary small-btn" data-act="play">Spielen</button><button class="btn small-btn" data-act="select">Auswählen</button>
        <button class="btn small-btn" data-act="edit">Bearbeiten</button>${p.loader === 'fabric' ? '<button class="btn small-btn" data-act="mods">Mods</button>' : ''}
        ${p.builtin ? '' : '<button class="btn ghost danger small-btn" data-act="del">Löschen</button>'}</div>
    </div>`).join('');
  $$('.profile-card', grid).forEach((card) => card.addEventListener('click', async (e) => {
    const act = e.target.dataset && e.target.dataset.act;
    const id = card.dataset.id;
    if (!act) return;
    if (act === 'play') startGame($('play-server').value, id);
    if (act === 'select') { S.config = await call('config:set', { selectedProfile: id }); renderProfiles(); renderPlay(); toast('Profil ausgewählt', 'ok'); }
    if (act === 'edit') editProfile(profileById(id));
    if (act === 'mods') { S.modsProfile = id; showPage('mods'); }
    if (act === 'del' && await confirmBox('Profil löschen?', 'Das Profil wird aus der Liste entfernt. Welten und Mods bleiben im Spielordner erhalten.')) {
      const profiles = S.config.profiles.filter((p) => p.id !== id);
      S.config = await call('config:set', { profiles, selectedProfile: S.config.selectedProfile === id ? profiles[0].id : S.config.selectedProfile });
      renderProfiles(); renderPlay();
    }
  }));
}

async function editProfile(p) {
  if (!S.versions) S.versions = await attempt(() => call('versions:list'));
  if (!S.versions) return;
  const isNew = !p;
  const cur = p || { name: '', version: S.config.qeekersVersion, loader: 'fabric' };
  const options = (loader) => S.versions
    .filter((v) => (S.config.showSnapshots ? ['release', 'snapshot'].includes(v.type) : v.type === 'release'))
    .filter((v) => !v.date || v.date >= '2014-09-02') // ab 1.8
    .filter((v) => loader !== 'fabric' || v.fabric)
    .map((v) => `<option value="${esc(v.id)}"${v.id === cur.version ? ' selected' : ''}>${esc(v.id)}${v.type === 'snapshot' ? ' (Snapshot)' : ''}${hasQk(v.id) ? ' – Qeekers' : ''}</option>`).join('');
  const values = await dialog(isNew ? 'Neues Profil' : 'Profil bearbeiten', `
    <label>Name<input name="name" maxlength="32" required value="${esc(cur.name)}" placeholder="z. B. Survival 1.21"></label>
    <label>Loader<select class="field" name="loader" id="dlg-loader"><option value="fabric"${cur.loader === 'fabric' ? ' selected' : ''}>Fabric (Mods)</option><option value="vanilla"${cur.loader === 'vanilla' ? ' selected' : ''}>Vanilla</option></select></label>
    <label>Version<select class="field" name="version" id="dlg-version">${options(cur.loader)}</select></label>
    <p class="muted small">Alle Versionen von 1.8 bis zur neuesten. Die passende Java-Version lädt der Launcher automatisch. Capes & Cosmetics im Spiel laufen mit Fabric ${esc(qkVersions().join(', '))}, andere Versionen starten ohne die Qeekers-Mod.</p>`,
  isNew ? 'Erstellen' : 'Speichern', (form) => {
    form.querySelector('#dlg-loader').addEventListener('change', (e) => { form.querySelector('#dlg-version').innerHTML = options(e.target.value); });
  });
  if (!values) return;
  const profiles = [...S.config.profiles];
  if (isNew) profiles.push({ id: `p${Date.now().toString(36)}`, name: values.name.trim(), version: values.version, loader: values.loader });
  else Object.assign(profiles.find((x) => x.id === p.id), { name: values.name.trim(), version: values.version, loader: values.loader });
  S.config = await call('config:set', { profiles });
  renderProfiles(); renderPlay();
  toast(isNew ? 'Profil erstellt' : 'Profil gespeichert', 'ok');
}
$('btn-new-profile').addEventListener('click', () => editProfile(null));

// ---------- Mods ----------
function openMods() {
  const sel = $('mods-profile');
  S.modsProfile = profileById(S.modsProfile || S.config.selectedProfile).id;
  fillProfileSelect(sel, S.modsProfile);
  loadMods();
  renderModCats();
  if (!$('mod-results').children.length) { $('mod-sort').value = 'downloads'; searchMods(); }
}
$('mods-profile').addEventListener('change', async (e) => {
  let id = e.target.value;
  if (id.startsWith('ver:')) { id = (await profileForVersion(id.slice(4))).id; fillProfileSelect(e.target, id); }
  S.modsProfile = id; loadMods(); searchMods();
});

let instType = 'mod';
const INST = {
  mod: { empty: 'Noch keine Mods installiert.', del: 'Mod entfernen?', added: 'Mod(s) hinzugefügt' },
  shader: { empty: 'Noch keine Shader installiert. Such rechts unter „Shader“ einen aus.', del: 'Shader entfernen?', added: 'Shader hinzugefügt' },
  resourcepack: { empty: 'Noch keine Texturenpakete installiert. Such rechts unter „Texturen“ eins aus.', del: 'Texturenpaket entfernen?', added: 'Texturenpaket(e) hinzugefügt' },
};
function setInstType(t) {
  instType = t;
  $$('#inst-types button').forEach((x) => x.classList.toggle('on', x.dataset.t === t));
  loadMods();
}
$$('#inst-types button').forEach((b) => b.addEventListener('click', () => setInstType(b.dataset.t)));

async function loadBoost(res) {
  const p = profileById(S.modsProfile), box = $('boost');
  const b = res || await call('mods:boost', { profileId: p.id }).catch(() => null);
  box.classList.toggle('hidden', !b || !b.fabric);
  if (!b || !b.fabric) return;
  const all = b.mods.every((m) => m.on);
  $('boost-mods').innerHTML = b.mods.map((m) => `<span class="chip${m.on ? ' on' : ''}">${m.on ? '✓ ' : ''}${esc(m.name)}</span>`).join('');
  $('boost-info').textContent = all ? 'Läuft. Noch mehr FPS: im Spiel rechte Shift-Taste → Anzeige → „Mehr FPS“, und Shader ausschalten.'
    : (b.failed && b.failed.length ? `${b.failed.join(', ')} gibt es für ${p.version} nicht. ` : '') + 'Lädt bekannte Leistungs-Mods passend zu deiner Version und nimmt die FPS-Grenze raus. Dein Spiel sieht gleich aus.';
  $('btn-boost').classList.toggle('hidden', all);
}
$('btn-boost').addEventListener('click', async () => {
  const b = $('btn-boost'); b.disabled = true; b.textContent = 'Lädt …';
  const r = await attempt(() => call('mods:boost', { profileId: S.modsProfile, install: true }));
  b.disabled = false; b.textContent = 'Mehr FPS holen';
  if (r) { toast(r.done && r.done.length ? `FPS-Boost aktiv: ${r.done.join(', ')}` : 'Alles schon da, FPS-Grenze ist raus.', 'ok'); loadMods(); loadBoost(r); }
});
async function loadMods() {
  loadBoost();
  const p = profileById(S.modsProfile), type = instType;
  const vanilla = p.loader !== 'fabric';
  $('mods-vanilla').classList.toggle('hidden', !vanilla);
  $('btn-mod-file').disabled = vanilla && type !== 'resourcepack';
  const list = await attempt(() => call('mods:list', { profileId: p.id, type })) || [];
  if (type !== instType) return;
  $('mod-list').innerHTML = list.length ? list.map((m, i) => `
    <div class="mod${m.enabled ? '' : ' off'}" style="animation-delay:${i * 25}ms" data-file="${esc(m.file)}">
      <div class="mod-ph">${esc(m.name.charAt(0).toUpperCase())}</div>
      <div class="mod-info"><b>${esc(m.name)}</b><small>${m.builtin ? 'Eingebaut · wird beim Start installiert' : `${m.size ? `${(m.size / 1024 / 1024).toFixed(1)} MB` : 'Ordner'}${type !== 'mod' ? (m.enabled ? ' · aktiv' : ' · aus') : ''}`}</small></div>
      ${m.builtin ? '<span class="badge accent">Qeekers</span>' : `<input type="checkbox" class="switch" ${m.enabled ? 'checked' : ''} title="An/Aus"><button class="btn ghost danger small-btn" title="Entfernen">✕</button>`}
    </div>`).join('') : `<div class="empty">${INST[type].empty}</div>`;
  $$('.mod', $('mod-list')).forEach((row) => {
    const file = row.dataset.file;
    const sw = row.querySelector('.switch');
    if (sw) sw.addEventListener('change', async () => { await attempt(() => call('mods:toggle', { profileId: p.id, file, type })); loadMods(); });
    const del = row.querySelector('.danger');
    if (del) del.addEventListener('click', async () => { if (await confirmBox(INST[type].del, file)) { await attempt(() => call('mods:remove', { profileId: p.id, file, type })); loadMods(); } });
  });
}
$('btn-mod-file').addEventListener('click', async () => { const n = await attempt(() => call('mods:add', { profileId: S.modsProfile, type: instType })); if (n) { toast(`${n} ${INST[instType].added}`, 'ok'); loadMods(); } });
$('btn-mod-folder').addEventListener('click', () => api.send('open:mods', S.modsProfile));
// Mod-Browser: Typ (Mods / Shader / Texturen), Kategorie, Sortierung, „Mehr laden“
const MOD_CATS = {
  mod: [['', 'Alle'], ['optimization', 'Performance'], ['utility', 'Nützlich'], ['decoration', 'Deko'], ['adventure', 'Abenteuer'], ['technology', 'Technik'],
    ['magic', 'Magie'], ['worldgen', 'Welten'], ['mobs', 'Mobs'], ['equipment', 'Ausrüstung'], ['storage', 'Lager'], ['social', 'Sozial'], ['library', 'Bibliotheken']],
  shader: [['', 'Alle'], ['realistic', 'Realistisch'], ['semi-realistic', 'Halb-realistisch'], ['vanilla-like', 'Wie Vanilla'], ['cartoon', 'Cartoon'], ['fantasy', 'Fantasy'], ['potato', 'Schwacher PC']],
  resourcepack: [['', 'Alle'], ['32x', '32x'], ['16x', '16x'], ['realistic', 'Realistisch'], ['simplistic', 'Schlicht'], ['vanilla-like', 'Wie Vanilla'], ['gui', 'GUI'], ['combat', 'PvP']],
};
const MS = { type: 'mod', cat: '', offset: 0, total: 0 };
function renderModCats() {
  $('mod-cats').innerHTML = MOD_CATS[MS.type].map(([k, n]) => `<button class="${k === MS.cat ? 'on' : ''}" data-c="${k}">${n}</button>`).join('');
  $$('#mod-cats button').forEach((b) => b.addEventListener('click', () => { MS.cat = b.dataset.c; renderModCats(); searchMods(); }));
}
$$('#mod-types button').forEach((b) => b.addEventListener('click', () => {
  $$('#mod-types button').forEach((x) => x.classList.toggle('on', x === b));
  MS.type = b.dataset.t; MS.cat = '';
  $('mod-query').placeholder = { mod: 'z. B. Sodium, Iris, Lithium …', shader: 'z. B. Complementary, BSL …', resourcepack: 'z. B. Faithful, Fresh Animations …' }[MS.type];
  renderModCats(); searchMods();
}));
$('mod-sort').addEventListener('change', () => searchMods());
async function searchMods(more = false) {
  const p = profileById(S.modsProfile);
  const box = $('mod-results');
  if (MS.type !== 'resourcepack' && p.loader !== 'fabric') {
    box.innerHTML = `<div class="empty">${MS.type === 'shader' ? 'Shader' : 'Mods'} brauchen ein Fabric-Profil – Texturen gehen auch mit Vanilla.</div>`;
    return;
  }
  if (!more) { MS.offset = 0; box.innerHTML = '<div class="empty"><span class="spinner" style="display:inline-block"></span></div>'; }
  const res = await attempt(() => call('mods:search', { profileId: p.id, query: $('mod-query').value.trim(), type: MS.type, category: MS.cat, sort: $('mod-sort').value, offset: MS.offset }));
  const hits = res ? res.hits || res : [];
  MS.total = res ? res.total || hits.length : 0;
  const html = hits.map((h, i) => `
    <div class="mod" style="animation-delay:${Math.min(i, 12) * 25}ms">
      ${h.icon ? `<img src="${esc(h.icon)}" alt="" loading="lazy">` : `<div class="mod-ph">${esc(h.title.charAt(0))}</div>`}
      <div class="mod-info"><b>${esc(h.title)}</b><small>${esc(h.description)}</small><small>${esc(h.author)} · ${Number(h.downloads).toLocaleString('de-DE')} Downloads</small></div>
      <button class="btn ${h.installed ? 'ghost' : 'primary'} small-btn" data-id="${esc(h.id)}">${h.installed ? 'Neu laden' : 'Installieren'}</button>
    </div>`).join('');
  $('mod-more') && $('mod-more').remove();
  if (more) box.insertAdjacentHTML('beforeend', html); else box.innerHTML = html || '<div class="empty">Nichts gefunden – andere Kategorie oder Suche probieren.</div>';
  MS.offset += hits.length;
  if (MS.offset < MS.total && hits.length) {
    box.insertAdjacentHTML('beforeend', `<button class="btn ghost" id="mod-more">Mehr laden (${(MS.total - MS.offset).toLocaleString('de-DE')} weitere)</button>`);
    $('mod-more').addEventListener('click', () => searchMods(true));
  }
  $$('[data-id]:not([data-wired])', box).forEach((b) => {
    b.dataset.wired = '1';
    b.addEventListener('click', async () => {
      b.disabled = true; b.textContent = 'Lädt …';
      const n = await attempt(() => call('mods:install', { profileId: p.id, projectId: b.dataset.id, type: MS.type }));
      b.textContent = n ? 'Installiert' : 'Installieren';
      if (n) { sfx('equip'); toast(n > 1 ? `Installiert (inkl. ${n - 1} benötigte Mod${n > 2 ? 's' : ''})` : 'Installiert', 'ok'); setInstType(MS.type); } else b.disabled = false;
    });
  });
}
$('mod-search').addEventListener('submit', (e) => { e.preventDefault(); searchMods(); });

// ---------- Skins & Outfits ----------
function skinLibrary() {
  const list = [...S.skins];
  if (S.account.skin) list.unshift({ id: 'current', name: 'Aktueller Skin', slim: S.account.slim, image: S.account.skin, builtin: true, current: true });
  return list;
}

function openSkins() {
  if (!S.skinSel && S.account.skin) S.skinSel = skinLibrary()[0];
  mountViewer('skins');
  renderSkins();
  renderOutfits();
  viewerFor('skins');
  QViewer.turn(-0.5);
}

function renderSkins() {
  const lib = skinLibrary();
  $('skin-grid').innerHTML = lib.map((s, i) => `<button class="skin-card${S.skinSel && S.skinSel.id === s.id ? ' selected' : ''}" style="animation-delay:${i * 30}ms" data-id="${esc(s.id)}"><canvas width="48" height="48"></canvas><small>${esc(s.name)}</small></button>`).join('');
  $$('.skin-card', $('skin-grid')).forEach((card) => {
    const s = lib.find((x) => x.id === card.dataset.id);
    drawHead(card.querySelector('canvas'), s.image);
    card.addEventListener('click', () => { S.skinSel = s; renderSkins(); viewerFor('skins'); });
  });
  $('btn-skin-apply').disabled = !S.skinSel || !!S.skinSel.current;
  $('btn-skin-delete').disabled = !S.skinSel || S.skinSel.builtin;
}

$('btn-skin-upload').addEventListener('click', async () => {
  const file = await attempt(() => call('skins:pick'));
  if (!file) return;
  const values = await dialog('Skin speichern', `
    <label>Name<input name="name" maxlength="32" required value="${esc(file.name)}"></label>
    <label>Modell<select class="field" name="model"><option value="classic">Classic (breite Arme)</option><option value="slim">Slim (schmale Arme)</option></select></label>`);
  if (!values) return;
  const id = await attempt(() => call('skins:save', { name: values.name, slim: values.model === 'slim', image: file.image }), 'Skin gespeichert');
  if (!id) return;
  S.skins = await call('skins:list');
  S.skinSel = S.skins.find((s) => s.id === id) || null;
  renderSkins(); viewerFor('skins');
});

$('btn-skin-apply').addEventListener('click', async () => {
  if (!S.skinSel) return;
  const ok = await attempt(() => call('skins:apply', { image: S.skinSel.image, slim: S.skinSel.slim }), 'Skin gesetzt – gilt überall in Minecraft');
  if (ok) { S.account.skin = S.skinSel.image; S.account.slim = S.skinSel.slim; S.skinSel = skinLibrary()[0]; drawHead($('avatar'), S.account.skin); renderSkins(); makeSnapshots(true); }
});
$('btn-skin-delete').addEventListener('click', async () => {
  if (!S.skinSel || S.skinSel.builtin || !await confirmBox('Skin löschen?', S.skinSel.name)) return;
  await attempt(() => call('skins:remove', { id: S.skinSel.id }));
  S.skins = await call('skins:list'); S.skinSel = null; renderSkins(); viewerFor('skins');
});

function currentCapeRef() {
  if (S.current) {
    const p = S.presets.find((x) => x.image === S.current); if (p) return { kind: 'preset', id: p.id, name: p.name };
    const m = S.mine.find((x) => x.image === S.current); if (m) return { kind: 'mine', id: m.id, name: m.name };
  }
  const mj = activeMojangCape();
  return mj ? { kind: 'mojang', id: mj.id, name: mj.name } : { kind: 'none' };
}

function renderOutfits() {
  const list = S.config.outfits || [];
  $('outfit-list').innerHTML = list.length ? list.map((o, i) => `<div class="outfit" style="animation-delay:${i * 30}ms" data-i="${i}"><canvas width="36" height="36"></canvas>
      <div class="mod-info"><b>${esc(o.name)}</b><small>${esc([o.cape && o.cape.name, ...(o.cosmetics || []).map((id) => (defOf(id) || {}).name).filter(Boolean)].filter(Boolean).join(' · ') || 'Nur Skin')}</small></div>
      <button class="btn primary small-btn" data-act="wear">Anziehen</button><button class="btn ghost danger small-btn" data-act="del">✕</button></div>`).join('')
    : '<div class="empty small">Noch keine Outfits.</div>';
  $$('.outfit', $('outfit-list')).forEach((row) => {
    const o = list[Number(row.dataset.i)];
    const skin = S.skins.find((s) => s.id === o.skinId);
    drawHead(row.querySelector('canvas'), skin ? skin.image : activeSkin());
    row.addEventListener('click', async (e) => {
      if (e.target.dataset.act === 'wear') wearOutfit(o);
      if (e.target.dataset.act === 'del' && await confirmBox('Outfit löschen?', o.name)) {
        S.config = await call('config:set', { outfits: list.filter((x) => x !== o) }); renderOutfits();
      }
    });
  });
}

$('btn-outfit-save').addEventListener('click', async () => {
  const values = await dialog('Outfit speichern', '<label>Name<input name="name" maxlength="32" required placeholder="z. B. Winter-Look"></label><p class="muted small">Gespeichert werden: der ausgewählte Skin, dein aktuelles Cape und deine angelegten Cosmetics.</p>');
  if (!values) return;
  const outfit = { id: Date.now().toString(36), name: values.name.trim(), skinId: S.skinSel ? S.skinSel.id : null, cape: currentCapeRef(), cosmetics: [...S.equipped] };
  S.config = await call('config:set', { outfits: [...(S.config.outfits || []), outfit] });
  renderOutfits();
  toast('Outfit gespeichert', 'ok');
});

async function wearOutfit(o) {
  try {
    const skin = S.skins.find((s) => s.id === o.skinId);
    if (skin) { await call('skins:apply', { image: skin.image, slim: skin.slim }); S.account.skin = skin.image; S.account.slim = skin.slim; }
    if (o.cape) {
      if (o.cape.kind === 'preset') await call('cape:apply', { preset: o.cape.id });
      if (o.cape.kind === 'mine') await call('cape:apply', { mine: o.cape.id });
      if (o.cape.kind === 'mojang') await call('cape:mojang', { id: o.cape.id });
      if (o.cape.kind === 'none') await call('cape:remove').catch(() => {});
    }
    S.equipped = await call('cosmetics:set', { equipped: o.cosmetics || [] });
    S.draft = [...S.equipped];
    S.current = await call('cape:current').catch(() => null);
    drawHead($('avatar'), activeSkin());
    viewerFor(S.page);
    toast(`Outfit „${o.name}“ angezogen`, 'ok');
  } catch (err) { toast(errMsg(err), 'error'); }
}

// ---------- Capes ----------
const CAPE_CATS = ['Alle', 'Animiert', 'qeeker', 'Logo', 'Team', 'Saison', 'Muster', 'Farben'];
function openCapes() {
  mountViewer('capes');
  renderCapes();
  viewerFor('capes');
  QViewer.turn(Math.PI * 0.82); // von hinten, damit man das Cape sieht
}

function capeItems() {
  const fav = new Set(S.config.favorites || []);
  const presets = S.presets.map((p) => ({ key: `p:${p.id}`, kind: 'preset', id: p.id, name: p.name, image: p.image, cat: p.category, locked: !owned(`cape:${p.id}`) }));
  const mine = S.mine.map((m) => ({ key: `m:${m.id}`, kind: 'mine', id: m.id, name: m.name, image: m.image, cat: 'Eigene' }));
  const mojang = S.account.capes.map((c) => ({ key: `j:${c.id}`, kind: 'mojang', id: c.id, name: c.name, image: c.image, cat: 'Minecraft', active: c.active }));
  if (S.capeTab === 'mine') return mine;
  if (S.capeTab === 'mojang') return mojang;
  if (S.capeTab === 'fav') return [...presets, ...mine, ...mojang].filter((c) => fav.has(c.key));
  return [...presets, ...mine, ...mojang].filter((c) => S.capeCat === 'Alle' || c.cat === S.capeCat);
}

function renderCapes() {
  $$('#cape-tabs button').forEach((b) => b.classList.toggle('on', b.dataset.v === S.capeTab));
  $('cape-chips').innerHTML = S.capeTab === 'all' ? CAPE_CATS.map((c) => `<button class="${c === S.capeCat ? 'on' : ''}" data-c="${c}">${c}</button>`).join('') : '';
  $$('#cape-chips button').forEach((b) => b.addEventListener('click', () => { S.capeCat = b.dataset.c; renderCapes(); }));
  const fav = new Set(S.config.favorites || []);
  const items = capeItems();
  const empty = { mine: 'Noch keine eigenen Capes – lade eins hoch.', fav: 'Markiere Capes mit ☆, um sie hier zu sammeln.', mojang: 'Dein Account hat keine offiziellen Minecraft-Capes (z. B. Migrator).' };
  $('cape-grid').innerHTML = items.length ? items.map((c, i) => `
    <button class="cape-card tilt${S.capeSel && S.capeSel.key === c.key ? ' selected' : ''}${c.locked ? ' locked' : ''}" style="animation-delay:${Math.min(i, 20) * 25}ms" data-key="${esc(c.key)}">
      <span class="star${fav.has(c.key) ? ' on' : ''}" data-star title="Favorit">${fav.has(c.key) ? '★' : '☆'}</span>
      ${c.locked ? `<span class="lock">🔒</span>` : ''}<canvas width="108" height="172"></canvas><div class="name">${esc(c.name)}</div>
      <div class="tag">${(c.kind === 'mojang' && c.active) || (c.image && c.image === S.current) ? 'AKTIV' : esc(c.kind === 'mojang' ? 'MINECRAFT' : c.cat === 'Animiert' ? 'ANIMIERT' : '')}</div></button>`).join('')
    : `<div class="empty" style="grid-column:1/-1">${empty[S.capeTab] || 'Keine Capes in dieser Kategorie.'}</div>`;
  $$('.cape-card', $('cape-grid')).forEach((card) => {
    const c = items.find((x) => x.key === card.dataset.key);
    drawCape(card.querySelector('canvas'), c.image);
    card.addEventListener('click', async (e) => {
      if (e.target.closest('[data-star]')) {
        const set = new Set(S.config.favorites || []);
        set.has(c.key) ? set.delete(c.key) : set.add(c.key);
        S.config = await call('config:set', { favorites: [...set] });
        return renderCapes();
      }
      S.capeSel = c;
      renderCapes(); viewerFor('capes'); QViewer.pop();
    });
  });
  const sel = S.capeSel;
  $('cape-sel-name').textContent = sel ? sel.name : (currentCapeRef().name ? `Aktiv: ${currentCapeRef().name}` : 'Kein Cape gewählt');
  $('cape-sel-sub').textContent = sel ? (sel.kind === 'mojang' ? 'Offizielles Minecraft-Cape – für alle sichtbar' : 'Qeekers-Cape – sichtbar für alle mit dem Client') : 'Wähle ein Cape aus';
  $('btn-cape-apply').disabled = !sel;
  $('btn-cape-apply').textContent = sel && sel.locked ? `Im Shop holen` : 'Cape setzen';
  $('btn-cape-remove').textContent = S.capeTab === 'mojang' ? 'Ausblenden' : 'Ablegen';
}
$('cape-tabs').addEventListener('click', (e) => { const b = e.target.closest('button'); if (b) { S.capeTab = b.dataset.v; renderCapes(); } });
$('cape-mode').addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return;
  S.elytra = b.dataset.v === 'elytra';
  $$('#cape-mode button').forEach((x) => x.classList.toggle('on', x === b));
  viewerFor('capes');
});
$('btn-cape-apply').addEventListener('click', async () => {
  const c = S.capeSel; if (!c) return;
  if (c.locked) return openDetail(entryOf(itemByKey(`cape:${c.id}`)));
  $('btn-cape-apply').disabled = true;
  const ok = await attempt(() => (c.kind === 'mojang' ? call('cape:mojang', { id: c.id }) : call('cape:apply', c.kind === 'preset' ? { preset: c.id } : { mine: c.id })), 'Cape gesetzt! Im Spiel erscheint es nach spätestens 5 Minuten (oder neu joinen).');
  if (ok) {
    S.current = c.kind === 'mojang' ? null : c.image;
    S.account.capes.forEach((x) => { x.active = c.kind === 'mojang' && x.id === c.id; });
    S.capeSel = null;
  }
  renderCapes(); viewerFor('capes');
});
$('btn-cape-remove').addEventListener('click', async () => {
  if (S.capeTab === 'mojang') {
    if (await attempt(() => call('cape:mojang', { id: null }), 'Minecraft-Cape ausgeblendet')) S.account.capes.forEach((x) => { x.active = false; });
  } else if (await attempt(() => call('cape:remove'), 'Cape abgelegt')) S.current = null;
  S.capeSel = null; renderCapes(); viewerFor('capes');
});
$('btn-cape-upload').addEventListener('click', async () => {
  const c = await attempt(() => call('capes:pick'));
  if (!c) return;
  S.mine = await call('capes:mine');
  S.capeTab = 'mine';
  S.capeSel = { key: `m:${c.id}`, kind: 'mine', id: c.id, name: c.name, image: c.image };
  renderCapes(); viewerFor('capes');
  toast('Cape hinzugefügt – jetzt „Cape setzen“ drücken', 'ok');
});

// ---------- Cosmetics ----------
const SLOTS = { hat: 'Hüte', bandana: 'Bandanas', face: 'Gesicht', head: 'Kopf-Tiere', wings: 'Flügel', back: 'Rücken', shield: 'Schilde', hand: 'Hand', suit: 'Anzüge', overlay: 'Overlays', shoes: 'Schuhe', pet: 'Pets', buddy: 'Buddys', effect: 'Effekte', aura: 'Auren' };
const BACK_SLOTS = ['wings', 'back']; // verdecken das Cape
const SET_ORDER = ['qeeker', 'Himmel', 'Inferno', 'Froststurm', 'Void', 'Winterzauber', 'Galaxie', 'Wolkenreich', 'Weihnachten', 'Samurai', 'Party', null];
const RARITY = { Normal: 0, Selten: 1, Episch: 2, Legendär: 3, Mythisch: 4 };

function openCosmetics() {
  S.draft = [...S.equipped];
  S.adjDraft = { ...(S.adjust || {}) };
  mountViewer('cosmetics');
  renderCosmetics();
  viewerFor('cosmetics');
  QViewer.turn(-0.5);
}

function renderCosmetics() {
  const filters = ['Alle', ...Object.values(SLOTS), 'Emotes'];
  $('cos-chips').innerHTML = filters.map((f) => `<button class="${f === S.cosFilter ? 'on' : ''}" data-f="${f}">${f}</button>`).join('');
  $$('#cos-chips button').forEach((b) => b.addEventListener('click', () => { S.cosFilter = b.dataset.f; if (b.dataset.f !== 'Emotes') QViewer.stopEmote(false); renderCosmetics(); }));
  if (S.cosFilter === 'Emotes') return renderEmotes();
  const list = S.defs.filter((d) => S.cosFilter === 'Alle' || SLOTS[d.slot] === S.cosFilter);
  let n = 0;
  $('cos-list').innerHTML = SET_ORDER.map((set) => {
    const items = list.filter((d) => (d.set || null) === set).sort((a, b) => RARITY[b.rarity] - RARITY[a.rarity]);
    if (!items.length) return '';
    return `<div class="cos-set"><h4>${set ? `<b>${esc(set)}</b> Set` : '<b>Klassiker</b>'} <span>· ${items.length}</span></h4><div class="cos-grid">${items.map((d) => {
      const [c1, c2] = d.card || ['#141416', '#ffffff'];
      const shot = S.shots[d.id];
      const locked = !owned(`cosmetic:${d.id}`);
      return `<button class="cos-card tilt rar-${esc(d.rarity)}${S.draft.includes(d.id) ? ' on' : ''}${locked ? ' locked' : ''}" style="--c1:${c1};--c2:${c2};animation-delay:${Math.min(n++, 24) * 22}ms" data-id="${esc(d.id)}">
        <div class="cos-name">${esc(d.name)}</div>
        <div class="cos-shot">${shot ? `<img src="${shot}" alt="">` : '<div class="loading"></div>'}</div>
        <div class="cos-foot"><span class="rarity" data-r="${esc(d.rarity)}">${esc(d.rarity)}</span>${locked ? priceTag(entryOf(itemByKey(`cosmetic:${d.id}`))) : `<span class="slot-tag">${SLOTS[d.slot]}</span>`}</div>
        <span class="worn">AN</span>${locked ? '<span class="lock">🔒</span>' : ''}</button>`;
    }).join('')}</div></div>`;
  }).join('') || '<div class="empty">Keine Cosmetics in dieser Kategorie.</div>';
  $$('.cos-card', $('cos-list')).forEach((card) => card.addEventListener('click', () => toggleCosmetic(card.dataset.id)));
  updateCosBar();
}

function toggleCosmetic(id) {
  const def = defOf(id);
  if (S.draft.includes(id)) S.draft = S.draft.filter((x) => x !== id);
  else S.draft = [...S.draft.filter((x) => (defOf(x) || {}).slot !== def.slot), id]; // ein Teil pro Platz
  sfx(S.draft.includes(id) ? 'on' : 'off');
  $$('.cos-card', $('cos-list')).forEach((c) => c.classList.toggle('on', S.draft.includes(c.dataset.id)));
  updateCosBar();
  viewerFor('cosmetics');
  QViewer.pop();
}

const ADJ_SLOTS = ['face', 'hat', 'bandana']; // diese Teile kann man höher/tiefer setzen
const adjOf = (id) => (S.adjDraft || {})[id] || 0;
const adjChanged = () => S.draft.some((id) => adjOf(id) !== ((S.adjust || {})[id] || 0));

function updateCosBar() {
  const names = S.draft.map((id) => (defOf(id) || {}).name).filter(Boolean);
  $('cos-sel').textContent = names.length ? names.join(' · ') : 'Nichts angelegt';
  const changed = JSON.stringify([...S.draft].sort()) !== JSON.stringify([...S.equipped].sort()) || adjChanged();
  $('cos-sel-sub').textContent = changed ? 'Nicht gespeichert – drück „Speichern“' : 'Ein Teil pro Platz · ✕ auf der Figur legt ab';
  const locked = S.draft.filter((id) => !owned(`cosmetic:${id}`));
  $('btn-cos-save').disabled = !changed;
  $('btn-cos-save').textContent = locked.length ? 'Im Shop holen' : 'Speichern';
  $('btn-cos-clear').disabled = !S.draft.length && !S.equipped.length;
  if (locked.length) $('cos-sel-sub').textContent = `Noch nicht gekauft: ${locked.map((id) => (defOf(id) || {}).name).join(', ')}`;
  renderWorn();
}

// Chips oben auf der Bühne: jedes angelegte Teil mit ✕ (sofort ablegen) und – bei Brillen, Hüten, Bandanas – Höhe
function renderWorn() {
  const box = $('cos-worn');
  if (!box) return;
  box.innerHTML = S.draft.map((id) => {
    const d = defOf(id); if (!d) return '';
    const y = adjOf(id);
    const adj = ADJ_SLOTS.includes(d.slot) ? `<span class="adj" title="Höhe einstellen"><button data-adj="${esc(id)}" data-d="-0.5" title="tiefer">▾</button><span>${y > 0 ? '+' : ''}${y} px</span><button data-adj="${esc(id)}" data-d="0.5" title="höher">▴</button></span>` : '';
    return `<span class="worn-chip">${esc(d.name)}${adj}<button class="x" data-off="${esc(id)}" title="Ablegen">✕</button></span>`;
  }).join('');
  $$('[data-off]', box).forEach((b) => b.addEventListener('click', () => takeOff([b.dataset.off])));
  $$('[data-adj]', box).forEach((b) => b.addEventListener('click', () => {
    const id = b.dataset.adj, y = Math.max(-3, Math.min(3, adjOf(id) + parseFloat(b.dataset.d)));
    S.adjDraft = { ...S.adjDraft, [id]: y };
    sfx('tick');
    updateCosBar(); viewerFor('cosmetics');
  }));
}

// Ablegen speichert sofort (gekaufte Teile bleiben natürlich im Besitz)
async function takeOff(ids) {
  const keep = S.draft.filter((x) => !ids.includes(x));
  S.draft = keep;
  sfx('off');
  $$('.cos-card', $('cos-list')).forEach((c) => c.classList.toggle('on', S.draft.includes(c.dataset.id)));
  updateCosBar(); viewerFor('cosmetics');
  const save = S.equipped.filter((x) => !ids.includes(x));
  if (save.length === S.equipped.length) return; // war nur im Entwurf
  const saved = await attempt(() => call('cosmetics:set', { equipped: save, adjust: S.adjust }), ids.length > 1 ? 'Alles abgelegt' : `${(defOf(ids[0]) || {}).name || 'Teil'} abgelegt`);
  if (saved) {
    S.equipped = saved;
    S.draft = [...saved, ...S.draft.filter((x) => !saved.includes(x))];
    updateCosBar();
  }
}

$('btn-cos-clear').addEventListener('click', () => takeOff([...new Set([...S.draft, ...S.equipped])]));
$('btn-cos-save').addEventListener('click', async () => {
  const locked = S.draft.filter((id) => !owned(`cosmetic:${id}`));
  if (locked.length) return openDetail(entryOf(itemByKey(`cosmetic:${locked[0]}`)));
  const saved = await attempt(() => call('cosmetics:set', { equipped: S.draft, adjust: S.adjDraft }), 'Cosmetics gespeichert – alle mit dem Client sehen sie');
  if (saved) { S.equipped = saved; S.draft = [...saved]; S.adjust = { ...S.adjDraft }; sfx('equip'); updateCosBar(); }
});

// Vorschaubilder für die Karten nach und nach erzeugen
let snapRun = 0;
// Vorschaubilder erst erzeugen, wenn die Karte sichtbar wird – eins nach dem anderen, in Leerlauf-Pausen.
// So ruckelt die große 3D-Figur nicht.
const shotQueue = [];
let shotBusy = false;
const idle = () => new Promise((r) => (window.requestIdleCallback ? requestIdleCallback(() => r(), { timeout: 250 }) : setTimeout(r, 60)));
function shotTarget(box) {
  const card = box.closest('[data-key],[data-id],[data-emote]');
  if (!card) return null;
  if (card.dataset.emote) return { kind: 'emote', id: card.dataset.emote };
  if (card.dataset.id) return { kind: 'cosmetic', id: card.dataset.id };
  const key = card.dataset.key || '';
  if (key.startsWith('cosmetic:')) return { kind: 'cosmetic', id: key.slice(9) };
  if (key.startsWith('emote:')) return { kind: 'emote', id: key.slice(6) };
  if (S.shop && S.shop.bundles.some((b) => b.id === key)) return { kind: 'set', id: key };
  return null;
}
const shotStore = (k) => (k === 'emote' ? S.emoteShots : k === 'set' ? S.setShots : S.shots);
function fillShots(kind, id, url) {
  const sel = kind === 'cosmetic' ? `.cos-card[data-id="${id}"] .cos-shot, .shop-card[data-key="cosmetic:${id}"] .cos-shot`
    : kind === 'emote' ? `.emote-card[data-emote="${id}"] .cos-shot, .shop-card[data-key="emote:${id}"] .cos-shot`
      : `.shop-card[data-key="${id}"] .cos-shot`;
  $$(sel).forEach((box) => { box.innerHTML = `<img src="${url}" alt="">${kind === 'emote' ? '<span class="play">▶</span>' : ''}`; });
}
async function pumpShots() {
  if (shotBusy || !window.skinview3d || !S.defs.length) return;
  shotBusy = true;
  try {
    while (shotQueue.length) {
      const { kind, id, box } = shotQueue.pop();          // zuletzt sichtbar gewordene Karte zuerst
      const store = shotStore(kind);
      if (store[id]) { fillShots(kind, id, store[id]); continue; }
      if (box && !box.isConnected) continue;              // Karte ist nicht mehr da (anderer Tab) – später erneut

      let entry;
      if (kind === 'cosmetic') entry = id;
      else if (kind === 'emote') { const e = emoteOf(id); if (!e) continue; entry = { key: id, ids: [], emote: e }; }
      else { const b = S.shop.bundles.find((x) => x.id === id); if (!b) continue; entry = { key: id, ids: onePerSlot(b.items.map((k) => k.split(':')[1])) }; }
      const out = await QViewer.snapshots(S.defs, activeSkin(), S.account.slim, [entry]).catch(() => ({}));
      if (out[id]) { store[id] = out[id]; fillShots(kind, id, out[id]); }
      await idle();
    }
  } finally { shotBusy = false; }
}
const shotIO = new IntersectionObserver((entries) => {
  for (const en of entries) {
    if (!en.isIntersecting) continue;
    shotIO.unobserve(en.target);
    const t = shotTarget(en.target);
    if (!t) continue;
    if (shotStore(t.kind)[t.id]) { fillShots(t.kind, t.id, shotStore(t.kind)[t.id]); continue; }
    const i = shotQueue.findIndex((q) => q.kind === t.kind && q.id === t.id);
    if (i >= 0) shotQueue.splice(i, 1);
    shotQueue.push({ ...t, box: en.target });
  }
  pumpShots();
}, { rootMargin: '150px' });
function observeShots(root = document) {
  $$('.cos-shot', root).forEach((box) => { if (!box.querySelector('img') && !box.querySelector('canvas')) shotIO.observe(box); });
}
let shotScan = 0;
new MutationObserver(() => { cancelAnimationFrame(shotScan); shotScan = requestAnimationFrame(() => observeShots()); })
  .observe(document.body, { childList: true, subtree: true });
function makeSnapshots() {
  observeShots();   // Kartenbilder sind vorab erzeugt; gezeichnet wird nur, was fehlt
}

// ---------- Emotes: Vorschau + Emote-Rad (8 Plätze, Taste B im Spiel) ----------
const emoteOf = (id) => (S.emotes || []).find((e) => e.id === id);
const EMOTE_CARD = { Normal: ['#18181b', '#c9c9d1'], Selten: ['#0f1824', '#5cc8ff'], Episch: ['#1a0b2e', '#a05cff'], Legendär: ['#1a1405', '#ffc62e'], Mythisch: ['#26060f', '#ff4d6d'] };
function renderEmotes() {
  const wheel = (S.config.emoteWheel || []).concat(Array(8).fill('')).slice(0, 8);
  const R = { Normal: 0, Selten: 1, Episch: 2, Legendär: 3, Mythisch: 4 };
  const list = [...(S.emotes || [])].sort((a, b) => (owned(`emote:${a.id}`) ? 0 : 1) - (owned(`emote:${b.id}`) ? 0 : 1) || R[a.rarity] - R[b.rarity]);
  const seg = wheel.map((id, i) => {
    const e = emoteOf(id);
    const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
    return `<button class="wheel-slot${S.wheelSel === i ? ' sel' : ''}${e ? '' : ' empty'}" data-i="${i}" style="left:${50 + Math.cos(a) * 38}%;top:${50 + Math.sin(a) * 38}%">
      ${e && S.emoteShots[e.id] ? `<img src="${S.emoteShots[e.id]}" alt="">` : ''}<span>${e ? esc(e.name) : '+'}</span></button>`;
  }).join('');
  $('cos-list').innerHTML = `
    <div class="emote-wrap">
      <div class="emote-wheel"><div class="wheel-ring"></div>${seg}<div class="wheel-hub"><b>B</b><small>im Spiel</small></div></div>
      <p class="muted small" style="text-align:center">Platz im Rad antippen, dann ein Emote wählen. Im Spiel <b>B</b> gedrückt halten, mit der Maus wählen, loslassen.</p>
    </div>
    <div class="cos-set"><h4><b>Emotes</b> <span>· ${list.length}</span></h4><div class="cos-grid">${list.map((e, n) => {
      const locked = !owned(`emote:${e.id}`);
      const [c1, c2] = EMOTE_CARD[e.rarity] || EMOTE_CARD.Normal;
      const shot = S.emoteShots[e.id];
      return `<button class="cos-card tilt emote-card rar-${esc(e.rarity)}${wheel.includes(e.id) ? ' on' : ''}${locked ? ' locked' : ''}" style="--c1:${c1};--c2:${c2};animation-delay:${Math.min(n, 24) * 22}ms" data-emote="${esc(e.id)}">
        <div class="cos-name">${esc(e.name)}</div>
        <div class="cos-shot">${shot ? `<img src="${shot}" alt="">` : '<div class="loading"></div>'}<span class="play">▶</span></div>
        <div class="cos-foot"><span class="rarity" data-r="${esc(e.rarity)}">${esc(e.rarity)}</span>${locked ? priceTag(entryOf(itemByKey(`emote:${e.id}`))) : '<span class="slot-tag">Emote</span>'}</div>
        <span class="worn">RAD</span>${locked ? '<span class="lock">🔒</span>' : ''}</button>`;
    }).join('')}</div></div>`;
  $$('.wheel-slot', $('cos-list')).forEach((b) => b.addEventListener('click', () => {
    const i = Number(b.dataset.i);
    S.wheelSel = S.wheelSel === i ? null : i;
    renderEmotes();
  }));
  $$('.emote-card', $('cos-list')).forEach((card) => card.addEventListener('click', async () => {
    const e = emoteOf(card.dataset.emote);
    sfx('emote');
    QViewer.playEmote(e, { forever: true });
    if (!owned(`emote:${e.id}`)) { if (S.wheelSel !== null && S.wheelSel !== undefined) toast(`${e.name} gibt es im Shop`); return; }
    if (S.wheelSel === null || S.wheelSel === undefined) return;
    const next = wheel.map((x) => (x === e.id ? '' : x));
    next[S.wheelSel] = e.id;
    S.wheelSel = null;
    S.config = await call('config:set', { emoteWheel: next });
    toast(`${e.name} liegt jetzt im Emote-Rad`, 'ok');
    renderEmotes();
  }));
  $('cos-sel').textContent = 'Emote-Rad';
  $('cos-sel-sub').textContent = 'Wird beim Spielstart an die Mod übergeben';
  $('btn-cos-save').disabled = true;
}

function makeEmoteShots() { observeShots(); }


// Vorschau eines Sets: höchstens ein Teil pro Platz (sonst überlagert sich alles)
function onePerSlot(ids) {
  const seen = new Set();
  return ids.filter((id) => { const sl = (defOf(id) || {}).slot; if (!sl || seen.has(sl)) return false; seen.add(sl); return true; });
}

// ---------- Shop & Q-Coins ----------
const CAPE_CARD = { Animiert: ['#1a1405', '#ffc62e'], qeeker: ['#101012', '#ffffff'], Logo: ['#121214', '#d9d9de'], Muster: ['#0f1824', '#5cc8ff'],
  Saison: ['#0f2a3d', '#ffffff'], Farben: ['#18181b', '#c9c9d1'], Team: ['#1a0b2e', '#a05cff'] };
const itemByKey = (key) => (S.shop ? S.shop.items.find((i) => i.key === key) : null);
function owned(key) {
  const it = itemByKey(key);
  if (!it) return true;                       // eigene Capes etc.
  if (it.price === 0 && !it.exclusive) return true;
  return !!(S.me && S.me.owned.includes(key));
}
function todayPrice(key) {
  const d = S.shop && S.shop.today.find((x) => x.key === key);
  const it = itemByKey(key);
  return d ? { price: d.price, old: d.oldPrice } : { price: it ? it.price : 0, old: null };
}
function bundlePrice(b) {
  const ownedValue = b.items.filter((k) => S.me && S.me.owned.includes(k)).reduce((s, k) => s + (itemByKey(k)?.price || 0), 0);
  return Math.max(0, Math.round((b.price * (1 - ownedValue / b.fullPrice)) / 10) * 10);
}
const coinHtml = '<span class="coin"></span>';
function priceTag(entry) {
  if (entry.owned) return '<span class="price owned">✓ Besitzt</span>';
  if (entry.exclusive) return '<span class="price excl">Exklusiv</span>';
  if (!entry.price) return '<span class="price free">Gratis</span>';
  return `<span class="price">${coinHtml}${entry.price.toLocaleString('de-DE')}${entry.old ? ` <s>${entry.old.toLocaleString('de-DE')}</s>` : ''}</span>`;
}

async function refreshMe() {
  S.me = await call('shop:me').catch(() => null);
  renderCoins();
}
let shownCoins = null;
function renderCoins() {
  const el = $('coin-amount');
  const target = S.me ? S.me.coins : null;
  $('coins').classList.toggle('ready', !!(S.me && S.me.dailyReady));
  if (target === null) { el.textContent = '–'; return; }
  if (shownCoins === null || shownCoins === target) { shownCoins = target; el.textContent = target.toLocaleString('de-DE'); return; }
  const from = shownCoins, t0 = performance.now();
  shownCoins = target;
  $('coins').classList.remove('bump'); void $('coins').offsetWidth; $('coins').classList.add('bump');
  const step = (now) => {                        // Coins zählen weich hoch/runter
    const k = Math.min(1, (now - t0) / 700);
    el.textContent = Math.round(from + (target - from) * (1 - (1 - k) ** 3)).toLocaleString('de-DE');
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// Eintrag für eine Karte bauen
function entryOf(item) {
  const tp = todayPrice(item.key);
  const own = owned(item.key);
  const def = item.type === 'cosmetic' ? defOf(item.id) : null;
  const preset = item.type === 'cape' ? S.presets.find((p) => p.id === item.id) : null;
  return {
    kind: 'item', key: item.key, type: item.type, id: item.id, name: item.name, rarity: item.rarity, category: item.category,
    card: def ? def.card : item.type === 'emote' ? (EMOTE_CARD[item.rarity] || EMOTE_CARD.Normal) : CAPE_CARD[item.category] || ['#141416', '#ffffff'], image: preset ? preset.image : null,
    price: tp.price, old: own ? null : tp.old, owned: own, exclusive: item.exclusive && !own,
  };
}
function entryOfBundle(b) {
  const first = defOf((b.items[0] || '').split(':')[1]) || {};
  const own = b.items.every((k) => owned(k));
  return { kind: 'bundle', key: b.id, id: b.id, name: b.name, rarity: 'Legendär', category: 'Set', card: first.card || ['#141416', '#ffffff'],
    price: bundlePrice(b), old: own ? null : b.fullPrice, owned: own, exclusive: false, items: b.items };
}

function shopCard(e, i = 0) {
  const [c1, c2] = e.card;
  let shot;
  if (e.type === 'cape') shot = '<canvas width="160" height="256"></canvas>';
  else if (e.kind === 'bundle') shot = S.setShots[e.key] ? `<img src="${S.setShots[e.key]}" alt="">` : '<div class="loading"></div>';
  else if (e.type === 'emote') shot = (S.emoteShots[e.id] ? `<img src="${S.emoteShots[e.id]}" alt="">` : '<div class="loading"></div>') + '<span class="play">▶</span>';
  else shot = S.shots[e.id] ? `<img src="${S.shots[e.id]}" alt="">` : '<div class="loading"></div>';
  const sale = e.old && !e.owned ? `<span class="sale">-${Math.round((1 - e.price / e.old) * 100)}%</span>` : '';
  const vars = e.kind === 'item' ? variantsOf(e.key).length : 0;
  const badge = e.owned ? '<span class="card-badge own">✓ Besitzt</span>' : vars ? `<span class="card-badge">+${vars} ${vars === 1 ? 'Variante' : 'Varianten'}</span>` : '';
  const label = e.kind === 'bundle' ? `${e.items.length} Teile` : e.type === 'cape' ? 'Cape' : e.type === 'emote' ? 'Emote' : (SLOTS[(defOf(e.id) || {}).slot] || '');
  return `<div class="cos-card shop-card tilt rar-${esc(e.rarity)}" role="button" tabindex="0" style="--c1:${c1};--c2:${c2};animation-delay:${Math.min(i, 24) * 22}ms" data-key="${esc(e.key)}" data-kind="${e.kind}">
    ${sale}${badge}<button class="wish${isWished(e.key) ? ' on' : ''}" data-wish="${esc(e.key)}" title="Merken"><svg viewBox="0 0 24 24"><path d="M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z"/></svg></button>
    <div class="cos-shot">${shot}</div>
    <div class="card-info"><div class="cos-name">${esc(e.name)}</div>
      <div class="cos-foot"><span class="rar-line"><i class="dot" data-r="${esc(e.rarity)}"></i>${esc(e.rarity)} <em>· ${esc(label)}</em></span>${priceTag(e)}</div></div></div>`;
}
function wireCards(root, list) {
  $$('.shop-card', root).forEach((card) => {
    const e = list.find((x) => x.key === card.dataset.key);
    if (e.type === 'cape') drawCape(card.querySelector('canvas'), e.image);
    card.addEventListener('click', (ev) => {
      const w = ev.target.closest('.wish');
      if (w) {
        ev.stopPropagation();
        w.classList.toggle('on'); w.classList.remove('pop'); void w.offsetWidth; w.classList.add('pop');
        toggleWish(e.key).then(() => { if (S.shopTab === 'wish') renderShopList(); else renderShopSide(); });
        return;
      }
      openDetail(e);
    });
    card.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') openDetail(e); });
  });
}

let heroTimer = null, resetTimer = null;
function stopShopTimers() { clearInterval(heroTimer); clearInterval(resetTimer); heroTimer = resetTimer = null; }

function openShop() {
  if (!S.shop) { $('shop-list').innerHTML = '<div class="empty">Shop konnte nicht geladen werden.</div>'; return; }
  mountViewer('shop');
  QViewer.setAutoRotate(true);
  renderHero(S.heroIdx);
  renderDaily();
  renderShopList();
  makeSetShots();
  stopShopTimers();
  heroTimer = setInterval(() => renderHero(S.heroIdx + 1), 7000);
  const tick = () => {
    const ms = Math.max(0, S.shop.resetAt - Date.now());
    const h = Math.floor(ms / 3.6e6), m = Math.floor((ms % 3.6e6) / 6e4), s = Math.floor((ms % 6e4) / 1000);
    $('shop-reset').textContent = `Neue Angebote in ${h}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  };
  tick(); resetTimer = setInterval(tick, 1000);
}

function renderHero(idx) {
  const feats = S.shop.featured.map((id) => S.shop.bundles.find((b) => b.id === id)).filter(Boolean);
  if (!feats.length) return;
  S.heroIdx = (idx + feats.length) % feats.length;
  const b = feats[S.heroIdx];
  const e = entryOfBundle(b);
  const ids = onePerSlot(b.items.map((k) => k.split(':')[1]));
  $('shop-hero').style.setProperty('--hero-c', e.card[1]);
  const info = $('hero-info');
  info.classList.remove('swap'); void info.offsetWidth; info.classList.add('swap');
  info.innerHTML = `<div class="eyebrow">EMPFOHLEN · SET</div><h2>${esc(b.name)}</h2>
    <p>${esc(ids.map((id) => (defOf(id) || {}).name).filter(Boolean).join(' · '))}</p>
    <div class="row">${priceTag(e)}<button class="btn primary" id="hero-open">${e.owned ? 'Ansehen' : 'Jetzt holen'}</button></div>`;
  $('hero-open').addEventListener('click', () => openDetail(e));
  $('hero-dots').innerHTML = feats.map((_, i) => `<button class="${i === S.heroIdx ? 'on' : ''}" data-i="${i}"></button>`).join('');
  $$('#hero-dots button').forEach((d) => d.addEventListener('click', () => { renderHero(Number(d.dataset.i)); clearInterval(heroTimer); heroTimer = setInterval(() => renderHero(S.heroIdx + 1), 7000); }));
  if (S.page === 'shop' && !$('modal').classList.contains('open')) {
    QViewer.update({ skin: activeSkin(), slim: S.account.slim, cape: null, defs: S.defs, cosmetics: ids, thinCape: S.config.thinCape !== false });
    QViewer.pop();
  }
}

function renderDaily() {
  const list = S.shop.today.map((d) => entryOf(itemByKey(d.key))).filter(Boolean);
  $('shop-daily').innerHTML = list.map(shopCard).join('');
  wireCards($('shop-daily'), list);
}

// ---------- Shop durchsuchen: Kategorien links, Raster rechts ----------
const SHOP_CATS = [
  ['all', 'Alle', 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z'],
  ['wish', 'Merkliste', 'M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.6-7 10-7 10z'],
  ['sets', 'Sets', 'M4 8l8-4 8 4-8 4zM4 12l8 4 8-4M4 16l8 4 8-4'],
  ['emotes', 'Emotes', 'M12 4a2 2 0 1 0 0 .1M12 7v6M12 9l-5-3M12 9l5 3M12 13l-3 7M12 13l3 7'],
  ['capes', 'Capes', 'M7 3h10l-.6 2.5L19 21l-3.5-1.6L12 21l-3.5-1.6L5 21 7.6 5.5z'],
  ['wings', 'Flügel', 'M12 8c-3-4-8-4-9 0 2 0 3 2 4 4-1 2 0 4 2 4 1-2 2-5 3-8zM12 8c3-4 8-4 9 0-2 0-3 2-4 4 1 2 0 4-2 4-1-2-2-5-3-8z'],
  ['aura', 'Auren', 'M12 3v3M12 18v3M3 12h3M18 12h3M6 6l2 2M16 16l2 2M6 18l2-2M16 8l2-2'],
  ['hat', 'Hüte', 'M4 16h16M6 16c0-5 2.5-9 6-9s6 4 6 9'],
  ['bandana', 'Bandanas', 'M4 10h16v3H4zM18 13l2 5M16 13l1 5'],
  ['head', 'Kopf-Tiere', 'M12 4a4 4 0 0 0-4 4v2H7l1 10h8l1-10h-1V8a4 4 0 0 0-4-4zM9 8h.1M15 8h.1'],
  ['pet', 'Pets', 'M8 9a2 2 0 1 0 0-.1M16 9a2 2 0 1 0 0-.1M6 15c1.5 3 10.5 3 12 0'],
  ['buddy', 'Buddys', 'M5 14h10l3-4h2v5l-2 3H6zM7 18v3M15 18v3'],
  ['back', 'Rücken', 'M8 6h8l1 14H7zM10 6V4h4v2'],
  ['suit', 'Anzüge', 'M8 4l4 2 4-2 4 4-3 2v10H7V10L4 8z'],
  ['overlay', 'Overlays', 'M8 3h8v18H8zM5 7l3 1M19 7l-3 1M5 17l3-1M19 17l-3-1'],
  ['shoes', 'Schuhe', 'M4 15V9l5 1 3 4 8 1v3H4z'],
  ['shield', 'Schilde', 'M12 3 5 6v6c0 4 3 7 7 9 4-2 7-5 7-9V6z'],
  ['effect', 'Effekte', 'M12 3l2 6 6 .5-4.6 3.8 1.6 6L12 16l-5 3.3 1.6-6L4 9.5 10 9z'],
  ['hand', 'Hand', 'M14 3l7 7-9 9-4 1 1-4zM6 18l-3 3'],
  ['face', 'Gesicht', 'M4 10h16v4H4zM9 10v4M15 10v4'],
];
const isWished = (key) => (S.config.wishlist || []).includes(key);
async function toggleWish(key) {
  const set = new Set(S.config.wishlist || []);
  set.has(key) ? set.delete(key) : set.add(key);
  S.config = await call('config:set', { wishlist: [...set] });
}
const variantsOf = (key) => S.shop.items.filter((i) => i.base === key);
function shopEntries(cat) {
  if (cat === 'sets') return S.shop.bundles.map(entryOfBundle);
  const items = S.shop.items.filter((i) => {
    if (cat === 'wish') return isWished(i.key);
    if (i.base) return false;                                  // Varianten zeigt die Detailansicht
    if (cat === 'all') return true;
    if (cat === 'capes') return i.type === 'cape';
    if (cat === 'emotes') return i.type === 'emote';
    return i.type === 'cosmetic' && i.slot === cat;
  });
  const list = items.map(entryOf);
  if (cat === 'wish') list.push(...S.shop.bundles.filter((b) => isWished(b.id)).map(entryOfBundle));
  return list;
}
function renderShopSide() {
  const count = (k) => shopEntries(k).length;
  $('shop-side').innerHTML = SHOP_CATS.map(([k, label, path]) => {
    const n = count(k);
    if (!n && !['all', 'wish'].includes(k)) return '';
    return `<button class="side-cat${S.shopTab === k ? ' on' : ''}" data-k="${k}"><svg viewBox="0 0 24 24"><path d="${path}"/></svg><span>${label}</span><b>${n}</b></button>`;
  }).join('');
  $$('#shop-side .side-cat').forEach((b) => b.addEventListener('click', () => { S.shopTab = b.dataset.k; renderShopList(); $('shop-list').scrollIntoView({ behavior: 'smooth', block: 'nearest' }); }));
}
function renderShopList() {
  if (!['all', 'wish', 'sets', 'capes', 'emotes', ...Object.keys(SLOTS)].includes(S.shopTab)) S.shopTab = 'all';
  renderShopSide();
  $('shop-cat-title').textContent = (SHOP_CATS.find((c) => c[0] === S.shopTab) || [0, 'Alle'])[1];
  const q = ($('shop-search').value || '').trim().toLowerCase();
  let list = shopEntries(S.shopTab).filter((e) => !q || e.name.toLowerCase().includes(q) || String(e.category).toLowerCase().includes(q));
  const sort = $('shop-sort').value;
  const R = { Normal: 0, Selten: 1, Episch: 2, Legendär: 3, Mythisch: 4, Exklusiv: 5 };
  list.sort((x, y) => (x.owned - y.owned) || (sort === 'name' ? x.name.localeCompare(y.name, 'de')
    : sort === 'price-asc' ? (x.price || 0) - (y.price || 0) : sort === 'price-desc' ? (y.price || 0) - (x.price || 0)
      : (R[y.rarity] || 0) - (R[x.rarity] || 0) || (y.price || 0) - (x.price || 0)));
  $('shop-list').innerHTML = list.map(shopCard).join('') || `<div class="empty">${S.shopTab === 'wish' ? 'Noch nichts gemerkt – tipp bei einem Item aufs Herz.' : 'Nichts gefunden.'}</div>`;
  wireCards($('shop-list'), list);
}
$('shop-search').addEventListener('input', () => renderShopList());
$('shop-sort').addEventListener('change', () => renderShopList());

function makeSetShots() { observeShots(); }

// ---------- Detail-Ansicht mit 3D und Kaufen ----------
function openModal(html, cls = '') {
  const card = $('modal-card');
  card.className = `modal-card glass ${cls}`;
  card.innerHTML = html;
  $('modal').classList.remove('hidden');
  $('modal').classList.add('open');
}
function closeModal() {
  QViewer.stopEmote(false);
  QViewer.setControls({});
  $('modal').classList.add('hidden');
  $('modal').classList.remove('open');
  $('modal-card').className = 'modal-card glass';
  if (S.page === 'play') openPlay(); else if (['skins', 'capes', 'cosmetics', 'shop'].includes(S.page)) { mountViewer(S.page); S.page === 'shop' ? renderHero(S.heroIdx) : viewerFor(S.page); }
}
$('modal').addEventListener('click', (e) => { if (e.target.id === 'modal' && $('modal').classList.contains('open')) closeModal(); });

function openDetail(e) {
  const isCape = e.type === 'cape';
  const ids = e.kind === 'bundle' ? onePerSlot(e.items.map((k) => k.split(':')[1])) : (e.type === 'cosmetic' ? [e.id] : []);
  const rows = e.kind === 'bundle' ? e.items.map((k) => {
    const it = itemByKey(k);
    return `<div><span>${esc(it ? it.name : k)}</span><span class="muted">${owned(k) ? '✓' : `${(it?.price || 0).toLocaleString('de-DE')}`}</span></div>`;
  }).join('') : '';
  const baseKey = e.kind === 'item' ? ((itemByKey(e.key) || {}).base || e.key) : null;
  const fam = baseKey ? [itemByKey(baseKey), ...variantsOf(baseKey)].filter(Boolean) : [];
  const isEmote = e.type === 'emote';
  const sub = e.kind === 'bundle' ? `Set · spare ${(e.old - e.price).toLocaleString('de-DE')} Q-Coins` : isCape ? `Cape · ${e.category}` : isEmote ? 'Emote · im Spiel mit B' : `${SLOTS[(defOf(e.id) || {}).slot] || ''} · ${e.category}`;
  openModal(`
    <div class="detail-stage" style="--hero-c:${e.card[1]}"><div class="viewer-slot"></div></div>
    <div class="detail-info">
      <span class="rarity" data-r="${esc(e.rarity)}" style="align-self:flex-start">${esc(e.rarity)}</span>
      <h3>${esc(e.name)}</h3><p class="muted">${esc(sub)}</p>
      ${rows ? `<div class="detail-list">${rows}</div>` : ''}
      ${isCape ? '<div class="seg" id="det-mode" style="align-self:flex-start"><button data-v="cape" class="on">Cape</button><button data-v="elytra">Elytra</button></div>' : ''}
      ${fam.length > 1 ? `<div class="variants"><span class="muted small">Varianten</span><div>${fam.map((it) => { const d = defOf(it.id) || {}; const c = d.card || ['#222', '#fff']; return `<button class="var-dot${it.key === e.key ? ' on' : ''}" data-vkey="${esc(it.key)}" title="${esc(it.name)}" style="--a:${c[0]};--b:${c[1]}">${owned(it.key) ? '<i>✓</i>' : ''}</button>`; }).join('')}</div></div>` : ''}
      <div class="row">${priceTag(e)}</div>
      <div class="row end"><button class="btn ghost" id="det-close">Schließen</button>
        ${e.owned ? `<button class="btn primary" id="det-wear">${isEmote ? 'Zum Emote-Rad' : 'Anziehen'}</button>` : e.exclusive ? '' : `<button class="btn primary" id="det-buy">${e.price ? 'Kaufen' : 'Holen'}</button>`}</div>
    </div>`, 'detail');
  const slot = document.querySelector('#modal-card .viewer-slot');
  QViewer.mount(slot);
  QViewer.setAutoRotate(true);
  const show = (elytra) => QViewer.update({ skin: activeSkin(), slim: S.account.slim, cape: isCape ? e.image : null, elytra, defs: S.defs, cosmetics: ids, thinCape: S.config.thinCape !== false });
  show(false);
  if (isEmote) { QViewer.setAutoRotate(false); QViewer.turn(-0.45); QViewer.playEmote(emoteOf(e.id), { forever: true }); }
  const sl = ids.map((id) => (defOf(id) || {}).slot);
  if (!isEmote) QViewer.turn(isCape || sl.some((x) => ['wings', 'back'].includes(x)) ? Math.PI * 0.82 : sl.includes('hand') ? 0.9 : -0.5);
  if (isCape) $('det-mode').addEventListener('click', (ev) => {
    const b = ev.target.closest('button'); if (!b) return;
    $$('#det-mode button').forEach((x) => x.classList.toggle('on', x === b));
    show(b.dataset.v === 'elytra');
  });
  $('det-close').addEventListener('click', closeModal);
  $$('#modal-card .var-dot').forEach((b) => b.addEventListener('click', () => { const it = itemByKey(b.dataset.vkey); if (it && it.key !== e.key) openDetail(entryOf(it)); }));
  const buyBtn = $('det-buy');
  if (buyBtn) buyBtn.addEventListener('click', () => buy(e, buyBtn));
  const wear = $('det-wear');
  if (wear) wear.addEventListener('click', () => wearEntry(e));
}

async function buy(e, btn) {
  if (!S.me) return toast('Shop ist gerade nicht erreichbar (Cape-Server prüfen).', 'error');
  if (e.price > S.me.coins) return toast(`Dir fehlen ${(e.price - S.me.coins).toLocaleString('de-DE')} Q-Coins.`, 'error');
  btn.disabled = true; btn.textContent = 'Kaufe …';
  try {
    const res = await call('shop:buy', e.kind === 'bundle' ? { bundle: e.id } : { key: e.key });
    S.me = res; renderCoins();
    sfx('buy');
    confetti(btn);
    toast(`${e.name} gehört jetzt dir!`, 'ok');
    if (S.page === 'shop') { renderDaily(); renderShopList(); }
    if (S.page === 'capes') renderCapes();
    if (S.page === 'cosmetics') renderCosmetics();
    setTimeout(() => openDetail({ ...e, owned: true, old: null }), 350);
  } catch (err) {
    btn.disabled = false; btn.textContent = 'Kaufen';
    toast(errMsg(err), 'error');
  }
}

async function wearEntry(e) {
  if (e.type === 'emote') { closeModal(); S.cosFilter = 'Emotes'; showPage('cosmetics'); return; }
  try {
    if (e.type === 'cape') {
      await call('cape:apply', { preset: e.id });
      S.current = e.image;
    } else {
      const ids = e.kind === 'bundle' ? e.items.map((k) => k.split(':')[1]) : [e.id];
      let next = [...S.equipped];
      for (const id of ids) { const slot = (defOf(id) || {}).slot; next = [...next.filter((x) => (defOf(x) || {}).slot !== slot), id]; }
      S.equipped = await call('cosmetics:set', { equipped: next });
      S.draft = [...S.equipped];
    }
    toast(`${e.name} angezogen`, 'ok');
    sfx('equip');
    QViewer.pop();
  } catch (err) { toast(errMsg(err), 'error'); }
}

// ---------- Coins-Dialog mit wöchentlicher Belohnung ----------
function waitText(ms) {
  const d = Math.floor(ms / 864e5), h = Math.floor((ms % 864e5) / 3.6e6), m = Math.floor((ms % 3.6e6) / 6e4);
  return d ? `${d} ${d === 1 ? 'Tag' : 'Tagen'} ${h} Std.` : h ? `${h} Std. ${m} Min.` : `${Math.max(1, m)} Min.`;
}
function openCoins() {
  sfx('click');
  if (!S.me) return toast('Shop ist gerade nicht erreichbar (Cape-Server prüfen).', 'error');
  const ready = S.me.dailyReady;
  const wait = Math.max(0, S.me.nextDaily - Date.now());
  const daily = (S.shop && S.shop.currency.daily) || 50;
  openModal(`<h3>Q-Coins</h3>
    <div class="chest" id="chest">🎁</div>
    <p style="text-align:center"><span class="price" style="font-size:18px">${coinHtml}${S.me.coins.toLocaleString('de-DE')}</span></p>
    <p class="muted" style="text-align:center">${ready ? `Deine Wochen-Belohnung ist bereit: <b>${daily} Q-Coins</b>` : `Nächste Wochen-Belohnung in ${waitText(wait)}`}</p>
    <p class="muted" style="text-align:center;font-size:12px;margin-top:-6px">Einmal pro Woche ${daily} Q-Coins gratis abholen</p>
    <div class="row end"><button class="btn ghost" id="c-close">Schließen</button>
      <button class="btn" id="c-buy">Coins kaufen</button>
      <button class="btn primary" id="c-claim" ${ready ? '' : 'disabled'}>Abholen</button></div>`);
  $('c-close').addEventListener('click', closeModal);
  $('c-buy').addEventListener('click', () => {
    sfx('click');
    if (S.config.shopUrl) api.send('open:external', S.config.shopUrl);
    else toast('Coins kaufen kommt bald – trag in den Einstellungen deinen Store-Link ein.');
  });
  $('c-claim').addEventListener('click', async (ev) => {
    const btn = ev.currentTarget;
    btn.disabled = true;
    try {
      S.me = await call('shop:daily');
      $('chest').classList.add('open');
      sfx('chest'); setTimeout(() => sfx('coins'), 180);
      confetti(btn);
      renderCoins();
      toast(`+${daily} Q-Coins!`, 'ok');
      setTimeout(closeModal, 900);
    } catch (err) { toast(errMsg(err), 'error'); btn.disabled = false; }
  });
}
$('coins').addEventListener('click', openCoins);

// ---------- Konfetti ----------
function confetti(from) {
  const cv = $('confetti');
  const ctx = cv.getContext('2d');
  const rect = (from || document.body).getBoundingClientRect();
  cv.width = innerWidth; cv.height = innerHeight;
  const ox = rect.left + rect.width / 2, oy = rect.top + rect.height / 2;
  const cols = ['#ffd228', '#ffffff', getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#ffd228', '#ffb02e', '#fff3a8'];
  const ps = Array.from({ length: 90 }, () => ({ x: ox, y: oy, vx: (Math.random() - 0.5) * 14, vy: -Math.random() * 13 - 3, r: Math.random() * 360,
    vr: (Math.random() - 0.5) * 20, s: 4 + Math.random() * 6, c: cols[Math.floor(Math.random() * cols.length)], life: 1 }));
  const t0 = performance.now();
  const step = (now) => {
    ctx.clearRect(0, 0, cv.width, cv.height);
    let alive = false;
    for (const p of ps) {
      p.vy += 0.42; p.vx *= 0.99; p.x += p.vx; p.y += p.vy; p.r += p.vr; p.life -= 0.012;
      if (p.life <= 0) continue;
      alive = true;
      ctx.save(); ctx.globalAlpha = Math.max(0, p.life); ctx.translate(p.x, p.y); ctx.rotate(p.r * Math.PI / 180);
      ctx.fillStyle = p.c; ctx.fillRect(-p.s / 2, -p.s / 4, p.s, p.s / 2); ctx.restore();
    }
    if (alive && now - t0 < 3000) requestAnimationFrame(step); else ctx.clearRect(0, 0, cv.width, cv.height);
  };
  requestAnimationFrame(step);
}

// ---------- 3D-Neigen der Karten ----------
let tiltEl = null;
document.addEventListener('pointermove', (ev) => {
  const el = ev.target.closest && ev.target.closest('.tilt');
  if (tiltEl && tiltEl !== el) { tiltEl.classList.remove('tilting'); tiltEl = null; }
  if (!el || document.body.classList.contains('no-anim')) return;
  const r = el.getBoundingClientRect();
  const x = (ev.clientX - r.left) / r.width, y = (ev.clientY - r.top) / r.height;
  el.style.setProperty('--ry', `${(x - 0.5) * 14}deg`);
  el.style.setProperty('--rx', `${(0.5 - y) * 12}deg`);
  el.style.setProperty('--mx', `${x * 100}%`);
  el.style.setProperty('--my', `${y * 100}%`);
  el.classList.add('tilting');
  tiltEl = el;
});
document.addEventListener('pointerleave', () => { if (tiltEl) { tiltEl.classList.remove('tilting'); tiltEl = null; } });

// ---------- Server ----------
async function pingAll() {
  await Promise.all(S.config.servers.map(async (s) => { S.ping[s.address] = await call('server:ping', { address: s.address }).catch(() => ({ online: false })); }));
  renderPlay();
  if (S.page === 'servers') renderServers();
}

function renderServers() {
  const list = $('server-list');
  list.innerHTML = S.config.servers.length ? S.config.servers.map((s, i) => {
    const p = S.ping[s.address];
    const status = !p ? '<span class="spinner" style="display:inline-block;width:12px;height:12px"></span>'
      : p.online ? '<span class="dot on"></span>' : p.online === false ? '<span class="dot off"></span>' : '';
    return `<div class="glass server" style="animation-delay:${i * 40}ms" data-i="${i}">
      <div class="server-icon">${p && p.favicon ? `<img src="${p.favicon}" alt="">` : esc(s.name.charAt(0).toUpperCase())}</div>
      <div class="server-info"><div class="server-name">${esc(s.name)} ${status}</div>
        <div class="server-motd">${esc(p ? (p.online ? p.motd : p.note || 'Server ist offline oder nicht erreichbar') : 'Status wird geladen …')}</div>
        <div class="server-meta"><span>${esc(s.address)}</span>${p && p.online ? `<span>${p.players.online}/${p.players.max} Spieler</span><span>${p.ping} ms</span><span>${esc(p.version)}</span>` : ''}</div></div>
      <button class="btn primary" data-act="join">Beitreten</button><button class="btn ghost danger small-btn" data-act="del" title="Entfernen">✕</button></div>`;
  }).join('') : '<div class="empty">Noch keine Server gespeichert.</div>';
  $$('.server', list).forEach((row) => row.addEventListener('click', async (e) => {
    const s = S.config.servers[Number(row.dataset.i)];
    if (e.target.dataset.act === 'join') startGame(s.address);
    if (e.target.dataset.act === 'del' && await confirmBox('Server entfernen?', s.name)) {
      S.config = await call('config:set', { servers: S.config.servers.filter((x) => x !== s) });
      renderServers(); renderPlay();
    }
  }));
}
$('btn-srv-refresh').addEventListener('click', () => { S.ping = {}; renderServers(); pingAll(); });
$('add-server').addEventListener('submit', async (e) => {
  e.preventDefault();
  const name = $('srv-name').value.trim();
  const address = $('srv-address').value.trim().replace(/\s/g, '');
  if (!name || !address) return;
  S.config = await call('config:set', { servers: [...S.config.servers, { name, address }] });
  $('srv-name').value = ''; $('srv-address').value = '';
  renderServers(); renderPlay(); pingAll();
  toast(`${name} hinzugefügt`, 'ok');
});

// ---------- Einstellungen ----------
function renderSettings() {
  const c = S.config;
  renderSwatches();
  $('set-animations').checked = c.animations !== false;
  $('set-memory').value = c.memory; $('mem-value').textContent = `${c.memory} GB`;
  $('set-width').value = c.width; $('set-height').value = c.height;
  $('set-fullscreen').checked = !!c.fullscreen;
  $('set-thincape').checked = c.thinCape !== false;
  $('set-sounds').checked = c.sounds !== false;
  $('set-volume').value = c.soundVolume ?? 60;
  $('set-jvm').value = c.jvmArgs || '';
  $('set-boost').checked = c.fpsBoost !== false;
  $('set-java').value = c.javaPath || '';
  $('set-after').value = c.afterLaunch || 'keep';
  $('set-snapshots').checked = !!c.showSnapshots;
  $('set-capeapi').value = c.capeApi;
  $('set-shopurl').value = c.shopUrl || '';
}
$('set-memory').addEventListener('input', (e) => { $('mem-value').textContent = `${e.target.value} GB`; });
$('set-animations').addEventListener('change', (e) => document.body.classList.toggle('no-anim', !e.target.checked));
$('btn-save-settings').addEventListener('click', async () => {
  const capeApi = $('set-capeapi').value.trim().replace(/\/+$/, '');
  if (capeApi && !/^https?:\/\//.test(capeApi)) return toast('Cape-Server muss mit http:// oder https:// anfangen.', 'error');
  S.config = await call('config:set', {
    animations: $('set-animations').checked, memory: Number($('set-memory').value),
    width: Number($('set-width').value), height: Number($('set-height').value), fullscreen: $('set-fullscreen').checked, thinCape: $('set-thincape').checked, sounds: $('set-sounds').checked, soundVolume: Number($('set-volume').value),
    fpsBoost: $('set-boost').checked, jvmArgs: $('set-jvm').value.trim(), javaPath: $('set-java').value.trim(), afterLaunch: $('set-after').value,
    showSnapshots: $('set-snapshots').checked, capeApi: capeApi || 'https://qeekers-api.qeekers.workers.dev',
    shopUrl: /^https:\/\//.test($('set-shopurl').value.trim()) ? $('set-shopurl').value.trim() : '',
  });
  S.versions = null;
  renderSettings();
  toast('Einstellungen gespeichert', 'ok');
});

// Live-Einstellungen vom Server (vom Owner im Web-Menü gesetzt): News-Banner + Links
async function loadLiveConfig() {
  try {
    const api = S.config.capeApi;
    if (!api) return;
    const c = await fetch(`${api}/config`, { cache: 'no-store' }).then((r) => (r.ok ? r.json() : {}));
    if (c.discordUrl) S.config.discordUrl = c.discordUrl;
    if (c.shopUrl) S.config.shopUrl = c.shopUrl;
    const el = $('news-live');
    if (el && c.news && c.news.trim()) { el.textContent = c.news.trim(); el.classList.remove('hidden'); }
    else if (el) el.classList.add('hidden');
  } catch { /* offline – dann eben ohne Live-News */ }
}

// ---------- Start ----------
(async function init() {
  $$('.qlogo').forEach((el) => { el.innerHTML = logoSvg(); });
  S.config = await call('config:get');
  applyAccent(S.config.accent || '#ffffff');
  document.body.classList.toggle('no-anim', S.config.animations === false);
  loadLiveConfig(); // News-Text und Links, die der Owner im Web-Menü setzt
  movePill();
  renderPlay();
  pingAll();
  const minSplash = new Promise((r) => setTimeout(r, 1700)); // Logo-Animation ausspielen
  $('splash-text').textContent = 'Anmeldung wird geprüft …';
  S.user = await call('auth:restore').catch(() => null);
  if (S.user) { $('splash-text').textContent = `Willkommen zurück, ${S.user.name}`; await afterLogin(); } else showLogin('ready');
  await minSplash;
  $('splash').classList.add('leaving');
  setTimeout(() => $('splash').remove(), 600);
})();


// ---------- Admin: Coins geben/abziehen, Items verschenken ----------
function openAdmin() {
  if (!S.admin) { showPage('play'); return; }
  renderAdminPlayer();
  loadAdminLog();
  loadAdminUsers();
  call('update:check').then(renderUpdate).catch(() => {});
}
const COUNTRY_FLAG = (c) => (c && /^[A-Z]{2}$/.test(c) ? c.replace(/./g, (ch) => String.fromCodePoint(127397 + ch.charCodeAt(0))) : '🌐');
async function loadAdminUsers() {
  try {
    const res = await call('admin:users');
    const list = res.users || [];
    $('admin-users-count').textContent = `(${res.count || list.length})`;
    $('admin-users').innerHTML = list.length ? `<div class="admin-userlist">${list.map((u) => {
      const ago = u.last ? timeAgo(u.last) : '';
      return `<div class="admin-user${u.banned ? ' banned' : ''}">
        <span class="au-flag" title="${esc(u.country || '')}">${COUNTRY_FLAG(u.country)}</span>
        <span class="au-name">${esc(u.name)}${u.banned ? ' <span class="au-ban">gebannt</span>' : ''}</span>
        <span class="au-meta muted">${esc(ago)}${u.visits ? ` · ${u.visits}×` : ''}</span>
        <button class="btn ${u.banned ? 'ghost' : 'danger'} small-btn" data-ban="${esc(u.name)}" data-on="${u.banned ? 1 : 0}">${u.banned ? 'Entbannen' : 'Bannen'}</button>
      </div>`;
    }).join('')}</div>` : '<span class="muted">Noch niemand hat den Client benutzt.</span>';
    $$('[data-ban]', $('admin-users')).forEach((b) => b.addEventListener('click', () => toggleBan(b.dataset.ban, b.dataset.on === '1')));
  } catch { $('admin-users').textContent = 'Konnte nicht geladen werden.'; }
}
function timeAgo(ms) {
  const s = Math.max(0, Math.round((Date.now() - ms) / 1000));
  if (s < 60) return 'gerade eben';
  if (s < 3600) return `vor ${Math.floor(s / 60)} Min.`;
  if (s < 86400) return `vor ${Math.floor(s / 3600)} Std.`;
  return `vor ${Math.floor(s / 86400)} Tag(en)`;
}
async function toggleBan(name, isBanned) {
  if (!isBanned) {
    const reason = prompt(`Warum wird ${name} gebannt? (optional)`);
    if (reason === null) return;
    try { await call('admin:ban', { name, reason }); sfx('error'); toast(`${name} gebannt`, 'ok'); } catch (e) { return toast(errMsg(e), 'error'); }
  } else {
    try { await call('admin:unban', { name }); toast(`${name} entbannt`, 'ok'); } catch (e) { return toast(errMsg(e), 'error'); }
  }
  loadAdminUsers();
  loadAdminLog();
  if (S.adminPlayer && S.adminPlayer.name.toLowerCase() === name.toLowerCase()) { S.adminPlayer.banned = !isBanned; renderAdminPlayer(); }
}
async function loadAdminLog() {
  try {
    const log = await call('admin:log');
    const name = (k) => (itemByKey(k) || {}).name || k;
    $('admin-log').innerHTML = log.length ? log.slice(0, 12).map((e) => {
      const parts = [];
      if (e.coins) parts.push(`${e.coins > 0 ? '+' : ''}${e.coins.toLocaleString('de-DE')} Coins`);
      if (e.add && e.add.length) parts.push(`geschenkt: ${e.add.map(name).slice(0, 4).join(', ')}${e.add.length > 4 ? ' …' : ''}`);
      if (e.remove && e.remove.length) parts.push(`entfernt: ${e.remove.map(name).join(', ')}`);
      return `<div class="log-row"><b>${esc(e.to)}</b> <span>${esc(parts.join(' · ') || '–')}</span><time>${new Date(e.t).toLocaleString('de-DE', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })}</time></div>`;
    }).join('') : 'Noch keine Aktionen.';
  } catch { $('admin-log').textContent = '–'; }
}
function renderAdminPlayer() {
  const p = S.adminPlayer;
  const box = $('admin-player');
  if (!p) { box.innerHTML = '<div class="empty">Such einen Spieler, um ihm Coins zu geben oder etwas zu schenken.</div>'; return; }
  const items = S.shop ? S.shop.items : [];
  const group = (type) => items.filter((i) => i.type === type)
    .map((i) => `<option value="${esc(i.key)}" ${p.owned.includes(i.key) ? 'disabled' : ''}>${esc(i.name)}${i.exclusive ? ' (exklusiv)' : ''}${p.owned.includes(i.key) ? ' ✓' : ''}</option>`).join('');
  const bundles = S.shop ? S.shop.bundles.map((b) => `<option value="bundle:${esc(b.id)}">${esc(b.name)} (ganzes Set)</option>`).join('') : '';
  const owned = p.owned.map((k) => `<span class="chip owned-chip">${esc((itemByKey(k) || {}).name || k)}<button type="button" data-remove="${esc(k)}" title="Wegnehmen">×</button></span>`).join('');
  box.innerHTML = `
    <div class="glass admin-card pop-in">
      <div class="admin-head">
        <canvas class="admin-avatar" width="48" height="48" id="admin-avatar"></canvas>
        <div><h2>${esc(p.name)}${p.banned ? ' <span class="au-ban">gebannt</span>' : ''}</h2><p class="muted">${esc(p.uuid)}</p></div>
        <div class="admin-coins">${coinHtml}<b>${p.coins.toLocaleString('de-DE')}</b><span>Q-Coins</span></div>
        <button class="btn ${p.banned ? 'ghost' : 'danger'}" id="admin-ban">${p.banned ? 'Entbannen' : 'Bannen'}</button>
      </div>
      <h3>Coins</h3>
      <div class="admin-row">
        ${[1000, 10000, 100000, 1000000, 100000000].map((n) => `<button class="btn" data-coins="${n}">+${n >= 1e6 ? (n / 1e6) + ' Mio' : n.toLocaleString('de-DE')}</button>`).join('')}
        <input type="number" id="admin-amount" placeholder="Eigene Menge (bis 1 Mrd.)" step="1">
        <button class="btn primary" data-coins="custom">Geben</button>
        <button class="btn danger" data-coins="-custom">Abziehen</button>
      </div>
      <h3>Verschenken</h3>
      <div class="admin-row">
        <select class="field" id="admin-item"><option value="">Cape, Cosmetic oder Set wählen …</option>
          <optgroup label="Sets">${bundles}</optgroup><optgroup label="Capes">${group('cape')}</optgroup><optgroup label="Cosmetics">${group('cosmetic')}</optgroup></select>
        <button class="btn primary" id="admin-gift">Schenken</button>
      </div>
      <h3>Besitzt <span class="muted">(${p.owned.length})</span></h3>
      <div class="admin-owned">${owned || '<span class="muted">Noch nichts gekauft – kostenlose Capes hat jeder.</span>'}</div>
    </div>`;
  $$('[data-coins]', box).forEach((b) => b.addEventListener('click', () => {
    let n = b.dataset.coins;
    if (n.endsWith('custom')) {
      const v = Math.trunc(Number($('admin-amount').value) || 0);
      if (!v) { toast('Gib eine Menge ein.', 'error'); return; }
      n = n.startsWith('-') ? -Math.abs(v) : Math.abs(v);
    }
    adminGrant({ coins: Number(n) }, `${Number(n) > 0 ? '+' : ''}${Number(n).toLocaleString('de-DE')} Coins für ${p.name}`);
  }));
  $('admin-gift').addEventListener('click', () => {
    const v = $('admin-item').value;
    if (!v) { toast('Wähl erst etwas aus.', 'error'); return; }
    if (v.startsWith('bundle:')) adminGrant({ bundles: [v.slice(7)] }, `Set an ${p.name} verschenkt`);
    else adminGrant({ items: [v] }, `${(itemByKey(v) || {}).name || v} an ${p.name} verschenkt`);
  });
  $$('[data-remove]', box).forEach((b) => b.addEventListener('click', () => {
    const k = b.dataset.remove;
    adminGrant({ removeItems: [k] }, `${(itemByKey(k) || {}).name || k} bei ${p.name} entfernt`);
  }));
  $('admin-ban').addEventListener('click', () => toggleBan(p.name, !!p.banned));
  drawAdminHead(p.uuid);
}
function drawAdminHead(uuid) {
  const c = $('admin-avatar');
  if (!c) return;
  const g = c.getContext('2d');
  g.fillStyle = 'rgba(255,255,255,.08)'; g.fillRect(0, 0, 48, 48);
  g.font = '700 22px Inter, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = '#fff'; g.fillText((S.adminPlayer.name || '?')[0].toUpperCase(), 24, 25);
}
async function adminGrant(change, okMsg) {
  try {
    S.adminPlayer = await call('admin:grant', { name: S.adminPlayer.uuid, ...change });
    toast(okMsg, 'ok');
    renderAdminPlayer();
    loadAdminLog();
    if (S.user && S.adminPlayer.uuid === String(S.user.uuid || '').replace(/-/g, '')) refreshMe();
  } catch (err) { toast(errMsg(err), 'error'); }
}
$('admin-search').addEventListener('submit', async (e) => {
  e.preventDefault();
  const q = $('admin-q').value.trim();
  if (!q) return;
  const btn = e.target.querySelector('button');
  btn.disabled = true;
  try {
    S.adminPlayer = await call('admin:player', { q });
    renderAdminPlayer();
  } catch (err) { toast(errMsg(err), 'error'); }
  btn.disabled = false;
});
$('admin-users-refresh').addEventListener('click', () => { sfx('click'); loadAdminUsers(); });

$('set-volume').addEventListener('change', () => { const keep = S.config.soundVolume; S.config.soundVolume = Number($('set-volume').value); sfx('coins'); S.config.soundVolume = keep; });

// Kurze Töne kommen aus sfx(), die Musik der Trend-Emotes (m-…) als Datei
let emoteMusic = null;
function stopEmoteMusic() { if (emoteMusic) { emoteMusic.pause(); emoteMusic = null; } }
QViewer.onSound = (name) => {
  if (!name.startsWith('m-')) { sfx('e-' + name); return; }
  stopEmoteMusic();
  if (!S.config || S.config.sounds === false) return;
  emoteMusic = new Audio(`sounds/${name}.ogg`);
  emoteMusic.volume = Math.min(1, (S.config.soundVolume ?? 60) / 100 * 0.6);
  emoteMusic.play().catch(() => {});
};
QViewer.onEmoteStop = stopEmoteMusic;

// Updates: Leiste für alle, Freischalten für den Owner
let U = {};
function renderUpdate(u) {
  if (!u) return;
  U = u;
  const show = u.state === 'downloading' || u.state === 'ready';
  $('upd-bar').classList.toggle('hidden', !show);
  $('upd-go').classList.toggle('hidden', u.state !== 'ready');
  $('upd-text').textContent = u.state === 'ready' ? `Update ${u.available || ''} ist bereit.` : `Update wird geladen … ${u.percent || 0} %`;
  const live = u.approved === u.available || (!u.available && u.approved === u.current);
  const target = u.available || u.current;
  $('rel-info').textContent = !u.current ? 'Updates gehen nur im installierten Launcher.'
    : live ? `Version ${u.approved} ist für alle freigeschaltet.`
      : u.available ? `Neue Version ${u.available} ist fertig. Spieler haben sie noch nicht.`
        : `Du hast Version ${u.current}. Für die Spieler ist sie noch nicht freigeschaltet.`;
  $('rel-go').disabled = !u.current || live;
  $('rel-go').dataset.v = target || '';
  $('rel-test').classList.toggle('hidden', !u.available || show);
}
api.on('update:status', renderUpdate);
call('update:get').then(renderUpdate).catch(() => {});
$('upd-go').addEventListener('click', () => { sfx('click'); call('update:install').catch(() => {}); });
$('rel-test').addEventListener('click', async () => { sfx('click'); renderUpdate(await call('update:force').catch(() => null)); });
$('rel-go').addEventListener('click', async () => {
  sfx('click');
  const version = $('rel-go').dataset.v;
  if (!version || !confirm(`Version ${version} jetzt für alle Spieler freischalten?`)) return;
  $('rel-go').disabled = true;
  try { await call('admin:release', { version }); toast(`Update ${version} ist für alle freigeschaltet.`, 'ok'); loadAdminLog(); }
  catch (e) { toast(e.message || 'Freischalten hat nicht geklappt', 'err'); }
  renderUpdate(await call('update:check').catch(() => null));
});

// Bugs & Vorschläge: Discord-Ticket (Link kommt aus der Konfiguration)
$('btn-feedback').addEventListener('click', () => {
  sfx('click');
  const url = (S.config && S.config.discordUrl) || 'https://discord.gg/9HDn4vv8NG';
  api.send('open:external', url);
  toast('Discord öffnet sich – erstell dort in 🎫│ticket-erstellen ein Ticket.', 'ok');
});
