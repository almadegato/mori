// content.js — lê a tela do TEC, percebe quando uma questão foi errada
// e guarda no chrome.storage.local. Não clica, não responde, não envia nada.
(function () {
  'use strict';

  const VERSAO = '1.1.0';

  // ---------- Seletores (hipóteses; confira com o Diagnóstico do popup) ----------
  const SEL = {
    errou: '.questao-enunciado-resolucao-errou',
    acertou: '.questao-enunciado-resolucao-acertou',
    enunciado: '[tec-formatar-html="vm.questao.enunciado"], .questao-enunciado-texto',
    alternativas: '.questao-enunciado-alternativas > li',
    altLetra: '.questao-enunciado-alternativa-opcao',
    altTexto: '.questao-enunciado-alternativa-texto',
    marcada: '.questao-alternativa-selecionada',
    comentario: '[tec-formatar-html="vm.comentario.textoComentario"]',
    professor: '[ng-bind="vm.comentario.nomeProfessor"]'
  };

  // ---------- Utilidades ----------
  const limpa = s => String(s == null ? '' : s).replace(/ /g, ' ').replace(/[ \t]+/g, ' ').replace(/\s*\n\s*/g, '\n').trim();
  const umaLinha = s => limpa(s).replace(/\n+/g, ' ');
  const sem = s => String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

  // Data ISO no fuso local (não UTC)
  function hojeISO() {
    const d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

  // Hash curto (djb2) para identificar questões sem id
  // Impressão digital do enunciado (a mesma usada pelo painel)
  const fp = t => sem(t).replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim().slice(0, 300);
  // Ignora textos inválidos vindos de objetos
  const val = s => (s && s !== '[object Object]' ? s : '');

  function hash(s) {
    let h = 5381;
    for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0;
    return (h >>> 0).toString(36);
  }

  function visivel(el) {
    if (!el || !el.getClientRects().length) return false;
    const cs = getComputedStyle(el);
    return cs.visibility !== 'hidden' && cs.display !== 'none';
  }
  const primeiroVisivel = sel => [...document.querySelectorAll(sel)].find(visivel) || null;

  // ---------- Dados vindos do page.js (AngularJS) ----------
  let NG = { ng: false, ok: false, em: 0, q: null };
  window.addEventListener('message', ev => {
    if (ev.source !== window || !ev.data || ev.data.src !== 'tec-page') return;
    NG = ev.data;
  });

  // ---------- Leitura da questão na tela ----------
  // Texto do cabeçalho: sobe a partir do enunciado até achar "Matéria:" ou "#123..."
  // Prefere o primeiro ancestral que tenha o "#id"; se não houver, o que tem "Matéria:"
  function textoCabecalho(enunEl) {
    let el = enunEl, comMateria = '';
    for (let i = 0; el && i < 25; i++) {
      el = el.parentElement;
      if (!el || el === document.body) break;
      const t = el.innerText || '';
      if (/#\d{5,}\s/.test(t)) return t;
      if (!comMateria && /Mat[ée]ria\s*:/i.test(t)) comMateria = t;
    }
    return comMateria;
  }

  function lerCabecalho(t) {
    const r = {};
    let m;
    if ((m = t.match(/Mat[ée]ria\s*:\s*([^\n]+)/i))) r.mat = umaLinha(m[1]);
    if ((m = t.match(/Assunto\s*:\s*([^\n]+)/i))) r.ass = umaLinha(m[1]);
    if ((m = t.match(/#(\d{5,})\s+([^\n]+)/))) {
      r.idTela = m[1];
      r.prova = umaLinha(m[2]);
      const partes = r.prova.split(/\s+[-–]\s+/);
      const iAno = partes.findIndex(p => /^(19|20)\d{2}$/.test(p.trim()));
      if (iAno > 0) {
        r.banca = partes.slice(0, iAno).join(' - ').trim();
        r.ano = partes[iAno].trim();
        r.orgao = (partes[iAno + 1] || '').trim();
      } else {
        r.banca = (partes[0] || '').trim();
      }
    }
    return r;
  }

  // Letra/valor de uma alternativa (li)
  function letraDe(li) {
    if (!li) return '';
    const op = li.querySelector(SEL.altLetra);
    const tx = li.querySelector(SEL.altTexto);
    let l = umaLinha(op ? op.innerText : '').replace(/[).:\s]+$/, '');
    const t = umaLinha(tx ? tx.innerText : li.innerText);
    if (!l) l = /^certo/i.test(t) ? 'C' : /^errado/i.test(t) ? 'E' : t.slice(0, 1).toUpperCase();
    return l;
  }

  function lerQuestao() {
    const enunEl = primeiroVisivel(SEL.enunciado);
    if (!enunEl) return null;
    const enun = limpa(enunEl.innerText);
    if (!enun) return null;

    const errouEl = primeiroVisivel(SEL.errou);
    const acertouEl = primeiroVisivel(SEL.acertou);
    const status = errouEl ? 'errou' : acertouEl ? 'acertou' : 'aberta';

    const cab = lerCabecalho(textoCabecalho(enunEl));

    // Alternativas
    const lis = [...document.querySelectorAll(SEL.alternativas)].filter(visivel);
    const alts = lis.map(li => {
      const tx = li.querySelector(SEL.altTexto);
      return { l: letraDe(li), t: umaLinha(tx ? tx.innerText : li.innerText) };
    }).filter(a => a.t);

    // Alternativa marcada
    let marc = '';
    const selEl = primeiroVisivel(SEL.marcada);
    if (selEl) marc = letraDe(selEl.closest('li') || selEl);

    // Gabarito (texto "Gabarito: X" no bloco de resolução)
    let gab = '';
    const blocoRes = errouEl || acertouEl;
    if (blocoRes) {
      const m = (blocoRes.innerText || '').match(/Gabarito\s*:\s*(Certo|Errado|[A-E])\b/i);
      if (m) gab = /^certo$/i.test(m[1]) ? 'C' : /^errado$/i.test(m[1]) ? 'E' : m[1].toUpperCase();
    }

    // Comentário do professor (só existe depois de "Ver resolução")
    const comEl = primeiroVisivel(SEL.comentario);
    const profEl = document.querySelector(SEL.professor);
    const com = comEl ? limpa(comEl.innerText) : '';
    const prof = profEl ? umaLinha(profEl.innerText) : '';

    // Complemento com o AngularJS, só se for a mesma questão
    let ng = null;
    if (NG.ok && NG.q && Date.now() - NG.em < 3000) {
      const idNg = NG.q.idQuestao != null ? String(NG.q.idQuestao) : '';
      const ini = sem(NG.q.enunIni || '').replace(/\s+/g, ' ').slice(0, 40);
      const mesmo = cab.idTela ? idNg === cab.idTela : (ini && sem(enun).replace(/\s+/g, ' ').includes(ini));
      if (mesmo) ng = NG.q;
    }

    const idTec = cab.idTela || (ng && ng.idQuestao != null ? String(ng.idQuestao) : '');
    const id = idTec ? 'q' + idTec : 'h' + hash(enun.slice(0, 600));

    // Se a tela não mostrou, tenta o número vindo do Angular (1 = primeira alternativa)
    const porNumero = n => { n = parseInt(n, 10); return alts[n - 1] ? alts[n - 1].l : ''; };
    if (!marc && ng && ng.alternativaSelecionada != null) marc = porNumero(ng.alternativaSelecionada);
    if (!gab && ng && ng.numeroAlternativaCorreta != null && status !== 'aberta') gab = porNumero(ng.numeroAlternativaCorreta);

    return {
      status, anulada: !!(ng && ng.anulada),
      rec: {
        id,
        mat: cab.mat || (ng && ng.nomeMateria) || '',
        ass: cab.ass || (ng && ng.assunto) || '',
        cad: tituloCaderno(),
        banca: cab.banca || (ng && ng.bancaSigla) || '',
        orgao: cab.orgao || (ng && ng.orgaoNome) || '',
        ano: cab.ano || '',
        prova: cab.prova || '',
        enun, alts, marc, gab,
        com: com || val(ng && ng.comentario) || '',
        prof: prof || val(ng && ng.professor) || '',
        url: location.href
      }
    };
  }

  // ---------- Caderno ----------
  function tituloCaderno() {
    if (/\/questoes\/filtrar/i.test(location.pathname) || /^Filtre as Quest/i.test(document.title)) return 'Filtro de questões';
    return umaLinha(document.title.replace(/\s*[-|–]\s*TEC\s*Concursos.*$/i, '').replace(/^TEC\s*Concursos\s*[-|–]\s*/i, ''));
  }
  const RE_CAD = /Quest[ãa]o\s+(\d+)\s+de\s+(\d+)\s*\(\s*(\d+)\s+Resolvidas?\s*,\s*(\d+)\s+Acertos?\s+e\s+(\d+)\s+Erros?\s*\)/i;

  function lerCaderno(textoPagina, mat) {
    const m = (textoPagina || '').replace(/\s+/g, ' ').match(RE_CAD);
    if (!m) return null;
    const u = location.href.match(/cadernos?\/(\d+)/i) || location.pathname.match(/\/(\d{4,})(?:\/|$)/);
    const cad = tituloCaderno();
    return {
      id: 'c' + (u ? u[1] : hash(cad)),
      cad, mat: mat || '',
      tot: +m[2], res: +m[3], ac: +m[4], er: +m[5],
      d: hojeISO(), t: Date.now(), url: location.href, lido: m[0]
    };
  }

  // ---------- Armazenamento ----------
  function vivo() { try { return !!(chrome.runtime && chrome.runtime.id); } catch (e) { return false; } }
  const ler = k => new Promise(ok => chrome.storage.local.get(k, r => ok(r || {})));
  const gravar = o => new Promise(ok => chrome.storage.local.set(o, ok));

  let ocupado = false;

  async function salvarErro(novo, rec) {
    const r = await ler('erros');
    const erros = r.erros || {};
    // A mesma questão pode ser lida com id "h…" (sem cabeçalho) ou "q…" (com o número do TEC)
    if (!erros[rec.id]) {
      const f = fp(rec.enun);
      const outro = Object.values(erros).find(x => x.id !== rec.id && fp(x.enun) === f && (rec.id[0] === 'h' || x.id[0] === 'h'));
      if (outro) {
        if (rec.id[0] === 'h') rec.id = outro.id;               // usa o id já conhecido
        else { delete erros[outro.id]; erros[rec.id] = Object.assign({}, outro, { id: rec.id }); } // troca h… por q…
      }
    }
    const velho = erros[rec.id];
    const hoje = hojeISO();
    let aviso = null;
    let reg;

    if (!velho) {
      reg = Object.assign({ id: rec.id, d: hoje, t: Date.now(), v: 1, ds: [hoje] }, rec);
      aviso = 'novo';
    } else {
      reg = Object.assign({}, velho);
      // Mantém o que já havia; o que veio novo e não está vazio complementa/atualiza
      for (const k in rec) {
        const v = rec[k];
        const vazio = v == null || v === '' || (Array.isArray(v) && !v.length);
        if (!vazio) reg[k] = v;
      }
      if (novo) {
        reg.v = (velho.v || 1) + 1;
        reg.ds = (velho.ds || [velho.d]).concat(hoje);
        reg.d = hoje;
        reg.t = Date.now();
        aviso = 'repetida';
      } else if (!velho.com && reg.com) {
        aviso = 'comentario';
      }
    }

    // Não regrava se nada mudou
    if (velho && JSON.stringify(velho) === JSON.stringify(reg)) return;
    erros[rec.id] = reg;
    await gravar({ erros });

    const total = Object.keys(erros).length;
    if (aviso === 'novo') toast('✗ Erro guardado (' + total + ' no total)' + (reg.com ? '' : '\nAbra “Ver resolução” para guardar o comentário.'));
    else if (aviso === 'repetida') toast('⚠ Errada ' + reg.v + ' vezes!' + (reg.com ? '' : '\nAbra “Ver resolução” para guardar o comentário.'));
    else if (aviso === 'comentario') toast('💬 Comentário guardado');
  }

  async function salvarCaderno(c) {
    const r = await ler('cads');
    const cads = r.cads || {};
    const velho = cads[c.id];
    if (velho && c.res < velho.res) return; // página ainda carregando: não diminui
    const novo = Object.assign({}, velho || {}, c, { mat: (velho && velho.mat) || c.mat });
    delete novo.lido;
    const chave = o => o && [o.cad, o.mat, o.tot, o.res, o.ac, o.er, o.d].join('|');
    if (chave(velho) === chave(novo)) return;
    cads[c.id] = novo;
    await gravar({ cads });
  }

  // ---------- Máquina de estados ----------
  // Um erro novo só conta se a questão ficou SEM resolver por 2 s seguidos e depois ficou errada.
  let atual = { id: null, abertaDesde: 0, armada: false };

  async function tick() {
    if (!vivo()) { clearInterval(timer); return; }
    if (ocupado) return;
    ocupado = true;
    try {
      const q = lerQuestao();
      const cad = lerCaderno(document.body ? document.body.innerText : '', q && q.rec.mat);
      if (cad) await salvarCaderno(cad);
      if (!q) return;

      const chave = fp(q.rec.enun);
      if (chave !== atual.id) atual = { id: chave, abertaDesde: 0, armada: false };
      const agora = Date.now();

      if (q.status === 'aberta') {
        if (!atual.abertaDesde) atual.abertaDesde = agora;
        if (agora - atual.abertaDesde >= 2000) atual.armada = true;
      } else if (q.status === 'errou') {
        atual.abertaDesde = 0;
        if (!q.anulada) {
          const novo = atual.armada;
          atual.armada = false;
          await salvarErro(novo, q.rec);
        }
      } else {
        atual.abertaDesde = 0;
        atual.armada = false;
      }
    } catch (e) {
      // Silencioso: a página pode estar trocando de questão
    } finally {
      ocupado = false;
    }
  }
  // Junta registros antigos duplicados (h… e q… com o mesmo enunciado) e limpa "[object Object]"
  function unificar() {
    if (!vivo()) return;
    chrome.storage.local.get('erros', r => {
      const erros = (r && r.erros) || {};
      const antes = JSON.stringify(erros);
      Object.values(erros).forEach(x => { if (x.com === '[object Object]') x.com = ''; });
      const porFp = {};
      Object.values(erros).filter(x => x.id[0] === 'q').forEach(x => { porFp[fp(x.enun)] = x; });
      Object.values(erros).filter(x => x.id[0] === 'h').forEach(h => {
        const q = porFp[fp(h.enun)];
        if (!q) return;
        for (const k in h) { const v = h[k]; if (k !== 'id' && v !== '' && v != null && (q[k] == null || q[k] === '' || (Array.isArray(q[k]) && !q[k].length))) q[k] = v; }
        q.v = Math.max(q.v || 1, h.v || 1);
        q.ds = [...new Set([...(q.ds || []), ...(h.ds || [])])].sort();
        if ((h.t || 0) > (q.t || 0)) { q.t = h.t; q.d = h.d; }
        delete erros[h.id];
      });
      if (JSON.stringify(erros) !== antes) chrome.storage.local.set({ erros });
    });
  }
  unificar();

  const timer = setInterval(tick, 1000);

  // ---------- Aviso no canto ----------
  function toast(msg) {
    let el = document.getElementById('tec-erros-toast');
    if (!el) {
      el = document.createElement('div');
      el.id = 'tec-erros-toast';
      el.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:2147483647;max-width:320px;padding:10px 14px;border-radius:10px;' +
        'background:#2a1416;color:#fff;font:600 14px/1.4 system-ui,sans-serif;box-shadow:0 4px 16px rgba(0,0,0,.35);white-space:pre-line;pointer-events:none;transition:opacity .3s';
      document.documentElement.appendChild(el);
    }
    el.textContent = msg;
    el.style.opacity = '1';
    clearTimeout(toast.t);
    toast.t = setTimeout(() => { el.style.opacity = '0'; }, 5000);
  }

  // ---------- Diagnóstico (pedido pelo popup) ----------
  function diagnostico() {
    const conta = {};
    for (const k in SEL) {
      const els = [...document.querySelectorAll(SEL[k])];
      conta[k] = { seletor: SEL[k], total: els.length, visiveis: els.filter(visivel).length };
    }
    const q = lerQuestao();
    const textoPag = document.body ? document.body.innerText : '';
    const enunEl = primeiroVisivel(SEL.enunciado);
    const corta = s => (s && s.length > 300 ? s.slice(0, 300) + '…' : s);
    const resumoQ = q && Object.assign({}, q.rec, { enun: corta(q.rec.enun), com: corta(q.rec.com) });
    const trechoCad = (textoPag.replace(/\s+/g, ' ').match(/Quest[ãa]o\s+\d+\s+de\s+\d+.{0,80}/i) || [''])[0];
    return {
      versao: VERSAO,
      quando: new Date().toString(),
      url: location.href,
      titulo: document.title,
      seletores: conta,
      angular: {
        detectado: !!NG.ng,
        vmQuestaoEncontrado: !!NG.ok,
        ultimaMensagemHaMs: NG.em ? Date.now() - NG.em : null,
        dados: NG.q || null
      },
      questao: q ? { status: q.status, anulada: q.anulada, leitura: resumoQ } : 'nenhum enunciado visível',
      cabecalhoTexto: enunEl ? corta(textoCabecalho(enunEl)) : '',
      estado: atual,
      caderno: { lido: lerCaderno(textoPag, q && q.rec.mat), trechoNaTela: trechoCad || '(texto "Questão X de Y" não encontrado)' }
    };
  }

  chrome.runtime.onMessage.addListener((msg, _sender, responder) => {
    if (msg && msg.t === 'diag') {
      try { responder(diagnostico()); } catch (e) { responder({ erro: String(e) }); }
    }
  });
})();
