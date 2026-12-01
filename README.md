# Chat with your map and data

[![Validar aplicação](https://github.com/caiochf/FTL_map_chat/actions/workflows/ci.yml/badge.svg)](https://github.com/caiochf/FTL_map_chat/actions/workflows/ci.yml)

**Aplicação online:** [Acessar o Atlas SP](https://atlas-sp-chat.streamlit.app/)

Aplicação web local para consultar dados de segurança pública de São Paulo a
partir de um recorte desenhado no mapa. O fluxo: a pergunta é classificada em uma taxonomia, as três fontes são
filtradas por município, ano e tópico, e o contexto resultante é enviado ao
Gemini para uma conversa encadeada.

## Funcionalidades

- seleção de uma região por polígono ou retângulo no mapa;
- seleção múltipla dos anos de 2023 a 2026;
- identificação dos municípios paulistas que intersectam a região;
- classificação da pergunta com `gemini-3.1-flash-lite`;
- filtros sobre Infosiga, SSP e notícias;
- conversa encadeada com `gemini-3.5-flash-lite`, exibida em streaming;
- visualização automática dos resultados no mapa;
- mapa de calor, pontos e distribuição por município;
- botões de plot sempre visíveis, além dos filtros visuais locais;
- ferramentas para o Gemini consultar os DataFrames completos e alterar o mapa;
- contador de tokens;
- perguntas prontas para demonstração;
- painel de fontes, escalas e limitações;
- relatório da conversa e pacote ZIP com os dados filtrados;
- testes automáticos de integridade executados pelo GitHub Actions.

## O projeto

O mapa não funciona apenas como ilustração: ele é a entrada espacial da
consulta. O recorte desenhado é relacionado aos municípios, aplicado de forma
consistente a três fontes com escalas diferentes e mantido disponível para as
ferramentas locais do agente. Assim, a LLM pode explicar os agregados, consultar
o recorte completo quando necessário e alterar a visualização sem modificar os
dados originalmente filtrados.

Essa arquitetura pode ser adaptada para outras unidades territoriais e fontes
institucionais substituindo a malha, a taxonomia e os adaptadores em
`rag_mapa/filters.py`.


## Estrutura

```text
rag-mapa-gemini/
├── main.py                    # Inicializador e interface Streamlit
├── rag_mapa/
│   ├── __init__.py
│   ├── filters.py             # Filtros equivalentes aos do notebook
│   ├── evidence.py            # Relatórios e exportação reproduzível
│   └── map_visuals.py         # Camadas e filtros locais de visualização
├── data/
│   ├── municipios_sp.parquet
│   ├── infosiga.parquet
│   ├── ssp.csv
│   ├── noticias.csv
│   ├── taxonomia.csv
│   └── README.md
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
├── tests/                     # Contratos dos dados e testes da exportação
├── .github/workflows/ci.yml   # Integração contínua
├── uv.lock
└── README.md
```

## Requisitos

- Python 3.11 ou superior;
- uma chave da API Gemini criada no Google AI Studio;
- `uv` recomendado para instalar e executar o ambiente.

## Instalação

Clone o repositório e entre na pasta:

```bash
git clone URL_DO_SEU_REPOSITORIO.git
cd rag-mapa-gemini
```

Instale as dependências:

```bash
uv sync
```

Se preferir `pip`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No Windows, a ativação do ambiente virtual é:

```powershell
.venv\Scripts\activate
```

## Configuração do Gemini

Copie o arquivo de exemplo:

```bash
cp .env.example .env
```

Preencha a chave sem colocá-la entre aspas:

```dotenv
GEMINI_API_KEY=sua_chave_aqui
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_CLASSIFIER_MODEL=gemini-3.1-flash-lite
```

O `.env` está no `.gitignore` e não deve ser enviado ao GitHub. Se a variável
não estiver definida, a chave pode ser digitada na barra lateral da aplicação;
ela permanece somente na sessão.

## Execução

O usuário precisa chamar apenas um arquivo Python:

```bash
uv run python main.py
```

Com o ambiente virtual já ativado, também funciona:

```bash
python main.py
```

O navegador será aberto automaticamente. Para encerrar, pressione `Ctrl+C` no
terminal.

## Publicação no Streamlit Community Cloud

O repositório já contém `.streamlit/config.toml` e aceita tanto
`python main.py` localmente quanto `streamlit run main.py` na nuvem.

1. Envie esta pasta para a branch `main` do GitHub.
2. Acesse [share.streamlit.io](https://share.streamlit.io/) e conecte sua conta
   do GitHub.
3. Selecione o repositório `caiochf/FTL_map_chat`, a branch `main` e o arquivo
   principal `main.py`.
4. Em **Advanced settings → Secrets**, cadastre:

```toml
GEMINI_API_KEY = "sua_chave_aqui"
GEMINI_MODEL = "gemini-3.5-flash-lite"
GEMINI_CLASSIFIER_MODEL = "gemini-3.1-flash-lite"
```

5. Clique em **Deploy**. A chave fica nos segredos da plataforma e não deve ser
   adicionada ao GitHub.

O arquivo `requirements.txt` será detectado automaticamente. Cada novo push na
branch configurada provoca a atualização da aplicação publicada.

## Roteiro rápido

1. Desenhe uma região que contenha ao menos um município.
2. Marque um ou mais anos.
3. Use uma das perguntas prontas — **Sinistros**, **Roubos** ou **Drogas** — ou
   escreva uma pergunta própria.
4. Mostre o streaming da resposta e peça no chat uma nova visualização do mapa.
5. Abra **Exportar análise** e baixe o relatório ou o pacote ZIP reproduzível.

## Fluxo do RAG

1. O usuário desenha uma região no mapa.
2. A aplicação encontra os municípios que intersectam o polígono.
3. O Gemini classifica a pergunta em um único tópico da taxonomia.
4. Infosiga usa `gpd.sjoin(..., predicate="within")`.
5. SSP e notícias usam correspondência direta com `NM_MUN`.
6. As fontes são filtradas pelos anos selecionados e pelo tópico.
7. Os DataFrames completos ficam locais; o Gemini recebe totais, agrupamentos e
   registros representativos no primeiro contexto.
8. A resposta é renderizada conforme os tokens são recebidos do Gemini.
9. O histórico recente e uma memória compacta mantêm a continuidade do chat.
10. Nas mensagens seguintes, o agente pode consultar os DataFrames completos
    sob demanda antes de responder, evitando perda de informação.
11. Pedidos de visualização também podem acionar a função do mapa.

![Esquema de funcionamento](schema.png)

## Dados

Os dados necessários já estão em `data/`. Os arquivos geográficos foram
convertidos para GeoParquet para reduzir o tamanho do repositório sem alterar a
lógica dos filtros. Consulte [data/README.md](data/README.md) para detalhes e
para o comando de reconstrução.

As fontes possuem escalas distintas: o Infosiga contém pontos, a SSP apresenta
estatísticas municipais mensais, as notícias são documentos associados a
municípios e a malha do IBGE delimita as unidades espaciais. A interface mostra
essas diferenças e as limitações conhecidas para evitar que agregados municipais
sejam interpretados como localizações exatas.

## Evidências e reprodutibilidade

Após iniciar uma análise, a seção **Exportar análise** oferece:

- relatório Markdown com área, anos, tópico, contagens, limitações e conversa;
- ZIP com o relatório, um manifesto JSON e cópias CSV das três fontes já
  filtradas;
- coordenadas em latitude e longitude para os registros geográficos exportados.

O workflow `.github/workflows/ci.yml` verifica a sintaxe, a presença dos dados,
as colunas obrigatórias, os CRS geográficos e a criação do pacote de exportação.
Para executar as mesmas verificações localmente:

```bash
uv run python -m unittest discover -s tests -v
```

## Extensão com funções do agente

Caso deseje adicionar funções, o ponto de extensão está marcado em `main.py`:

```python
# INSERIR FUNÇÕES AQUI
```

As funções de visualização modificam apenas
`st.session_state.visualizacao_mapa`. Os DataFrames originais ficam preservados
em `st.session_state.dados_filtrados`, evitando que uma mudança de visualização
altere o recorte usado na conversa. O ponto indicado também pode receber novas
declarações de ferramentas no futuro.



