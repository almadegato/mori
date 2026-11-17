// page.js — roda no mundo MAIN (mesmo JavaScript da página do TEC).
// Só LÊ os dados do AngularJS e repassa um resumo ao content.js. Não altera nada.
(function () {
  'use strict';

  // Remove tags HTML e espaços extras
  function texto(html) {
    return String(html == null ? '' : html).replace(/<[^>]*>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\s+/g, ' ').trim();
  }

  // Primeiro valor definido entre vários caminhos possíveis
  function pega(obj, caminhos) {
    for (const c of caminhos) {
      let v = obj;
      for (const p of c.split('.')) { v = v == null ? undefined : v[p]; }
      if (v !== undefined && v !== null && v !== '') return v;
    }
    return null;
  }

  // Sobe pelos scopes do AngularJS até achar vm.questao
  function acharVm() {
    const ng = window.angular;
    if (!ng) return null;
    const el = document.querySelector('[tec-formatar-html="vm.questao.enunciado"]') || document.querySelector('.questao-enunciado-texto');
    if (!el) return null;
    let s = null;
    try { const e = ng.element(el); s = (e.scope && e.scope()) || e.inheritedData('$scope') || null; } catch (err) { return null; }
    for (let i = 0; s && i < 40; i++) {
      if (s.vm && s.vm.questao) return s.vm;
      s = s.$parent;
    }
    return null;
  }

  function resumo() {
    const out = { src: 'tec-page', ng: !!window.angular, ok: false, em: Date.now() };
    let vm = null;
    try { vm = acharVm(); } catch (e) { vm = null; }
    const q = vm && vm.questao;
    if (!q) return out;
    out.ok = true;
    const com = vm.comentario || {};
    out.q = {
      idQuestao: pega(q, ['idQuestao', 'id']),
      nomeMateria: pega(q, ['nomeMateria', 'materia.nome']),
      bancaSigla: pega(q, ['bancaSigla', 'banca.sigla']),
      orgaoNome: pega(q, ['orgaoNome', 'orgaoSigla', 'orgao.nome']),
      numeroAlternativaCorreta: pega(q, ['numeroAlternativaCorreta']),
      alternativaSelecionada: pega(q, ['alternativaSelecionada']) || pega(vm, ['alternativaSelecionada']),
      anulada: !!pega(q, ['anulada']),
      formatoQuestao: pega(q, ['formatoQuestao']),
      assunto: pega(vm, ['nomeAssuntoExibicao']) || pega(q, ['nomeAssunto', 'assunto.nome']),
      enunIni: texto(q.enunciado).slice(0, 80),
      comentario: texto(pega(com, ['textoComentario'])),
      professor: pega(com, ['nomeProfessor'])
    };
    // Valores primitivos apenas (postMessage não aceita objetos do Angular)
    for (const k in out.q) {
      const v = out.q[k];
      if (v !== null && typeof v === 'object') out.q[k] = JSON.stringify(v).slice(0, 200);
    }
    return out;
  }

  setInterval(function () {
    try { window.postMessage(resumo(), window.location.origin); } catch (e) { /* ignora */ }
  }, 1000);
})();
