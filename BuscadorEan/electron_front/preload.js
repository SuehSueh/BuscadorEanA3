const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  // Seleção de arquivos
  selectInput: () => ipcRenderer.invoke('select-input'),
  selectOutput: () => ipcRenderer.invoke('select-output'),

  // Controle do job
  startJob: (opts) => ipcRenderer.invoke('start-job', opts),
  cancelJob: () => ipcRenderer.invoke('cancel-job'),

  // Eventos vindos do backend
  onBackendEvent: (cb) =>
    ipcRenderer.on('backend-event', (e, data) => cb(data)),

  onBackendLog: (cb) =>
    ipcRenderer.on('backend-log', (e, data) => cb(data)),

  // Para debug extra (erro do backend Python, etc)
  onBackendError: (cb) =>
    ipcRenderer.on('backend-error', (e, data) => cb(data)),
});
