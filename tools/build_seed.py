#!/usr/bin/env python3
"""Converte os roteiros de conteudo/*.txt no pacote pre-instalado do app.

Formato dos arquivos:
  # PACOTE <id> | <titulo>
  ## DOC <titulo> | <materia>
  ### <titulo do card>
  texto (paragrafos, linhas "- " viram lista, "▸ " vira subtitulo, **negrito**)
  ## TRILHA <titulo> | <materia>
  FASE quiz|mem|boss|prova <titulo da fase>
  ### <titulo do card>   (dentro de uma fase, antes das questoes: card de licao, liberado no
                          feed quando a fase e concluida; corpo igual ao dos cards de DOC)
  Q <enunciado>          (alternativas: "- errada" / "* correta"; ou "= Certo|Errado")
  C: <comentario>
  P <item> = <resposta>  (pares do jogo da memoria: prazos, quoruns, competencias...)
  PESO <n>               (numero de questoes da materia na prova; usado no painel do ENAC)
  BLOCO <I|II|III>       (bloco da prova objetiva; usado no painel do TRF5)
  PRIO <n>               (prioridade do mapa de estudo, 1 = maior; usado no painel do TRF5)
  DESTAQUE <texto>       (por que a materia pesa: aparece no painel do TRF5)
  TAG <nome>             (antes do primeiro bloco: tag aplicada a todos os cards do pacote)
  FASE boss sem questoes = chefe montado com 10 questoes das fases de perguntas anteriores.
  FASE bossec <titulo>   (chefe de secao: sem questoes, sorteia 10 das fases de perguntas da secao atual)
  FASE prova = questoes reais de provas (4 vidas).
  FASE erros = questoes que o usuario errou em simulados (como "prova", com outro texto de abertura).
  | <linha>              (logo depois de Q: continua o enunciado em nova linha, ex.: itens I, II, III)
  SECAO <titulo>         (abre uma secao no mapa da trilha a partir da proxima FASE)
  DATA <aaaa-mm-dd>      (data da prova: o app mostra a contagem regressiva da trilha)
  LIVRE                  (todas as fases da trilha ficam abertas, sem exigir a anterior)

Blocos DOC/TRILHA com o mesmo titulo dentro do pacote sao mesclados; arquivos com o mesmo
id de PACOTE viram um pacote so. Pacotes listados em RETIRED sao removidos dos aparelhos.
Uso: python3 tools/build_seed.py   (atualiza index.html e app/src/main/assets/index.html)
"""
import glob, hashlib, html, json, os, random, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = 1
# pacotes antigos cujo conteudo foi incorporado as trilhas do ENAC
RETIRED = ['registros', 'registros2', 'protesto-notas', 'rural-sumulas']


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    s = re.sub(r'^((?:ATENÇÃO|OBSERVAÇÃO|DICA|IMPORTANTE)[^:]{0,30}:)', r'<b>\1</b>', s)
    return s


def render(lines):
    out, para, items = [], [], []

    def flush():
        if para:
            out.append('<p>' + '<br>'.join(inline(x) for x in para) + '</p>')
            para.clear()
        if items:
            out.append('<ul>' + ''.join('<li>' + inline(x) + '</li>' for x in items) + '</ul>')
            items.clear()

    for ln in lines:
        t = ln.strip()
        if not t:
            flush()
        elif t.startswith('- '):
            if para:
                flush()
            items.append(t[2:])
        elif t.startswith('▸'):
            flush()
            out.append('<p class="sub">' + inline(t.lstrip('▸ ')) + '</p>')
        else:
            if items:
                flush()
            para.append(t)
    flush()
    return ''.join(out)


