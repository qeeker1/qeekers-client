const { contextBridge, ipcRenderer } = require('electron');

const on = (channel) => (fn) => {
  const handler = (_e, data) => fn(data);
  ipcRenderer.on(channel, handler);
  return () => ipcRenderer.removeListener(channel, handler);
};

contextBridge.exposeInMainWorld('qeekers', {
  window: {
    minimize: () => ipcRenderer.send('win:minimize'),
    maximize: () => ipcRenderer.send('win:maximize'),
    close: () => ipcRenderer.send('win:close'),
  },
  openExternal: (url) => ipcRenderer.send('open:external', url),
  openGameDir: () => ipcRenderer.send('open:gamedir'),

  getConfig: () => ipcRenderer.invoke('config:get'),
  setConfig: (patch) => ipcRenderer.invoke('config:set', patch),

  restoreLogin: () => ipcRenderer.invoke('auth:restore'),
  login: () => ipcRenderer.invoke('auth:login'),
  logout: () => ipcRenderer.invoke('auth:logout'),

  launch: (server) => ipcRenderer.invoke('game:launch', { server }),
  onStatus: on('launch:status'),
  onProgress: on('launch:progress'),
  onStarted: on('launch:started'),
  onClosed: on('launch:closed'),

  capePresets: () => ipcRenderer.invoke('cape:presets'),
  currentCape: () => ipcRenderer.invoke('cape:current'),
  pickCape: () => ipcRenderer.invoke('cape:pick'),
  applyCape: (opts) => ipcRenderer.invoke('cape:apply', opts),
  removeCape: () => ipcRenderer.invoke('cape:remove'),
});
