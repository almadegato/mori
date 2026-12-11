# Vídeos de prova oral

Os vídeos do feed (pasta `app/src/main/assets/oral/`) são gerados a partir da planilha
"Banco de perguntas - prova oral" do Google Drive. Cada questão vira um MP4 vertical
(540×960): a examinadora pergunta, a candidata responde, a figura de quem fala cresce,
a legenda acompanha a voz e o artigo citado aparece transcrito.

## Como gerar de novo

1. Exporte as linhas da planilha para `rows.json` (lista de objetos com as colunas
   questao, ordem, materia, pergunta, resposta, lei_1, dispositivo_1, texto_1,
   lei_2, dispositivo_2, texto_2, revisado).
2. Vozes: ElevenLabs, modelo `eleven_v4`. Examinadora = Fernanda
   (`7iqXtOF3wl3pomwXFY7G`), candidata = Roberta (`RGymW84CSmfVugnA5tvA`).
   Cada fala (a pergunta inteira ou a resposta inteira) é um clipe WAV mono de 24 kHz em
   `clipes/<chave>.wav`, com `chave = sha1(voice_id + '|' + fala_el(texto))[:16]`
   (funções `chave_el` e `fala_el` de `gerar.py`). Para gerar só o que mudou, rode
   `chave_el` em cada linha nova ou alterada e sintetize os textos `fala_el(...)` que
   ainda não têm clipe. Várias falas da mesma voz podem ir numa só geração separadas por
   `[long pause]` e depois ser cortadas nas pausas. Custo: cerca de 0,5 crédito por
   caractere (o banco atual inteiro tem uns 58 mil caracteres, perto de 29 mil créditos).
   Sem clipe, o gerador usa o Kokoro (`pm_alex`/`pf_dora`) como reserva; veja `KOKORO_DIR`.
   Aponte a pasta dos clipes em `CLIPS` (padrão: `clipes/` ao lado do script).
3. `python3 gerar.py rows.json saida/` (ou só algumas questões: `... saida/ 12 15`).
4. Copie `saida/q*.mp4` para `app/src/main/assets/oral/` e gere o `manifest.js`:
   `window.ORAL_MANIFEST={versao:"<data>",itens:<conteúdo de saida/manifest.json>};`
   Mudar a `versao` faz o app atualizar os cards (sem perder o histórico de revisão).
