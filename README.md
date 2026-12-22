# FTL Projeto

[Português](README.md) | [English](README.en.md)

## Aplicação RAG geoespacial

A primeira versão executável do fluxo descrito em `Notebook.ipynb` está em
`main.py`. A metade esquerda da interface contém o mapa; a parte superior
direita exibe os parâmetros; e a parte inferior direita contém o chat. É
possível desenhar uma única região por vez, selecionar um ou mais anos entre
2023 e 2026 e continuar a conversa com o Gemini no mesmo recorte. A interface e
os exemplos rápidos são exibidos em inglês. As respostas do RAG também são
sempre geradas em inglês; os dados, campos e classificações taxonômicas
permanecem em português.

### Demonstração visual

| Visão geral da aplicação | Exemplo rápido em inglês |
|---|---|
| ![Atlas SP application overview](docs/screenshots/01-application-overview.png) | ![English quick prompt](docs/screenshots/02-quick-prompt-in-english.png) |

| Fontes e limitações documentadas | Área selecionada e municípios detectados |
|---|---|
| ![Data sources and known limitations](docs/screenshots/03-data-sources-and-limitations.png) | ![Selected analysis area](docs/screenshots/04-selected-analysis-area.png) |

| Análise comparativa no chat | Mapa atualizado por comando no chat |
|---|---|
| ![Análise comparativa de sinistros no chat do Atlas SP](docs/screenshots/06-chat-analysis.png) | ![Mapa do Atlas SP filtrado por um comando enviado no chat](docs/screenshots/07-chat-map-update.png) |

<p align="center">
  <img src="docs/screenshots/05-mobile-layout.png" alt="Atlas SP mobile layout" width="360">
</p>

<p align="center"><em>Layout responsivo em dispositivo móvel.</em></p>

### Configuração

Instale as dependências do projeto:

```bash
uv sync
```

Crie um `.env` a partir do exemplo e informe a chave da API Gemini:

```bash
cp .env.example .env
```

A chave também pode ser informada de forma interativa na barra lateral da
aplicação. Nesse caso, ela permanece apenas na sessão e não é gravada em disco.

### Execução

O usuário precisa chamar somente um arquivo Python:

```bash
uv run python main.py
```

O navegador será aberto com a aplicação. O botão **Reiniciar** apaga a área,
os anos, a pergunta, o contexto filtrado e todo o histórico do chat.

O chat usa `gemini-3.5-flash-lite` e o classificador conserva o modelo do
notebook, `gemini-3.1-flash-lite`. Eles podem ser alterados por
`GEMINI_MODEL` e `GEMINI_CLASSIFIER_MODEL` no `.env`.

### Fontes usadas pelo RAG

- Infosiga: sinistros georreferenciados filtrados pelos municípios que
  intersectam a área desenhada, pelo ano e pela taxonomia.
- SSP: estatísticas municipais filtradas por ano e natureza equivalente.
- Notícias: matérias relacionadas aos municípios, anos e tópico classificado.

Os três DataFrames filtrados são serializados integralmente no contexto, como
no notebook. O chat usa `previous_interaction_id` para manter a conversa e os
dados filtrados permanecem preservados na sessão até a reinicialização.

## Preparação das notícias para RAG

O script `Notícias SP/preparar_rag.py` lê a coleta existente e gera
`Notícias SP/noticias_rag.json`, `Notícias SP/noticias_rag.jsonl` e
`Notícias SP/noticias_excluidas.json`:

```bash
uv run python 'Notícias SP/preparar_rag.py'
```

O cadastro municipal local em `Notícias SP/.cache/municipios_brasil.json` é
necessário. A seleção utiliza apenas título e resumo armazenados, exige texto
extraído e ao menos um município de SP identificado. `municipios_sp_relacionados`
indica menções relacionadas à notícia, não necessariamente o local do fato;
`evidencias_municipios_sp` conserva os trechos correspondentes. A classificação
por regras preenche `naturezas_ssp` quando encontra evidência e mantém assuntos
adicionais em `assuntos_complementares`. Listas vazias indicam ausência de
classificação, não ausência de crime. Ambos os passos são aproximados; o arquivo
de excluídos permite rever perdas e o arquivo de entrada permanece intacto.

