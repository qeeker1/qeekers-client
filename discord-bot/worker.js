// Qeekers Server Bot – Discord-Bot als Cloudflare Worker (kostenlos, läuft ohne eigenen PC).
// Kann: /setup (Rollen, Kanäle, Panels), Tickets (Bug, Vorschlag, Support), Giveaways, Selbst-Rollen,
// Regeln bestätigen, Umfragen, Ankündigungen, Server-Status, Profil (Cosmetics), Download.
//
// Einstellungen im Cloudflare-Dashboard (Worker -> Settings):
//   Secret   DISCORD_TOKEN       Bot-Token aus dem Discord Developer Portal (nur dort kopieren, nie teilen)
//   Variable DISCORD_PUBLIC_KEY  "Public Key" der App
//   Variable DISCORD_APP_ID      "Application ID" der App
//   KV       BOT                 Speicher (kann derselbe Namespace wie beim Coins-Server sein)
//   Cron     * * * * *           beendet Giveaways und führt /setup zu Ende
// Danach einmal https://<worker>/register aufrufen – das meldet die Slash-Befehle bei Discord an.

const API = 'https://discord.com/api/v10';
const GOLD = 0xffd228, RED = 0xe0304a, GREEN = 0x3ad06b, BLUE = 0x5cc8ff;
const MC_SERVER = 'thundersmp.my-mc.net';
const QK_API = 'https://qeekers-api.qeekers.workers.dev';
const DOWNLOAD = 'https://qeeker1.github.io/qeekers-client/';

// ---------- Rechte (Bitfelder) ----------
const P = {
  CREATE_INVITE: 1n, KICK: 2n, BAN: 4n, ADMIN: 8n, MANAGE_CHANNELS: 16n, ADD_REACTIONS: 64n, VIEW: 1024n, SEND: 2048n,
  MANAGE_MESSAGES: 8192n, EMBED: 16384n, ATTACH: 32768n, HISTORY: 65536n, MENTION_EVERYONE: 131072n, CONNECT: 1048576n,
  SPEAK: 2097152n, MUTE: 4194304n, MOVE: 16777216n, NICK: 67108864n, MANAGE_ROLES: 268435456n, SLASH: 2147483648n,
  THREADS: 34359738368n, TIMEOUT: 1099511627776n,
};
const bits = (...xs) => String(xs.reduce((a, b) => a | b, 0n));
const TALK = [P.VIEW, P.SEND, P.HISTORY, P.EMBED, P.ATTACH, P.ADD_REACTIONS, P.SLASH, P.THREADS];

// ---------- Aufbau des Servers ----------
const ROLES = [ // oben = höher
  { key: 'owner', name: '👑 Owner', color: 0xffd228, hoist: true, perms: [P.ADMIN] },
  { key: 'admin', name: '🛡️ Admin', color: 0xff4f4f, hoist: true, perms: [P.ADMIN] },
  { key: 'mod', name: '🔨 Moderator', color: 0x5cc8ff, hoist: true, perms: [P.KICK, P.BAN, P.MANAGE_MESSAGES, P.TIMEOUT, P.MUTE, P.MOVE, P.NICK, P.VIEW, P.SEND, P.HISTORY] },
  { key: 'support', name: '💬 Supporter', color: 0x3ad06b, hoist: true, perms: [P.MANAGE_MESSAGES, P.VIEW, P.SEND, P.HISTORY] },
  { key: 'premium', name: '💎 Premium', color: 0xc77dff, hoist: true, perms: [] },
  { key: 'beta', name: '🧪 Tester', color: 0x19d3c5, hoist: false, perms: [] },
  { key: 'member', name: '✅ Mitglied', color: 0xd8d8e0, hoist: false, perms: [] },
  { key: 'ping_updates', name: '🔔 Updates', color: 0, hoist: false, perms: [] },
  { key: 'ping_giveaways', name: '🎉 Giveaways', color: 0, hoist: false, perms: [] },
  { key: 'ping_polls', name: '📊 Umfragen', color: 0, hoist: false, perms: [] },
  { key: 'ping_events', name: '🎮 Events', color: 0, hoist: false, perms: [] },
];
const STAFF = ['owner', 'admin', 'mod', 'support'];

// type: 0 Text, 2 Sprache, 4 Kategorie. look: wer sieht/schreibt (all = auch ohne Mitglied-Rolle)
const LAYOUT = [
  { key: 'cat_info', name: '📌 INFO', type: 4, look: 'all-read' },
  { key: 'welcome', name: '👋│willkommen', parent: 'cat_info', look: 'all-read', topic: 'Willkommen beim Qeekers Client!' },
  { key: 'rules', name: '📜│regeln', parent: 'cat_info', look: 'all-read', topic: 'Lies die Regeln und bestätige unten.' },
  { key: 'news', name: '📢│ankündigungen', parent: 'cat_info', look: 'member-read', topic: 'Neuigkeiten zum Qeekers Client' },
  { key: 'updates', name: '🆕│updates', parent: 'cat_info', look: 'member-read', topic: 'Changelogs und neue Versionen' },
  { key: 'download', name: '⬇️│download', parent: 'cat_info', look: 'member-read', topic: 'Hier gibt es den Qeekers Client' },
  { key: 'roles', name: '🎭│rollen', parent: 'cat_info', look: 'member-read', topic: 'Hol dir deine Rollen' },
  { key: 'cat_comm', name: '💬 COMMUNITY', type: 4, look: 'member' },
  { key: 'chat', name: '💬│chat', parent: 'cat_comm', look: 'member', topic: 'Quatschen über alles' },
  { key: 'screens', name: '📸│screenshots', parent: 'cat_comm', look: 'member', topic: 'Zeig deine besten Bilder mit dem Qeekers Client' },
  { key: 'ideas', name: '✨│cosmetics-ideen', parent: 'cat_comm', look: 'member', topic: 'Welche Capes und Cosmetics wünschst du dir?' },
  { key: 'mc', name: '⛏️│thundersmp', parent: 'cat_comm', look: 'member', topic: `Alles rund um ${MC_SERVER}` },
  { key: 'cmds', name: '🤖│bot-befehle', parent: 'cat_comm', look: 'member', topic: '/status, /profil, /download, /hilfe' },
  { key: 'cat_events', name: '🎉 EVENTS', type: 4, look: 'member' },
  { key: 'giveaways', name: '🎁│giveaways', parent: 'cat_events', look: 'member-read', topic: 'Mitmachen und gewinnen!' },
  { key: 'polls', name: '📊│umfragen', parent: 'cat_events', look: 'member-read', topic: 'Stimm mit ab' },
  { key: 'cat_support', name: '🛠️ SUPPORT', type: 4, look: 'member' },
  { key: 'tickets', name: '🎫│ticket-erstellen', parent: 'cat_support', look: 'member-read', topic: 'Bug melden, Vorschlag machen oder Hilfe holen' },
  { key: 'faq', name: '❓│faq', parent: 'cat_support', look: 'member-read', topic: 'Häufige Fragen' },
  { key: 'cat_tickets', name: '🎫 TICKETS', type: 4, look: 'staff' },
  { key: 'cat_voice', name: '🔊 VOICE', type: 4, look: 'member' },
  { key: 'v_lobby', name: '🎧 Lobby', type: 2, parent: 'cat_voice', look: 'member' },
  { key: 'v_play1', name: '🎮 Zocken 1', type: 2, parent: 'cat_voice', look: 'member' },
  { key: 'v_play2', name: '🎮 Zocken 2', type: 2, parent: 'cat_voice', look: 'member' },
  { key: 'v_afk', name: '💤 AFK', type: 2, parent: 'cat_voice', look: 'member' },
  { key: 'cat_team', name: '🔒 TEAM', type: 4, look: 'staff' },
  { key: 'team', name: '🛡️│team-chat', parent: 'cat_team', look: 'staff' },
  { key: 'log', name: '📋│bot-log', parent: 'cat_team', look: 'staff' },
];

