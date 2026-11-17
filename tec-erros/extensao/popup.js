// popup.js — contagem, exportação, limpeza e diagnóstico
'use strict';

const $ = id => document.getElementById(id);
const ler = () => new Promise(ok => chrome.storage.local.get(['erros', 'cads'], r => ok(r || {})));

function hojeISO() {
  const d = new Date();
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
}

function aviso(t, erro) {
  $('msg').style.color = erro ? '#b02a30' : '#2a7a3a';
  $('msg').textContent = t;
}

// Mesmo formato que o painel importa
async function montarJSON() {
  const r = await ler();
  return {
    app: 'tec-erros', v: 1, em: new Date().toISOString(),
    erros: Object.values(r.erros || {}),
    cads: Object.values(r.cads || {})
  };
}

async function atualizar() {
  const r = await ler();
  const erros = Object.values(r.erros || {});
  $('nErros').textContent = erros.length;
  $('nRep').textContent = erros.filter(e => (e.v || 1) >= 2).length;
  $('nCads').textContent = Object.keys(r.cads || {}).length;
}

$('bBaixar').addEventListener('click', async () => {
  const j = await montarJSON();
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(j, null, 1)], { type: 'application/json' }));
  a.download = 'tec-erros-' + hojeISO() + '.json';
  document.body.appendChild(a);
  a.click();
  a.remove();
  aviso('Arquivo baixado (' + j.erros.length + ' erros).');
});

$('bCopiar').addEventListener('click', async () => {
  const j = await montarJSON();
  try {
    await navigator.clipboard.writeText(JSON.stringify(j));
    aviso('JSON copiado (' + j.erros.length + ' erros). Cole no painel.');
  } catch (e) {
    aviso('Não consegui copiar: ' + e.message, true);
  }
});

// Limpar: precisa de dois cliques em até 4 segundos
let armado = null;
$('bLimpar').addEventListener('click', async () => {
  const b = $('bLimpar');
  if (!armado) {
    b.textContent = '⚠ Clique de novo para apagar TUDO';
    b.classList.add('confirmar');
    armado = setTimeout(() => { armado = null; b.textContent = '🗑 Limpar tudo'; b.classList.remove('confirmar'); }, 4000);
    return;
  }
  clearTimeout(armado);
  armado = null;
  await new Promise(ok => chrome.storage.local.remove(['erros', 'cads'], ok));
  b.textContent = '🗑 Limpar tudo';
  b.classList.remove('confirmar');
  aviso('Tudo apagado.');
  atualizar();
});

// Diagnóstico: pede ao content.js da aba atual um relatório dos seletores
$('bDiag').addEventListener('click', async () => {
  $('diag').style.display = 'block';
  $('diagTxt').textContent = 'Lendo a aba…';
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab) { $('diagTxt').textContent = 'Nenhuma aba ativa.'; return; }
  chrome.tabs.sendMessage(tab.id, { t: 'diag' }, resp => {
    if (chrome.runtime.lastError || !resp) {
      $('diagTxt').textContent = 'A extensão não está ativa nesta aba.\n' +
        'Abra uma questão em https://www.tecconcursos.com.br/ e recarregue a página (F5) depois de instalar a extensão.\n\n' +
        'Detalhe: ' + (chrome.runtime.lastError ? chrome.runtime.lastError.message : 'sem resposta');
      return;
    }
    $('diagTxt').textContent = JSON.stringify(resp, null, 2);
  });
});

$('bCopiarDiag').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText('Relatório de diagnóstico TEC Erros:\n' + $('diagTxt').textContent);
    aviso('Relatório copiado. Cole na conversa com o Claude.');
  } catch (e) {
    aviso('Não consegui copiar: ' + e.message, true);
  }
});

atualizar();
