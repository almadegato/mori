#!/usr/bin/env python3
"""Gera os vídeos de prova oral do Mori a partir das linhas da planilha.

Uso:
  python3 gerar.py rows.json saida/            # gera áudio e vídeo de todas as questões
  python3 gerar.py rows.json saida/ 12 15      # só as questões 12 e 15

rows.json: lista de linhas da planilha (questao, ordem, materia, pergunta, resposta,
lei_1, dispositivo_1, texto_1, lei_2, dispositivo_2, texto_2, revisado).
Vozes: ElevenLabs (eleven_v4) — Fernanda = examinadora, Roberta = candidata.
O áudio de cada fala (pergunta ou resposta inteira) fica em CLIPS/<chave>.wav, onde
chave = sha1(voice_id + '|' + fala_el(texto))[:16]; veja LEIA-ME.md para gerar os clipes.
Sem o clipe, cai no Kokoro (pm_alex / pf_dora) como reserva.
"""
import hashlib, json, os, re, subprocess, sys
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
KOK = os.environ.get('KOKORO_DIR', '/home/claude/kok')
W, H, FPS = 540, 960, 20
SR = 24000
VOZ = {'ex': 'pm_alex', 'ca': 'pf_dora'}
NOME = {'ex': 'Examinadora', 'ca': 'Candidata'}
EL = {'ex': '7iqXtOF3wl3pomwXFY7G', 'ca': 'RGymW84CSmfVugnA5tvA'}
CLIPS = os.environ.get('CLIPS', os.path.join(HERE, 'clipes'))
COR = {'ex': (143, 166, 255), 'ca': (240, 163, 94)}
FONT = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
def F(w, s): return ImageFont.truetype(FONT % w, s)

# ---------- texto ----------
ABREV = r'\b(arts?|Arts?|inc|al|n|p|ex|cf|v|Min|Dec|Prov|Res)\.\s'
def frases(t):
    t = re.sub(ABREV, lambda m: m.group(0).replace('. ', '. '), t.strip())
    out = re.split(r'(?<=[.!?])\s+(?=[A-ZÀ-Ý"“(])', t)
    return [s.replace(' ', ' ').strip() for s in out if s.strip()]

ORD = {1:'primeiro',2:'segundo',3:'terceiro',4:'quarto',5:'quinto',6:'sexto',7:'sétimo',8:'oitavo',9:'nono'}
def rom(s):
    v = {'I':1,'V':5,'X':10,'L':50,'C':100}; n = 0
    for a, b in zip(s, s[1:] + ' '):
        n += -v[a] if b in v and v[b] > v[a] else v[a]
    return n
SIGLAS = [(r'\bREsp\b','recurso especial'),(r'\bRE\b','recurso extraordinário'),(r'\bHC\b','hábeas córpus'),
  (r'\bADPF\b','a dê pê éfe'),(r'\bADI\b','a dê í'),(r'\bADO\b','a dê ó'),(r'\bADC\b','a dê cê'),(r'\bMI\b','mandado de injunção'),
  (r'\bIRDR\b','í érre dê érre'),(r'\bIAC\b','í á cê'),(r'\bLINDB\b','Lei de Introdução às Normas do Direito Brasileiro'),
  (r'\bECA\b','é cê á'),(r'\bCOSIP\b','Cosip'),(r'\bEIA/RIMA\b','eia rima'),(r'\bTAF\b','teste de aptidão física'),
  (r'\bCorte IDH\b','Corte Interamericana'),(r'\bEC\b','Emenda Constitucional'),(r'\bCNJ\b','cê éne jota'),
  (r'\bMP\b','Ministério Público'),(r'\bDF\b','Distrito Federal'),(r'\bONU\b','Onu'),(r'\bIA\b','inteligência artificial'),
  (r'\bSLU\b','sociedade limitada unipessoal'),(r'\bEIRELI\b','eireli'),(r'\bSV\b','súmula vinculante'),(r'\bCF\b','Constituição'),
  (r'\bCP\b','Código Penal'),(r'\bCC\b','Código Civil'),(r'\bLCP\b','Lei de Contravenções'),(r'\bEUA\b','Estados Unidos')]
