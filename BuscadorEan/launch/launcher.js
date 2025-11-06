const path = require('path');
const { spawn } = require('child_process');

// __dirname dentro do pkg vira o local real do .exe
const appPath = path.dirname(process.execPath);

const backendPath = path.join(appPath, 'backend.exe');
const frontPath = path.join(appPath, 'Buscador EAN.exe');

function startProcess(exePath, name) {
    const proc = spawn(exePath, [], { stdio: 'inherit' });

    proc.on('close', (code) => {
        console.log(`${name} finalizou com código ${code}`);
    });

    proc.on('error', (err) => {
        console.error(`Erro ao iniciar ${name}:`, err);
    });

    return proc;
}

console.log('Iniciando backend...');
const backendProcess = startProcess(backendPath, 'Backend');

setTimeout(() => {
    console.log('Iniciando front-end...');
    const frontProcess = startProcess(frontPath, 'Front-end');

    frontProcess.on('close', () => {
        console.log('Front-end fechado, encerrando backend...');
        backendProcess.kill();
    });
}, 2000);