function overwrites(look, guild, R) {
  const everyone = guild;
  const staff = STAFF.map((k) => R[k]).filter(Boolean);
  const o = [];
  const allow = (id, ...p) => o.push({ id, type: 0, allow: bits(...p), deny: '0' });
  const deny = (id, ...p) => o.push({ id, type: 0, allow: '0', deny: bits(...p) });
  if (look === 'all-read') { o.push({ id: everyone, type: 0, allow: bits(P.VIEW, P.HISTORY), deny: bits(P.SEND, P.ADD_REACTIONS, P.THREADS) }); }
  else if (look === 'member-read') { deny(everyone, P.VIEW); o.push({ id: R.member, type: 0, allow: bits(P.VIEW, P.HISTORY, P.ADD_REACTIONS), deny: bits(P.SEND, P.THREADS) }); }
  else if (look === 'member') { deny(everyone, P.VIEW); allow(R.member, ...TALK, P.CONNECT, P.SPEAK); }
  else if (look === 'staff') { deny(everyone, P.VIEW); }
  for (const s of staff) allow(s, ...TALK, P.CONNECT, P.SPEAK, P.MANAGE_MESSAGES);
  return o;
}

// ---------- Helfer ----------
const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const hex = (s) => new Uint8Array(s.match(/.{2}/g).map((b) => parseInt(b, 16)));

async function verify(req, env, body) {
  const sig = req.headers.get('X-Signature-Ed25519'), ts = req.headers.get('X-Signature-Timestamp');
  if (!sig || !ts || !env.DISCORD_PUBLIC_KEY) return false;
  let key;
  try { key = await crypto.subtle.importKey('raw', hex(env.DISCORD_PUBLIC_KEY), { name: 'Ed25519' }, false, ['verify']); }
  catch { key = await crypto.subtle.importKey('raw', hex(env.DISCORD_PUBLIC_KEY), { name: 'NODE-ED25519', namedCurve: 'NODE-ED25519' }, false, ['verify']); }
  return crypto.subtle.verify(key.algorithm.name === 'Ed25519' ? 'Ed25519' : { name: 'NODE-ED25519' }, key, hex(sig), new TextEncoder().encode(ts + body));
}

