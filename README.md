# Atlas SP — RAG geoespacial com Gemini

Aplicação web local para consultar dados de segurança pública de São Paulo a
partir de um recorte desenhado no mapa. O fluxo segue o notebook de prototipação
original: a pergunta é classificada em uma taxonomia, as três fontes são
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
- contador de tokens retornado pela própria API;
- mapa à esquerda, parâmetros no superior direito e chat no inferior direito;
- interface responsiva de monitoramento em tempo real baseada em `design.md`;
- reinicialização completa da sessão.

## Estrutura

```text
rag-mapa-gemini/
├── main.py                    # Inicializador e interface Streamlit
├── rag_mapa/
│   ├── __init__.py
│   ├── filters.py             # Filtros equivalentes aos do notebook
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
├── design.md                  # Direção visual da interface
├── pyproject.toml
├── requirements.txt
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

## Dados

Os dados necessários já estão em `data/`. Os arquivos geográficos foram
convertidos para GeoParquet para reduzir o tamanho do repositório sem alterar a
lógica dos filtros. Consulte [data/README.md](data/README.md) para detalhes e
para o comando de reconstrução.

## Extensão com funções do agente

O ponto de extensão está marcado em `main.py`:

```python
# INSERIR FUNÇÕES AQUI
```

As funções de visualização modificam apenas
`st.session_state.visualizacao_mapa`. Os DataFrames originais ficam preservados
em `st.session_state.dados_filtrados`, evitando que uma mudança de visualização
altere o recorte usado na conversa. O ponto indicado também pode receber novas
declarações de ferramentas no futuro.

## Publicação no GitHub

Antes do primeiro envio, revise os termos das fontes em `data/` e escolha uma
licença para o código. Depois:

```bash
git init
git add .
git commit -m "Primeira versão do RAG geoespacial"
git branch -M main
git remote add origin URL_DO_SEU_REPOSITORIO.git
git push -u origin main
```

Nunca adicione o arquivo `.env` ao commit.

## Observações

- A API Gemini pode ter limites de uso e cobrança conforme a conta utilizada.
- Regiões muito amplas produzem contextos maiores e respostas mais lentas.
- A ausência de registros em uma fonte não implica ausência do fenômeno; pode
  indicar que o tópico não possui correspondência naquela base.
- Confirme licenças e termos de redistribuição antes de tornar os dados públicos.