def fala(t):
    t = re.sub(r'\b[Aa]rts\.\s*', 'artigos ', t)
    t = re.sub(r'\b[Aa]rt\.\s*', 'artigo ', t)
    t = re.sub(r'§§\s*', 'parágrafos ', t)
    t = re.sub(r'§\s*', 'parágrafo ', t)
    t = re.sub(r'\b(\d)º', lambda m: ORD[int(m.group(1))] if m.group(1) != '0' else '0', t)
    t = re.sub(r'(\d)º', r'\1', t)
    t = re.sub(r'(artigo \S+?|parágrafo \S+?),\s+([IVXLC]+)\b', lambda m: m.group(1) + ', inciso ' + str(rom(m.group(2))), t)
    t = re.sub(r'(\d[\d.]*)/(\d{2,4})\b', r'\1 de \2', t)
    for a, b in SIGLAS: t = re.sub(a, b, t)
    t = t.replace('“', '').replace('”', '').replace('"', '')
    return t

SIGLAS_EL = [(a, b) for a, b in SIGLAS if a.strip('\\b') not in {'ADPF','ADI','ADO','ADC','IRDR','IAC','ECA','CNJ'}]
def fala_el(t):
    global SIGLAS
    old = SIGLAS; SIGLAS = SIGLAS_EL
    try: return fala(t)
    finally: SIGLAS = old
def chave_el(texto, quem):
    return hashlib.sha1((EL[quem] + '|' + fala_el(' '.join(frases(texto)))).encode()).hexdigest()[:16]

def gaps(y, hop=0.01):
    h = int(SR * hop); n = len(y) // h
    if n == 0: return []
    e = np.sqrt((y[:n * h].reshape(n, h) ** 2).mean(1) + 1e-12); db = 20 * np.log10(e / e.max())
    s = db < -42; out = []; i = 0
    while i < n:
        if s[i]:
            j = i
            while j < n and s[j]: j += 1
            if i > 0 and j < n: out.append((i * hop, j * hop))
            i = j
        else: i += 1
    return out

def turno(texto, quem, cache):
    """Áudio da fala inteira e o instante (s) em que começa cada frase."""
    fs = frases(texto)
    p = os.path.join(CLIPS, chave_el(texto, quem) + '.wav')
    if not os.path.exists(p):
        ys = [voz(f, quem, cache) for f in fs]; ini = []; t = 0; partes = []
        for k, y in enumerate(ys):
            ini.append(t); partes.append(y); t += len(y) / SR
            if k < len(ys) - 1: partes.append(np.zeros(int(SR * 0.3), 'float32')); t += 0.3
        return np.concatenate(partes), ini
    y, sr = sf.read(p, dtype='float32')
    if y.ndim > 1: y = y.mean(1)
    if sr != SR: raise SystemExit('clipe deve estar em 24 kHz: ' + p)
    dur = len(y) / SR; tot = sum(len(f) for f in fs); g = [x for x in gaps(y) if x[1] - x[0] >= 0.15]
    ini = [0.0]; acc = 0
    for f in fs[:-1]:
        acc += len(f); alvo = dur * acc / tot
        perto = [x for x in g if abs(x[1] - alvo) < 1.5 and x[1] > ini[-1] + 0.3]
        ini.append(min(perto, key=lambda x: abs(x[1] - alvo))[1] - 0.05 if perto else alvo)
    return y, ini

# ---------- voz ----------
_k = None
def voz(texto, quem, cache):
    global _k
    h = hashlib.sha1((VOZ[quem] + '|' + texto).encode()).hexdigest()[:16]
    p = os.path.join(cache, h + '.wav')
    if not os.path.exists(p):
        if _k is None:
            from kokoro_onnx import Kokoro
            _k = Kokoro(os.path.join(KOK, 'model.onnx'), os.path.join(KOK, 'voices.npz'))
        y, sr = _k.create(fala(texto), voice=VOZ[quem], speed=1.0, lang='pt-br')
        sf.write(p, y, sr)
    y, _ = sf.read(p, dtype='float32')
    return y