def parse(path):
    pack, docs, trails = None, {}, {}
    cur = None  # ('doc', obj) | ('trail', obj)
    card = phase = q = lesson = sec = None

    def end_lesson():
        nonlocal lesson
        if lesson:
            body = lesson['lines']
            while body and not body[-1].strip():
                body.pop()
            words = len(re.sub(r'\*\*', '', ' '.join(body)).split())
            cur[1].setdefault('lessons', []).append({'t': lesson['t'], 'h': render(body), 'wc': words, 'ph': lesson['ph']})
            lesson = None

    def end_card():
        nonlocal card
        if card:
            body = card['lines']
            words = len(re.sub(r'\*\*', '', ' '.join(body)).split())
            cur[1]['cards'].append({'t': card['t'], 'h': render(body), 'wc': words})
            card = None

    def end_q():
        nonlocal q
        if q:
            if not q.get('gab'):
                sys.exit('%s: questao sem gabarito: %s' % (path, q['stem'][:60]))
            phase['questoes'].append({'enunciado': q['stem'], 'alternativas': q['alts'], 'gabarito': q['gab'], 'comentario': q.get('com', '')})
            q = None

    for raw in open(path, encoding='utf-8'):
        ln = raw.rstrip('\n')
        if ln.startswith('# PACOTE '):
            pid, title = [x.strip() for x in ln[9:].split('|', 1)]
            pack = {'id': pid, 'title': title}
        elif ln.startswith('TAG ') and cur is None and pack:
            pack['tag'] = ln[4:].strip()
        elif ln.startswith('## DOC ') or ln.startswith('## TRILHA '):
            end_card(); end_lesson(); end_q() if phase else None
            kind = 'doc' if ln.startswith('## DOC ') else 'trail'
            title, subj = [x.strip() for x in ln.split(' ', 2)[2].split('|', 1)]
            store = docs if kind == 'doc' else trails
            obj = store.setdefault(title, {'title': title, 'subj': subj, 'cards': [], 'fases': []})
            cur, phase = (kind, obj), None
        elif ln.startswith('### ') and not (cur and cur[0] == 'trail'):
            end_card()
            card = {'t': ln[4:].strip(), 'lines': []}
        elif cur and cur[0] == 'doc':
            if card is not None:
                card['lines'].append(ln)
        elif cur and cur[0] == 'trail':
            t = ln.strip()
            directive = t.startswith(('FASE ', 'Q ', 'P ', '### ', 'C: ', '= ', '* ', 'SECAO ', 'DATA ', 'LIVRE')) or (t.startswith(('- ', '| ')) and q is not None)
            if lesson is not None and not directive:
                lesson['lines'].append(ln)
                continue
            if not t:
                continue
            if lesson is not None:
                end_lesson()
            if t.startswith('### '):
                end_q()
                if phase is None:
                    sys.exit('%s: card de licao fora de fase: %s' % (path, t))
                lesson = {'t': t[4:].strip(), 'lines': [], 'ph': len(cur[1]['fases']) - 1}
                continue
            if t.startswith('PESO '):
                cur[1]['peso'] = int(t[5:])
                continue
            if t.startswith('BLOCO '):
                cur[1]['bloco'] = t[6:].strip()
                continue
            if t.startswith('PRIO '):
                cur[1]['prio'] = int(t[5:])
                continue
            if t.startswith('DESTAQUE '):
                cur[1]['dest'] = t[9:].strip()
                continue
            if t.startswith('DATA '):
                if not re.match(r'^\d{4}-\d{2}-\d{2}$', t[5:].strip()):
                    sys.exit('%s: data invalida: %s' % (path, t))
                cur[1]['data'] = t[5:].strip()
                continue
            if t == 'LIVRE':
                cur[1]['livre'] = 1
                continue
            if t.startswith('SECAO '):
                end_q()
                sec = t[6:].strip()
                continue
            if t.startswith('FASE '):
                end_q()
                _, tipo, titulo = t.split(' ', 2)
                tp = {'mem': 'memoria', 'boss': 'chefe', 'bossec': 'chefe', 'prova': 'prova', 'erros': 'prova', 'quiz': 'quiz'}.get(tipo)
                if not tp:
                    sys.exit('%s: tipo de fase desconhecido: %s' % (path, t))
                phase = {'tipo': tp, 'titulo': titulo, 'questoes': [], 'pares': []}
                if tipo == 'erros':
                    phase['erros'] = 1
                if tipo == 'bossec':
                    phase['_sec'] = 1
                if sec:
                    phase['secao'] = sec
                    sec = None
                cur[1]['fases'].append(phase)
            elif t.startswith('Q '):
                end_q()
                q = {'stem': t[2:].strip(), 'alts': []}
            elif t.startswith('| ') and q is not None and not q['alts']:
                q['stem'] += '\n' + t[2:].strip()
            elif t.startswith('* ') or t.startswith('- '):
                if t.startswith('* '):
                    q['gab'] = 'ABCDE'[len(q['alts'])]
                q['alts'].append(t[2:].strip())
            elif t.startswith('= '):
                q['gab'] = t[2:].strip()
            elif t.startswith('C: '):
                q['com'] = t[3:].strip()
            elif t.startswith('P '):
                a, b = [x.strip() for x in t[2:].split(' = ', 1)]
                phase['pares'].append({'artigo': a, 'conteudo': b})
            else:
                sys.exit('%s: linha nao reconhecida: %s' % (path, t))
    end_card(); end_lesson(); end_q() if phase else None
    if not pack:
        sys.exit(path + ': falta a linha # PACOTE')

    def key(s):
        s = re.sub(r'[^a-z0-9]+', '-', s.lower().encode('ascii', 'ignore').decode()).strip('-')
        if pack['id'] in ('enac', 'trf5') and len(s) > 40:  # titulos longos: evita colisao sem mudar as chaves antigas
            s = s[:32] + '-' + hashlib.md5(s.encode()).hexdigest()[:7]
        return pack['id'] + '-' + s[:40]

    lesson_trails = [t for t in trails.values() if t.get('lessons')]
    pack['docs'] = [dict({'key': key(d['title']), 'title': d['title'], 'subj': d['subj'], 'cards': d['cards']}, **({'trail': ''} if lesson_trails else {})) for d in docs.values()]
    pack['docs'] += [{'key': key(t['title']), 'title': t['title'], 'subj': t['subj'], 'cards': t['lessons'], 'trail': key(t['title'])} for t in lesson_trails]
    pack['trails'] = [dict({'key': key(t['title']), 'titulo': t['title'], 'subj': t['subj'], 'fases': t['fases']}, **{k: t[k] for k in ('peso', 'bloco', 'prio', 'dest', 'data') if t.get(k)}, **({'livre': 1} if t.get('livre') else {})) for t in trails.values()]
    for t in pack['trails']:
        rnd = random.Random(t['key'])
        for i, f in enumerate(t['fases']):
            so_secao = f.pop('_sec', 0)
            if so_secao:
                f['so_secao'] = 1
            if f['tipo'] == 'chefe' and not f['questoes']:
                ini = max([j for j in range(i + 1) if t['fases'][j].get('secao')] or [0]) if so_secao else 0
                pool = [q for g in t['fases'][ini:i] if g['tipo'] == 'quiz' or g.get('erros') for q in g['questoes']]
                f['questoes'] = rnd.sample(pool, min(10, len(pool)))
            if f['tipo'] in ('chefe', 'prova') and not f['questoes']:
                sys.exit('%s: fase sem questoes em %s' % (path, t['titulo']))
        for f in t['fases']:
            if f['tipo'] == 'quiz' and not f['questoes']:
                sys.exit('%s: fase de perguntas vazia em %s' % (path, t['titulo']))
            if f['tipo'] == 'memoria' and len(f['pares']) < 3:
                sys.exit('%s: fase de memoria com poucos pares em %s' % (path, t['titulo']))
    return pack


