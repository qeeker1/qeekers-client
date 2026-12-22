const { contextBridge, ipcRenderer } = require('electron');

// Nur diese Kanäle darf die Oberfläche aufrufen
const INVOKE = [
  'config:get', 'config:set',
  'auth:restore', 'auth:login', 'auth:logout', 'account:info',
  'skins:list', 'skins:pick', 'skins:save', 'skins:remove', 'skins:apply',
  'capes:presets', 'capes:mine', 'capes:pick', 'capes:removeMine', 'cape:current', 'cape:apply', 'cape:remove', 'cape:mojang',
  'cosmetics:defs', 'cosmetics:get', 'cosmetics:set', 'cosmetics:adjust', 'emotes:defs', 'cards:get',
  'shop:catalog', 'shop:me', 'shop:daily', 'shop:buy',
  'update:get', 'update:check', 'update:install', 'update:force', 'admin:release', 'admin:me', 'admin:player', 'admin:grant', 'admin:log', 'admin:users', 'admin:ban', 'admin:unban',
  'versions:list', 'mods:list', 'mods:toggle', 'mods:remove', 'mods:add', 'mods:search', 'mods:install', 'mods:boost',
  'server:ping', 'game:launch',
];
const SEND = ['win:minimize', 'win:maximize', 'win:close', 'open:external', 'open:gamedir', 'open:logs', 'open:mods'];
const EVENTS = ['launch:status', 'launch:progress', 'launch:started', 'launch:closed', 'update:status'];

contextBridge.exposeInMainWorld('qeekers', {
  call: (channel, arg) => {
    if (!INVOKE.includes(channel)) return Promise.reject(new Error(`Unbekannter Kanal: ${channel}`));
    return ipcRenderer.invoke(channel, arg);
  },
  send: (channel, arg) => { if (SEND.includes(channel)) ipcRenderer.send(channel, arg); },
  on: (channel, fn) => {
    if (!EVENTS.includes(channel)) return () => {};
    const h = (_e, d) => fn(d);
    ipcRenderer.on(channel, h);
    return () => ipcRenderer.removeListener(channel, h);
  },
});
