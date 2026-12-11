# Vídeos de prova oral

Os vídeos do feed (pasta `app/src/main/assets/oral/`) são gerados a partir da planilha
"Banco de perguntas - prova oral" do Google Drive. Cada questão vira um MP4 vertical
(540×960): o examinador pergunta, a candidata responde, a figura de quem fala cresce,
a legenda acompanha a voz e o artigo citado aparece transcrito.

## Como gerar de novo

1. Exporte as linhas da planilha para `rows.json` (lista de objetos com as colunas
   questao, ordem, materia, pergunta, resposta, lei_1, dispositivo_1, texto_1,
   lei_2, dispositivo_2, texto_2, revisado).
2. Vozes: Kokoro (ONNX), vozes `pm_alex` (examinador) e `pf_dora` (candidata).
   `pip install kokoro-onnx soundfile pillow numpy` e baixe de
   huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX os arquivos `onnx/model.onnx`
   e `voices/pf_dora.bin`, `voices/pm_alex.bin`; junte as vozes num `voices.npz`
   (cada uma com formato 510×1×256). Aponte a pasta em `KOKORO_DIR`.
3. `python3 gerar.py rows.json saida/` (ou só algumas questões: `... saida/ 12 15`).
4. Copie `saida/q*.mp4` para `app/src/main/assets/oral/` e gere o `manifest.js`:
   `window.ORAL_MANIFEST={versao:"<data>",itens:<conteúdo de saida/manifest.json>};`
   Mudar a `versao` faz o app atualizar os cards (sem perder o histórico de revisão).
