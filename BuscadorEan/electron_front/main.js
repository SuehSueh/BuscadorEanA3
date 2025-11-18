const { app, BrowserWindow, ipcMain, dialog } = require('electron');
const path = require('path');
const { spawn } = require('child_process');

let mainWindow;
let pyProc;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1000,
    height: 700,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
    },
  });
  
  /*function myFunction() {
  var x = document.getElementById("checkbox-group");
  if (getComputedStyle(x).display === "none") {
    x.style.display = "flex";
  } else {
    x.style.display = "none";
  }
}*/


  mainWindow.loadFile(path.join(__dirname, 'index.html'));

  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

// Selecionar arquivo de entrada
ipcMain.handle('select-input', async () => {
  const result = await dialog.showOpenDialog(mainWindow, {
    properties: ['openFile'],
    filters: [{ name: 'Excel', extensions: ['xlsx'] }],
  });
  return result.filePaths[0];
});

// Selecionar arquivo de saída
ipcMain.handle('select-output', async () => {
  const result = await dialog.showSaveDialog(mainWindow, {
    filters: [{ name: 'Excel', extensions: ['xlsx'] }],
  });
  return result.filePath;
});

// Iniciar job (executar backend.exe)
ipcMain.handle('start-job', async (event, opts) => {
  if (!pyProc) {
    const backendExe = path.join(
    process.resourcesPath,
    'backend',
    'backend.exe'
);



    // argumentos: input, output e fontes
    const args = [
      '--input', opts.input,
      '--output', opts.output,
      '--sources', opts.sources.join(',')
    ];

    pyProc = spawn(backendExe, args);

    pyProc.stdout.on('data', (data) => {
      try {
        const msg = JSON.parse(data.toString());
        if (msg.type === 'progress') {
          mainWindow.webContents.send('backend-event', msg);
        } else {
          mainWindow.webContents.send('backend-log', data.toString());
        }
      } catch (e) {
        mainWindow.webContents.send('backend-log', data.toString());
      }
    });

    pyProc.stderr.on('data', (data) => {
      mainWindow.webContents.send('backend-log', `ERR: ${data}`);
    });

    pyProc.on('close', (code) => {
      mainWindow.webContents.send(
        'backend-log',
        `Python finalizado com código ${code}`
      );
      pyProc = null;
    });
  }
});

// Cancelar job
ipcMain.handle('cancel-job', async () => {
  if (pyProc) {
    pyProc.kill();
    mainWindow.webContents.send('backend-log', 'Trabalho cancelado pelo usuário.');
    pyProc = null;
  }
});

app.on('ready', createWindow);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') {
    if (pyProc) pyProc.kill();
    app.quit();
  }
});

app.on('activate', () => {
  if (mainWindow === null) {
    createWindow();
  }
});