def main():
    packs = []
    for p in [parse(p) for p in sorted(glob.glob(os.path.join(ROOT, 'conteudo', '*.txt')))]:
        same = next((x for x in packs if x['id'] == p['id']), None)
        if same:
            same['docs'] += p['docs']
            same['trails'] += p['trails']
        else:
            packs.append(p)
    bad = [p['id'] for p in packs if p['id'] in RETIRED]
    if bad:
        sys.exit('pacotes aposentados ainda em conteudo/: %s' % bad)
    for p in packs:
        keys = [d['key'] for d in p['docs']] + [t['key'] for t in p['trails']]
        dup = {k for k in keys if keys.count(k) > 1 and keys.count(k) != 2}
        if dup:
            sys.exit('chaves repetidas no pacote %s: %s' % (p['id'], dup))
        p['rev'] = hashlib.md5(json.dumps(p, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]
    data = json.dumps({'v': VERSION, 'packs': packs, 'retired': RETIRED}, ensure_ascii=False, separators=(',', ':'))
    data = data.replace('</', '<\\/')
    tag = '<script type="application/json" id="seedData">' + data + '</script>'
    idx = os.path.join(ROOT, 'index.html')
    src = open(idx, encoding='utf-8').read()
    pat = re.compile(r'<script type="application/json" id="seedData">.*?</script>', re.S)
    if pat.search(src):
        src = pat.sub(lambda m: tag, src, count=1)
    else:
        src = src.replace('<script type="application/octet-stream" id="pdfjsLib">', tag + '\n<script type="application/octet-stream" id="pdfjsLib">', 1)
    open(idx, 'w', encoding='utf-8').write(src)
    shutil.copyfile(idx, os.path.join(ROOT, 'app', 'src', 'main', 'assets', 'index.html'))
    n = lambda k: sum(len(d[k]) for p in packs for d in (p['docs'] if k == 'cards' else []))
    cards = sum(len(d['cards']) for p in packs for d in p['docs'])
    for p in packs:
        print('  %-14s %3d docs %4d cards %3d trilhas %4d questoes' % (p['id'], len(p['docs']), sum(len(d['cards']) for d in p['docs']), len(p['trails']), sum(len(f['questoes']) for t in p['trails'] for f in t['fases'] if f['tipo'] != 'chefe')))
    qs = sum(len(f['questoes']) for p in packs for t in p['trails'] for f in t['fases'])
    pairs = sum(len(f['pares']) for p in packs for t in p['trails'] for f in t['fases'])
    trails = sum(len(p['trails']) for p in packs)
    print('%d pacotes, %d cards, %d trilhas, %d questoes, %d pares, %d KB' % (len(packs), cards, trails, qs, pairs, len(data) // 1024))


if __name__ == '__main__':
    main()
