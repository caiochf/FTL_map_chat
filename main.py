"""Aplicacao interativa do fluxo definido em Notebook.ipynb.

Execute somente:

    uv run python main.py
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import unicodedata


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
APP_CHILD_FLAG = "FTL_STREAMLIT_CHILD"


# The model-facing tool contract is English. These mappings are the single
# boundary where tool arguments become the Portuguese identifiers used by the
# local filters and by the source data.
_TOOL_ARGUMENT_KEYS = {
    "source": "fonte",
    "group_by": "agrupar_por",
    "limit": "limite",
    "mode": "modo",
    "years": "anos",
    "municipalities": "municipios",
    "shifts": "turnos",
    "weekdays": "dias",
    "road_types": "tipos_via",
    "severities": "gravidades",
    "months": "meses",
    "news_sources": "fontes_noticias",
}

_TOOL_VALUES_TO_INTERNAL = {
    "fonte": {
        "all": "todas",
        "todas": "todas",
        "auto": "auto",
        "infosiga": "infosiga",
        "ssp": "ssp",
        "news": "noticias",
        "noticias": "noticias",
    },
    "agrupar_por": {
        "none": "nenhum",
        "nenhum": "nenhum",
        "year": "ano",
        "ano": "ano",
        "municipality": "municipio",
        "municipio": "municipio",
        "month": "mes",
        "mes": "mes",
        "shift": "turno",
        "turno": "turno",
        "weekday": "dia",
        "day": "dia",
        "dia": "dia",
        "road_type": "tipo_via",
        "tipo_via": "tipo_via",
        "severity": "gravidade",
        "gravidade": "gravidade",
        "source": "fonte",
        "fonte": "fonte",
    },
    "modo": {
        "automatic": "automatico",
        "automatico": "automatico",
        "heatmap": "calor",
        "heat": "calor",
        "calor": "calor",
        "points": "pontos",
        "pontos": "pontos",
        "municipalities": "municipios",
        "municipios": "municipios",
    },
    "gravidades": {
        "fatal": "fatal",
        "serious": "grave",
        "grave": "grave",
        "minor": "leve",
        "leve": "leve",
        "uninjured": "ileso",
        "ileso": "ileso",
    },
}

_TOOL_CONFIG_KEYS_TO_ENGLISH = {
    internal: external for external, internal in _TOOL_ARGUMENT_KEYS.items()
}

_TOOL_VALUES_TO_ENGLISH = {
    "fonte": {
        "todas": "all",
        "auto": "auto",
        "infosiga": "infosiga",
        "ssp": "ssp",
        "noticias": "news",
    },
    "agrupar_por": {
        "nenhum": "none",
        "ano": "year",
        "municipio": "municipality",
        "mes": "month",
        "turno": "shift",
        "dia": "weekday",
        "tipo_via": "road_type",
        "gravidade": "severity",
        "fonte": "source",
    },
    "modo": {
        "automatico": "automatic",
        "calor": "heatmap",
        "pontos": "points",
        "municipios": "municipalities",
    },
    "gravidades": {
        "fatal": "fatal",
        "grave": "serious",
        "leve": "minor",
        "ileso": "uninjured",
    },
}

_SOURCE_VALUE_LABELS_EN = {
    "MADRUGADA": "Early morning",
    "MANHA": "Morning",
    "NOITE": "Night",
    "TARDE": "Afternoon",
    "NAO DISPONIVEL": "Not available",
    "Domingo": "Sunday",
    "Segunda-feira": "Monday",
    "Terça-feira": "Tuesday",
    "Quarta-feira": "Wednesday",
    "Quinta-feira": "Thursday",
    "Sexta-feira": "Friday",
    "Sábado": "Saturday",
    "ESTRADAS E RODOVIAS": "Roads and highways",
    "VIAS URBANAS": "Urban roads",
    "fatal": "Fatal",
    "grave": "Serious",
    "leve": "Minor",
    "ileso": "Uninjured",
}

_EXPLICIT_MAP_REQUEST_TERMS = (
    "mapa",
    "mapeie",
    "no mapa",
    "visualiz",
    "mapa de calor",
    "pontos no mapa",
    "filtre o mapa",
    "filter the map",
    "on the map",
    "map",
    "mapping",
    "heatmap",
    "plot",
    "points on the map",
)


def source_value_label_english(value: object) -> str:
    """Translate display labels without changing the underlying source value."""
    text = str(value)
    return _SOURCE_VALUE_LABELS_EN.get(text, text)


def question_requests_map(question: str) -> bool:
    """Expose the map tool only for an explicit visualization request."""
    text = question.casefold()
    return any(term in text for term in _EXPLICIT_MAP_REQUEST_TERMS)


def tool_arguments_to_internal(arguments: dict[str, object]) -> dict[str, object]:
    """Translate the English tool contract without touching source literals."""
    internal_arguments: dict[str, object] = {}
    internal_keys = set(_TOOL_ARGUMENT_KEYS.values())
    for key, value in arguments.items():
        internal_key = _TOOL_ARGUMENT_KEYS.get(key, key if key in internal_keys else "")
        if not internal_key:
            continue
        value_mapping = _TOOL_VALUES_TO_INTERNAL.get(internal_key, {})

        def translate(item: object) -> object:
            if not isinstance(item, str):
                return item
            return value_mapping.get(item.casefold(), item)

        if isinstance(value, list):
            internal_arguments[internal_key] = [translate(item) for item in value]
        else:
            internal_arguments[internal_key] = translate(value)
    return internal_arguments


def tool_summary_to_english(summary: dict[str, object]) -> dict[str, object]:
    """Expose app-generated metadata in English while preserving data values."""
    translated: dict[str, object] = {}
    for key, value in summary.items():
        if key == "configuracao_aplicada" and isinstance(value, dict):
            config: dict[str, object] = {}
            for config_key, config_value in value.items():
                english_key = _TOOL_CONFIG_KEYS_TO_ENGLISH.get(config_key, config_key)
                value_mapping = _TOOL_VALUES_TO_ENGLISH.get(config_key, {})
                if isinstance(config_value, list):
                    config[english_key] = [
                        value_mapping.get(str(item).casefold(), item)
                        for item in config_value
                    ]
                elif isinstance(config_value, str):
                    config[english_key] = value_mapping.get(
                        config_value.casefold(), config_value
                    )
                else:
                    config[english_key] = config_value
            translated["applied_configuration"] = config
        elif key == "infosiga_eventos":
            translated["infosiga_events"] = value
        elif key == "ssp_ocorrencias":
            translated["ssp_occurrences"] = value
        elif key == "noticias":
            translated["news_items"] = value
        else:
            translated[key] = value
    return translated


def _launch_streamlit() -> int:
    env = os.environ.copy()
    env[APP_CHILD_FLAG] = "1"
    command = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(Path(__file__).resolve()),
        "--server.headless=false",
        "--browser.gatherUsageStats=false",
    ]
    try:
        return subprocess.call(command, cwd=BASE_DIR, env=env)
    except KeyboardInterrupt:
        return 0


def _executando_no_streamlit() -> bool:
    """Distingue `python main.py` de `streamlit run main.py`.

    Localmente, o primeiro comando abre o Streamlit para o usuário. No
    Streamlit Community Cloud, o segundo já é executado pela plataforma e não
    deve iniciar um servidor filho.
    """
    if os.getenv(APP_CHILD_FLAG) == "1":
        return True
    try:
        from streamlit.runtime import exists

        return bool(exists())
    except ImportError:
        return False


def _run_app() -> None:
    import json
    from collections.abc import Iterator
    from typing import Any

    import folium
    from folium.plugins import Draw
    import geopandas as gpd
    from google import genai
    import pandas as pd
    from dotenv import load_dotenv
    from shapely.geometry import Polygon, shape
    import streamlit as st
    from streamlit_folium import st_folium

    from rag_mapa.evidence import (
        FONTES_DADOS,
        metadados_analise,
        pacote_zip,
        relatorio_markdown,
    )
    from rag_mapa.filters import filtrar_infosiga, filtrar_noticias, filtrar_ssp
    from rag_mapa.languages import (
        instrucao_idioma_pergunta,
        traduzir,
    )
    from rag_mapa.map_visuals import (
        adicionar_visualizacao,
        atualizar_configuracao,
        configuracao_padrao,
        filtrar_visualizacao,
        fonte_tem_posicao_exata,
        modos_permitidos,
        opcoes_visualizacao,
        resumo_visualizacao,
        visualizacao_tem_resultado,
    )

    load_dotenv(BASE_DIR / ".env")
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    classifier_model = os.getenv("GEMINI_CLASSIFIER_MODEL", "gemini-3.1-flash-lite")
    def t(chave: str, **valores: object) -> str:
        return traduzir(chave, "en", **valores)

    st.set_page_config(
        page_title=t("page.title"),
        page_icon=":material/monitoring:",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        """
        <style>
        :root {
            --monitor-bg:#f4f6f8;
            --monitor-surface:#ffffff;
            --monitor-surface-muted:#f8fafb;
            --monitor-text:#17202b;
            --monitor-muted:#687585;
            --monitor-border:#dce2e8;
            --monitor-border-strong:#c7d0da;
            --monitor-red:#dc3e42;
            --monitor-red-soft:#fff1f1;
            --monitor-orange:#d98218;
            --monitor-orange-dark:#b9680d;
            --monitor-orange-soft:#fff6e8;
            --monitor-green:#22a957;
            --monitor-green-soft:#ecf9f1;
        }
        @keyframes monitor-enter {
            from { opacity:0; transform:translateY(16px); }
            to { opacity:1; transform:translateY(0); }
        }
        @keyframes status-blink {
            0%,100% { opacity:1; transform:scale(1); }
            50% { opacity:.45; transform:scale(.82); }
        }
        html,body,.stApp,button,input,textarea,select {
            font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif !important;
        }
        .material-symbols-rounded, span[data-testid="stIconMaterial"] {
            font-family:"Material Symbols Rounded" !important;
        }
        .stApp {
            color:var(--monitor-text);
            background:
                linear-gradient(180deg,#eef2f5 0,#f4f6f8 190px,#f4f6f8 100%);
        }
        .block-container { max-width:1280px; padding:4.5rem 1.5rem 2rem; }
        header[data-testid="stHeader"] { background:rgba(244,246,248,.92); border-bottom:1px solid rgba(220,226,232,.8); }
        [data-testid="stSidebar"] { background:var(--monitor-surface); border-right:1px solid var(--monitor-border); }
        [data-testid="stSidebarCollapsedControl"] button,
        [data-testid="stSidebarCollapseButton"] button,
        button[kind="header"] {
            color:var(--monitor-text) !important; background:var(--monitor-surface) !important;
            border:1px solid var(--monitor-border-strong) !important;
        }
        [data-testid="stSidebarCollapsedControl"] svg,
        [data-testid="stSidebarCollapseButton"] svg,
        button[kind="header"] svg { fill:currentColor !important; stroke:currentColor !important; }
        h1,h2,h3,h4 { color:var(--monitor-text) !important; letter-spacing:-.025em; }
        h1 { font-size:2.25rem !important; font-weight:700 !important; }
        p,label,.stMarkdown,span { color:var(--monitor-text); }
        small,[data-testid="stCaptionContainer"] { color:var(--monitor-muted) !important; }
        code { font-family:"JetBrains Mono","SFMono-Regular",Consolas,monospace !important; }
        .topbar { display:flex; align-items:center; gap:.85rem; min-height:3.2rem; margin-bottom:.45rem; }
        .topbar h1 { margin:0; font-size:2.25rem; font-weight:700; letter-spacing:-.035em; }
        .topbar .product-description { color:var(--monitor-muted); font-size:.9rem; }
        .topbar .system-status {
            display:inline-flex; align-items:center; gap:.45rem; margin-left:auto;
            color:#167c3d; background:var(--monitor-green-soft); border:1px solid #bce8cb;
            border-radius:999px; padding:.32rem .62rem; font-size:.75rem; font-weight:600;
            letter-spacing:.025em; white-space:nowrap;
        }
        .topbar .system-status::before {
            content:""; width:.48rem; height:.48rem; border-radius:50%; background:var(--monitor-green);
            animation:status-blink 1.8s ease-in-out infinite;
        }
        .topbar .system-status--offline { color:#9d282c; background:var(--monitor-red-soft); border-color:#f1b8ba; }
        .topbar .system-status--offline::before { background:var(--monitor-red); animation:none; }
        .section-kicker { color:var(--monitor-muted); text-transform:uppercase; letter-spacing:.075em;
                          font-size:.75rem; font-weight:600; margin-bottom:.1rem; }
        .selection-ok,.selection-wait {
            background:var(--monitor-green-soft); border:1px solid #bce8cb; border-left:4px solid var(--monitor-green);
            padding:.65rem .8rem; border-radius:8px; color:#165f34; margin:.35rem 0 .7rem;
        }
        .selection-wait { background:var(--monitor-orange-soft); border-color:#f2d49c;
                          border-left-color:var(--monitor-orange); color:#75460b; }
        .context-pill { display:inline-block; padding:.28rem .58rem; border-radius:999px;
                        border:1px solid var(--monitor-border-strong); background:var(--monitor-surface-muted);
                        color:#394655; font-size:.8rem; font-weight:500; margin:0 .22rem .3rem 0; }
        .token-counter { margin:.55rem 0 .2rem; padding:.48rem .62rem; border-radius:8px;
                         color:#394655; background:#f1f4f7; border:1px solid var(--monitor-border);
                         font-size:.78rem; line-height:1.45; }
        .token-counter strong { color:var(--monitor-text); }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background:var(--monitor-surface); border:1px solid var(--monitor-border); border-radius:8px;
            box-shadow:0 2px 12px rgba(23,32,43,.06); animation:monitor-enter 480ms ease-out both;
        }
        div[data-testid="stMetric"] { background:var(--monitor-surface-muted); border:1px solid var(--monitor-border);
                                      border-radius:8px; padding:.48rem .65rem; }
        [data-testid="stMetricValue"] { color:var(--monitor-text) !important; font-family:"JetBrains Mono","SFMono-Regular",Consolas,monospace !important; }
        [data-testid="stMetricLabel"] { color:var(--monitor-muted) !important; font-size:.75rem !important; }
        div.stButton > button { border-radius:8px; min-height:2.65rem; font-weight:600;
                                color:#445161; background:var(--monitor-surface);
                                border:1.5px solid var(--monitor-border-strong); transition:transform .2s ease,box-shadow .2s ease,background .2s ease; }
        div.stButton > button:hover { color:var(--monitor-text); background:#f7f9fa;
                                      border-color:#aeb9c5; transform:translateY(-1px) scale(1.01);
                                      box-shadow:0 5px 14px rgba(23,32,43,.1); }
        div.stButton > button:active { transform:translateY(1px); }
        div.stButton > button[kind="primary"] { color:#fff; background:var(--monitor-orange);
                                                border-color:var(--monitor-orange); }
        div.stButton > button[kind="primary"]:hover { color:#fff; background:var(--monitor-orange-dark);
                                                       border-color:var(--monitor-orange-dark); }
        .st-key-reiniciar_app button { color:var(--monitor-red) !important; border-color:#e6a5a7 !important; }
        .st-key-reiniciar_app button:hover { color:#fff !important; background:var(--monitor-red) !important;
                                             border-color:var(--monitor-red) !important; }
        div[data-testid="stChatMessage"] { background:var(--monitor-surface-muted); border:1px solid var(--monitor-border);
                                           border-radius:8px; padding:.35rem .65rem; }
        div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {
            border-left:3px solid var(--monitor-green);
        }
        div[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
            border-left:3px solid var(--monitor-orange); background:var(--monitor-orange-soft);
        }
        [data-testid="stChatInput"], [data-testid="stTextArea"] textarea, [data-baseweb="input"] > div {
            color:var(--monitor-text) !important; background:var(--monitor-surface) !important;
            border-color:var(--monitor-border-strong) !important; border-radius:8px !important;
        }
        [data-testid="stTextArea"] textarea:focus { border-color:var(--monitor-orange) !important;
                                                     box-shadow:0 0 0 2px rgba(217,130,24,.2) !important; }
        [data-baseweb="select"] > div,
        [data-baseweb="select"] span,
        [data-baseweb="tag"] { color:var(--monitor-text) !important; }
        [data-baseweb="popover"], [role="listbox"], [role="option"] {
            color:var(--monitor-text) !important; background:var(--monitor-surface) !important;
        }
        button:disabled { color:#687585 !important; background:#e9edf1 !important; opacity:1 !important; }
        [data-testid="stExpander"] summary, [data-testid="stExpander"] summary svg {
            color:var(--monitor-text) !important; fill:currentColor !important;
        }
        [data-testid="stChatInput"] button { color:var(--monitor-text) !important; }
        textarea::placeholder, input::placeholder { color:#8995a3 !important; opacity:1; }
        a { color:#a95e08 !important; }
        [data-testid="stStatusWidget"] { border-color:var(--monitor-border) !important; background:var(--monitor-surface-muted); }
        [data-testid="stAlert"] { color:var(--monitor-text); background:var(--monitor-surface); border:1px solid var(--monitor-border); }
        [data-testid="stAlert"]:has([data-testid="stAlertContentError"]) { background:var(--monitor-red-soft); border-color:#f1b8ba; }
        input[type="checkbox"] { accent-color:var(--monitor-orange); }
        iframe { border:1px solid var(--monitor-border); border-radius:8px; box-shadow:0 2px 12px rgba(23,32,43,.08); }
        hr { border-color:var(--monitor-border) !important; }
        @media (max-width:768px) {
            .block-container { padding:4.25rem 1rem 1.5rem; }
            .topbar { align-items:flex-start; flex-wrap:wrap; }
            .topbar .product-description { width:100%; order:3; }
            .topbar .system-status { margin-left:0; }
        }
        @media (prefers-reduced-motion:reduce) {
            *,*::before,*::after { animation:none !important; transition:none !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    @st.cache_data(show_spinner=False)
    def carregar_municipios_sp() -> gpd.GeoDataFrame:
        caminho = DATA_DIR / "municipios_sp.parquet"
        municipios = gpd.read_parquet(caminho)
        return municipios.to_crs(epsg=4326)

    @st.cache_data(show_spinner=False)
    def carregar_topicos() -> list[str]:
        tabela = pd.read_csv(DATA_DIR / "taxonomia.csv")
        return tabela["topico"].dropna().astype(str).tolist()

    @st.cache_data(show_spinner=False)
    def carregar_limite_sp() -> Any:
        return carregar_municipios_sp().geometry.union_all().simplify(0.01)

    @st.cache_data(show_spinner=False)
    def filtrar_dados_cache(
        municipios_nomes: tuple[str, ...],
        topico: str,
        anos: tuple[int, ...],
    ) -> tuple[gpd.GeoDataFrame, pd.DataFrame, pd.DataFrame]:
        municipios = carregar_municipios_sp()
        municipios = municipios[municipios["NM_MUN"].isin(municipios_nomes)].copy()
        return filtrar_dados(municipios, topico, list(anos))

    def client_gemini(api_key: str) -> genai.Client:
        return genai.Client(api_key=api_key)

    def uso_vazio() -> dict[str, int]:
        return {"entrada": 0, "saida": 0, "raciocinio": 0, "ferramentas": 0, "total": 0}

    def extrair_uso(usage: Any) -> dict[str, int]:
        if usage is None:
            return uso_vazio()
        return {
            "entrada": int(getattr(usage, "total_input_tokens", 0) or 0),
            "saida": int(getattr(usage, "total_output_tokens", 0) or 0),
            "raciocinio": int(getattr(usage, "total_thought_tokens", 0) or 0),
            "ferramentas": int(getattr(usage, "total_tool_use_tokens", 0) or 0),
            "total": int(getattr(usage, "total_tokens", 0) or 0),
        }

    def somar_uso(*usos: dict[str, int]) -> dict[str, int]:
        total = uso_vazio()
        for uso in usos:
            for chave in total:
                total[chave] += int(uso.get(chave, 0) or 0)
        return total

    def classificar_topico(
        client: genai.Client,
        pergunta: str,
    ) -> tuple[str, dict[str, int]]:
        """Mesma classificacao por taxonomia usada no notebook."""
        topicos = carregar_topicos()
        entrada = f"""Classify the question below using the provided taxonomy.
The question may be written in any language, but reply only with the exact taxonomy
item. The taxonomy remains in Portuguese; do not translate the classification.

User question:
{pergunta}

Taxonomy in Portuguese:
{topicos}
"""
        interaction = client.interactions.create(
            model=classifier_model,
            input=entrada,
            store=False,
            generation_config={"max_output_tokens": 32, "thinking_level": "minimal"},
        )
        texto = (interaction.output_text or "").strip().strip("`\"'")
        if texto in topicos:
            return texto, extrair_uso(interaction.usage)
        texto_maiusculo = texto.upper()
        for topico in topicos:
            if topico in texto_maiusculo:
                return topico, extrair_uso(interaction.usage)
        raise ValueError(f"Unrecognized classification: {texto or 'empty response'}")

    def selecionar_municipios(regiao_geojson: dict[str, Any]) -> gpd.GeoDataFrame:
        """Mesma sequencia Polygon -> intersects usada no notebook."""
        geometria_json = regiao_geojson["geometry"]
        if geometria_json.get("type") == "Polygon":
            regiao = Polygon(geometria_json["coordinates"][0])
        else:
            regiao = shape(geometria_json)
        if not regiao.is_valid:
            regiao = regiao.buffer(0)
        municipios = carregar_municipios_sp()
        return municipios[municipios.intersects(regiao)].copy()

    def filtrar_dados(
        municipios: gpd.GeoDataFrame,
        topico: str,
        anos: list[int],
    ) -> tuple[gpd.GeoDataFrame, pd.DataFrame, pd.DataFrame]:
        infosiga = filtrar_infosiga(
            municipios,
            classificacao_do_crime=topico,
            anos=anos,
            referencia=DATA_DIR / "infosiga.parquet",
        )
        ssp = filtrar_ssp(
            municipios,
            classificacao_do_crime=topico,
            anos=anos,
            referencia=DATA_DIR / "ssp.csv",
        )
        noticias = filtrar_noticias(
            municipios,
            classificacao_do_crime=topico,
            anos=anos,
            referencia=DATA_DIR / "noticias.csv",
        )
        return infosiga, ssp, noticias

    def construir_contexto(
        infosiga: gpd.GeoDataFrame,
        ssp: pd.DataFrame,
        noticias: pd.DataFrame,
    ) -> str:
        """Gera agregados compactos; os registros completos permanecem locais."""

        def contagens(serie: pd.Series, limite: int = 30) -> dict[str, int]:
            if serie.empty:
                return {}
            valores = serie.dropna().astype(str).value_counts().head(limite)
            return {str(chave): int(valor) for chave, valor in valores.items()}

        datas_infosiga = pd.to_datetime(
            infosiga.get("data_sinistro", pd.Series(dtype=str)),
            errors="coerce",
            dayfirst=True,
        )
        quantidade_ssp = pd.to_numeric(
            ssp.get("quantidade", pd.Series(dtype=float)), errors="coerce"
        ).fillna(0)
        ssp_aux = ssp.assign(_quantidade=quantidade_ssp)
        noticias_recentes: list[dict[str, Any]] = []
        if not noticias.empty:
            colunas = [
                "data_publicacao",
                "titulo",
                "fonte",
                "municipios_sp_relacionados",
                "resumo",
                "link",
            ]
            recentes = noticias.sort_values("data_publicacao", ascending=False).head(12)
            for registro in recentes[colunas].fillna("").to_dict(orient="records"):
                registro["resumo"] = str(registro["resumo"])[:320]
                noticias_recentes.append(registro)

        contexto = {
            "infosiga": {
                "events": len(infosiga),
                "by_year": contagens(datas_infosiga.dt.year.dropna().astype(int)),
                "by_shift": contagens(infosiga.get("turno", pd.Series(dtype=str))),
                "by_weekday": contagens(
                    infosiga.get("dia_da_semana", pd.Series(dtype=str))
                ),
                "by_road_type": contagens(
                    infosiga.get("tipo_via", pd.Series(dtype=str))
                ),
                "by_crash_type": contagens(
                    infosiga.get("tp_sinistro_primario", pd.Series(dtype=str))
                ),
                "severity": {
                    nome: int(
                        pd.to_numeric(
                            infosiga.get(f"qtd_gravidade_{nome}", pd.Series(dtype=float)),
                            errors="coerce",
                        ).fillna(0).sum()
                    )
                    for nome in ("fatal", "grave", "leve", "ileso")
                },
            },
            "ssp": {
                "aggregated_rows": len(ssp),
                "occurrences": int(quantidade_ssp.sum()),
                "by_year": {
                    str(chave): int(valor)
                    for chave, valor in ssp_aux.groupby("ANO")["_quantidade"].sum().items()
                }
                if not ssp.empty
                else {},
                "by_month": {
                    str(chave): int(valor)
                    for chave, valor in ssp_aux.groupby("MES")["_quantidade"].sum().items()
                }
                if not ssp.empty
                else {},
                "by_municipality": {
                    str(chave): int(valor)
                    for chave, valor in ssp_aux.groupby("MUNICIPIO")["_quantidade"]
                    .sum()
                    .sort_values(ascending=False)
                    .head(30)
                    .items()
                }
                if not ssp.empty
                else {},
            },
            "news": {
                "total": len(noticias),
                "by_year": contagens(noticias.get("ano", pd.Series(dtype=int))),
                "by_municipality": contagens(
                    noticias.get("municipios_sp_relacionados", pd.Series(dtype=str))
                ),
                "by_source": contagens(noticias.get("fonte", pd.Series(dtype=str))),
                "most_recent": noticias_recentes,
            },
            "representative_records": {
                "infosiga": json.loads(
                    pd.DataFrame(infosiga.drop(columns="geometry", errors="ignore"))
                    .head(120)
                    .to_json(orient="records", date_format="iso", force_ascii=False)
                ),
                "ssp": json.loads(
                    ssp.head(120).to_json(orient="records", force_ascii=False)
                ),
                "news": json.loads(
                    noticias.sort_values("data_publicacao", ascending=False)
                    .head(20)
                    .to_json(orient="records", force_ascii=False)
                )
                if not noticias.empty
                else [],
            },
            "coverage_note": (
                "Totals and groupings use every filtered record. Listed records are "
                "only a sample; for follow-up questions, use query_filtered_data to "
                "query the complete DataFrames. Source field names and values remain "
                "in Portuguese."
            ),
        }
        return json.dumps(contexto, ensure_ascii=False, separators=(",", ":"))

    def criar_interacao_stream(
        client: genai.Client,
        entrada: Any,
        previous_interaction_id: str | None = None,
        ferramentas: list[dict[str, Any]] | None = None,
    ) -> tuple[Iterator[str], dict[str, Any]]:
        parametros: dict[str, Any] = {
            "model": model_name,
            "input": entrada,
            "stream": True,
            "store": bool(ferramentas or previous_interaction_id),
            "generation_config": {
                "max_output_tokens": 600,
                "thinking_level": "minimal",
            },
            "system_instruction": (
                f"{instrucao_idioma_pergunta()} "
                "Answer directly and use only the provided context. All tool names, "
                "argument keys, and operational enum values are in English. Values copied "
                "from source data, such as municipality names, shifts, weekdays, road "
                "types, news sources, field names, and taxonomy values, remain in "
                "Portuguese and must be passed exactly as declared by the tool schema. "
                "When query_filtered_data is available, use it to confirm counts, "
                "groupings, or record details before answering. Use configure_map_view "
                "only when the user explicitly requests a visual map change. Never claim "
                "to have changed the map without successfully calling that tool. After a "
                "tool result, explain the result to the user in English."
            ),
        }
        if previous_interaction_id:
            parametros["previous_interaction_id"] = previous_interaction_id
        if ferramentas:
            parametros["tools"] = ferramentas
            parametros["generation_config"]["tool_choice"] = "auto"

        # Tool calls may change only st.session_state.visualizacao_mapa.
        # The original DataFrames remain preserved in st.session_state.dados_filtrados.

        eventos = client.interactions.create(**parametros)
        estado: dict[str, Any] = {
            "interaction_id": None,
            "texto": "",
            "uso": uso_vazio(),
            "chamadas": [],
        }

        def gerar_tokens() -> Iterator[str]:
            def obter(objeto: Any, chave: str, padrao: Any = None) -> Any:
                if isinstance(objeto, dict):
                    return objeto.get(chave, padrao)
                return getattr(objeto, chave, padrao)

            chamadas: dict[int, dict[str, Any]] = {}
            for evento in eventos:
                tipo_evento = obter(evento, "event_type", "")
                if tipo_evento == "error":
                    erro = obter(evento, "error")
                    raise RuntimeError(obter(erro, "message", "Gemini API error."))
                if tipo_evento in {"interaction.created", "interaction.completed"}:
                    interacao = obter(evento, "interaction")
                    interaction_id = obter(evento, "interaction_id") or obter(interacao, "id")
                    if interaction_id:
                        estado["interaction_id"] = interaction_id
                    if tipo_evento == "interaction.completed":
                        estado["uso"] = extrair_uso(obter(interacao, "usage"))

                if tipo_evento == "step.start":
                    indice = int(obter(evento, "index", len(chamadas)))
                    passo = obter(evento, "step")
                    if obter(passo, "type") == "function_call":
                        chamadas[indice] = {
                            "id": obter(passo, "id", ""),
                            "name": obter(passo, "name", ""),
                            "arguments": obter(passo, "arguments", {}) or {},
                            "arguments_raw": "",
                        }

                if tipo_evento != "step.delta":
                    continue
                delta = obter(evento, "delta")
                tipo_delta = obter(delta, "type")
                if tipo_delta == "arguments_delta":
                    indice = int(obter(evento, "index", 0))
                    chamada = chamadas.setdefault(
                        indice,
                        {"id": "", "name": "", "arguments": {}, "arguments_raw": ""},
                    )
                    chamada["arguments_raw"] += obter(delta, "arguments", "") or ""
                    continue
                if tipo_delta != "text":
                    continue
                trecho = obter(delta, "text", "") or ""
                if trecho:
                    estado["texto"] = (estado["texto"] or "") + trecho
                    yield trecho

            for chamada in chamadas.values():
                if chamada["arguments_raw"]:
                    try:
                        chamada["arguments"] = json.loads(chamada["arguments_raw"])
                    except json.JSONDecodeError as exc:
                        raise ValueError("Gemini returned invalid function arguments.") from exc
                chamada.pop("arguments_raw", None)
                estado["chamadas"].append(chamada)

        return gerar_tokens(), estado

    def ferramentas_agente(permitir_mapa: bool) -> list[dict[str, Any]]:
        opcoes = opcoes_visualizacao(st.session_state.dados_filtrados)

        def lista_fonte(valores: list[Any], descricao: str) -> dict[str, Any]:
            items: dict[str, Any] = {"type": "string"}
            if valores:
                items["enum"] = valores
            return {
                "type": "array",
                "description": descricao,
                "items": items,
            }

        propriedades_filtros: dict[str, Any] = {
            "years": {
                "type": "array",
                "description": "Years to include.",
                "items": {
                    "type": "integer",
                    "enum": st.session_state.get("anos_selecionados", []),
                },
            },
            "municipalities": lista_fonte(
                st.session_state.get("municipios_nomes", []),
                "Municipality source values. Copy the declared Portuguese values exactly.",
            ),
            "shifts": lista_fonte(
                opcoes["turnos"],
                "Shift source values. Copy the declared Portuguese values exactly.",
            ),
            "weekdays": lista_fonte(
                opcoes["dias"],
                "Weekday source values. Copy the declared Portuguese values exactly.",
            ),
            "road_types": lista_fonte(
                opcoes["tipos_via"],
                "Road-type source values. Copy the declared Portuguese values exactly.",
            ),
            "severities": {
                "type": "array",
                "description": "English severity filters; they are mapped to source columns.",
                "items": {
                    "type": "string",
                    "enum": ["fatal", "serious", "minor", "uninjured"],
                },
            },
            "months": {
                "type": "array",
                "description": "Month numbers from 1 to 12.",
                "items": {"type": "integer", "minimum": 1, "maximum": 12},
            },
            "news_sources": lista_fonte(
                opcoes["fontes_noticias"],
                "News-source values. Copy the declared source names exactly.",
            ),
        }
        ferramentas: list[dict[str, Any]] = [
            {
                "type": "function",
                "name": "query_filtered_data",
                "description": (
                    "Queries the complete filtered DataFrames and returns exact counts, "
                    "groupings, and records. Use it before answering factual questions "
                    "about the data. This does not change the map."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "source": {
                            "type": "string",
                            "description": "Data source to query; defaults to all.",
                            "enum": ["all", "infosiga", "ssp", "news"],
                        },
                        "group_by": {
                            "type": "string",
                            "description": "Optional exact grouping.",
                            "enum": [
                                "none",
                                "year",
                                "municipality",
                                "month",
                                "shift",
                                "weekday",
                                "road_type",
                                "severity",
                                "source",
                            ],
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum records or groups to return.",
                            "minimum": 1,
                            "maximum": 50,
                        },
                        **propriedades_filtros,
                    },
                },
            }
        ]
        if permitir_mapa:
            ferramentas.append(
                {
                    "type": "function",
                    "name": "configure_map_view",
                    "description": (
                        "Changes only the map visualization and preserves the RAG data. "
                        "Call it only when the user explicitly asks to change the map."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "source": {
                                "type": "string",
                                "enum": ["auto", "infosiga", "ssp", "news"],
                            },
                            "mode": {
                                "type": "string",
                                "enum": [
                                    "automatic",
                                    "heatmap",
                                    "points",
                                    "municipalities",
                                ],
                                "description": (
                                    "Heatmaps and points require exact coordinates and can "
                                    "only use Infosiga. SSP and news use municipalities."
                                ),
                            },
                            **propriedades_filtros,
                        },
                    },
                }
            )
        return ferramentas

    def normalizar_argumentos_dados(argumentos: dict[str, Any]) -> dict[str, Any]:
        argumentos = dict(argumentos)
        opcoes = opcoes_visualizacao(st.session_state.dados_filtrados)
        validos_por_chave = {
            "municipios": st.session_state.get("municipios_nomes", []),
            "turnos": opcoes["turnos"],
            "dias": opcoes["dias"],
            "tipos_via": opcoes["tipos_via"],
            "fontes_noticias": opcoes["fontes_noticias"],
        }

        def chave_texto(valor: Any) -> str:
            texto = unicodedata.normalize("NFKD", str(valor).casefold())
            return "".join(
                caractere
                for caractere in texto
                if not unicodedata.combining(caractere)
            )

        for chave, validos in validos_por_chave.items():
            if chave not in argumentos:
                continue
            mapa_validos = {chave_texto(valor): valor for valor in validos}
            valores = argumentos[chave]
            if not isinstance(valores, list):
                valores = [valores]
            argumentos[chave] = [
                mapa_validos[chave_texto(valor)]
                for valor in valores
                if chave_texto(valor) in mapa_validos
            ]
        return argumentos

    def municipios_da_sessao() -> gpd.GeoDataFrame:
        municipios = carregar_municipios_sp()
        return municipios[
            municipios["NM_MUN"].isin(st.session_state.get("municipios_nomes", []))
        ].copy()

    def consultar_dados_filtrados(argumentos: dict[str, Any]) -> dict[str, Any]:
        argumentos = normalizar_argumentos_dados(argumentos)
        config = atualizar_configuracao(
            configuracao_padrao(st.session_state.get("anos_selecionados", [])),
            argumentos,
            anos_validos=st.session_state.get("anos_selecionados", []),
            municipios_validos=st.session_state.get("municipios_nomes", []),
        )
        municipios = municipios_da_sessao()
        filtrados = filtrar_visualizacao(
            st.session_state.dados_filtrados,
            config,
            municipios,
        )
        fonte = str(argumentos.get("fonte", "todas")).lower()
        if fonte not in {"todas", "infosiga", "ssp", "noticias"}:
            fonte = "todas"
        agrupar_por = str(argumentos.get("agrupar_por", "nenhum")).lower()
        try:
            limite_solicitado = int(argumentos.get("limite", 20) or 20)
        except (TypeError, ValueError):
            limite_solicitado = 20
        limite = max(1, min(limite_solicitado, 50))
        resultado: dict[str, Any] = tool_summary_to_english(
            resumo_visualizacao(
                st.session_state.dados_filtrados,
                config,
                municipios,
            )
        )
        resultado["queried_source"] = _TOOL_VALUES_TO_ENGLISH["fonte"].get(
            fonte, fonte
        )
        resultado["group_by"] = _TOOL_VALUES_TO_ENGLISH["agrupar_por"].get(
            agrupar_por, agrupar_por
        )

        def valores_contados(serie: pd.Series) -> dict[str, int]:
            contados = serie.dropna().astype(str).value_counts().head(limite)
            return {str(chave): int(valor) for chave, valor in contados.items()}

        if fonte in {"todas", "infosiga"}:
            infosiga = filtrados["infosiga"].copy()
            agrupamento_infosiga: dict[str, int] = {}
            if agrupar_por == "ano":
                datas = pd.to_datetime(infosiga["data_sinistro"], errors="coerce", dayfirst=True)
                agrupamento_infosiga = valores_contados(datas.dt.year.dropna().astype(int))
            elif agrupar_por == "turno":
                agrupamento_infosiga = valores_contados(infosiga["turno"])
            elif agrupar_por == "dia":
                agrupamento_infosiga = valores_contados(infosiga["dia_da_semana"])
            elif agrupar_por == "tipo_via":
                agrupamento_infosiga = valores_contados(infosiga["tipo_via"])
            elif agrupar_por == "gravidade":
                agrupamento_infosiga = {
                    gravidade: int(
                        pd.to_numeric(
                            infosiga.get(
                                f"qtd_gravidade_{gravidade}", pd.Series(dtype=float)
                            ),
                            errors="coerce",
                        ).fillna(0).sum()
                    )
                    for gravidade in ("fatal", "grave", "leve", "ileso")
                }
            elif agrupar_por == "municipio" and not infosiga.empty:
                associados = gpd.sjoin(
                    infosiga.to_crs(municipios.crs),
                    municipios[["NM_MUN", "geometry"]],
                    how="inner",
                    predicate="within",
                )
                agrupamento_infosiga = valores_contados(associados["NM_MUN"])
            amostra_infosiga = pd.DataFrame(
                infosiga.drop(columns="geometry", errors="ignore")
            ).head(limite)
            resultado["infosiga"] = {
                "exact_total": len(infosiga),
                "grouping": agrupamento_infosiga,
                "records": json.loads(
                    amostra_infosiga.to_json(
                        orient="records", date_format="iso", force_ascii=False
                    )
                ),
            }

        if fonte in {"todas", "ssp"}:
            ssp = filtrados["ssp"].copy()
            quantidades = pd.to_numeric(
                ssp.get("quantidade", pd.Series(dtype=float)), errors="coerce"
            ).fillna(0)
            coluna_grupo = {
                "ano": "ANO",
                "municipio": "MUNICIPIO",
                "mes": "MES",
            }.get(agrupar_por)
            agrupamento_ssp: dict[str, int] = {}
            if coluna_grupo and not ssp.empty:
                agrupado = quantidades.groupby(ssp[coluna_grupo]).sum().sort_values(ascending=False)
                agrupamento_ssp = {
                    str(chave): int(valor) for chave, valor in agrupado.head(limite).items()
                }
            resultado["ssp"] = {
                "aggregated_rows": len(ssp),
                "exact_occurrences": int(quantidades.sum()),
                "grouping": agrupamento_ssp,
                "records": json.loads(
                    ssp.head(limite).to_json(orient="records", force_ascii=False)
                ),
            }

        if fonte in {"todas", "noticias"}:
            noticias = filtrados["noticias"].copy()
            coluna_grupo = {
                "ano": "ano",
                "municipio": "municipios_sp_relacionados",
                "fonte": "fonte",
            }.get(agrupar_por)
            agrupamento_noticias = (
                valores_contados(noticias[coluna_grupo])
                if coluna_grupo and not noticias.empty
                else {}
            )
            registros_noticias = json.loads(
                noticias.head(limite).to_json(orient="records", force_ascii=False)
            )
            resultado["news"] = {
                "exact_total": len(noticias),
                "grouping": agrupamento_noticias,
                "records": registros_noticias,
            }
        return resultado

    def executar_funcao_agente(nome: str, argumentos: dict[str, Any]) -> dict[str, Any]:
        argumentos_internos = tool_arguments_to_internal(argumentos)
        if nome in {"query_filtered_data", "consultar_dados_filtrados"}:
            return consultar_dados_filtrados(argumentos_internos)
        if nome not in {"configure_map_view", "configurar_visualizacao_mapa"}:
            return {"error": f"Unknown function: {nome}"}
        argumentos_internos = normalizar_argumentos_dados(argumentos_internos)
        atual = st.session_state.get("visualizacao_mapa") or configuracao_padrao(
            st.session_state.get("anos_selecionados", [])
        )
        nova = atualizar_configuracao(
            atual,
            argumentos_internos,
            anos_validos=st.session_state.get("anos_selecionados", []),
            municipios_validos=st.session_state.get("municipios_nomes", []),
        )
        st.session_state.visualizacao_mapa = nova
        st.session_state.mapa_nonce += 1
        municipios = municipios_da_sessao()
        return tool_summary_to_english(
            resumo_visualizacao(
                st.session_state.dados_filtrados,
                nova,
                municipios,
            )
        )

    def responder_agente_stream(
        client: genai.Client,
        entrada: str,
        *,
        usar_ferramentas: bool,
        permitir_mapa: bool = False,
    ) -> tuple[Iterator[str], dict[str, Any]]:
        estado_final: dict[str, Any] = {
            "interaction_id": None,
            "texto": "",
            "uso": uso_vazio(),
            "mapa_alterado": False,
        }

        def gerar() -> Iterator[str]:
            entrada_atual: Any = entrada
            previous_id: str | None = None
            ferramentas = ferramentas_agente(permitir_mapa) if usar_ferramentas else None
            for _ in range(3):
                tokens, estado = criar_interacao_stream(
                    client,
                    entrada_atual,
                    previous_interaction_id=previous_id,
                    ferramentas=ferramentas,
                )
                for token in tokens:
                    estado_final["texto"] += token
                    yield token
                estado_final["uso"] = somar_uso(estado_final["uso"], estado["uso"])
                estado_final["interaction_id"] = estado["interaction_id"]
                if not estado["chamadas"]:
                    if not estado_final["texto"]:
                        raise ValueError("Gemini returned an empty response.")
                    return
                if not estado["interaction_id"]:
                    raise ValueError(
                        "Gemini requested a function without providing the ID required to continue."
                    )

                resultados = []
                for chamada in estado["chamadas"]:
                    resultado = executar_funcao_agente(chamada["name"], chamada["arguments"])
                    tem_erro = "error" in resultado
                    if chamada["name"] in {
                        "configure_map_view",
                        "configurar_visualizacao_mapa",
                    } and not tem_erro:
                        estado_final["mapa_alterado"] = True
                    resultado_funcao: dict[str, Any] = {
                        "type": "function_result",
                        "name": chamada["name"],
                        "call_id": chamada["id"],
                        "result": [
                            {
                                "type": "text",
                                "text": json.dumps(resultado, ensure_ascii=False),
                            }
                        ],
                    }
                    if tem_erro:
                        resultado_funcao["is_error"] = True
                    resultados.append(resultado_funcao)
                entrada_atual = resultados
                previous_id = estado["interaction_id"]
            raise RuntimeError("The agent exceeded the function-call limit.")

        return gerar(), estado_final

    def responder_inicial_stream(
        client: genai.Client,
        pergunta: str,
        contexto: str,
    ) -> tuple[Iterator[str], dict[str, Any]]:
        entrada = f"""Answer concisely according to the provided context.

<user_question>
{pergunta}
</user_question>

Aggregated context from the filtered sources (data remain in Portuguese):
{contexto}
"""
        return responder_agente_stream(
            client,
            entrada,
            usar_ferramentas=False,
        )

    def responder_continuacao_stream(
        client: genai.Client,
        pergunta: str,
        contexto: str,
        mensagens: list[dict[str, str]],
    ) -> tuple[Iterator[str], dict[str, Any]]:
        historico = []
        for mensagem in mensagens[-10:]:
            papel = "USER" if mensagem["role"] == "user" else "ASSISTANT"
            historico.append(f"{papel}: {mensagem['content'][:900]}")
        intencoes_anteriores = " | ".join(
            mensagem["content"][:240]
            for mensagem in mensagens
            if mensagem["role"] == "user"
        )[-3000:]
        entrada = f"""Continue the conversation using the context and recent history.

Aggregated context from the filtered sources (data remain in Portuguese):
{contexto}

Recent history:
{chr(10).join(historico)}

Compact memory of previous questions:
{intencoes_anteriores}

<user_question>
{pergunta}
</user_question>
"""
        return responder_agente_stream(
            client,
            entrada,
            usar_ferramentas=True,
            permitir_mapa=question_requests_map(pergunta),
        )

    def reiniciar() -> None:
        chave_digitada = st.session_state.get("gemini_api_key_input", "")
        st.session_state.clear()
        if chave_digitada:
            st.session_state.gemini_api_key_input = chave_digitada
        st.rerun()

    defaults = {
        "etapa": "configuracao",
        "regiao_geojson": None,
        "mensagens": [],
        "mapa_nonce": 0,
        "visualizacao_mapa": {},
        "uso_tokens": uso_vazio(),
    }
    for chave, valor in defaults.items():
        if chave not in st.session_state:
            st.session_state[chave] = valor

    chave_ambiente = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    with st.sidebar:
        st.subheader(t("gemini.settings"))
        if chave_ambiente:
            st.success(t("gemini.key_loaded"))
            chave_api = chave_ambiente
        else:
            chave_api = st.text_input(
                t("gemini.api_key"),
                type="password",
                key="gemini_api_key_input",
                help=t("gemini.api_key_help"),
            )
        st.caption(f"{t('gemini.classifier')}: `{classifier_model}`")
        st.caption(f"Chat: `{model_name}`")

        with st.expander(t("about.title"), expanded=False):
            st.markdown(t("about.body"))

        with st.expander(t("sources.title"), expanded=False):
            chaves_fontes = {
                "Infosiga": ("source.infosiga", "scale.point"),
                "SSP-SP": ("source.ssp", "scale.municipality_month"),
                "News": ("source.news", "scale.document"),
                "IBGE": ("source.ibge", "scale.municipality"),
            }
            for fonte in FONTES_DADOS:
                chave_conteudo, chave_escala = chaves_fontes[fonte["nome"]]
                st.markdown(
                    f"**{fonte['nome']}** — {t(chave_conteudo)}  \n"
                    f"{t('sources.scale')}: {t(chave_escala)} · "
                    f"{t('sources.period')}: {fonte['periodo']}"
                )
            st.markdown(f"**{t('sources.limitations')}**")
            chaves_limitacoes = (
                "limitation.coverage",
                "limitation.spatial",
                "limitation.ssp",
                "limitation.news",
                "limitation.llm",
            )
            for chave_limitacao in chaves_limitacoes:
                st.markdown(f"- {t(chave_limitacao)}")

    titulo, acao = st.columns([7, 1])
    status_classe = "system-status" if chave_api else "system-status system-status--offline"
    status_texto = t("header.online") if chave_api else t("header.offline")
    with titulo:
        st.markdown(
            '<div class="topbar"><h1>Atlas SP</h1>'
            f'<span class="product-description">{t("header.description")}</span>'
            f'<span class="{status_classe}">{status_texto}</span></div>',
            unsafe_allow_html=True,
        )
    with acao:
        if st.button(
            t("restart"),
            key="reiniciar_app",
            use_container_width=True,
            help=t("restart.help"),
        ):
            reiniciar()

    municipios_sp = carregar_municipios_sp()
    municipios_preview = gpd.GeoDataFrame()
    if st.session_state.regiao_geojson:
        municipios_preview = selecionar_municipios(st.session_state.regiao_geojson)

    esquerda, direita = st.columns([1.06, 0.94], gap="large", vertical_alignment="top")

    with esquerda:
        st.markdown(
            f'<div class="section-kicker">{t("area.section")}</div>',
            unsafe_allow_html=True,
        )
        st.markdown(f"#### {t('area.select')}")
        if st.session_state.etapa == "configuracao":
            st.caption(t("area.draw"))
        else:
            st.caption(t("area.locked"))

        if st.session_state.etapa == "chat":
            st.markdown(
                f'<div class="section-kicker">{t("visualization.section")}</div>',
                unsafe_allow_html=True,
            )
            config_rapida = st.session_state.visualizacao_mapa or configuracao_padrao(
                st.session_state.anos_selecionados
            )
            fonte_rapida = config_rapida.get("fonte", "auto")
            permite_posicao_exata = fonte_tem_posicao_exata(fonte_rapida)
            config_auto = configuracao_padrao(st.session_state.anos_selecionados)
            config_infosiga = {
                **config_rapida,
                "fonte": "infosiga",
            }
            config_municipios = {
                **config_rapida,
                "modo": "municipios",
            }
            tem_auto = visualizacao_tem_resultado(
                st.session_state.dados_filtrados,
                config_auto,
                municipios_preview,
            )
            tem_infosiga = visualizacao_tem_resultado(
                st.session_state.dados_filtrados,
                config_infosiga,
                municipios_preview,
            )
            tem_municipios = visualizacao_tem_resultado(
                st.session_state.dados_filtrados,
                config_municipios,
                municipios_preview,
            )
            revisao_rapida = st.session_state.mapa_nonce
            auto_col, calor_col, pontos_col, municipios_col = st.columns(4)
            if auto_col.button(
                t("visualization.auto"),
                key=f"plot_auto_{revisao_rapida}",
                use_container_width=True,
                disabled=not tem_auto,
                help=(
                    t("visualization.no_sources")
                    if not tem_auto
                    else t("visualization.auto_help")
                ),
            ):
                st.session_state.visualizacao_mapa = configuracao_padrao(
                    st.session_state.anos_selecionados
                )
                st.session_state.mapa_nonce += 1
                st.rerun()
            if calor_col.button(
                t("visualization.heat"),
                key=f"plot_calor_{revisao_rapida}",
                use_container_width=True,
                disabled=not permite_posicao_exata or not tem_infosiga,
                help=(
                    t("visualization.coordinates_only")
                    if not permite_posicao_exata
                    else (
                        t("visualization.no_infosiga")
                        if not tem_infosiga
                        else t("visualization.heat_help")
                    )
                ),
            ):
                st.session_state.visualizacao_mapa = {
                    **config_rapida,
                    "fonte": "infosiga",
                    "modo": "calor",
                }
                st.session_state.mapa_nonce += 1
                st.rerun()
            if pontos_col.button(
                t("visualization.points"),
                key=f"plot_pontos_{revisao_rapida}",
                use_container_width=True,
                disabled=not permite_posicao_exata or not tem_infosiga,
                help=(
                    t("visualization.coordinates_only")
                    if not permite_posicao_exata
                    else (
                        t("visualization.no_infosiga")
                        if not tem_infosiga
                        else t("visualization.points_help")
                    )
                ),
            ):
                st.session_state.visualizacao_mapa = {
                    **config_rapida,
                    "fonte": "infosiga",
                    "modo": "pontos",
                }
                st.session_state.mapa_nonce += 1
                st.rerun()
            if municipios_col.button(
                t("visualization.municipalities"),
                key=f"plot_municipios_{revisao_rapida}",
                use_container_width=True,
                disabled=not tem_municipios,
                help=(
                    t("visualization.no_results")
                    if not tem_municipios
                    else t("visualization.municipalities_help")
                ),
            ):
                st.session_state.visualizacao_mapa = {
                    **config_rapida,
                    "modo": "municipios",
                }
                st.session_state.mapa_nonce += 1
                st.rerun()

        limite_sp = carregar_limite_sp()
        mapa = folium.Map(
            location=[-22.3, -48.7],
            zoom_start=6,
            tiles="OpenStreetMap",
            control_scale=True,
        )
        mapa.get_root().html.add_child(
            folium.Element(
                """
                <style>
                .leaflet-tile-pane {
                    filter: grayscale(.22) saturate(.82) contrast(.96);
                }
                .leaflet-control { filter: saturate(.82); }
                </style>
                """
            )
        )
        folium.GeoJson(
            limite_sp,
            name=t("map.state"),
            style_function=lambda _: {
                "color": "#22a957",
                "weight": 2,
                "fillColor": "#22a957",
                "fillOpacity": 0.05,
            },
        ).add_to(mapa)
        if st.session_state.regiao_geojson:
            folium.GeoJson(
                st.session_state.regiao_geojson,
                name=t("map.selected_region"),
                style_function=lambda _: {
                    "color": "#d98218",
                    "weight": 3,
                    "fillColor": "#d98218",
                    "fillOpacity": 0.16,
                },
            ).add_to(mapa)
            limites = shape(st.session_state.regiao_geojson["geometry"]).bounds
            mapa.fit_bounds([[limites[1], limites[0]], [limites[3], limites[2]]])
        if st.session_state.etapa == "chat" and not municipios_preview.empty:
            folium.GeoJson(
                municipios_preview[["NM_MUN", "geometry"]],
                name=t("map.area_municipalities"),
                tooltip=folium.GeoJsonTooltip(
                    fields=["NM_MUN"], aliases=[t("map.municipality")]
                ),
                style_function=lambda _: {
                    "color": "#22a957",
                    "weight": 1.2,
                    "fillOpacity": 0.02,
                },
            ).add_to(mapa)
            config_mapa = st.session_state.visualizacao_mapa or configuracao_padrao(
                st.session_state.anos_selecionados
            )
            st.session_state.resumo_mapa = adicionar_visualizacao(
                mapa,
                st.session_state.dados_filtrados,
                config_mapa,
                municipios_preview,
                rotulos={
                    "distribuicao_municipal": t("map.municipal_distribution"),
                    "municipio": t("map.municipality"),
                    "registros": t("map.records"),
                    "densidade_sinistros": t("map.crash_density"),
                    "sinistros": t("map.crashes"),
                },
            )
        if st.session_state.etapa == "configuracao":
            Draw(
                export=False,
                draw_options={
                    "polyline": False,
                    "polygon": {"allowIntersection": False, "showArea": True},
                    "rectangle": True,
                    "circle": False,
                    "marker": False,
                    "circlemarker": False,
                },
                edit_options={"edit": False, "remove": False},
            ).add_to(mapa)

        retorno_mapa = st_folium(
            mapa,
            key=f"mapa_regiao_{st.session_state.mapa_nonce}",
            height=720,
            use_container_width=True,
            returned_objects=["last_active_drawing"],
        )
        if st.session_state.etapa == "configuracao":
            novo_desenho = retorno_mapa.get("last_active_drawing") if retorno_mapa else None
            if novo_desenho and novo_desenho.get("geometry"):
                atual = json.dumps(st.session_state.regiao_geojson, sort_keys=True)
                novo = json.dumps(novo_desenho, sort_keys=True)
                if novo != atual:
                    st.session_state.regiao_geojson = novo_desenho
                    st.rerun()

    with direita:
        with st.container(border=True):
            st.markdown(
                f'<div class="section-kicker">{t("parameters.section")}</div>',
                unsafe_allow_html=True,
            )
            if st.session_state.etapa == "configuracao":
                if st.session_state.regiao_geojson and not municipios_preview.empty:
                    nomes = sorted(municipios_preview["NM_MUN"].astype(str))
                    nomes_curto = ", ".join(nomes[:5])
                    if len(nomes) > 5:
                        nomes_curto += f" {t('selection.more', count=len(nomes) - 5)}"
                    st.markdown(
                        f'<div class="selection-ok"><strong>{t("selection.count", count=len(nomes))}</strong> '
                        f'{nomes_curto}</div>',
                        unsafe_allow_html=True,
                    )
                elif st.session_state.regiao_geojson:
                    st.error(t("selection.no_intersection"))
                else:
                    st.markdown(
                        f'<div class="selection-wait">{t("selection.waiting")}</div>',
                        unsafe_allow_html=True,
                    )

                st.caption(t("years"))
                colunas_anos = st.columns(4)
                anos = []
                for coluna, ano in zip(colunas_anos, [2023, 2024, 2025, 2026]):
                    with coluna:
                        if st.checkbox(str(ano), value=ano == 2026, key=f"ano_{ano}"):
                            anos.append(ano)
            else:
                nomes = st.session_state.municipios_nomes
                nomes_curto = ", ".join(nomes[:4])
                if len(nomes) > 4:
                    nomes_curto += f" {t('selection.more', count=len(nomes) - 4)}"
                st.markdown(
                    f'<span class="context-pill">{t("pill.area")}: {nomes_curto}</span>'
                    f'<span class="context-pill">{t("pill.years")}: {", ".join(map(str, st.session_state.anos_selecionados))}</span>'
                    f'<span class="context-pill">{t("pill.topic")}: {st.session_state.topico}</span>',
                    unsafe_allow_html=True,
                )
                contagens = st.session_state.contagens
                metrica1, metrica2, metrica3 = st.columns(3)
                metrica1.metric("Infosiga", f"{contagens['infosiga']:,}")
                metrica2.metric("SSP", f"{contagens['ssp']:,}")
                metrica3.metric(t("metric.news"), f"{contagens['noticias']:,}")

                uso = st.session_state.uso_tokens
                texto_tokens = t(
                    "tokens.summary",
                    total=f'{uso["total"]:,}',
                    input=f'{uso["entrada"]:,}',
                    output=f'{uso["saida"]:,}',
                    thought=f'{uso["raciocinio"]:,}',
                )
                st.markdown(
                    f'<div class="token-counter">{texto_tokens}</div>',
                    unsafe_allow_html=True,
                )

                with st.expander(t("export.title"), expanded=False):
                    st.caption(t("export.caption"))
                    primeira_pergunta = next(
                        (
                            mensagem["content"]
                            for mensagem in st.session_state.mensagens
                            if mensagem.get("role") == "user"
                        ),
                        "",
                    )
                    manifesto = metadados_analise(
                        municipios=st.session_state.municipios_nomes,
                        anos=st.session_state.anos_selecionados,
                        topico=st.session_state.topico,
                        contagens=st.session_state.contagens,
                        uso_tokens=st.session_state.uso_tokens,
                        pergunta_inicial=primeira_pergunta,
                    )
                    relatorio = relatorio_markdown(
                        manifesto,
                        st.session_state.mensagens,
                    )
                    st.download_button(
                        t("export.report"),
                        data=relatorio.encode("utf-8"),
                        file_name="atlas_sp_report.md",
                        mime="text/markdown",
                        use_container_width=True,
                    )
                    if st.button(
                        t("export.prepare"),
                        key="preparar_exportacao",
                        use_container_width=True,
                    ):
                        with st.spinner(t("export.preparing")):
                            st.session_state.pacote_exportacao = pacote_zip(
                                st.session_state.dados_filtrados,
                                manifesto,
                                relatorio,
                            )
                    if st.session_state.get("pacote_exportacao"):
                        st.download_button(
                            t("export.data"),
                            data=st.session_state.pacote_exportacao,
                            file_name="atlas_sp_data.zip",
                            mime="application/zip",
                            type="primary",
                            use_container_width=True,
                        )

                with st.expander(t("filters.title"), expanded=False):
                    config_atual = st.session_state.visualizacao_mapa or configuracao_padrao(
                        st.session_state.anos_selecionados
                    )
                    revisao = st.session_state.mapa_nonce
                    rotulos_fontes = {
                        "auto": t("filters.source_auto"),
                        "infosiga": "Infosiga",
                        "ssp": "SSP",
                        "noticias": t("filters.news"),
                    }
                    rotulos_modos = {
                        "automatico": t("filters.mode_auto"),
                        "calor": t("filters.heatmap"),
                        "pontos": t("visualization.points"),
                        "municipios": t("filters.by_municipality"),
                    }
                    fonte_ui = st.selectbox(
                        t("filters.source"),
                        list(rotulos_fontes),
                        index=list(rotulos_fontes).index(config_atual.get("fonte", "auto")),
                        format_func=rotulos_fontes.get,
                        key=f"fonte_mapa_{revisao}",
                    )
                    modos_ui = list(modos_permitidos(fonte_ui))
                    modo_atual = config_atual.get("modo", "automatico")
                    if modo_atual not in modos_ui:
                        modo_atual = "municipios"
                    modo_ui = st.selectbox(
                        t("filters.mode"),
                        modos_ui,
                        index=modos_ui.index(modo_atual),
                        format_func=rotulos_modos.get,
                        key=f"modo_mapa_{revisao}_{fonte_ui}",
                    )
                    if not fonte_tem_posicao_exata(fonte_ui):
                        st.caption(t("filters.aggregated_help"))
                    anos_ui = st.multiselect(
                        t("filters.years"),
                        st.session_state.anos_selecionados,
                        default=config_atual.get("anos") or st.session_state.anos_selecionados,
                        key=f"anos_mapa_{revisao}",
                    )
                    municipios_ui = st.multiselect(
                        t("filters.municipalities"),
                        st.session_state.municipios_nomes,
                        default=config_atual.get("municipios", []),
                        key=f"municipios_mapa_{revisao}",
                    )
                    opcoes = opcoes_visualizacao(st.session_state.dados_filtrados)
                    turnos_ui = st.multiselect(
                        t("filters.shifts"),
                        opcoes["turnos"],
                        default=config_atual.get("turnos", []),
                        format_func=source_value_label_english,
                        key=f"turnos_mapa_{revisao}",
                    )
                    st.caption(t("filters.advanced"))
                    dias_ui = st.multiselect(
                        t("filters.weekdays"),
                        opcoes["dias"],
                        default=config_atual.get("dias", []),
                        format_func=source_value_label_english,
                        key=f"dias_mapa_{revisao}",
                    )
                    tipos_via_ui = st.multiselect(
                        t("filters.road_types"),
                        opcoes["tipos_via"],
                        default=config_atual.get("tipos_via", []),
                        format_func=source_value_label_english,
                        key=f"tipos_via_mapa_{revisao}",
                    )
                    gravidades_ui = st.multiselect(
                        t("filters.severity"),
                        ["fatal", "grave", "leve", "ileso"],
                        default=config_atual.get("gravidades", []),
                        format_func=source_value_label_english,
                        key=f"gravidades_mapa_{revisao}",
                    )
                    meses_ui = st.multiselect(
                        t("filters.months"),
                        list(range(1, 13)),
                        default=config_atual.get("meses", []),
                        key=f"meses_mapa_{revisao}",
                    )
                    fontes_noticias_ui = st.multiselect(
                        t("filters.news_sources"),
                        opcoes["fontes_noticias"],
                        default=config_atual.get("fontes_noticias", []),
                        key=f"fontes_noticias_mapa_{revisao}",
                    )
                    config_candidata = atualizar_configuracao(
                        config_atual,
                        {
                            "fonte": fonte_ui,
                            "modo": modo_ui,
                            "anos": anos_ui,
                            "municipios": municipios_ui,
                            "turnos": turnos_ui,
                            "dias": dias_ui,
                            "tipos_via": tipos_via_ui,
                            "gravidades": gravidades_ui,
                            "meses": meses_ui,
                            "fontes_noticias": fontes_noticias_ui,
                        },
                        anos_validos=st.session_state.anos_selecionados,
                        municipios_validos=st.session_state.municipios_nomes,
                    )
                    tem_resultado = visualizacao_tem_resultado(
                        st.session_state.dados_filtrados,
                        config_candidata,
                        municipios_preview,
                    )
                    if not tem_resultado:
                        st.warning(t("filters.no_match"))
                    aplicar_col, limpar_col = st.columns(2)
                    if aplicar_col.button(
                        t("filters.apply"),
                        type="primary",
                        key=f"aplicar_mapa_{revisao}",
                        use_container_width=True,
                        disabled=not tem_resultado,
                    ):
                        st.session_state.visualizacao_mapa = config_candidata
                        st.session_state.mapa_nonce += 1
                        st.rerun()
                    if limpar_col.button(
                        t("filters.restore"),
                        key=f"limpar_mapa_{revisao}",
                        use_container_width=True,
                    ):
                        st.session_state.visualizacao_mapa = configuracao_padrao(
                            st.session_state.anos_selecionados
                        )
                        st.session_state.mapa_nonce += 1
                        st.rerun()

        st.markdown(
            f'<div class="section-kicker">{t("chat.section")}</div>',
            unsafe_allow_html=True,
        )
        if st.session_state.etapa == "configuracao":
            with st.container(border=True):
                st.markdown(f"#### {t('chat.first_question')}")
                st.caption(t("chat.classifier_caption"))
                st.caption(t("chat.examples"))
                exemplo1, exemplo2, exemplo3 = st.columns(3)
                exemplos = (
                    (
                        exemplo1,
                        "crashes",
                        t("example.crashes.label"),
                        t("example.crashes.prompt"),
                    ),
                    (
                        exemplo2,
                        "robberies",
                        t("example.robberies.label"),
                        t("example.robberies.prompt"),
                    ),
                    (
                        exemplo3,
                        "drugs",
                        t("example.drugs.label"),
                        t("example.drugs.prompt"),
                    ),
                )
                for coluna, identificador, rotulo, pergunta_exemplo in exemplos:
                    if coluna.button(
                        rotulo,
                        key=f"exemplo_{identificador}",
                        use_container_width=True,
                    ):
                        st.session_state.pergunta_inicial = pergunta_exemplo
                pergunta_inicial = st.text_area(
                    t("chat.question"),
                    placeholder=t("chat.placeholder"),
                    height=160,
                    key="pergunta_inicial",
                    label_visibility="collapsed",
                )
                iniciar = st.button(
                    t("chat.start"),
                    type="primary",
                    use_container_width=True,
                    disabled=not bool(chave_api),
                )
                if not chave_api:
                    st.info(t("chat.api_required"))

            if iniciar:
                if not st.session_state.regiao_geojson:
                    st.error(t("error.draw_region"))
                elif municipios_preview.empty:
                    st.error(t("error.no_municipality"))
                elif not anos:
                    st.error(t("error.select_year"))
                elif not pergunta_inicial.strip():
                    st.error(t("error.enter_question"))
                else:
                    try:
                        with st.status(t("progress.preparing"), expanded=True) as status:
                            cliente = client_gemini(chave_api)
                            st.write(t("progress.classifying"))
                            topico, uso_classificador = classificar_topico(
                                cliente, pergunta_inicial.strip()
                            )
                            st.write(t("progress.topic", topic=topico))
                            st.write(t("progress.filtering"))
                            nomes_municipios = tuple(
                                sorted(municipios_preview["NM_MUN"].astype(str).tolist())
                            )
                            infosiga, ssp, noticias = filtrar_dados_cache(
                                nomes_municipios,
                                topico,
                                tuple(sorted(anos)),
                            )
                            st.write(
                                t(
                                    "progress.found",
                                    infosiga=len(infosiga),
                                    ssp=len(ssp),
                                    news=len(noticias),
                                )
                            )
                            contexto = construir_contexto(infosiga, ssp, noticias)
                            status.update(
                                label=t("progress.ready"),
                                state="complete",
                                expanded=False,
                            )

                        with st.chat_message("user"):
                            st.markdown(pergunta_inicial.strip())
                        with st.chat_message("assistant"):
                            tokens, estado_interacao = responder_inicial_stream(
                                cliente,
                                pergunta_inicial.strip(),
                                contexto,
                            )
                            resposta = st.write_stream(tokens)

                        interaction_id = estado_interacao["interaction_id"]
                        if not isinstance(resposta, str):
                            resposta = estado_interacao["texto"] or ""
                        uso_sessao = somar_uso(uso_classificador, estado_interacao["uso"])

                        st.session_state.update(
                            {
                                "etapa": "chat",
                                "anos_selecionados": anos,
                                "municipios_nomes": sorted(
                                    municipios_preview["NM_MUN"].astype(str).tolist()
                                ),
                                "topico": topico,
                                "mensagens": [
                                    {"role": "user", "content": pergunta_inicial.strip()},
                                    {"role": "assistant", "content": resposta},
                                ],
                                "interaction_id": interaction_id,
                                "contexto_compacto": contexto,
                                "uso_tokens": uso_sessao,
                                "contagens": {
                                    "infosiga": len(infosiga),
                                    "ssp": len(ssp),
                                    "noticias": len(noticias),
                                },
                                "dados_filtrados": {
                                    "infosiga": infosiga,
                                    "ssp": ssp,
                                    "noticias": noticias,
                                },
                                "visualizacao_mapa": configuracao_padrao(anos),
                                "api_key_sessao": chave_api,
                            }
                        )
                        st.rerun()
                    except Exception as exc:
                        st.error(t("error.start", error=exc))
        else:
            chat_area = st.container(height=520, border=True)
            with chat_area:
                for mensagem in st.session_state.mensagens:
                    with st.chat_message(mensagem["role"]):
                        st.markdown(mensagem["content"])

            nova_pergunta = st.chat_input(
                t("chat.continue"),
                key="entrada_chat",
            )
            if nova_pergunta:
                st.session_state.pop("pacote_exportacao", None)
                st.session_state.mensagens.append({"role": "user", "content": nova_pergunta})
                try:
                    with chat_area:
                        with st.chat_message("user"):
                            st.markdown(nova_pergunta)
                        with st.chat_message("assistant"):
                            chave_chat = st.session_state.get("api_key_sessao") or chave_api
                            tokens, estado_interacao = responder_continuacao_stream(
                                client_gemini(chave_chat),
                                nova_pergunta,
                                st.session_state.contexto_compacto,
                                st.session_state.mensagens[:-1],
                            )
                            resposta = st.write_stream(tokens)
                    if not isinstance(resposta, str):
                        resposta = estado_interacao["texto"] or ""
                    st.session_state.interaction_id = estado_interacao["interaction_id"]
                    st.session_state.uso_tokens = somar_uso(
                        st.session_state.uso_tokens,
                        estado_interacao["uso"],
                    )
                    st.session_state.mensagens.append(
                        {"role": "assistant", "content": resposta}
                    )
                    if estado_interacao["mapa_alterado"]:
                        st.rerun()
                except Exception as exc:
                    with chat_area:
                        st.error(t("error.response", error=exc))
                    st.session_state.mensagens.pop()


if __name__ == "__main__":
    if _executando_no_streamlit():
        _run_app()
    else:
        raise SystemExit(_launch_streamlit())