// Discord-API mit Bot-Token (wartet bei Rate-Limit automatisch)
async function dc(env, method, path, body, reason) {
  for (let i = 0; i < 4; i++) {
    const headers = { Authorization: `Bot ${env.DISCORD_TOKEN}`, 'User-Agent': 'QeekersServerBot (https://github.com/qeeker1/qeekers-client, 1.0)' };
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    if (reason) headers['X-Audit-Log-Reason'] = encodeURIComponent(reason);
    const r = await fetch(API + path, { method, headers, body: body !== undefined ? JSON.stringify(body) : undefined });
    if (r.status === 429) { const j = await r.json().catch(() => ({})); await sleep(Math.min(5000, (j.retry_after || 1) * 1000)); continue; }
    if (r.status === 204) return null;
    const j = await r.json().catch(() => null);
    if (!r.ok) throw new Error(`Discord ${method} ${path}: ${r.status} ${JSON.stringify(j).slice(0, 200)}`);
    return j;
  }
  throw new Error('Discord Rate-Limit');
}
// Antwort auf eine Interaktion nachträglich bearbeiten / Folgenachricht
const editReply = (env, token, data) => fetch(`${API}/webhooks/${env.DISCORD_APP_ID}/${token}/messages/@original`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });
const followup = (env, token, data) => fetch(`${API}/webhooks/${env.DISCORD_APP_ID}/${token}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) });

const reply = (content, opts = {}) => json({ type: 4, data: { content, flags: opts.public ? 0 : 64, embeds: opts.embeds, components: opts.components, allowed_mentions: opts.mentions || { parse: [] } } });
const embedReply = (embed, opts = {}) => json({ type: 4, data: { embeds: [embed], flags: opts.public ? 0 : 64, components: opts.components, allowed_mentions: { parse: [] } } });
const btn = (custom_id, label, style = 2, emoji, disabled) => ({ type: 2, style, label, custom_id, emoji: emoji ? { name: emoji } : undefined, disabled });
const link = (url, label, emoji) => ({ type: 2, style: 5, label, url, emoji: emoji ? { name: emoji } : undefined });
const row = (...c) => ({ type: 1, components: c });

async function guildCfg(env, gid) { return (await env.BOT.get(`bot:g:${gid}`, 'json')) || { roles: {}, ch: {} }; }
const saveCfg = (env, gid, cfg) => env.BOT.put(`bot:g:${gid}`, JSON.stringify(cfg));
const isStaff = (member, cfg) => {
  const p = BigInt(member.permissions || '0');
  if ((p & P.ADMIN) === P.ADMIN || (p & P.MANAGE_MESSAGES) === P.MANAGE_MESSAGES) return true;
  return STAFF.some((k) => cfg.roles[k] && member.roles.includes(cfg.roles[k]));
};
const opt = (data, name) => {
  const flat = (o) => o.flatMap((x) => (x.options ? [x, ...flat(x.options)] : [x]));
  const f = flat(data.options || []).find((x) => x.name === name);
  return f ? f.value : undefined;
};
function parseDuration(s) {
  let ms = 0;
  for (const [, n, u] of String(s).toLowerCase().matchAll(/(\d+)\s*(w|d|t|h|std|m|min|s)/g)) {
    ms += Number(n) * ({ w: 6048e5, d: 864e5, t: 864e5, h: 36e5, std: 36e5, m: 6e4, min: 6e4, s: 1e3 }[u]);
  }
  return ms;
}
const ts = (ms, f = 'R') => `<t:${Math.floor(ms / 1000)}:${f}>`;

// ---------- Slash-Befehle ----------
const ADMIN_ONLY = String(P.ADMIN), MOD_ONLY = String(P.MANAGE_MESSAGES);
const COMMANDS = [
  { name: 'setup', description: 'Richtet den ganzen Server ein (Rollen, Kanäle, Panels)', default_member_permissions: ADMIN_ONLY, dm_permission: false },
  { name: 'giveaway', description: 'Giveaways verwalten', default_member_permissions: MOD_ONLY, dm_permission: false, options: [
    { type: 1, name: 'start', description: 'Neues Giveaway starten', options: [
      { type: 3, name: 'preis', description: 'Was gibt es zu gewinnen?', required: true, max_length: 200 },
      { type: 3, name: 'dauer', description: 'z. B. 30m, 2h, 1d, 1w', required: true },
      { type: 4, name: 'gewinner', description: 'Anzahl Gewinner (Standard 1)', min_value: 1, max_value: 20 },
      { type: 7, name: 'kanal', description: 'Kanal (Standard: #giveaways)', channel_types: [0, 5] },
      { type: 3, name: 'info', description: 'Zusatztext', max_length: 500 },
    ] },
    { type: 1, name: 'beenden', description: 'Giveaway sofort beenden', options: [{ type: 3, name: 'id', description: 'Giveaway-ID (steht unten im Giveaway)', required: true }] },
    { type: 1, name: 'reroll', description: 'Neue Gewinner ziehen', options: [{ type: 3, name: 'id', description: 'Giveaway-ID', required: true }] },
  ] },
  { name: 'umfrage', description: 'Umfrage mit Knöpfen starten', default_member_permissions: MOD_ONLY, dm_permission: false, options: [
    { type: 3, name: 'frage', description: 'Die Frage', required: true, max_length: 200 },
    { type: 3, name: 'optionen', description: 'Antworten mit Komma getrennt (2 bis 5)', required: true, max_length: 300 },
  ] },
  { name: 'ankuendigung', description: 'Ankündigung posten', default_member_permissions: ADMIN_ONLY, dm_permission: false, options: [
    { type: 3, name: 'titel', description: 'Überschrift', required: true, max_length: 200 },
    { type: 3, name: 'text', description: 'Text (\\n für neue Zeile)', required: true, max_length: 3500 },
    { type: 5, name: 'ping', description: 'Rolle 🔔 Updates erwähnen?' },
    { type: 3, name: 'kanal', description: 'Wohin?', choices: [{ name: 'ankündigungen', value: 'news' }, { name: 'updates', value: 'updates' }, { name: 'download', value: 'download' }] },
  ] },
  { name: 'status', description: `Zeigt, ob ${MC_SERVER} online ist` },
  { name: 'profil', description: 'Qeekers-Profil eines Spielers (Cosmetics)', options: [{ type: 3, name: 'spieler', description: 'Minecraft-Name', required: true, max_length: 16 }] },
  { name: 'download', description: 'Download-Link zum Qeekers Client' },
  { name: 'ticket', description: 'Ticket öffnen (Bug, Vorschlag, Hilfe)' },
  { name: 'hilfe', description: 'Alle Befehle des Qeekers Server Bots' },
];

// ---------- Setup (in Etappen, weil Cloudflare pro Aufruf nur ~50 Anfragen erlaubt) ----------
async function runSetup(env, gid, budget = 40) {
  const cfg = await guildCfg(env, gid);
  let used = 0, lastSave = 0;
  // höchstens alle 5 s speichern (KV-Limit), am Ende immer
  const save = async (force) => { if (force || Date.now() - lastSave > 5000) { await saveCfg(env, gid, cfg); lastSave = Date.now(); } };
  const out = async (done) => { await save(true); return { done, cfg }; };
  const call = async (...a) => { used++; return dc(env, ...a); };
  const roles = await call('GET', `/guilds/${gid}/roles`);
  for (const r of ROLES) {
    if (used >= budget) return out(false);
    let id = cfg.roles[r.key];
    if (!id || !roles.find((x) => x.id === id)) {
      const found = roles.find((x) => x.name === r.name);
      id = found ? found.id : (await call('POST', `/guilds/${gid}/roles`, { name: r.name, color: r.color, hoist: r.hoist, mentionable: r.key.startsWith('ping_') || r.key === 'beta', permissions: bits(0n, ...r.perms) }, 'Qeekers Setup')).id;
      cfg.roles[r.key] = id; await save();
    }
  }
  if (!cfg.rolesOrdered && used < budget) {
    // eigene Rollen unter die Bot-Rolle sortieren, in der Reihenfolge von ROLES
    const all = await call('GET', `/guilds/${gid}/roles`);
    const botRole = all.find((x) => x.tags && x.tags.bot_id === env.DISCORD_APP_ID);
    const top = botRole ? botRole.position - 1 : ROLES.length;
    const pos = ROLES.map((r, i) => ({ id: cfg.roles[r.key], position: Math.max(1, top - i) }));
    try { await call('PATCH', `/guilds/${gid}/roles`, pos); } catch { /* Sortieren ist nur Kosmetik */ }
    cfg.rolesOrdered = true; await save();
  }
  const chans = await call('GET', `/guilds/${gid}/channels`);
  for (const c of LAYOUT) {
    if (used >= budget) return out(false);
    const have = cfg.ch[c.key] && chans.find((x) => x.id === cfg.ch[c.key]);
    if (have) continue;
    const found = chans.find((x) => x.name === c.name && x.type === (c.type || 0));
    if (found) { cfg.ch[c.key] = found.id; continue; }
    const body = { name: c.name, type: c.type || 0, permission_overwrites: overwrites(c.look, gid, cfg.roles) };
    if (c.parent) body.parent_id = cfg.ch[c.parent];
    if (c.topic) body.topic = c.topic;
    const made = await call('POST', `/guilds/${gid}/channels`, body, 'Qeekers Setup');
    cfg.ch[c.key] = made.id; await save();
  }
  // Panels und Texte (je einmal)
  const posts = [
    ['welcome', welcomeMsg], ['rules', rulesMsg], ['roles', rolesMsg], ['tickets', ticketMsg], ['download', downloadMsg()], ['faq', faqMsg],
  ];
  cfg.posted = cfg.posted || {};
  for (const [key, msg] of posts) {
    if (cfg.posted[key]) continue;
    if (used >= budget) return out(false);
    await call('POST', `/channels/${cfg.ch[key]}/messages`, msg);
    cfg.posted[key] = true; await save();
  }
  if (!cfg.guildDone && used < budget) {
    try { await call('PATCH', `/guilds/${gid}`, { system_channel_id: cfg.ch.welcome, rules_channel_id: undefined }); } catch { /* optional */ }
    if (cfg.owner) { try { await call('PUT', `/guilds/${gid}/members/${cfg.owner}/roles/${cfg.roles.owner}`); } catch { /* Owner-Rolle evtl. über der Bot-Rolle */ } }
    if (!cfg.invite) { try { cfg.invite = 'https://discord.gg/' + (await call('POST', `/channels/${cfg.ch.welcome}/invites`, { max_age: 0, max_uses: 0, unique: false })).code; } catch { /* egal */ } }
    cfg.guildDone = true;
  }
  return out(true);
}
async function setupStep(env, gid) {
  const job = await env.BOT.get(`bot:setup:${gid}`, 'json');
  // nicht doppelt gleichzeitig laufen (Befehl + Cron)
  const lock = Number(await env.BOT.get(`bot:setup:lock:${gid}`)) || 0;
  if (Date.now() - lock < 45e3) return;
  await env.BOT.put(`bot:setup:lock:${gid}`, String(Date.now()), { expirationTtl: 120 });
  let res;
  try { res = await runSetup(env, gid); }
  catch (e) { await env.BOT.delete(`bot:setup:lock:${gid}`); if (job) await editReply(env, job.token, { content: `⚠️ Setup-Fehler: ${String(e.message).slice(0, 300)}\nPrüf, ob der Bot die Rolle **Administrator** hat, und führ /setup nochmal aus.` }).catch(() => {}); await env.BOT.delete(`bot:setup:${gid}`); return; }
  await env.BOT.delete(`bot:setup:lock:${gid}`);
  const n = Object.keys(res.cfg.ch).length, total = LAYOUT.length;
  if (res.done) {
    await env.BOT.delete(`bot:setup:${gid}`);
    if (job) await editReply(env, job.token, { content: `✅ **Fertig!** ${Object.keys(res.cfg.roles).length} Rollen, ${n} Kanäle, Panels für Regeln, Rollen, Tickets und Download.${res.cfg.invite ? `\nEinladungslink: ${res.cfg.invite}` : ''}\nTipp: Zieh die Rolle **👑 Owner** in den Servereinstellungen ganz nach oben.` }).catch(() => {});
    if (res.cfg.ch.log) await dc(env, 'POST', `/channels/${res.cfg.ch.log}/messages`, { content: '✅ Server-Setup abgeschlossen.' }).catch(() => {});
  } else if (job) {
    await editReply(env, job.token, { content: `⏳ Setup läuft … ${Object.keys(res.cfg.roles).length}/${ROLES.length} Rollen, ${n}/${total} Kanäle. Geht automatisch weiter (ca. 1 Minute pro Schritt).` }).catch(() => {});
  }
}

// ---------- Einmaliger Umzug von Beta auf Release ----------
// Benennt um, was noch den alten Namen hat, und bearbeitet die eigenen Panels. Löscht nichts, postet nichts neu.
const UMZUG = 'release-1';
async function umzug(env) {
  const st = (await env.BOT.get('bot:umzug', 'json')) || {};
  if (st.fertig === UMZUG || (st.versuch || 0) >= 5) return;
  await env.BOT.put('bot:umzug', JSON.stringify({ versuch: (st.versuch || 0) + 1 }));
  await dc(env, 'PUT', `/applications/${env.DISCORD_APP_ID}/commands`, COMMANDS);
  for (const { name } of (await env.BOT.list({ prefix: 'bot:g:' })).keys) {
    const gid = name.slice(6), cfg = await guildCfg(env, gid);
    const role = (await dc(env, 'GET', `/guilds/${gid}/roles`)).find((x) => x.id === cfg.roles.beta);
    if (role && /beta/i.test(role.name)) await dc(env, 'PATCH', `/guilds/${gid}/roles/${role.id}`, { name: ROLES.find((x) => x.key === 'beta').name }, 'Release');
    const chans = await dc(env, 'GET', `/guilds/${gid}/channels`);
    for (const l of LAYOUT) {
      const c = chans.find((x) => x.id === cfg.ch[l.key]), body = {};
      if (c && /beta/i.test(c.name)) body.name = l.name;
      if (c && /beta/i.test(c.topic || '')) body.topic = l.topic;
      if (Object.keys(body).length) await dc(env, 'PATCH', `/channels/${c.id}`, body, 'Release');
    }
    for (const [key, msg] of [['welcome', welcomeMsg], ['roles', rolesMsg], ['download', downloadMsg()], ['faq', faqMsg]]) {
      if (!cfg.ch[key]) continue;
      const list = await dc(env, 'GET', `/channels/${cfg.ch[key]}/messages?after=0&limit=50`); // die ältesten zuerst, dort steht das Panel
      const own = list.filter((m) => m.author && m.author.id === env.DISCORD_APP_ID && m.embeds && m.embeds.length).sort((a, b) => (BigInt(a.id) < BigInt(b.id) ? -1 : 1))[0];
      if (own) await dc(env, 'PATCH', `/channels/${cfg.ch[key]}/messages/${own.id}`, msg);
    }
  }
  await env.BOT.put('bot:umzug', JSON.stringify({ fertig: UMZUG }));
}

// ---------- Texte & Panels ----------
const welcomeMsg = {
  embeds: [{ color: GOLD, title: '👋 Willkommen beim Qeekers Client!', description:
    'Der Minecraft-Client von **qeeker** – mit animierten Capes, 3D-Cosmetics, Emotes und Q-Coins-Shop.\n\n' +
    '**So geht\'s los**\n1️⃣ Lies die Regeln in 📜│regeln und klick auf **Regeln akzeptieren**\n2️⃣ Hol dir Rollen in 🎭│rollen\n3️⃣ Lade den Client in ⬇️│download\n\n' +
    `Unser Server: **${MC_SERVER}**\nBug gefunden oder Idee? → 🎫│ticket-erstellen`,
    footer: { text: 'Qeekers Server Bot' } }],
};
const rulesMsg = {
  embeds: [{ color: GOLD, title: '📜 Regeln', description: [
    '**1.** Sei respektvoll – keine Beleidigungen, kein Rassismus, kein Mobbing.',
    '**2.** Kein Spam, keine Werbung für andere Server oder Clients.',
    '**3.** Keine NSFW-Inhalte, keine Gewalt- oder Gruselbilder.',
    '**4.** Keine Cheats, Hacks oder gecrackten Clients teilen.',
    '**5.** Bugs und Vorschläge bitte als **Ticket** in 🎫│ticket-erstellen.',
    '**6.** Gib niemals Passwörter, Codes oder Kontodaten weiter – das Team fragt nie danach.',
    '**7.** Hör auf das Team. Bei Problemen: Ticket öffnen.',
    '\nMit dem Knopf unten akzeptierst du die Regeln und bekommst die Rolle **✅ Mitglied**.'].join('\n') }],
  components: [row(btn('verify', 'Regeln akzeptieren', 3, '✅'))],
};
const rolesMsg = {
  embeds: [{ color: BLUE, title: '🎭 Rollen', description: 'Klick auf einen Knopf, um eine Rolle zu bekommen – nochmal klicken nimmt sie wieder weg.\n\n🔔 **Updates** – neue Versionen & Ankündigungen\n🎉 **Giveaways** – wenn es was zu gewinnen gibt\n📊 **Umfragen** – mitbestimmen\n🎮 **Events** – Events auf ThunderSMP\n🧪 **Tester** – neue Funktionen zuerst testen' }],
  components: [row(btn('role:ping_updates', 'Updates', 2, '🔔'), btn('role:ping_giveaways', 'Giveaways', 2, '🎉'), btn('role:ping_polls', 'Umfragen', 2, '📊'), btn('role:ping_events', 'Events', 2, '🎮'), btn('role:beta', 'Tester', 1, '🧪'))],
};
const ticketMsg = {
  embeds: [{ color: GOLD, title: '🎫 Ticket erstellen', description: 'Du hast einen **Bug** gefunden, eine **Idee** für den Client oder brauchst **Hilfe**?\nKlick unten – es öffnet sich ein privater Kanal nur für dich und das Team.\n\n🐞 **Bug melden** – etwas funktioniert nicht\n💡 **Vorschlag** – neue Cosmetics, Funktionen, Verbesserungen\n❓ **Support** – Fragen zu Konto, Coins, Shop' }],
  components: [row(btn('tk:open:bug', 'Bug melden', 4, '🐞'), btn('tk:open:idea', 'Vorschlag', 3, '💡'), btn('tk:open:help', 'Support', 2, '❓'))],
};
const downloadMsg = () => ({
  embeds: [{ color: GOLD, title: '⬇️ Qeekers Client herunterladen', description: 'Der Release ist da! Lade den Installer herunter, starte ihn und melde dich mit deinem Microsoft-Konto an.\n\n' +
    '• Kostenlos für Windows: `Qeekers-Client-Setup.exe`\n• Alle Minecraft-Versionen ab **1.8** – Java lädt der Launcher selbst\n• Capes & Cosmetics im Spiel mit Fabric in 24 Versionen: **1.20.2 bis 26.4.1**\n\n' +
    'Am Client wird laufend weitergebaut. Wenn etwas hakt oder du eine Idee hast, öffne ein Ticket in 🎫│ticket-erstellen. Danke! 💛' }],
  components: [row(link(DOWNLOAD, 'Jetzt herunterladen', '⬇️'))],
});
const faqMsg = {
  embeds: [{ color: BLUE, title: '❓ Häufige Fragen', fields: [
    { name: 'Kostet der Client etwas?', value: 'Nein. Q-Coins für Cosmetics gibt es wöchentlich gratis (50 Coins) oder im Store.' },
    { name: 'Welche Versionen gehen?', value: 'Alle von 1.8 bis zur neuesten. Capes & Cosmetics sieht man mit der Qeekers-Mod (Fabric, 1.20.2 bis 26.4.1).' },
    { name: 'Wer sieht meine Cosmetics?', value: 'Alle, die den Qeekers Client nutzen.' },
    { name: 'Windows warnt beim Installieren?', value: 'Normal bei neuen Programmen ohne teures Zertifikat: „Weitere Informationen“ → „Trotzdem ausführen“.' },
    { name: 'Etwas geht nicht?', value: 'Ticket in 🎫│ticket-erstellen – mit Screenshot und kurzer Beschreibung.' },
  ] }],
};
const HELP = {
  color: GOLD, title: '🤖 Qeekers Server Bot – Befehle', description: [
    '`/status` – ist ThunderSMP online?', '`/profil <spieler>` – Cosmetics eines Spielers', '`/download` – Client herunterladen', '`/ticket` – Ticket öffnen',
    '\n**Team**', '`/giveaway start|beenden|reroll`', '`/umfrage`', '`/ankuendigung`', '`/setup` – Server einrichten (nur Admins)'].join('\n'),
};

// ---------- Tickets ----------
const TK = {
  bug: { label: 'Bug', emoji: '🐞', color: RED, q1: 'Was ist kaputt?', q2: 'Wie kann man es nachmachen? (Version, Schritte)', p1: 'z. B. Flügel stecken im Kopf', p2: '1. Launcher öffnen 2. …' },
  idea: { label: 'Vorschlag', emoji: '💡', color: GREEN, q1: 'Deine Idee in einem Satz', q2: 'Beschreib sie genauer', p1: 'z. B. Drachen-Pet', p2: 'Wie soll es aussehen, was soll es können?' },
  help: { label: 'Support', emoji: '❓', color: BLUE, q1: 'Worum geht es?', q2: 'Beschreib dein Problem', p1: 'z. B. Coins fehlen', p2: '…' },
};
function ticketModal(kind) {
  const t = TK[kind];
  return json({ type: 9, data: { custom_id: `tk:modal:${kind}`, title: `${t.emoji} ${t.label}`, components: [
    row({ type: 4, custom_id: 'title', style: 1, label: t.q1, placeholder: t.p1, required: true, max_length: 100 }),
    row({ type: 4, custom_id: 'body', style: 2, label: t.q2, placeholder: t.p2, required: true, max_length: 1500 }),
    row({ type: 4, custom_id: 'mc', style: 1, label: 'Minecraft-Name (optional)', required: false, max_length: 16 }),
  ] } });
}
async function createTicket(env, i, kind) {
  const gid = i.guild_id, user = i.member.user, cfg = await guildCfg(env, gid), t = TK[kind];
  const val = (id) => i.data.components.flatMap((r) => r.components).find((c) => c.custom_id === id)?.value || '';
  const n = (await env.BOT.get(`bot:tkn:${gid}`).then(Number).catch(() => 0)) + 1;
  await env.BOT.put(`bot:tkn:${gid}`, String(n));
  const staff = STAFF.map((k) => cfg.roles[k]).filter(Boolean);
  const ow = [{ id: gid, type: 0, allow: '0', deny: bits(P.VIEW) },
    { id: user.id, type: 1, allow: bits(...TALK), deny: '0' },
    ...staff.map((r) => ({ id: r, type: 0, allow: bits(...TALK, P.MANAGE_MESSAGES), deny: '0' }))];
  const name = `${t.emoji}│${kind === 'bug' ? 'bug' : kind === 'idea' ? 'idee' : 'hilfe'}-${String(n).padStart(3, '0')}-${user.username}`.toLowerCase().slice(0, 90);
  const ch = await dc(env, 'POST', `/guilds/${gid}/channels`, { name, type: 0, parent_id: cfg.ch.cat_tickets, permission_overwrites: ow, topic: `${t.label}-Ticket von ${user.username}` }, 'Ticket');
  await dc(env, 'POST', `/channels/${ch.id}/messages`, {
    content: `<@${user.id}>${cfg.roles.support ? ` <@&${cfg.roles.support}>` : ''}`,
    allowed_mentions: { users: [user.id], roles: cfg.roles.support ? [cfg.roles.support] : [] },
    embeds: [{ color: t.color, title: `${t.emoji} ${t.label} #${n}: ${val('title')}`, description: val('body'),
      fields: val('mc') ? [{ name: 'Minecraft', value: val('mc'), inline: true }] : [],
      footer: { text: 'Das Team meldet sich hier. Schreib gern noch Screenshots dazu.' }, timestamp: new Date().toISOString() }],
    components: [row(btn('tk:close', 'Ticket schließen', 4, '🔒'))],
  });
  if (cfg.ch.log) await dc(env, 'POST', `/channels/${cfg.ch.log}/messages`, { content: `🎫 Neues ${t.label}-Ticket #${n} von ${user.username}: <#${ch.id}>`, allowed_mentions: { parse: [] } }).catch(() => {});
  return ch.id;
}