## Coleta gratuita de notícias de segurança pública em São Paulo

O script `buscar_noticias_sp.py` consulta o índice público do GDELT, reúne links
de diferentes veículos e tenta extrair o texto de cada matéria com Trafilatura.
O resumo é extrativo e local: não usa API de IA paga nem exige chave.
Para evitar limites da API, ele faz uma busca ampla por mês (cerca de 47
consultas no período completo) e classifica os tópicos localmente, em vez de
consultar cada tópico separadamente.

```bash
uv sync
uv run python buscar_noticias_sp.py \
  --inicio 2023-01-01 \
  --fim 2026-11-07 \
  --limite 5000 \
  --saida noticias_sp.json \
  --jsonl noticias_sp.jsonl
```

O progresso é salvo atomicamente em `.cache/noticias_sp.checkpoint.json` a cada
25 matérias e também durante as consultas ao GDELT. Se a execução for
interrompida, repita exatamente os mesmos filtros e acrescente `--retomar`:

```bash
uv run python buscar_noticias_sp.py \
  --inicio 2023-01-01 \
  --fim 2026-11-07 \
  --limite 5000 \
  --saida noticias_sp.json \
  --jsonl noticias_sp.jsonl \
  --retomar
```

O intervalo pode ser alterado com `--checkpoint-a-cada 10`, e o arquivo com
`--checkpoint caminho/checkpoint.json`. Uma execução sem `--retomar` inicia um
novo estado e substitui o checkpoint indicado. Ao interromper com `Ctrl+C`, o
JSON parcial também é atualizado antes da saída.

### Execução longa e resiliente

Para reduzir uso de memória e evitar que uma página lenta paralise a coleta, o
script mantém uma fila limitada, aplica timeout a cada acesso, tenta novamente
consultas GDELT temporariamente indisponíveis e registra um aviso de atividade a
cada minuto. Os resultados, o cache municipal e os checkpoints são substituídos
atomicamente; uma queda durante a gravação preserva a última versão completa.
O log rotativo fica em `logs/noticias_sp.log` (até quatro arquivos de 5 MB).

Configuração conservadora para deixar rodando:

```bash
uv run python buscar_noticias_sp.py \
  --inicio 2023-01-01 \
  --fim 2026-11-07 \
  --limite 5000 \
  --saida noticias_sp.json \
  --jsonl noticias_sp.jsonl \
  --workers 6 \
  --timeout 25 \
  --intervalo-gdelt 12 \
  --checkpoint-a-cada 10
```

As consultas ao GDELT são serializadas e espaçadas. Se aparecer HTTP 429,
interrompa a versão antiga, aguarde alguns minutos e retome com
`--intervalo-gdelt 12` (ou um valor maior). O programa respeita `Retry-After`
e mantém as consultas limitadas como pendentes no checkpoint.

Em Linux com `systemd`, é possível impedir a suspensão enquanto o comando está
ativo envolvendo-o com `systemd-inhibit --what=sleep`. Se faltar energia ou o
processo for encerrado, repita os mesmos filtros com `--retomar`.

O JSON contém `ano`, `municipio`, `topico`, `link` e `resumo`, além de data,
título, fonte e ID estável. `municipio: null` significa que a matéria é estadual
ou que não foi possível atribuí-la com segurança. Cada linha do JSONL é uma
notícia independente, formato normalmente mais simples para ingestão em RAG.

Para um teste rápido, sem baixar o conteúdo das páginas:

```bash
uv run python buscar_noticias_sp.py --limite 20 --sem-extrair-texto
```

Limitações: o GDELT e os sites podem impor limites ou ficar indisponíveis; alguns
veículos bloqueiam extração automática; e o limite de 5.000 é um teto, não uma
garantia de que haverá 5.000 resultados únicos no intervalo. Antes de redistribuir
conteúdo, confira os termos de uso e direitos autorais de cada veículo.
