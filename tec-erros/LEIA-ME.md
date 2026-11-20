# TEC Erros: extensão + Caderno de erros (desktop)

Duas peças:

- **`extensao/`**: extensão do Chrome que guarda as questões que você erra no TEC Concursos (com gabarito e comentário do professor) e os totais de cada caderno. Ela só lê o que aparece na tela. Não clica, não responde e não envia nada para servidor nenhum: tudo fica no `chrome.storage.local` do seu navegador.
- **`caderno-de-erros.html`**: o painel que recebe esses dados. Abra no Chrome do computador. Não depende do Mori.

## Versão 1.1 (correções após o primeiro uso real)

- A mesma questão não é mais guardada duas vezes (uma com id `q…` e outra com id `h…` depois de abrir "Ver resolução"). Os pares já gravados são juntados sozinhos na próxima vez que você abrir o TEC.
- O comentário não aparece mais como `[object Object]`.
- No painel, questões com o mesmo enunciado contam como uma só (vale a maior contagem, não a soma). Os dados já importados são corrigidos ao abrir o painel.
- Na página "Filtrar questões" o caderno aparece como "Filtro de questões".

Para atualizar: substitua os arquivos da pasta da extensão, clique no ↻ do "TEC Erros" em `chrome://extensions` e recarregue a aba do TEC. Troque também o `caderno-de-erros.html`.

## 1. Instalar a extensão (primeira vez)

1. Descompacte `tec-erros-extensao.zip` numa pasta que você não vai apagar (por exemplo `Documentos\tec-erros-extensao`). Se baixou a pasta `extensao/`, serve do mesmo jeito.
2. No Chrome, digite na barra de endereço: `chrome://extensions` e aperte Enter.
3. No canto superior direito, ligue o **Modo do desenvolvedor**.
4. Clique em **Carregar sem compactação** e escolha a pasta onde está o `manifest.json`.
5. A extensão "TEC Erros" aparece na lista. Clique no ícone de quebra-cabeça (🧩) ao lado da barra de endereço e fixe o "TEC Erros" (📌) para o ícone vermelho ficar sempre visível.
6. Se o TEC já estava aberto, **recarregue a aba (F5)**.

Para atualizar depois (quando eu te mandar uma versão nova): substitua os arquivos da pasta e clique no ↻ do card da extensão em `chrome://extensions`.

## 2. Abrir o painel

1. Salve `caderno-de-erros.html` numa pasta fixa e abra com o Chrome (clique duplo ou arraste para o Chrome). Dica: salve nos favoritos.
2. **Para os dados chegarem sozinhos** (opcional): em `chrome://extensions`, clique em **Detalhes** no "TEC Erros" e ligue **Permitir acesso aos URLs de arquivo**. Recarregue o painel. No topo direito aparece "🔌 extensão conectada".
3. Sem isso, funciona também: popup da extensão › **Baixar JSON** (ou **Copiar JSON**) › painel › aba **Importar / dados**.

## 3. Como testar

1. Abra um caderno no TEC e uma questão que você ainda não resolveu. **Espere 2 segundos** e erre de propósito.
2. No canto inferior direito aparece "✗ Erro guardado (1 no total)" por 5 segundos.
3. Clique em **Ver resolução**: aparece "💬 Comentário guardado".
4. Clique no ícone da extensão: os números mostram 1 erro e 1 caderno.
5. Clique em **🔎 Diagnóstico desta aba**: o relatório mostra quantos elementos cada seletor achou, se o AngularJS foi detectado e o que foi lido da questão e do caderno.
6. Abra o painel. A questão aparece na aba **Erros**, e o caderno na aba **Cadernos**, que pergunta "Registrar tudo" ou "Só acompanhar daqui".

Regras de contagem:
- Um erro só conta de novo se a questão ficou **sem resolver por 2 segundos seguidos** e depois foi errada. Só reabrir uma questão já errada não conta.
- Questões anuladas não são guardadas.
- Os totais do caderno só são atualizados se o número de resolvidas não diminuir (a página pode estar carregando).

## 4. O painel

- **Erros**: filtros por matéria, assunto, banca, status (novo, revisado, virou card) e "só repetidas". As repetidas (errei 2× ou mais) ficam com borda vermelha. Botões: Revisada, Virou card, Copiar (texto pronto para colar em outro app de cards), Remover (não volta em importações futuras).
- **Matéria**: deduzida pela tabela de palavras-chave da aba **Edital**. Clique na matéria (✎) para corrigir. A correção vale para todas as questões com aquela matéria do TEC.
- **Tópico do edital**: se você cadastrar tópicos (linhas com `-`), o painel pergunta uma vez a qual tópico cada assunto do TEC corresponde e lembra a resposta. Existe a opção "não pertence a nenhum tópico".
- **Cadernos**: mostra resolvidas, certas e erradas, e registra só a diferença desde o último registro. O modo automático vem ligado por padrão para cadernos já acompanhados. Para cadernos novos: "Registrar tudo" ou "Só acompanhar daqui".
- **Registro manual**: só para questões feitas **fora** do TEC. As do TEC já entram pelo caderno; anotar de novo conta em dobro.
- **Backup**: aba Importar / dados › Baixar backup. Os dados do painel ficam no navegador.

## 5. Quando o TEC mudar e parar de funcionar

Abra uma questão errada no TEC, clique em **🔎 Diagnóstico desta aba** e depois em **📋 Copiar relatório**. Cole o relatório na conversa com o Claude para ajustar os seletores (`SEL` no começo do `content.js`).

## Permissões

- `storage`: guardar os erros no seu navegador.
- `https://www.tecconcursos.com.br/*`: ler a tela do TEC.
- A ponte (`bridge.js`) roda em páginas `file:///` **somente se** você ligar "Permitir acesso aos URLs de arquivo". Ela só manda um "ping" e não faz nada em páginas que não respondem como o painel. Se o seu painel ficar em outro endereço (por exemplo um site seu), troque `file:///*` no `manifest.json` por esse endereço.