// ---------- Giveaways ----------
function gwEmbed(g, ended) {
  const lines = [g.info ? `${g.info}\n` : '', ended ? `Beendet ${ts(g.end)}` : `Endet ${ts(g.end)} (${ts(g.end, 'f')})`,
    `Gewinner: **${g.winners}** · Teilnehmer: **${g.entries.length}**`, `Gestartet von <@${g.host}>`,
    ended ? `\n🏆 ${g.won && g.won.length ? g.won.map((u) => `<@${u}>`).join(', ') : 'Keine Teilnehmer 😢'}` : ''].filter(Boolean);
  return { color: ended ? 0x2b2b31 : GOLD, title: `🎉 ${g.prize}`, description: lines.join('\n'), footer: { text: `ID ${g.id}${ended ? ' · beendet' : ' · klick auf Teilnehmen!'}` } };
}
const gwButtons = (g, ended) => [row(btn(`gw:join:${g.id}`, ended ? 'Beendet' : `Teilnehmen (${g.entries.length})`, ended ? 2 : 1, '🎉', ended))];
function draw(entries, n) {
  const pool = [...entries], out = [];
  while (pool.length && out.length < n) {
    const r = new Uint32Array(1); crypto.getRandomValues(r);
    out.push(pool.splice(r[0] % pool.length, 1)[0]);
  }
  return out;
}
async function endGiveaway(env, id, reroll = false) {
  const g = await env.BOT.get(`bot:gw:${id}`, 'json');
  if (!g) return null;
  const pool = reroll ? g.entries.filter((u) => !(g.won || []).includes(u)) : g.entries;
  g.won = draw(pool.length ? pool : g.entries, g.winners);
  g.ended = true; g.end = reroll ? g.end : Math.min(g.end, Date.now());
  await env.BOT.put(`bot:gw:${id}`, JSON.stringify(g), { expirationTtl: 60 * 864e2 });
  const idx = ((await env.BOT.get('bot:gw:index', 'json')) || []).filter((x) => x !== id);
  await env.BOT.put('bot:gw:index', JSON.stringify(idx));
  await dc(env, 'PATCH', `/channels/${g.channel}/messages/${g.message}`, { embeds: [gwEmbed(g, true)], components: gwButtons(g, true) }).catch(() => {});
  await dc(env, 'POST', `/channels/${g.channel}/messages`, {
    content: g.won.length ? `🎊 ${reroll ? 'Neu gezogen' : 'Glückwunsch'} ${g.won.map((u) => `<@${u}>`).join(', ')}! Du hast **${g.prize}** gewonnen. Öffne ein Ticket, um deinen Gewinn abzuholen.` : `Das Giveaway **${g.prize}** ist vorbei – leider ohne Teilnehmer.`,
    allowed_mentions: { users: g.won }, message_reference: { message_id: g.message },
  }).catch(() => {});
  return g;
}

