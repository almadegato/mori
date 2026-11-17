#!/usr/bin/env python3
"""Converte os roteiros de conteudo/*.txt no pacote pre-instalado do app.

Formato dos arquivos:
  # PACOTE <id> | <titulo>
  ## DOC <titulo> | <materia>
  ### <titulo do card>
  texto (paragrafos, linhas "- " viram lista, "▸ " vira subtitulo, **negrito**)
  ## TRILHA <titulo> | <materia>
  FASE quiz|mem <titulo da fase>
  Q <enunciado>          (alternativas: "- errada" / "* correta"; ou "= Certo|Errado")
  C: <comentario>
  P <dispositivo> = <conteudo>   (pares do jogo da memoria)

Blocos DOC/TRILHA com o mesmo titulo dentro do pacote sao mesclados.
Uso: python3 tools/build_seed.py   (atualiza index.html e app/src/main/assets/index.html)
"""
import glob, html, json, os, re, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = 1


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
    card = phase = q = None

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
        elif ln.startswith('## DOC ') or ln.startswith('## TRILHA '):
            end_card(); end_q() if phase else None
            kind = 'doc' if ln.startswith('## DOC ') else 'trail'
            title, subj = [x.strip() for x in ln.split(' ', 2)[2].split('|', 1)]
            store = docs if kind == 'doc' else trails
            obj = store.setdefault(title, {'title': title, 'subj': subj, 'cards': [], 'fases': []})
            cur, phase = (kind, obj), None
        elif ln.startswith('### '):
            end_card()
            card = {'t': ln[4:].strip(), 'lines': []}
        elif cur and cur[0] == 'doc':
            if card is not None:
                card['lines'].append(ln)
        elif cur and cur[0] == 'trail':
            t = ln.strip()
            if not t:
                continue
            if t.startswith('FASE '):
                end_q()
                _, tipo, titulo = t.split(' ', 2)
                phase = {'tipo': 'memoria' if tipo == 'mem' else 'quiz', 'titulo': titulo, 'questoes': [], 'pares': []}
                cur[1]['fases'].append(phase)
            elif t.startswith('Q '):
                end_q()
                q = {'stem': t[2:].strip(), 'alts': []}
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
    end_card(); end_q() if phase else None
    if not pack:
        sys.exit(path + ': falta a linha # PACOTE')

    def key(s):
        s = re.sub(r'[^a-z0-9]+', '-', s.lower().encode('ascii', 'ignore').decode()).strip('-')
        return pack['id'] + '-' + s[:40]

    pack['docs'] = [{'key': key(d['title']), 'title': d['title'], 'subj': d['subj'], 'cards': d['cards']} for d in docs.values()]
    pack['trails'] = [{'key': key(t['title']), 'titulo': t['title'], 'subj': t['subj'], 'fases': t['fases']} for t in trails.values()]
    for t in pack['trails']:
        for f in t['fases']:
            if f['tipo'] == 'quiz' and not f['questoes']:
                sys.exit('%s: fase de perguntas vazia em %s' % (path, t['titulo']))
            if f['tipo'] == 'memoria' and len(f['pares']) < 3:
                sys.exit('%s: fase de memoria com poucos pares em %s' % (path, t['titulo']))
    return pack


def main():
    packs = [parse(p) for p in sorted(glob.glob(os.path.join(ROOT, 'conteudo', '*.txt')))]
    data = json.dumps({'v': VERSION, 'packs': packs}, ensure_ascii=False, separators=(',', ':'))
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
    qs = sum(len(f['questoes']) for p in packs for t in p['trails'] for f in t['fases'])
    pairs = sum(len(f['pares']) for p in packs for t in p['trails'] for f in t['fases'])
    trails = sum(len(p['trails']) for p in packs)
    print('%d pacotes, %d cards, %d trilhas, %d questoes, %d pares, %d KB' % (len(packs), cards, trails, qs, pairs, len(data) // 1024))


if __name__ == '__main__':
    main()
