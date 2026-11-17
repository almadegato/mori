// bridge.js — ponte opcional entre a extensão e o painel "Caderno de erros".
// Só age se a página responder ao ping com {src:'tec-panel', t:'pong', sid}.
// Em qualquer outra página não faz nada além do ping.
(function () {
  'use strict';

  let sidAtual = null;   // sessão do painel que já recebeu os dados
  let pareado = false;

  function vivo() { try { return !!(chrome.runtime && chrome.runtime.id); } catch (e) { return false; } }

  function enviarDados() {
    if (!vivo()) return;
    chrome.storage.local.get(['erros', 'cads'], r => {
      const json = {
        app: 'tec-erros', v: 1, em: new Date().toISOString(),
        erros: Object.values((r && r.erros) || {}),
        cads: Object.values((r && r.cads) || {})
      };
      window.postMessage({ src: 'tec-bridge', t: 'data', json }, '*');
    });
  }

  window.addEventListener('message', ev => {
    if (ev.source !== window) return; // ignora outras janelas/frames
    const m = ev.data;
    if (!m || m.src !== 'tec-panel' || m.t !== 'pong' || !m.sid) return;
    pareado = true;
    if (m.sid !== sidAtual) { sidAtual = m.sid; enviarDados(); }
  });

  // Quando os erros ou cadernos mudarem, reenvia (só se o painel respondeu)
  try {
    chrome.storage.onChanged.addListener((mud, area) => {
      if (pareado && area === 'local' && (mud.erros || mud.cads)) enviarDados();
    });
  } catch (e) { /* extensão recarregada */ }

  const ping = () => { if (!vivo()) { clearInterval(timer); return; } window.postMessage({ src: 'tec-bridge', t: 'ping' }, '*'); };
  const timer = setInterval(ping, 3000);
  ping();
})();