// ---------- Umfragen ----------
function pollView(p) {
  const total = p.votes ? Object.keys(p.votes).length : 0;
  const count = (i) => Object.values(p.votes || {}).filter((v) => v === i).length;
  const bar = (k) => '█'.repeat(Math.round(k * 12)) + '░'.repeat(12 - Math.round(k * 12));
  return {
    embeds: [{ color: BLUE, title: `📊 ${p.q}`, description: p.opts.map((o, i) => { const c = count(i), k = total ? c / total : 0; return `**${o}**\n\`${bar(k)}\` ${Math.round(k * 100)} % (${c})`; }).join('\n\n'), footer: { text: `${total} Stimme(n) · nochmal klicken = Stimme ändern` } }],
    components: [row(...p.opts.map((o, i) => btn(`poll:${p.id}:${i}`, o.slice(0, 70), 2)))],
  };
}

// ---------- Interaktionen ----------
async function onCommand(env, ctx, i) {
  const name = i.data.name, gid = i.guild_id;
  if (name === 'hilfe') return embedReply(HELP);
  if (name === 'download' || name === 'beta') return embedReply(downloadMsg().embeds[0], { components: downloadMsg().components });
  if (name === 'ticket') return reply('Was möchtest du melden?', { components: ticketMsg.components });
  if (name === 'status') {
    const s = await fetch(`https://api.mcsrvstat.us/3/${MC_SERVER}`, { headers: { 'User-Agent': 'QeekersServerBot' } }).then((r) => r.json()).catch(() => null);
    if (!s) return reply('Status konnte nicht abgefragt werden.');
    return embedReply({ color: s.online ? GREEN : RED, title: `${s.online ? '🟢' : '🔴'} ${MC_SERVER}`, description: s.online
      ? `**${s.players?.online ?? 0}/${s.players?.max ?? '?'}** Spieler online\nVersion: ${s.version || '?'}\n${(s.motd?.clean || []).join('\n')}${s.players?.list ? `\n\n${s.players.list.map((p) => p.name).slice(0, 20).join(', ')}` : ''}`
      : 'Der Server ist gerade offline.' }, { public: true });
  }
  if (name === 'profil') {
    const n = String(opt(i.data, 'spieler') || '');
    // Mojang blockt Cloudflare – Name -> UUID über playerdb.co
    const pdb = await fetch(`https://playerdb.co/api/player/minecraft/${encodeURIComponent(n)}`, { headers: { 'User-Agent': 'QeekersServerBot/1.0' } }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const pl = pdb && pdb.success && pdb.data && pdb.data.player;
    const prof = pl ? { id: String(pl.raw_id || pl.id).replace(/-/g, ''), name: pl.username } : null;
    if (!prof) return reply(`Spieler **${n}** nicht gefunden.`);
    const cos = await fetch(`${QK_API}/cosmetics/${prof.id}.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    const list = cos && cos.equipped && cos.equipped.length ? cos.equipped.map((x) => `• ${x.replace(/-/g, ' ')}`).join('\n') : 'Noch keine Cosmetics angelegt.';
    return embedReply({ color: GOLD, title: `👤 ${prof.name}`, thumbnail: { url: `https://mc-heads.net/body/${prof.id}/120` }, description: `**Angelegte Cosmetics**\n${list}` }, { public: true });
  }
  const cfg = await guildCfg(env, gid);
  if (name === 'setup') {
    cfg.owner = cfg.owner || i.member.user.id; await saveCfg(env, gid, cfg);
    await env.BOT.put(`bot:setup:${gid}`, JSON.stringify({ token: i.token, at: Date.now() }), { expirationTtl: 3600 });
    const idx = new Set((await env.BOT.get('bot:setup:index', 'json')) || []); idx.add(gid);
    await env.BOT.put('bot:setup:index', JSON.stringify([...idx]));
    ctx.waitUntil(setupStep(env, gid));
    return json({ type: 5, data: { flags: 64 } });
  }
  if (name === 'giveaway') {
    const sub = i.data.options[0].name;
    if (sub === 'start') {
      const dur = parseDuration(opt(i.data, 'dauer'));
      if (dur < 60e3 || dur > 30 * 864e5) return reply('Dauer bitte zwischen 1 Minute und 30 Tagen, z. B. `30m`, `2h`, `1d`.');
      const channel = opt(i.data, 'kanal') || cfg.ch.giveaways || i.channel_id;
      const g = { id: Math.random().toString(36).slice(2, 8), guild: gid, channel, prize: opt(i.data, 'preis'), winners: opt(i.data, 'gewinner') || 1,
        info: opt(i.data, 'info') || '', end: Date.now() + dur, host: i.member.user.id, entries: [] };
      const ping = cfg.roles.ping_giveaways;
      const msg = await dc(env, 'POST', `/channels/${channel}/messages`, { content: ping ? `<@&${ping}>` : undefined, allowed_mentions: { roles: ping ? [ping] : [] }, embeds: [gwEmbed(g)], components: gwButtons(g) });
      g.message = msg.id;
      await env.BOT.put(`bot:gw:${g.id}`, JSON.stringify(g), { expirationTtl: 60 * 864e2 });
      const idx = (await env.BOT.get('bot:gw:index', 'json')) || []; idx.push(g.id);
      await env.BOT.put('bot:gw:index', JSON.stringify(idx));
      return reply(`🎉 Giveaway gestartet in <#${channel}> (ID \`${g.id}\`), endet ${ts(g.end)}.`);
    }
    const id = String(opt(i.data, 'id') || '').trim();
    const g = await endGiveaway(env, id, sub === 'reroll');
    return reply(g ? (g.won.length ? `Gewinner: ${g.won.map((u) => `<@${u}>`).join(', ')}` : 'Keine Teilnehmer.') : `Giveaway \`${id}\` nicht gefunden.`);
  }
  if (name === 'umfrage') {
    const opts = String(opt(i.data, 'optionen')).split(',').map((s) => s.trim()).filter(Boolean).slice(0, 5);
    if (opts.length < 2) return reply('Bitte mindestens 2 Antworten, mit Komma getrennt.');
    const p = { id: Math.random().toString(36).slice(2, 8), q: opt(i.data, 'frage'), opts, votes: {} };
    await env.BOT.put(`bot:poll:${p.id}`, JSON.stringify(p), { expirationTtl: 90 * 864e2 });
    const channel = cfg.ch.polls || i.channel_id, ping = cfg.roles.ping_polls;
    await dc(env, 'POST', `/channels/${channel}/messages`, { ...pollView(p), content: ping ? `<@&${ping}>` : undefined, allowed_mentions: { roles: ping ? [ping] : [] } });
    return reply(`📊 Umfrage gepostet in <#${channel}>.`);
  }
  if (name === 'ankuendigung') {
    const where = cfg.ch[opt(i.data, 'kanal') || 'news'] || i.channel_id, ping = opt(i.data, 'ping') && cfg.roles.ping_updates;
    await dc(env, 'POST', `/channels/${where}/messages`, {
      content: ping ? `<@&${ping}>` : undefined, allowed_mentions: { roles: ping ? [ping] : [] },
      embeds: [{ color: GOLD, title: opt(i.data, 'titel'), description: String(opt(i.data, 'text')).replace(/\\n/g, '\n'), footer: { text: `von ${i.member.user.username}` }, timestamp: new Date().toISOString() }],
    });
    return reply(`📢 Gepostet in <#${where}>.`);
  }
  return reply('Unbekannter Befehl.');
}

async function onComponent(env, ctx, i) {
  const id = i.data.custom_id, gid = i.guild_id, uid = i.member.user.id;
  if (id.startsWith('tk:open:')) return ticketModal(id.split(':')[2]);
  const cfg = await guildCfg(env, gid);
  if (id === 'verify') {
    if (!cfg.roles.member) return reply('Der Server ist noch nicht eingerichtet (/setup).');
    if (i.member.roles.includes(cfg.roles.member)) return reply('✅ Du hast die Regeln schon akzeptiert. Viel Spaß!');
    await dc(env, 'PUT', `/guilds/${gid}/members/${uid}/roles/${cfg.roles.member}`, undefined, 'Regeln akzeptiert');
    return reply('✅ Danke! Du bist jetzt **Mitglied** und siehst alle Kanäle. Hol dir noch Rollen in 🎭│rollen.');
  }
  if (id.startsWith('role:')) {
    const key = id.slice(5), rid = cfg.roles[key];
    if (!rid) return reply('Diese Rolle gibt es noch nicht.');
    const has = i.member.roles.includes(rid);
    await dc(env, has ? 'DELETE' : 'PUT', `/guilds/${gid}/members/${uid}/roles/${rid}`, undefined, 'Selbst-Rolle');
    return reply(has ? `➖ Rolle <@&${rid}> entfernt.` : `➕ Du hast jetzt <@&${rid}>.`);
  }
  if (id === 'tk:close') {
    const ch = await dc(env, 'GET', `/channels/${i.channel_id}`);
    const opener = (ch.permission_overwrites || []).find((o) => o.type === 1);
    if (!isStaff(i.member, cfg) && (!opener || opener.id !== uid)) return reply('Nur das Team oder der Ersteller kann das Ticket schließen.');
    const ow = (ch.permission_overwrites || []).map((o) => (o.type === 1 ? { ...o, allow: bits(P.VIEW, P.HISTORY), deny: bits(P.SEND) } : o));
    await dc(env, 'PATCH', `/channels/${i.channel_id}`, { name: ch.name.replace(/^[^│]*│/, '🔒│geschlossen-').slice(0, 90), permission_overwrites: ow }, 'Ticket geschlossen');
    return json({ type: 4, data: { embeds: [{ color: 0x2b2b31, description: `🔒 Ticket geschlossen von <@${uid}>.` }], components: [row(btn('tk:reopen', 'Wieder öffnen', 2, '🔓'), btn('tk:delete', 'Löschen', 4, '🗑️'))], allowed_mentions: { parse: [] } } });
  }
  if (id === 'tk:reopen' || id === 'tk:delete') {
    if (!isStaff(i.member, cfg)) return reply('Nur das Team darf das.');
    if (id === 'tk:delete') { ctx.waitUntil(sleep(2000).then(() => dc(env, 'DELETE', `/channels/${i.channel_id}`, undefined, 'Ticket gelöscht'))); return reply('🗑️ Kanal wird gelöscht …', { public: true }); }
    const ch = await dc(env, 'GET', `/channels/${i.channel_id}`);
    const ow = (ch.permission_overwrites || []).map((o) => (o.type === 1 ? { ...o, allow: bits(...TALK), deny: '0' } : o));
    await dc(env, 'PATCH', `/channels/${i.channel_id}`, { name: ch.name.replace('🔒│geschlossen-', '🎫│'), permission_overwrites: ow });
    return reply('🔓 Ticket wieder offen.', { public: true });
  }
  if (id.startsWith('gw:join:')) {
    const g = await env.BOT.get(`bot:gw:${id.split(':')[2]}`, 'json');
    if (!g || g.ended) return reply('Dieses Giveaway ist vorbei.');
    const inside = g.entries.includes(uid);
    g.entries = inside ? g.entries.filter((x) => x !== uid) : [...g.entries, uid];
    await env.BOT.put(`bot:gw:${g.id}`, JSON.stringify(g), { expirationTtl: 60 * 864e2 });
    ctx.waitUntil(followup(env, i.token, { content: inside ? '➖ Du machst nicht mehr mit.' : '🎉 Du bist dabei! Viel Glück!', flags: 64 }));
    return json({ type: 7, data: { embeds: [gwEmbed(g)], components: gwButtons(g) } });
  }
  if (id.startsWith('poll:')) {
    const [, pid, k] = id.split(':');
    const p = await env.BOT.get(`bot:poll:${pid}`, 'json');
    if (!p) return reply('Diese Umfrage ist abgelaufen.');
    p.votes = p.votes || {}; p.votes[uid] = Number(k);
    await env.BOT.put(`bot:poll:${pid}`, JSON.stringify(p), { expirationTtl: 90 * 864e2 });
    return json({ type: 7, data: pollView(p) });
  }
  return reply('Unbekannter Knopf.');
}

async function onModal(env, ctx, i) {
  const id = i.data.custom_id;
  if (id.startsWith('tk:modal:')) {
    const kind = id.split(':')[2];
    ctx.waitUntil(createTicket(env, i, kind)
      .then((ch) => editReply(env, i.token, { content: `✅ Dein Ticket ist offen: <#${ch}>` }))
      .catch((e) => editReply(env, i.token, { content: `⚠️ Ticket konnte nicht erstellt werden: ${String(e.message).slice(0, 200)}` })));
    return json({ type: 5, data: { flags: 64 } });
  }
  return reply('?');
}

// KV erlaubt ~1 Schreibvorgang pro Sekunde je Schlüssel – bei 429 kurz warten und nochmal
function withKv(env) {
  if (!env.BOT || env.BOT.__qk) return env;
  const kv = env.BOT, last = new Map();
  const put = async (k, v, o) => {
    const wait = 1100 - (Date.now() - (last.get(k) || 0));
    if (wait > 0) await sleep(wait);
    for (let i = 0; ; i++) {
      try { const r = await kv.put(k, v, o); last.set(k, Date.now()); return r; }
      catch (e) { if (i >= 3 || !/429|Too Many/i.test(String(e.message))) throw e; await sleep(1200 * (i + 1)); }
    }
  };
  return { ...env, BOT: { __qk: true, get: (...a) => kv.get(...a), delete: (...a) => kv.delete(...a), list: (...a) => kv.list(...a), put } };
}

// ---------- Einstieg ----------
export default {
  async fetch(req, rawEnv, ctx) {
    const env = withKv(rawEnv);
    const url = new URL(req.url);
    if (req.method === 'GET' && url.pathname === '/') return new Response('Qeekers Server Bot läuft ✅');
    if (req.method === 'GET' && url.pathname === '/register') {
      if (!env.DISCORD_TOKEN || !env.DISCORD_APP_ID) return new Response('DISCORD_TOKEN oder DISCORD_APP_ID fehlt', { status: 500 });
      try { const r = await dc(env, 'PUT', `/applications/${env.DISCORD_APP_ID}/commands`, COMMANDS); return new Response(`✅ ${r.length} Befehle angemeldet: ${r.map((c) => '/' + c.name).join(', ')}`); }
      catch (e) { return new Response('Fehler: ' + e.message, { status: 500 }); }
    }
    if (req.method !== 'POST') return new Response('not found', { status: 404 });
    const body = await req.text();
    if (!(await verify(req, env, body))) return new Response('bad signature', { status: 401 });
    const i = JSON.parse(body);
    try {
      if (i.type === 1) return json({ type: 1 });
      if (!env.BOT) return reply('KV-Speicher BOT fehlt (Worker → Settings → Bindings).');
      if (i.type === 2) return await onCommand(env, ctx, i);
      if (i.type === 3) return await onComponent(env, ctx, i);
      if (i.type === 5) return await onModal(env, ctx, i);
    } catch (e) {
      console.error(e);
      return reply(`⚠️ Fehler: ${String(e.message).slice(0, 300)}`);
    }
    return reply('?');
  },
  // Jede Minute: abgelaufene Giveaways beenden, laufendes Setup weitermachen
  async scheduled(_ev, rawEnv, ctx) {
    const env = withKv(rawEnv);
    if (!env.BOT) return;
    ctx.waitUntil(umzug(env).catch((e) => console.error('Umzug', e)));
    const idx = (await env.BOT.get('bot:gw:index', 'json')) || [];
    for (const id of idx) {
      const g = await env.BOT.get(`bot:gw:${id}`, 'json');
      if (!g) { await env.BOT.put('bot:gw:index', JSON.stringify(idx.filter((x) => x !== id))); continue; }
      if (g.end <= Date.now()) ctx.waitUntil(endGiveaway(env, id));
    }
    const setups = (await env.BOT.get('bot:setup:index', 'json')) || [];
    const left = [];
    for (const gid of setups) {
      if (await env.BOT.get(`bot:setup:${gid}`)) { left.push(gid); ctx.waitUntil(setupStep(env, gid)); }
    }
    if (left.length !== setups.length) await env.BOT.put('bot:setup:index', JSON.stringify(left));
  },
};