# ---------- desenho ----------
def wrap(d, txt, font, width):
    linhas, cur = [], ''
    for w in txt.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) <= width: cur = t
        else:
            if cur: linhas.append(cur)
            cur = w
    if cur: linhas.append(cur)
    return linhas

def fundo():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1, 1, W)[None, :]
    r = np.sqrt(x ** 2 * 0.8 + ((y - 0.28) * 1.6) ** 2)
    a = np.clip(1 - r, 0, 1)[..., None]
    c0 = np.array([23, 7, 13]); c1 = np.array([42, 15, 26]); c2 = np.array([92, 32, 48])
    img = c0 + (c1 - c0) * np.clip(1 - y[..., None] * 0.6, 0, 1) + (c2 - c1) * a ** 1.6
    return Image.fromarray(np.clip(img, 0, 255).astype('uint8'), 'RGB')

FIG = {f'{q}_{m}': Image.open(os.path.join(HERE, f'{q}_{m}.png')).convert('RGBA') for q in ('ex', 'ca') for m in ('c', 'o')}
_fc = {}
def figura(q, aberta, larg, op):
    k = (q, aberta, larg, op)
    if k not in _fc:
        im = FIG[f'{q}_{"o" if aberta else "c"}'].resize((larg, int(larg * 1.05)), Image.LANCZOS)
        if op < 100:
            a = im.split()[3].point(lambda v: v * op // 100); im.putalpha(a)
        _fc[k] = im
        if len(_fc) > 400: _fc.clear()
    return _fc[k]

def pill(d, x, y, txt, font, fg, bg, pad=(12, 5)):
    w = d.textlength(txt, font=font); b = font.getbbox('Ag')
    d.rounded_rectangle([x, y, x + w + pad[0] * 2, y + (b[3] - b[1]) + pad[1] * 2 + 2], radius=99, fill=bg)
    d.text((x + pad[0], y + pad[1] - b[1] + 1), txt, font=font, fill=fg)
    return w + pad[0] * 2

def camada_texto(seg):
    """Camada RGBA com artigo (se houver) e legenda da frase."""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    q = seg['quem']
    # legenda (logo abaixo do palco)
    for size in (28, 26, 24, 22):
        f = F('Bold', size); ln = wrap(d, seg['t'], f, W - 56)
        if len(ln) <= 7: break
    lh = int(size * 1.32); y0 = 512
    pill(d, 28, 470, NOME[q], F('Bold', 17), (20, 7, 12), COR[q] + (255,))
    for i, l in enumerate(ln):
        d.text((29, y0 + i * lh + 2), l, font=f, fill=(0, 0, 0, 140))
        d.text((28, y0 + i * lh), l, font=f, fill=(255, 255, 255, 255))
    # artigo (abaixo da legenda)
    a = seg.get('art')
    if a:
        ft, fx = F('Bold', 17), F('Regular', 17)
        tit = wrap(d, a['lei'] + (' · ' + a['ref'] if a['ref'] else ''), ft, W - 84)
        corpo = wrap(d, a['txt'], fx, W - 84)
        top = y0 + lh * len(ln) + 18; lh2 = 23
        maxl = max(2, (H - 26 - top - 24 - len(tit) * 22) // lh2)
        if len(corpo) > maxl: corpo = corpo[:maxl]; corpo[-1] = corpo[-1].rstrip(',;: ') + ' …'
        h = 22 + len(tit) * 22 + 6 + len(corpo) * lh2
        d.rounded_rectangle([24, top, W - 24, top + h], radius=16, fill=(255, 250, 246, 248))
        yy = top + 12
        for l in tit: d.text((42, yy), l, font=ft, fill=(168, 54, 31)); yy += 22
        yy += 6
        for l in corpo: d.text((42, yy), l, font=fx, fill=(38, 21, 27)); yy += lh2
    return im

def montar(questao, linhas, saida, cache):
    linhas = sorted(linhas, key=lambda r: int(r['ordem'] or 1))
    mat = linhas[0]['materia']
    segs = []
    for r in linhas:
        pq = {'texto': r['pergunta']}; rp = {'texto': r['resposta']}
        for t in frases(r['pergunta']): segs.append({'quem': 'ex', 't': t, '_r': pq})
        rf = [{'quem': 'ca', 't': t, '_r': rp} for t in frases(r['resposta'])]
        arts = [{'lei': r[f'lei_{n}'], 'ref': r[f'dispositivo_{n}'], 'txt': r[f'texto_{n}']} for n in (1, 2) if r[f'lei_{n}'] and r[f'texto_{n}']]
        # cada artigo aparece na frase que o cita (ou na ordem, se nenhuma cita) e fica na tela até o fim da resposta
        pos = []
        for k, a in enumerate(arts):
            m = re.search(r'\d[\d.]*(?:-[A-Z])?', a['ref'] if re.search(r'\d', a['ref']) else a['lei'])
            achou = None
            if m:
                tok = m.group(0)
                for j, f in enumerate(rf):
                    if j not in pos and re.search(r'(?<![\d.])' + re.escape(tok) + r'(?![\d])', f['t']): achou = j; break
            if achou is None:
                livres = [j for j in range(len(rf)) if j not in pos]
                achou = livres[min(k, len(livres) - 1)] if livres else len(rf) - 1
            pos.append(achou)
        for j in sorted(range(len(arts)), key=lambda k: pos[k]):
            for f in rf[pos[j]:]: f['art'] = arts[j]
        segs += rf
    # áudio e tempos: um clipe por fala (pergunta ou resposta), frases marcadas dentro dele
    falas_t = []
    for s in segs:
        if falas_t and falas_t[-1]['quem'] == s['quem'] and falas_t[-1]['r'] is s.get('_r'): falas_t[-1]['segs'].append(s)
        else: falas_t.append({'quem': s['quem'], 'r': s.get('_r'), 'texto': s['_r']['texto'], 'segs': [s]})
    partes, t = [np.zeros(int(SR * 0.6), 'float32')], 0.6
    for i, ft in enumerate(falas_t):
        y, ini = turno(ft['texto'], ft['quem'], cache)
        for s, a in zip(ft['segs'], ini): s['ini'] = t + a
        for k, s in enumerate(ft['segs']): s['fim'] = ft['segs'][k + 1]['ini'] - 0.05 if k + 1 < len(ft['segs']) else t + len(y) / SR
        partes.append(y); t += len(y) / SR
        gap = 1.6 if i + 1 == len(falas_t) else 0.75
        partes.append(np.zeros(int(SR * gap), 'float32')); t += gap
    audio = np.concatenate(partes); dur = len(audio) / SR
    wav = os.path.join(cache, f'q{questao}.wav'); sf.write(wav, audio, SR)
    env = np.abs(audio); fr = SR // FPS
    nfr = int(dur * FPS)
    rms = np.array([env[i * fr:(i + 1) * fr].mean() if i * fr < len(env) else 0 for i in range(nfr)])
    # layers estáticos
    base = fundo(); db = ImageDraw.Draw(base)
    pill(db, 24, 24, mat, F('SemiBold', 17), (255, 236, 242), (88, 40, 56))
    lbl = 'Prova oral'; f = F('Medium', 15); db.text((W - 24 - db.textlength(lbl, font=f), 31), lbl, font=f, fill=(243, 219, 228))
    caps = [camada_texto(s) for s in segs]
    out = os.path.join(saida, f'q{int(questao):03d}.mp4')
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
           '-i', wav, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '30', '-pix_fmt', 'yuv420p', '-g', str(FPS * 4),
           '-c:a', 'aac', '-b:a', '56k', '-ac', '1', '-shortest', '-movflags', '+faststart', out]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    wgt = 1.0  # 1 = examinador em destaque, 0 = candidata
    si = 0
    for i in range(nfr):
        tt = i / FPS
        while si + 1 < len(segs) and tt >= segs[si + 1]['ini'] - 0.25: si += 1
        s = segs[si]; alvo = 1.0 if s['quem'] == 'ex' else 0.0
        wgt += (alvo - wgt) * 0.22
        falando = s['ini'] <= tt <= s['fim'] and rms[i] > 0.02
        fr_ = base.copy(); d = ImageDraw.Draw(fr_)
        # progresso
        d.rounded_rectangle([24, 70, W - 24, 74], radius=2, fill=(78, 40, 52))
        d.rounded_rectangle([24, 70, 24 + int((W - 48) * min(1, tt / dur)), 74], radius=2, fill=(255, 255, 255))
        # figuras
        e = wgt; ws = {'ex': 1 + 0.6 * e, 'ca': 1 + 0.6 * (1 - e)}; tot = ws['ex'] + ws['ca']
        x = 24
        for q in ('ex', 'ca'):
            slot = (W - 48) * ws[q] / tot; at = e if q == 'ex' else 1 - e
            sc = 0.62 + 0.38 * at; larg = int(min(slot * 0.98, 300) * sc) // 2 * 2
            op = int(50 + 50 * at) // 5 * 5
            im = figura(q, falando and s['quem'] == q and (i // 2) % 2 == 0, larg, op)
            fx = int(x + (slot - larg) / 2); fy = 410 - im.size[1]
            fr_.paste(im, (fx, fy), im)
            f2 = F('SemiBold', 15); tw = d.textlength(NOME[q], font=f2)
            bg = COR[q] if at > 0.5 else (70, 40, 52); fg = (20, 7, 12) if at > 0.5 else (225, 205, 212)
            pill(d, int(x + slot / 2 - tw / 2 - 12), 418, NOME[q], f2, fg, bg)
            x += slot
        c = caps[si]; fr_.paste(c, (0, 0), c)
        pr.stdin.write(fr_.tobytes())
    pr.stdin.close(); pr.wait()
    return {'id': str(questao), 'materia': mat, 'arquivo': os.path.basename(out), 'duracao': round(dur, 1)}

def falas_de(linhas):
    out = []
    for r in sorted(linhas, key=lambda r: int(r['ordem'] or 1)):
        out.append({'quem': 'ex', 'frases': [{'t': r['pergunta']}]})
        fr = {'quem': 'ca', 'frases': [{'t': r['resposta']}]}
        arts = [{'lei': r[f'lei_{n}'], 'ref': r[f'dispositivo_{n}'], 'txt': r[f'texto_{n}']} for n in (1, 2) if r[f'lei_{n}'] and r[f'texto_{n}']]
        if arts: fr['arts'] = arts
        out.append(fr)
    return out

if __name__ == '__main__':
    rows = json.load(open(sys.argv[1])); saida = sys.argv[2]; so = set(sys.argv[3:])
    os.makedirs(saida, exist_ok=True); cache = os.path.join(saida, '_cache'); os.makedirs(cache, exist_ok=True)
    grupos = {}
    for r in rows: grupos.setdefault(r['questao'], []).append(r)
    man_p = os.path.join(saida, 'manifest.json')
    man = {m['id']: m for m in (json.load(open(man_p)) if os.path.exists(man_p) else [])}
    for q in sorted(grupos, key=lambda x: int(x)):
        if so and q not in so: continue
        info = montar(q, grupos[q], saida, cache)
        info['falas'] = falas_de(grupos[q]); info['revisado'] = all(r['revisado'].strip().lower().startswith('s') for r in grupos[q])
        man[q] = info
        json.dump(sorted(man.values(), key=lambda m: int(m['id'])), open(man_p, 'w'), ensure_ascii=False, indent=1)
        print('ok', q, info['duracao'], 's', flush=True)
