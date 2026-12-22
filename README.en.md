# FTL Project

[Português](README.md) | [English](README.en.md)

## Geospatial RAG application

The first executable version of the workflow described in `Notebook.ipynb` is
available in `main.py`. The left half of the interface contains the map; the
upper-right section displays the parameters; and the lower-right section
contains the chat. You can draw one region at a time, select one or more years
between 2023 and 2026 and continue the conversation with Gemini using the same
area of interest. The interface and quick examples are displayed in English.
RAG responses are also always generated in English; data, field names, and
taxonomic classifications remain in Portuguese.

### Product walkthrough

| Application overview | Quick prompt in English |
|---|---|
| ![Atlas SP application overview](docs/screenshots/01-application-overview.png) | ![English quick prompt](docs/screenshots/02-quick-prompt-in-english.png) |

| Documented sources and limitations | Selected area and detected municipalities |
|---|---|
| ![Data sources and known limitations](docs/screenshots/03-data-sources-and-limitations.png) | ![Selected analysis area](docs/screenshots/04-selected-analysis-area.png) |

| Comparative analysis in chat | Map updated through a chat command |
|---|---|
| ![Comparative traffic-crash analysis in the Atlas SP chat](docs/screenshots/06-chat-analysis.png) | ![Atlas SP map filtered through a command sent in chat](docs/screenshots/07-chat-map-update.png) |

<p align="center">
  <img src="docs/screenshots/05-mobile-layout.png" alt="Atlas SP mobile layout" width="360">
</p>

<p align="center"><em>Responsive layout on a mobile device.</em></p>

### Setup

Install the project dependencies:

```bash
uv sync
```

Create a `.env` file from the example and provide your Gemini API key:

```bash
cp .env.example .env
```

The key can also be entered interactively in the application's sidebar. In
that case, it remains available only for the current session and is not saved
to disk.

### Running the application

The user only needs to run one Python file:

```bash
uv run python main.py
```

The application will open in the browser. The **Restart** button clears the
area, years, question, filtered context, and the entire chat history.

The chat uses `gemini-3.5-flash-lite`, while the classifier retains the model
used in the notebook, `gemini-3.1-flash-lite`. They can be changed through
`GEMINI_MODEL` and `GEMINI_CLASSIFIER_MODEL` in the `.env` file.

### Sources used by the RAG system

- Infosiga: georeferenced traffic incidents filtered by the municipalities
  that intersect the drawn area, as well as by year and taxonomy.
- SSP: municipal statistics filtered by year and equivalent incident type.
- News: articles related to the municipalities, years, and classified topic.

The three filtered DataFrames are serialized in full into the context, as in
the notebook. The chat uses `previous_interaction_id` to maintain the
conversation, and the filtered data remains available in the session until it
is restarted.

## Preparing news data for RAG

The `Notícias SP/preparar_rag.py` script reads the existing collection and
generates `Notícias SP/noticias_rag.json`, `Notícias SP/noticias_rag.jsonl`,
and `Notícias SP/noticias_excluidas.json`:

```bash
uv run python 'Notícias SP/preparar_rag.py'
```

The local municipality registry at
`Notícias SP/.cache/municipios_brasil.json` is required. Selection uses only
the stored title and summary, requires extracted text, and requires at least
one identified municipality in the state of São Paulo. The
`municipios_sp_relacionados` field indicates municipalities mentioned in
connection with the article, which are not necessarily where the event took
place; `evidencias_municipios_sp` preserves the corresponding excerpts. The
rule-based classification fills `naturezas_ssp` when evidence is found and
stores additional subjects in `assuntos_complementares`. Empty lists indicate
the absence of a classification, not the absence of a crime. Both steps are
approximate; the excluded-items file can be used to review omissions, while
the input file remains unchanged.

## Free collection of public-safety news from São Paulo

The `buscar_noticias_sp.py` script queries GDELT's public index, gathers links
from different news outlets, and attempts to extract each article's text with
Trafilatura. Summaries are extractive and generated locally: the process does
not use a paid AI API or require an API key. To avoid API limits, it performs
one broad search per month (about 47 queries for the full period) and classifies
topics locally instead of querying each topic separately.

```bash
uv sync
uv run python buscar_noticias_sp.py \
  --inicio 2023-01-01 \
  --fim 2026-11-07 \
  --limite 5000 \
  --saida noticias_sp.json \
  --jsonl noticias_sp.jsonl
```

Progress is saved atomically to `.cache/noticias_sp.checkpoint.json` after
every 25 articles and also while querying GDELT. If execution is interrupted,
repeat the exact same filters and add `--retomar`:

```bash
uv run python buscar_noticias_sp.py \
  --inicio 2023-01-01 \
  --fim 2026-11-07 \
  --limite 5000 \
  --saida noticias_sp.json \
  --jsonl noticias_sp.jsonl \
  --retomar
```

The interval can be changed with `--checkpoint-a-cada 10`, and the checkpoint
file with `--checkpoint path/checkpoint.json`. A run without `--retomar` starts
from a new state and replaces the specified checkpoint. When interrupted with
`Ctrl+C`, the partial JSON file is also updated before the program exits.

### Long-running, resilient execution

To reduce memory usage and prevent a slow page from stalling the collection
process, the script maintains a bounded queue, applies a timeout to each
request, retries temporarily unavailable GDELT queries, and logs an activity
notice every minute. Results, the municipality cache, and checkpoints are
replaced atomically, so a failure during a write preserves the last complete
version. Rotating logs are stored in `logs/noticias_sp.log` (up to four 5 MB
files).

A conservative configuration for unattended execution:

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

GDELT queries are serialized and spaced apart. If an HTTP 429 response occurs,
stop the previous version, wait a few minutes, and resume with
`--intervalo-gdelt 12` (or a higher value). The program respects `Retry-After`
and keeps rate-limited queries marked as pending in the checkpoint.

On Linux with `systemd`, you can prevent the system from suspending while the
command is active by wrapping it with `systemd-inhibit --what=sleep`. If power
is lost or the process is terminated, repeat the same filters with `--retomar`.

The JSON output contains `ano`, `municipio`, `topico`, `link`, and `resumo`, in
addition to the date, title, source, and stable ID. A `municipio: null` value
means that the article has statewide scope or that a municipality could not be
assigned reliably. Each JSONL line is an independent article, which is usually
a simpler format for RAG ingestion.

For a quick test without downloading page content:

```bash
uv run python buscar_noticias_sp.py --limite 20 --sem-extrair-texto
```

Limitations: GDELT and news sites may impose limits or become unavailable; some
outlets block automated extraction; and the 5,000-item limit is a maximum, not
a guarantee that 5,000 unique results will be available for the selected
period. Before redistributing content, review each outlet's terms of use and
copyright restrictions.
