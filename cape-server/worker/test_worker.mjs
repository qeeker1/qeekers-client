import crypto from 'node:crypto';
const mod = await import('./worker.js');
const W = mod.default;
// Mock KV
const store = new Map();
const QK = {
  async get(k, type) { const e = store.get(k); if (!e) return null; if (type === 'json') return JSON.parse(e.v); if (type === 'arrayBuffer') return e.v; return typeof e.v === 'string' ? e.v : new TextDecoder().decode(e.v); },
  async getWithMetadata(k, type) { const e = store.get(k); if (!e) return { value: null, metadata: null }; return { value: e.v === '' ? null : e.v, metadata: e.m || null }; },
  async put(k, v, o = {}) { store.set(k, { v, m: o.metadata }); },
  async delete(k) { store.delete(k); },
};
const env = { QK, TEBEX_SECRET: 'testsecret', ADMIN_KEY: 'adm', PRESET_BASE: 'https://qeekers-capes.pages.dev' };
// Mock Mojang profile
const realFetch = globalThis.fetch;
globalThis.fetch = async (u, o) => {
  if (String(u).includes('minecraftservices')) {
    const t = o.headers.Authorization;
    if (t === 'Bearer good') return new Response(JSON.stringify({ id: '0123456789abcdef0123456789abcdef', name: 'tester' }), { status: 200 });
    if (t === 'Bearer admin') return new Response(JSON.stringify({ id: '6ff570e199e24eeeb81776ea711420b0', name: 'qeeker' }), { status: 200 });
    return new Response('no', { status: 401 });
  }
  const pdb = { success: true, data: { player: { id: '01234567-89ab-cdef-0123-456789abcdef', raw_id: '0123456789abcdef0123456789abcdef', username: 'tester' } } };
  if (String(u).includes('playerdb.co/api/player/minecraft/tester') || String(u).includes('playerdb.co/api/player/minecraft/0123456789abcdef')) return new Response(JSON.stringify(pdb), { status: 200 });
  if (String(u).includes('playerdb.co')) return new Response(JSON.stringify({ success: false }), { status: 400 });
  return realFetch(u, o);
};
const call = async (method, path, { body, headers = {} } = {}) => {
  const r = await W.fetch(new Request('https://x.workers.dev' + path, { method, body, headers }), env);
  const ct = r.headers.get('Content-Type') || '';
  return { s: r.status, b: ct.includes('json') ? await r.json() : await r.text(), h: r.headers };
};
const A = { Authorization: 'Bearer good' };
const ok = (c, m) => console.log((c ? 'OK  ' : 'FAIL') + ' ' + m);
let r = await call('GET', '/health'); ok(r.s === 200, 'health');
r = await call('GET', '/shop/me'); ok(r.s === 401, 'shop/me without auth 401');
r = await call('GET', '/shop/me', { headers: A }); ok(r.b.coins === 200, 'start coins 200: ' + r.b.coins);
r = await call('POST', '/shop/daily', { headers: A }); ok(r.b.coins === 250, 'daily +50');
r = await call('POST', '/shop/daily', { headers: A }); ok(r.s === 400, 'double daily rejected');
r = await call('PUT', '/capes/preset/qeeker', { headers: A }); ok(r.s === 402, 'paid preset locked: ' + r.s);
r = await call('PUT', '/capes/preset/logo-white', { headers: A }); ok(r.s === 200, 'free preset ok: ' + JSON.stringify(r.b));
r = await call('GET', '/capes/0123456789abcdef0123456789abcdef.png'); ok(r.s === 302 && r.h.get('Location').endsWith('/logo-white.png'), 'preset redirect ' + r.h.get('Location'));
r = await call('POST', '/shop/buy', { headers: { ...A, 'Content-Type': 'application/json' }, body: JSON.stringify({ key: 'cosmetic:cat-ears' }) }); ok(r.s === 200 || r.s === 402, 'buy cat-ears: ' + r.s + ' ' + JSON.stringify(r.b).slice(0, 80));
r = await call('PUT', '/cosmetics', { headers: A, body: JSON.stringify({ equipped: ['angel-wings'] }) }); ok(r.s === 402, 'locked cosmetic rejected');
r = await call('POST', '/admin/grant', { headers: { 'X-Admin-Key': 'bad' }, body: '{}' }); ok(r.s === 403, 'admin bad key');
r = await call('GET', '/admin/me', { headers: A }); ok(r.b.admin === false, 'normal player is not admin');
r = await call('POST', '/admin/grant', { headers: A, body: JSON.stringify({ name: 'tester', coins: 999 }) }); ok(r.s === 403, 'normal player cannot grant');
const AD = { Authorization: 'Bearer admin' };
r = await call('GET', '/admin/me', { headers: AD }); ok(r.b.admin === true, 'qeeker is admin');
r = await call('GET', '/admin/player?q=tester', { headers: AD }); ok(r.s === 200 && r.b.uuid === '0123456789abcdef0123456789abcdef', 'admin finds player by name: ' + r.b.name + ' ' + r.b.coins);
r = await call('GET', '/admin/player?q=niemand123', { headers: AD }); ok(r.s === 404, 'unknown player 404');
r = await call('POST', '/admin/grant', { headers: AD, body: JSON.stringify({ name: 'tester', coins: 100, items: ['cape:purpleblud'] }) }); ok(r.s === 200 && r.b.owned.includes('cape:purpleblud'), 'admin gifts exclusive cape + 100 coins: ' + r.b.coins);
r = await call('POST', '/admin/grant', { headers: AD, body: JSON.stringify({ name: 'tester', coins: -50, removeItems: ['cape:purpleblud'] }) }); ok(r.s === 200 && !r.b.owned.includes('cape:purpleblud'), 'admin removes item + takes 50: ' + r.b.coins);
r = await call('POST', '/admin/grant', { headers: AD, body: JSON.stringify({ name: 'tester', coins: -100000 }) }); ok(r.b.coins === 0, 'coins never below 0');
r = await call('POST', '/admin/grant', { headers: AD, body: JSON.stringify({ name: 'tester', bundles: ['set-void'] }) }); ok(r.b.owned.some((k) => k.includes('void')), 'admin gifts a whole set');
r = await call('GET', '/admin/log', { headers: AD }); ok(Array.isArray(r.b) && r.b.length === 4 && r.b[0].by === 'qeeker', 'admin log written: ' + r.b.length);
r = await call('POST', '/admin/grant', { headers: { 'X-Admin-Key': 'adm' }, body: JSON.stringify({ uuid: '0123456789abcdef0123456789abcdef', coins: 5000 }) }); ok(r.s === 200, 'admin grant: ' + r.b.coins);
r = await call('POST', '/shop/buy', { headers: A, body: JSON.stringify({ bundle: 'set-himmel' }) }); ok(r.s === 200, 'bundle himmel: ' + JSON.stringify(r.b).slice(0, 100));
r = await call('PUT', '/cosmetics', { headers: A, body: JSON.stringify({ equipped: ['angel-wings'] }) }); ok(r.s === 200, 'equip owned cosmetic');
r = await call('GET', '/cosmetics/0123456789abcdef0123456789abcdef.json'); ok(r.s === 200 && r.b.equipped[0] === 'angel-wings', 'get cosmetics');
r = await call('PUT', '/cosmetics', { headers: A, body: JSON.stringify({ equipped: ['angel-wings'], adjust: { 'angel-wings': 1.3, 'other': 2 } }) }); ok(r.s === 200 && r.b.adjust['angel-wings'] === 1.5 && !r.b.adjust.other, 'adjust stored + rounded');
r = await call('GET', '/cosmetics/0123456789abcdef0123456789abcdef.json'); ok(r.b.adjust && r.b.adjust['angel-wings'] === 1.5, 'adjust served');
// cape upload
const png = (w, h) => { const b = Buffer.alloc(33); Buffer.from([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a]).copy(b); b.writeUInt32BE(13, 8); b.write('IHDR', 12, 'ascii'); b.writeUInt32BE(w, 16); b.writeUInt32BE(h, 20); return b; };
r = await call('PUT', '/capes', { headers: A, body: png(64, 33) }); ok(r.s === 400, 'bad cape size rejected');
r = await call('PUT', '/capes', { headers: A, body: png(128, 64) }); ok(r.s === 200, 'cape upload');
r = await call('GET', '/capes/0123456789abcdef0123456789abcdef.png'); ok(r.s === 200 && r.h.get('Content-Type') === 'image/png', 'get uploaded cape');
r = await call('DELETE', '/capes', { headers: A }); r = await call('GET', '/capes/0123456789abcdef0123456789abcdef.png'); ok(r.s === 404, 'cape deleted');
// tebex
const sig = (raw) => crypto.createHmac('sha256', 'testsecret').update(crypto.createHash('sha256').update(raw).digest('hex')).digest('hex');
let raw = JSON.stringify({ id: 'abc-123', type: 'validation.webhook', subject: {} });
r = await call('POST', '/tebex/webhook', { headers: { 'X-Signature': sig(raw) }, body: raw }); ok(r.s === 200 && r.b.id === 'abc-123', 'tebex validation');
r = await call('POST', '/tebex/webhook', { headers: { 'X-Signature': 'bad' }, body: raw }); ok(r.s === 403, 'tebex bad sig');
const before = (await call('GET', '/shop/me', { headers: A })).b.coins;
raw = JSON.stringify({ id: 'p1', type: 'payment.completed', subject: { transaction_id: 'tbx-1', products: [{ id: 7893129, quantity: 1, username: { id: '01234567-89ab-cdef-0123-456789abcdef' } }] } });
r = await call('POST', '/tebex/webhook', { headers: { 'X-Signature': sig(raw) }, body: raw });
r = await call('POST', '/tebex/webhook', { headers: { 'X-Signature': sig(raw) }, body: raw });
let me = (await call('GET', '/shop/me', { headers: A })).b; ok(me.coins === before + 1000 && me.owned.includes('cape:qeeker'), `starter credited once (${before} -> ${me.coins}, qeeker cape ${me.owned.includes('cape:qeeker')})`);
raw = JSON.stringify({ id: 'p2', type: 'payment.refunded', subject: { transaction_id: 'tbx-1', products: [{ id: 7893129, quantity: 1, username: { id: '0123456789abcdef0123456789abcdef' } }] } });
await call('POST', '/tebex/webhook', { headers: { 'X-Signature': sig(raw) }, body: raw });
me = (await call('GET', '/shop/me', { headers: A })).b; ok(me.coins === before && !me.owned.includes('cape:qeeker'), 'refund reverted: ' + me.coins);
// Nutzerliste + Bans
r = await call('GET', '/shop/me', { headers: A }); // Nutzer wird dabei erfasst
r = await call('GET', '/admin/users', { headers: AD }); ok(r.s === 200 && r.b.users.some((u) => u.uuid === '0123456789abcdef0123456789abcdef'), 'admin sees users list (' + r.b.count + ')');
r = await call('POST', '/admin/ban', { headers: AD, body: JSON.stringify({ name: 'tester', reason: 'Cheating' }) }); ok(r.s === 200 && r.b.banned, 'player banned');
r = await call('GET', '/shop/me', { headers: A }); ok(r.s === 403 && r.b.banned, 'banned player blocked from shop');
r = await call('PUT', '/cosmetics', { headers: A, body: JSON.stringify({ equipped: ['angel-wings'] }) }); ok(r.s === 403, 'banned player cannot equip cosmetics');
r = await call('POST', '/admin/unban', { headers: AD, body: JSON.stringify({ name: 'tester' }) }); ok(r.s === 200 && !r.b.banned, 'player unbanned');
r = await call('GET', '/shop/me', { headers: A }); ok(r.s === 200, 'unbanned player can use shop again');
r = await call('POST', '/admin/grant', { headers: AD, body: JSON.stringify({ name: 'tester', coins: 100000000 }) }); ok(r.s === 200 && r.b.coins >= 100000000, 'admin can give 100 million coins: ' + r.b.coins);
r = await W.fetch(new Request('https://x/health'), {}); ok(r.status === 500, 'missing KV binding message');
r = await W.fetch(new Request('https://x/'), env); ok(r.status === 200 && (await r.text()).includes('Qeekers'), 'root shows status page');
r = await W.fetch(new Request('https://x/admin'), env); ok(r.status === 200 && (await r.text()).includes('Owner-Men'), 'owner panel served at /admin');
r = await call('GET', '/admin/catalog', { headers: AD }); ok(r.s === 200 && Array.isArray(r.b.items) && r.b.items.some((i) => i.name), 'catalog has item names');
r = await call('POST', '/admin/config', { headers: AD, body: JSON.stringify({ news: 'Hallo', discordUrl: 'https://discord.gg/x', shopUrl: 'http://evil' }) }); ok(r.s === 200 && r.b.news === 'Hallo' && r.b.discordUrl === 'https://discord.gg/x' && r.b.shopUrl === '', 'client config saved, bad url dropped');
r = await W.fetch(new Request('https://x/config'), env); ok(r.status === 200 && (await r.json()).news === 'Hallo', 'public /config serves news');
r = await call('POST', '/admin/release', { headers: AD, body: JSON.stringify({ version: 'v1.0.0-beta.4' }) }); ok(r.s === 200 && r.b.version === '1.0.0-beta.4', 'update released for everyone');
r = await call('POST', '/admin/release', { headers: AD, body: JSON.stringify({ version: '<script>' }) }); ok(r.s === 400, 'bad version rejected');
r = await call('POST', '/admin/release', { body: JSON.stringify({ version: '9.9.9' }) }); ok(r.s >= 400, 'release needs owner');
await call('POST', '/admin/config', { headers: AD, body: JSON.stringify({ news: 'Neu' }) });
r = await W.fetch(new Request('https://x/config'), env); { const c = await r.json(); ok(c.news === 'Neu' && c.release.version === '1.0.0-beta.4', 'release survives text edits'); }
