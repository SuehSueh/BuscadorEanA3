const inputPathEl = document.getElementById('inputPath');
const outputPathEl = document.getElementById('outputPath');
const btnInput = document.getElementById('btnInput');
const btnOutput = document.getElementById('btnOutput');
const btnStart = document.getElementById('btnStart');
const btnCancel = document.getElementById('btnCancel');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const statusEl = document.getElementById('status');
const logOutput = document.getElementById('logOutput');

let inputFile = '';
let outputFile = '';

function getSelectedSources() {
  const checkboxes = document.querySelectorAll('.chkFonte');
  const selected = [];
  checkboxes.forEach((chk) => {
    if (chk.checked) selected.push(chk.value);
  });
  return selected;
}
function myFunction() {
  var x = document.getElementById("checkbox-group");
  if (getComputedStyle(x).display === "none") {
    x.style.display = "block";
  } else {
    x.style.display = "none";
  }
}
// Seleção do arquivo de entrada
btnInput.addEventListener('click', async () => {
  const file = await window.api.selectInput();
  if (file) {
    inputFile = file;
    inputPathEl.value = file;
  }
});

// Seleção do arquivo de saída
btnOutput.addEventListener('click', async () => {
  const file = await window.api.selectOutput();
  if (file) {
    outputFile = file;
    outputPathEl.value = file;
  }
});

// Iniciar job
btnStart.addEventListener('click', async () => {
  if (!inputFile || !outputFile) {
    alert('Selecione arquivos de entrada e saída.');
    return;
  }

  const sources = getSelectedSources();
  if (sources.length === 0) {
    alert('Selecione pelo menos uma fonte.');
    return;
  }

  statusEl.textContent = 'Iniciando busca...';
  progressFill.style.width = '0%';
  progressText.textContent = '0%';
  logOutput.textContent = '';

  await window.api.startJob({
    input: inputFile,
    output: outputFile,
    sources: sources,
  });
});

// Cancelar job
btnCancel.addEventListener('click', async () => {
  await window.api.cancelJob();
  statusEl.textContent = 'Job cancelado.';
});

// Eventos vindos do backend
window.api.onBackendEvent((data) => {
  if (data.type === 'progress') {
    progressFill.style.width = `${data.value}%`;
    progressText.textContent = `${data.value}%`;
    statusEl.textContent = data.message || 'Em andamento...';
  }
});

window.api.onBackendLog((msg) => {
  logOutput.textContent += msg + '\n';
  logOutput.scrollTop = logOutput.scrollHeight;
});

window.api.onBackendError((msg) => {
  logOutput.textContent += 'ERRO: ' + msg + '\n';
  logOutput.scrollTop = logOutput.scrollHeight;
});
window.myFunction = function () {
  var x = document.getElementById("checkbox-group");
  x.classList.toggle("show");
};