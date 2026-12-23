// Test des Bots mit nachgebauter Discord-API und KV (ohne Netz)
import { webcrypto as wc } from 'node:crypto';
const kp = await wc.subtle.generateKey({ name: 'Ed25519' }, true, ['sign', 'verify']);
const pub = Buffer.from(await wc.subtle.exportKey('raw', kp.publicKey)).toString('hex');
const kv = new Map();
const lastW = new Map(); let kv429 = 0;
const BOT = { get: async (k, t) => { const v = kv.get(k); return v == null ? null : t === 'json' ? JSON.parse(v) : v; }, put: async (k, v) => { if (Date.now() - (lastW.get(k) || 0) < 1000) { kv429++; throw new Error('KV PUT failed: 429 Too Many Requests'); } lastW.set(k, Date.now()); kv.set(k, String(v)); }, delete: async (k) => { kv.delete(k); } };
BOT.list = async ({ prefix }) => ({ keys: [...kv.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })) });
const env = { BOT, DISCORD_TOKEN: 'x', DISCORD_PUBLIC_KEY: pub, DISCORD_APP_ID: '999' };
let calls = [], nid = 100;
const roles = [{ id: 'G', name: '@everyone', position: 0 }, { id: 'botrole', name: 'Qeekers Bot', position: 1, tags: { bot_id: '999' } }];
const chans = []; const msgs = {}; const memberRoles = new Set();
globalThis.fetch = async (url, o = {}) => {
  const m = o.method || 'GET'; const body = o.body ? JSON.parse(o.body) : undefined; const u = String(url);
  calls.push(`${m} ${u.replace('https://discord.com/api/v10', '')}`);
  const ok = (j, s = 200) => new Response(j === null ? null : JSON.stringify(j), { status: s });
  let mm;
  if (u.includes('mcsrvstat')) return ok({ online: true, players: { online: 3, max: 50 }, version: 'Paper 1.21', motd: { clean: ['ThunderSMP'] } });
  if (m === 'GET' && /\/guilds\/G\/roles$/.test(u)) return ok(roles);
  if (m === 'POST' && /\/guilds\/G\/roles$/.test(u)) { const r = { id: 'r' + nid++, ...body, position: 1 }; roles.push(r); return ok(r); }
  if (m === 'PATCH' && /\/guilds\/G\/roles$/.test(u)) return ok(roles);
  if (m === 'GET' && /\/guilds\/G\/channels$/.test(u)) return ok(chans);
  if (m === 'POST' && /\/guilds\/G\/channels$/.test(u)) { const c = { id: 'c' + nid++, ...body }; chans.push(c); return ok(c); }
  if ((mm = u.match(/\/channels\/(\w+)\/messages$/)) && m === 'POST') { const x = { id: 'm' + nid++, channel_id: mm[1], ...body }; (msgs[mm[1]] ||= []).push(x); return ok(x); }
  if ((mm = u.match(/\/channels\/(\w+)\/messages\/(\w+)$/)) && m === 'PATCH') { const x = (msgs[mm[1]] || []).find((y) => y.id === mm[2]); if (x) Object.assign(x, body); return ok({ id: mm[2] }); }
  if ((mm = u.match(/\/channels\/(\w+)\/messages\?/)) && m === 'GET') return ok((msgs[mm[1]] || []).map((x) => ({ ...x, id: x.id.replace('m', ''), author: x.author || { id: '999' } })).reverse());
  if ((mm = u.match(/\/channels\/(\w+)\/messages\/(\d+)$/))) return ok({});
  if ((mm = u.match(/\/guilds\/G\/roles\/(\w+)$/)) && m === 'PATCH') return ok(Object.assign(roles.find((x) => x.id === mm[1]), body));
  if ((mm = u.match(/\/channels\/(\w+)\/invites$/))) return ok({ code: 'qeekers' });
  if ((mm = u.match(/\/channels\/(\w+)$/))) { const c = chans.find((x) => x.id === mm[1]); if (m === 'PATCH') Object.assign(c, body); if (m === 'DELETE') return ok(null, 204); return ok(c); }
  if ((mm = u.match(/\/members\/(\w+)\/roles\/(\w+)$/))) { if (m === 'PUT') memberRoles.add(mm[2]); else memberRoles.delete(mm[2]); return ok(null, 204); }
  if (/\/guilds\/G$/.test(u)) return ok({});
  if (u.includes('/webhooks/')) return ok({});
  if (u.includes('/applications/')) return ok(body.map((c, i) => ({ ...c, id: String(i) })));
  return ok({ unknown: u }, 404);
};
const { default: bot } = await import('./worker.js');
const waits = [];
const ctx = { waitUntil: (p) => waits.push(p) };
const flush = async () => { while (waits.length) await waits.shift(); };
async function send(i) {
  const body = JSON.stringify(i), t = String(Math.floor(Date.now() / 1000));
  const sig = Buffer.from(await wc.subtle.sign('Ed25519', kp.privateKey, new TextEncoder().encode(t + body))).toString('hex');
  const r = await bot.fetch(new Request('https://bot/', { method: 'POST', body, headers: { 'X-Signature-Ed25519': sig, 'X-Signature-Timestamp': t } }), env, ctx);
  const j = r.status === 200 ? await r.json() : r.status; await flush(); return j;
}
const member = (rolesArr = [], perms = '8') => ({ user: { id: 'U1', username: 'qeeker' }, roles: rolesArr, permissions: perms });
const ok = (c, m) => console.log((c ? 'OK  ' : 'FAIL') + ' ' + m);
ok((await send({ type: 1 })).type === 1, 'ping');
const bad = await bot.fetch(new Request('https://bot/', { method: 'POST', body: '{}', headers: { 'X-Signature-Ed25519': '00'.repeat(64), 'X-Signature-Timestamp': '1' } }), env, ctx);
ok(bad.status === 401, 'bad signature rejected');
let r = await send({ type: 2, guild_id: 'G', channel_id: 'cX', token: 'tok', member: member(), data: { name: 'setup' } });
ok(r.type === 5, 'setup deferred');
for (let k = 0; k < 6 && kv.has('bot:setup:G'); k++) { kv.delete('bot:setup:lock:G'); await bot.scheduled({}, env, ctx); await flush(); }
const cfg = JSON.parse(kv.get('bot:g:G'));
ok(!kv.has('bot:setup:G'), 'setup finished');
ok(Object.keys(cfg.roles).length === 11, 'roles ' + Object.keys(cfg.roles).length);
ok(chans.length === 28, 'channels ' + chans.length);
ok(chans.filter((c) => c.parent_id).every((c) => chans.find((p) => p.id === c.parent_id)), 'parents ok');
ok(cfg.invite === 'https://discord.gg/qeekers', 'invite');
ok(memberRoles.has(cfg.roles.owner), 'owner role given');
ok(Object.keys(cfg.posted).length === 6, 'panels posted');
const before = chans.length; kv.set('bot:setup:G', JSON.stringify({ token: 't' })); kv.delete('bot:setup:lock:G');
await bot.scheduled({}, env, ctx); await flush(); kv.set('bot:setup:index', '["G"]');
ok(chans.length === before, 'setup idempotent');
// Regeln + Rollen
r = await send({ type: 3, guild_id: 'G', channel_id: cfg.ch.rules, token: 't', member: member([], '0'), data: { custom_id: 'verify' } });
ok(memberRoles.has(cfg.roles.member) && r.data.flags === 64, 'verify gives member');
r = await send({ type: 3, guild_id: 'G', channel_id: cfg.ch.roles, token: 't', member: member([], '0'), data: { custom_id: 'role:ping_updates' } });
ok(memberRoles.has(cfg.roles.ping_updates), 'self role add');
r = await send({ type: 3, guild_id: 'G', channel_id: cfg.ch.roles, token: 't', member: member([cfg.roles.ping_updates], '0'), data: { custom_id: 'role:ping_updates' } });
ok(!memberRoles.has(cfg.roles.ping_updates), 'self role remove');
// Ticket
r = await send({ type: 3, guild_id: 'G', channel_id: cfg.ch.tickets, token: 't', member: member([], '0'), data: { custom_id: 'tk:open:bug' } });
ok(r.type === 9 && r.data.custom_id === 'tk:modal:bug', 'ticket modal');
r = await send({ type: 5, guild_id: 'G', channel_id: cfg.ch.tickets, token: 't', member: member([], '0'), data: { custom_id: 'tk:modal:bug', components: [{ components: [{ custom_id: 'title', value: 'Flügel im Kopf' }] }, { components: [{ custom_id: 'body', value: 'Bei Mech' }] }, { components: [{ custom_id: 'mc', value: 'qeeker' }] }] } });
const tk = chans.find((c) => c.name.includes('bug-001'));
ok(r.type === 5 && tk && tk.parent_id === cfg.ch.cat_tickets && tk.permission_overwrites.some((o) => o.id === 'U1' && o.type === 1), 'ticket channel ' + (tk && tk.name));
r = await send({ type: 3, guild_id: 'G', channel_id: tk.id, token: 't', member: member([], '0'), data: { custom_id: 'tk:close' } });
ok(tk.name.includes('geschlossen') && r.type === 4, 'ticket closed by opener');
r = await send({ type: 3, guild_id: 'G', channel_id: tk.id, token: 't', member: member([], '0'), data: { custom_id: 'tk:delete' } });
ok(r.data.content.includes('Nur das Team'), 'non-staff cannot delete');
// Giveaway
r = await send({ type: 2, guild_id: 'G', channel_id: 'cX', token: 't', member: member(), data: { name: 'giveaway', options: [{ type: 1, name: 'start', options: [{ name: 'preis', value: '1000 Q-Coins' }, { name: 'dauer', value: '2m' }, { name: 'gewinner', value: 1 }] }] } });
const gid_ = JSON.parse(kv.get('bot:gw:index'))[0];
ok(r.data.content.includes(gid_), 'giveaway started ' + gid_);
r = await send({ type: 3, guild_id: 'G', channel_id: cfg.ch.giveaways, token: 't', member: member([], '0'), data: { custom_id: `gw:join:${gid_}` } });
ok(r.type === 7 && r.data.components[0].components[0].label.includes('(1)'), 'join giveaway');
const g = JSON.parse(kv.get(`bot:gw:${gid_}`)); g.end = Date.now() - 1; kv.set(`bot:gw:${gid_}`, JSON.stringify(g));
await bot.scheduled({}, env, ctx); await flush();
const g2 = JSON.parse(kv.get(`bot:gw:${gid_}`));
ok(g2.ended && g2.won[0] === 'U1' && JSON.parse(kv.get('bot:gw:index')).length === 0, 'giveaway ended by cron, winner U1');
// Umfrage, Status, Hilfe
r = await send({ type: 2, guild_id: 'G', channel_id: 'cX', token: 't', member: member(), data: { name: 'umfrage', options: [{ name: 'frage', value: 'Nächstes Cosmetic?' }, { name: 'optionen', value: 'Drache, Hut, Aura' }] } });
const pmsg = msgs[cfg.ch.polls].at(-1); const pid = pmsg.components[0].components[0].custom_id.split(':')[1];
r = await send({ type: 3, guild_id: 'G', channel_id: cfg.ch.polls, token: 't', member: member([], '0'), data: { custom_id: `poll:${pid}:2` } });
ok(r.type === 7 && r.data.embeds[0].description.includes('100 %'), 'poll vote');
r = await send({ type: 2, guild_id: 'G', channel_id: 'cX', token: 't', member: member(), data: { name: 'status' } });
ok(r.data.embeds[0].title.includes('🟢'), 'status');
r = await send({ type: 2, guild_id: 'G', channel_id: 'cX', token: 't', member: member(), data: { name: 'hilfe' } });
ok(r.data.embeds[0].title.includes('Befehle'), 'hilfe');
const reg = await bot.fetch(new Request('https://bot/register'), env, ctx);
ok((await reg.text()).includes('9 Befehle'), 'register commands');
// Umzug Beta -> Release
const dl = chans.find((c) => c.id === cfg.ch.download), rb = roles.find((x) => x.id === cfg.roles.beta);
dl.name = '⬇️│beta-download'; dl.topic = 'Hier gibt es die Beta'; rb.name = '🧪 Beta-Tester'; const own = msgs[dl.id][0]; own.embeds = [{ title: 'Beta' }]; own.id = 'm' + own.id.slice(1);
msgs[dl.id].push({ id: 'm9999', author: { id: 'U1' }, embeds: [{ title: 'fremd' }] });
kv.delete('bot:umzug'); calls = []; const nChans = chans.length, nMsgs = msgs[dl.id].length;
await bot.scheduled({}, env, ctx); await flush();
ok(dl.name === '⬇️│download' && !/beta/i.test(dl.topic) && rb.name === '🧪 Tester', 'umzug: Kanal, Thema, Rolle');
ok(calls.some((c) => c === `PATCH /channels/${dl.id}/messages/${own.id.slice(1)}`), 'umzug: eigenes Panel bearbeitet');
ok(!calls.some((c) => c.startsWith('DELETE') || c.startsWith('POST') || c.includes('/messages/9999')) && chans.length === nChans && msgs[dl.id].length === nMsgs, 'umzug: nichts gelöscht, gepostet oder Fremdes geändert');
calls = []; await bot.scheduled({}, env, ctx); await flush(); ok(calls.length === 0, 'umzug: nur einmal');
console.log('Discord-Aufrufe gesamt:', calls.length);
console.log('KV-429 im Test:', kv429);
