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
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  root.setProperty('--accent-ink', 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.55 ? '#111114' : '#ffffff');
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
function toast(msg, type = '') {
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

function showPage(name) {
  S.page = name;
  $$('.rail-btn').forEach((b) => b.classList.toggle('active', b.dataset.page === name));
  $$('.page').forEach((p) => p.classList.toggle('active', p.id === `page-${name}`));
  $('page-heading').textContent = $(`page-${name}`).dataset.title || '';
  $('main').classList.toggle('subpage', name !== 'play');
  movePill();
  const handlers = {
    profiles: renderProfiles, mods: openMods, skins: openSkins, capes: openCapes,
    cosmetics: openCosmetics, servers: renderServers, settings: renderSettings,
  };
  if (handlers[name]) handlers[name]();
}
$$('.rail-btn').forEach((b) => b.addEventListener('click', () => showPage(b.dataset.page)));
$$('[data-send]').forEach((b) => b.addEventListener('click', () => api.send(b.dataset.send)));

// ---------- 3D-Vorschau ----------
function mountViewer(page) {
  QViewer.mount(document.querySelector(`#page-${page} .viewer-slot`));
}
function viewerFor(page) {
  const skin = page === 'skins' && S.skinSel ? S.skinSel.image : activeSkin();
  const slim = page === 'skins' && S.skinSel ? !!S.skinSel.slim : S.account.slim;
  let cape = wornCape();
  let cosmetics = S.equipped;
  if (page === 'capes') {
    cape = S.capeSel ? S.capeSel.image : wornCape();
    cosmetics = S.equipped.filter((id) => !['back', 'pet'].includes((defOf(id) || {}).slot));
  }
  if (page === 'cosmetics') {
    cosmetics = S.draft;
    if (S.draft.some((id) => (defOf(id) || {}).slot === 'back')) cape = null; // Flügel statt Cape zeigen
  }
  QViewer.update({ skin, slim, cape, elytra: page === 'capes' && S.elytra, defs: S.defs, cosmetics, thinCape: S.config.thinCape !== false });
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
  drawHead($('avatar'), activeSkin());
  const news = presets.find((p) => p.id === 'qeeker') || presets[0];
  if (news) drawCape($('news-cape'), news.image);
  makeSnapshots();
  if (['skins', 'capes', 'cosmetics'].includes(S.page)) showPage(S.page);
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
const profileSub = (p) => `${p.loader === 'fabric' ? 'Fabric' : 'Vanilla'} ${p.version}${p.version === S.config.qeekersVersion && p.loader === 'fabric' ? ' · Qeekers' : ''}`;

function renderPlay() {
  const ps = $('play-profile');
  ps.innerHTML = S.config.profiles.map((p) => `<option value="${esc(p.id)}">${esc(p.name)} – ${esc(profileSub(p))}</option>`).join('');
  ps.value = profileById(S.config.selectedProfile).id;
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

$('play-profile').addEventListener('change', async (e) => { S.config = await call('config:set', { selectedProfile: e.target.value }); renderPlay(); });
$('play-server').addEventListener('change', async (e) => { S.config = await call('config:set', { lastServer: e.target.value }); renderPlay(); });

const STEP = { assets: 'Assets', natives: 'Natives', classes: 'Bibliotheken', 'classes-custom': 'Fabric', 'classes-maven-custom': 'Fabric', 'version-jar': 'Minecraft' };
function setProgress(text, pct) {
  $('progress').classList.remove('hidden');
  if (text) $('progress-text').textContent = text;
  if (pct !== undefined) $('progress-fill').style.width = `${pct}%`;
}
api.on('launch:status', (t) => setProgress(t));
api.on('launch:progress', (p) => setProgress(`Lade ${STEP[p.type] || p.type} … ${p.task}/${p.total}`, p.total ? Math.round((p.task / p.total) * 100) : 0));
api.on('launch:started', () => { $('btn-play').classList.remove('launching'); setProgress('Minecraft läuft – viel Spaß!', 100); });
api.on('launch:closed', (code) => {
  $('btn-play').disabled = false;
  $('progress').classList.add('hidden');
  if (code && code !== 0) toast(`Minecraft wurde mit Code ${code} beendet. Details im launcher.log.`, 'error');
});

async function startGame(server, profileId) {
  if (!S.user) return showLogin('ready');
  const p = profileById(profileId || S.config.selectedProfile);
  showPage('play');
  $('btn-play').disabled = true;
  $('btn-play').classList.add('launching');
  setProgress(`${p.name} (${p.version}) startet${server ? ` und verbindet mit ${server}` : ''} …`, 0);
  try {
    await call('game:launch', { profileId: p.id, server: server || null });
  } catch (err) {
    $('btn-play').disabled = false;
    $('btn-play').classList.remove('launching');
    $('progress').classList.add('hidden');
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
        ${p.loader === 'fabric' && p.version === S.config.qeekersVersion ? '<span class="badge accent">Capes & Cosmetics</span>' : ''}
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
    .filter((v) => loader !== 'fabric' || v.fabric)
    .map((v) => `<option value="${esc(v.id)}"${v.id === cur.version ? ' selected' : ''}>${esc(v.id)}${v.type === 'snapshot' ? ' (Snapshot)' : ''}${v.id === S.config.qeekersVersion ? ' – Qeekers' : ''}</option>`).join('');
  const values = await dialog(isNew ? 'Neues Profil' : 'Profil bearbeiten', `
    <label>Name<input name="name" maxlength="32" required value="${esc(cur.name)}" placeholder="z. B. Survival 1.21"></label>
    <label>Loader<select class="field" name="loader" id="dlg-loader"><option value="fabric"${cur.loader === 'fabric' ? ' selected' : ''}>Fabric (Mods)</option><option value="vanilla"${cur.loader === 'vanilla' ? ' selected' : ''}>Vanilla</option></select></label>
    <label>Version<select class="field" name="version" id="dlg-version">${options(cur.loader)}</select></label>
    <p class="muted small">Capes & Cosmetics laufen mit Fabric ${esc(S.config.qeekersVersion)}. Andere Versionen starten ohne die Qeekers-Mod.</p>`,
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
  sel.innerHTML = S.config.profiles.map((p) => `<option value="${esc(p.id)}">${esc(p.name)} – ${esc(profileSub(p))}</option>`).join('');
  sel.value = profileById(S.modsProfile || S.config.selectedProfile).id;
  S.modsProfile = sel.value;
  loadMods();
}
$('mods-profile').addEventListener('change', (e) => { S.modsProfile = e.target.value; $('mod-results').innerHTML = ''; loadMods(); });

async function loadMods() {
  const p = profileById(S.modsProfile);
  const vanilla = p.loader !== 'fabric';
  $('mods-vanilla').classList.toggle('hidden', !vanilla);
  $('btn-mod-file').disabled = vanilla;
  const list = await attempt(() => call('mods:list', { profileId: p.id })) || [];
  $('mod-list').innerHTML = list.length ? list.map((m, i) => `
    <div class="mod${m.enabled ? '' : ' off'}" style="animation-delay:${i * 25}ms" data-file="${esc(m.file)}">
      <div class="mod-ph">${esc(m.name.charAt(0).toUpperCase())}</div>
      <div class="mod-info"><b>${esc(m.name)}</b><small>${m.builtin ? 'Eingebaut · wird beim Start installiert' : `${(m.size / 1024 / 1024).toFixed(1)} MB`}</small></div>
      ${m.builtin ? '<span class="badge accent">Qeekers</span>' : `<input type="checkbox" class="switch" ${m.enabled ? 'checked' : ''} title="An/Aus"><button class="btn ghost danger small-btn" title="Entfernen">✕</button>`}
    </div>`).join('') : '<div class="empty">Noch keine Mods installiert.</div>';
  $$('.mod', $('mod-list')).forEach((row) => {
    const file = row.dataset.file;
    const sw = row.querySelector('.switch');
    if (sw) sw.addEventListener('change', async () => { await attempt(() => call('mods:toggle', { profileId: p.id, file })); loadMods(); });
    const del = row.querySelector('.danger');
    if (del) del.addEventListener('click', async () => { if (await confirmBox('Mod entfernen?', file)) { await attempt(() => call('mods:remove', { profileId: p.id, file })); loadMods(); } });
  });
}
$('btn-mod-file').addEventListener('click', async () => { const n = await attempt(() => call('mods:add', { profileId: S.modsProfile })); if (n) { toast(`${n} Mod(s) hinzugefügt`, 'ok'); loadMods(); } });
$('btn-mod-folder').addEventListener('click', () => api.send('open:mods', S.modsProfile));
$('mod-search').addEventListener('submit', async (e) => {
  e.preventDefault();
  const p = profileById(S.modsProfile);
  if (p.loader !== 'fabric') return toast('Mods brauchen ein Fabric-Profil.', 'error');
  $('mod-results').innerHTML = '<div class="empty"><span class="spinner" style="display:inline-block"></span></div>';
  const hits = await attempt(() => call('mods:search', { profileId: p.id, query: $('mod-query').value.trim() })) || [];
  $('mod-results').innerHTML = hits.length ? hits.map((h, i) => `
    <div class="mod" style="animation-delay:${i * 25}ms">
      ${h.icon ? `<img src="${esc(h.icon)}" alt="">` : `<div class="mod-ph">${esc(h.title.charAt(0))}</div>`}
      <div class="mod-info"><b>${esc(h.title)}</b><small>${esc(h.description)}</small><small>${esc(h.author)} · ${Number(h.downloads).toLocaleString('de-DE')} Downloads</small></div>
      <button class="btn primary small-btn" data-id="${esc(h.id)}">Installieren</button>
    </div>`).join('') + (hits.some((h) => h.sample) ? '<p class="muted small">Beispiel-Ergebnisse (Vorschau)</p>' : '') : '<div class="empty">Nichts gefunden.</div>';
  $$('[data-id]', $('mod-results')).forEach((b) => b.addEventListener('click', async () => {
    b.disabled = true; b.textContent = 'Lädt …';
    const n = await attempt(() => call('mods:install', { profileId: p.id, projectId: b.dataset.id }));
    b.textContent = n ? 'Installiert' : 'Installieren';
    if (n) { toast(n > 1 ? `Installiert (inkl. ${n - 1} benötigte Mod${n > 2 ? 's' : ''})` : 'Mod installiert', 'ok'); loadMods(); } else b.disabled = false;
  }));
});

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
  const presets = S.presets.map((p) => ({ key: `p:${p.id}`, kind: 'preset', id: p.id, name: p.name, image: p.image, cat: p.category }));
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
    <button class="cape-card${S.capeSel && S.capeSel.key === c.key ? ' selected' : ''}" style="animation-delay:${Math.min(i, 20) * 25}ms" data-key="${esc(c.key)}">
      <span class="star${fav.has(c.key) ? ' on' : ''}" data-star title="Favorit">${fav.has(c.key) ? '★' : '☆'}</span>
      <canvas width="108" height="172"></canvas><div class="name">${esc(c.name)}</div>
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
      renderCapes(); viewerFor('capes');
    });
  });
  const sel = S.capeSel;
  $('cape-sel-name').textContent = sel ? sel.name : (currentCapeRef().name ? `Aktiv: ${currentCapeRef().name}` : 'Kein Cape gewählt');
  $('cape-sel-sub').textContent = sel ? (sel.kind === 'mojang' ? 'Offizielles Minecraft-Cape – für alle sichtbar' : 'Qeekers-Cape – sichtbar für alle mit dem Client') : 'Wähle ein Cape aus';
  $('btn-cape-apply').disabled = !sel;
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
const SLOTS = { head: 'Kopf', back: 'Rücken', neck: 'Hals', pet: 'Begleiter', aura: 'Aura' };
const SET_ORDER = ['qeeker', 'Winterzauber', 'Froststurm', 'Phönix', 'Donner', 'Void', null];
const RARITY = { Normal: 0, Selten: 1, Episch: 2, Legendär: 3 };

function openCosmetics() {
  S.draft = [...S.equipped];
  mountViewer('cosmetics');
  renderCosmetics();
  viewerFor('cosmetics');
  QViewer.turn(-0.5);
}

function renderCosmetics() {
  const filters = ['Alle', ...Object.values(SLOTS)];
  $('cos-chips').innerHTML = filters.map((f) => `<button class="${f === S.cosFilter ? 'on' : ''}" data-f="${f}">${f}</button>`).join('');
  $$('#cos-chips button').forEach((b) => b.addEventListener('click', () => { S.cosFilter = b.dataset.f; renderCosmetics(); }));
  const list = S.defs.filter((d) => S.cosFilter === 'Alle' || SLOTS[d.slot] === S.cosFilter);
  let n = 0;
  $('cos-list').innerHTML = SET_ORDER.map((set) => {
    const items = list.filter((d) => (d.set || null) === set).sort((a, b) => RARITY[b.rarity] - RARITY[a.rarity]);
    if (!items.length) return '';
    return `<div class="cos-set"><h4>${set ? `<b>${esc(set)}</b> Set` : '<b>Klassiker</b>'} <span>· ${items.length}</span></h4><div class="cos-grid">${items.map((d) => {
      const [c1, c2] = d.card || ['#141416', '#ffffff'];
      const shot = S.shots[d.id];
      return `<button class="cos-card${S.draft.includes(d.id) ? ' on' : ''}" style="--c1:${c1};--c2:${c2};animation-delay:${Math.min(n++, 24) * 22}ms" data-id="${esc(d.id)}">
        <div class="cos-name">${esc(d.name)}</div>
        <div class="cos-shot">${shot ? `<img src="${shot}" alt="">` : '<div class="loading"></div>'}</div>
        <div class="cos-foot"><span class="rarity" data-r="${esc(d.rarity)}">${esc(d.rarity)}</span><span class="slot-tag">${SLOTS[d.slot]}</span></div>
        <span class="worn">AN</span></button>`;
    }).join('')}</div></div>`;
  }).join('') || '<div class="empty">Keine Cosmetics in dieser Kategorie.</div>';
  $$('.cos-card', $('cos-list')).forEach((card) => card.addEventListener('click', () => toggleCosmetic(card.dataset.id)));
  updateCosBar();
}

function toggleCosmetic(id) {
  const def = defOf(id);
  if (S.draft.includes(id)) S.draft = S.draft.filter((x) => x !== id);
  else S.draft = [...S.draft.filter((x) => (defOf(x) || {}).slot !== def.slot), id]; // ein Teil pro Platz
  $$('.cos-card', $('cos-list')).forEach((c) => c.classList.toggle('on', S.draft.includes(c.dataset.id)));
  updateCosBar();
  viewerFor('cosmetics');
}

function updateCosBar() {
  const names = S.draft.map((id) => (defOf(id) || {}).name).filter(Boolean);
  $('cos-sel').textContent = names.length ? names.join(' · ') : 'Nichts angelegt';
  const changed = JSON.stringify([...S.draft].sort()) !== JSON.stringify([...S.equipped].sort());
  $('cos-sel-sub').textContent = changed ? 'Nicht gespeichert – drück „Speichern“' : 'Ein Teil pro Platz: Kopf, Rücken, Hals, Begleiter, Aura';
  $('btn-cos-save').disabled = !changed;
}

$('btn-cos-clear').addEventListener('click', () => { S.draft = []; renderCosmetics(); viewerFor('cosmetics'); });
$('btn-cos-save').addEventListener('click', async () => {
  const saved = await attempt(() => call('cosmetics:set', { equipped: S.draft }), 'Cosmetics gespeichert – alle mit dem Client sehen sie');
  if (saved) { S.equipped = saved; S.draft = [...saved]; updateCosBar(); }
});

// Vorschaubilder für die Karten nach und nach erzeugen
let snapRun = 0;
async function makeSnapshots(force) {
  if (!S.defs.length || !window.skinview3d) return;
  const run = ++snapRun;
  if (force) S.shots = {};
  const ids = S.defs.map((d) => d.id).filter((id) => !S.shots[id]);
  for (let i = 0; i < ids.length; i += 5) {
    if (run !== snapRun) return;
    const shots = await QViewer.snapshots(S.defs, activeSkin(), S.account.slim, ids.slice(i, i + 5)).catch(() => ({}));
    Object.assign(S.shots, shots);
    for (const [id, url] of Object.entries(shots)) {
      const box = document.querySelector(`.cos-card[data-id="${id}"] .cos-shot`);
      if (box) box.innerHTML = `<img src="${url}" alt="">`;
    }
    await new Promise((r) => setTimeout(r, 30));
  }
}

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
  $('set-jvm').value = c.jvmArgs || '';
  $('set-java').value = c.javaPath || '';
  $('set-after').value = c.afterLaunch || 'keep';
  $('set-snapshots').checked = !!c.showSnapshots;
  $('set-capeapi').value = c.capeApi;
}
$('set-memory').addEventListener('input', (e) => { $('mem-value').textContent = `${e.target.value} GB`; });
$('set-animations').addEventListener('change', (e) => document.body.classList.toggle('no-anim', !e.target.checked));
$('btn-save-settings').addEventListener('click', async () => {
  const capeApi = $('set-capeapi').value.trim().replace(/\/+$/, '');
  if (capeApi && !/^https?:\/\//.test(capeApi)) return toast('Cape-Server muss mit http:// oder https:// anfangen.', 'error');
  S.config = await call('config:set', {
    animations: $('set-animations').checked, memory: Number($('set-memory').value),
    width: Number($('set-width').value), height: Number($('set-height').value), fullscreen: $('set-fullscreen').checked, thinCape: $('set-thincape').checked,
    jvmArgs: $('set-jvm').value.trim(), javaPath: $('set-java').value.trim(), afterLaunch: $('set-after').value,
    showSnapshots: $('set-snapshots').checked, capeApi: capeApi || 'http://localhost:8080',
  });
  S.versions = null;
  renderSettings();
  toast('Einstellungen gespeichert', 'ok');
});

// ---------- Start ----------
(async function init() {
  $$('.qlogo').forEach((el) => { el.innerHTML = logoSvg(); });
  S.config = await call('config:get');
  applyAccent(S.config.accent || '#ffffff');
  document.body.classList.toggle('no-anim', S.config.animations === false);
  movePill();
  renderPlay();
  pingAll();
  showLogin('checking');
  S.user = await call('auth:restore').catch(() => null);
  if (S.user) await afterLogin(); else showLogin('ready');
})();
