"""Aplicacao interativa do fluxo definido em Notebook.ipynb.

Execute somente:

    uv run python main.py
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
APP_CHILD_FLAG = "FTL_STREAMLIT_CHILD"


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


def _run_app() -> None:
    import json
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

    from rag_mapa.filters import filtrar_infosiga, filtrar_noticias, filtrar_ssp

    load_dotenv(BASE_DIR / ".env")
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    classifier_model = os.getenv("GEMINI_CLASSIFIER_MODEL", "gemini-3.1-flash-lite")

    st.set_page_config(
        page_title="Atlas SP | RAG geoespacial",
        page_icon="🗺️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        """
        <style>
        :root { --ink:#102a2b; --muted:#607879; --accent:#e2633c; --sea:#0c6663; }
        .stApp { background:linear-gradient(145deg,#f5f8f5 0%,#eef4f1 52%,#f8f6ef 100%); }
        .block-container { max-width:1540px; padding:1.15rem 2rem 2rem; }
        h1,h2,h3,h4 { color:var(--ink); letter-spacing:-.025em; }
        p,label,.stMarkdown { color:var(--ink); font-size:1rem; }
        .topbar { display:flex; align-items:baseline; gap:1rem; margin-bottom:.2rem; }
        .topbar h1 { margin:0; font-size:2.15rem; }
        .topbar span { color:var(--muted); font-size:1rem; }
        .section-kicker { color:var(--sea); text-transform:uppercase; letter-spacing:.13em;
                          font-size:.78rem; font-weight:800; margin-bottom:.1rem; }
        .selection-ok { background:#e3f2ed; border-left:4px solid #17806f; padding:.68rem .85rem;
                        border-radius:10px; color:#174e47; margin:.35rem 0 .7rem; }
        .selection-wait { background:#fff4e8; border-left:4px solid var(--accent); padding:.68rem .85rem;
                          border-radius:10px; color:#6b3d2c; margin:.35rem 0 .7rem; }
        .context-pill { display:inline-block; padding:.3rem .62rem; border-radius:999px;
                        background:#e0ece9; color:#174e47; font-size:.86rem; margin:0 .25rem .3rem 0; }
        div[data-testid="stVerticalBlockBorderWrapper"] { background:rgba(255,255,255,.68);
            border-color:rgba(16,42,43,.12); border-radius:18px; }
        div[data-testid="stMetric"] { background:rgba(255,255,255,.78); border:1px solid rgba(16,42,43,.1);
                                      border-radius:13px; padding:.5rem .7rem; }
        div.stButton > button[kind="primary"] { background:var(--accent); border-color:var(--accent); }
        div.stButton > button { border-radius:11px; min-height:2.65rem; font-weight:700; }
        div[data-testid="stChatMessage"] { background:rgba(255,255,255,.76); border:1px solid rgba(16,42,43,.08);
                                           border-radius:15px; padding:.3rem .55rem; }
        iframe { border-radius:16px; }
        @media (max-width:900px) { .block-container { padding:1rem; } .topbar { display:block; } }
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

    def client_gemini(api_key: str) -> genai.Client:
        return genai.Client(api_key=api_key)

    def classificar_topico(client: genai.Client, pergunta: str) -> str:
        """Mesma classificacao por taxonomia usada no notebook."""
        topicos = carregar_topicos()
        entrada = f"""De acordo com {pergunta}, responde apenas qual a classificação de acordo com a taxonomia.
Essa é a taxonomia
{topicos}
"""
        interaction = client.interactions.create(
            model=classifier_model,
            input=entrada,
        )
        texto = (interaction.output_text or "").strip().strip("`\"'")
        if texto in topicos:
            return texto
        texto_maiusculo = texto.upper()
        for topico in topicos:
            if topico in texto_maiusculo:
                return topico
        raise ValueError(f"Classificação não reconhecida: {texto or 'resposta vazia'}")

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
        """Serializa as tres fontes como no notebook, sem resumir ou reclassificar."""
        infosiga_sem_geometria = pd.DataFrame(infosiga.drop(columns="geometry", errors="ignore"))
        infosiga_texto = infosiga_sem_geometria.to_json(
            orient="records",
            date_format="iso",
            force_ascii=False,
        )
        ssp_texto = ssp.to_json(orient="records", force_ascii=False).strip()
        noticias_texto = noticias.to_json(orient="records", force_ascii=False).strip()
        return f"{infosiga_texto}\n{ssp_texto}\n{noticias_texto}"

    def criar_interacao(
        client: genai.Client,
        entrada: str,
        previous_interaction_id: str | None = None,
    ) -> Any:
        parametros: dict[str, Any] = {
            "model": model_name,
            "input": entrada,
        }
        if previous_interaction_id:
            parametros["previous_interaction_id"] = previous_interaction_id

        # INSERIR FUNÇÕES AQUI
        # Futuras funções devem alterar somente st.session_state.visualizacao_mapa.
        # Os DataFrames originais permanecem preservados em st.session_state.dados_filtrados.

        return client.interactions.create(**parametros)

    def responder_inicial(
        client: genai.Client,
        pergunta: str,
        contexto: str,
    ) -> tuple[str, str]:
        entrada = f"""De acordo com {pergunta}, responda ao usuário, de acordo com o contexto e de maneira resumida.

Contexto:
{contexto}
"""
        interaction = criar_interacao(client, entrada)
        texto = (interaction.output_text or "").strip()
        if not texto:
            raise ValueError("O Gemini retornou uma resposta vazia.")
        return texto, interaction.id

    def responder_continuacao(
        client: genai.Client,
        pergunta: str,
        previous_interaction_id: str,
    ) -> tuple[str, str]:
        interaction = criar_interacao(
            client,
            pergunta,
            previous_interaction_id=previous_interaction_id,
        )
        texto = (interaction.output_text or "").strip()
        if not texto:
            raise ValueError("O Gemini retornou uma resposta vazia.")
        return texto, interaction.id

    def reiniciar() -> None:
        st.session_state.clear()
        st.rerun()

    defaults = {
        "etapa": "configuracao",
        "regiao_geojson": None,
        "mensagens": [],
        "mapa_nonce": 0,
        "visualizacao_mapa": {},
    }
    for chave, valor in defaults.items():
        if chave not in st.session_state:
            st.session_state[chave] = valor

    chave_ambiente = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or ""
    with st.sidebar:
        st.subheader("Configuração do Gemini")
        if chave_ambiente:
            st.success("Chave carregada do ambiente")
            chave_api = chave_ambiente
        else:
            chave_api = st.text_input(
                "Chave da API Gemini",
                type="password",
                key="gemini_api_key_input",
                help="A chave fica apenas nesta sessão e não é gravada em arquivo.",
            )
        st.caption(f"Classificador: `{classifier_model}`")
        st.caption(f"Chat: `{model_name}`")

    titulo, acao = st.columns([7, 1])
    with titulo:
        st.markdown(
            '<div class="topbar"><h1>Atlas SP</h1><span>RAG geoespacial de segurança pública</span></div>',
            unsafe_allow_html=True,
        )
    with acao:
        if st.button("↻ Reiniciar", use_container_width=True, help="Limpa seleção, filtros e conversa"):
            reiniciar()

    municipios_sp = carregar_municipios_sp()
    municipios_preview = gpd.GeoDataFrame()
    if st.session_state.regiao_geojson:
        municipios_preview = selecionar_municipios(st.session_state.regiao_geojson)

    esquerda, direita = st.columns([1.06, 0.94], gap="large", vertical_alignment="top")

    with esquerda:
        st.markdown('<div class="section-kicker">Área de análise</div>', unsafe_allow_html=True)
        st.markdown("#### Selecione a região no mapa")
        if st.session_state.etapa == "configuracao":
            st.caption("Desenhe um polígono ou retângulo. Um novo desenho substitui o anterior.")
        else:
            st.caption("O recorte fica bloqueado durante o chat. Use Reiniciar para escolher outra área.")

        limite_sp = municipios_sp.geometry.union_all().simplify(0.01)
        mapa = folium.Map(
            location=[-22.3, -48.7],
            zoom_start=6,
            tiles="OpenStreetMap",
            control_scale=True,
        )
        folium.GeoJson(
            limite_sp,
            name="Estado de São Paulo",
            style_function=lambda _: {
                "color": "#0c6663",
                "weight": 2,
                "fillColor": "#65aaa2",
                "fillOpacity": 0.07,
            },
        ).add_to(mapa)
        if st.session_state.regiao_geojson:
            folium.GeoJson(
                st.session_state.regiao_geojson,
                name="Região selecionada",
                style_function=lambda _: {
                    "color": "#e2633c",
                    "weight": 3,
                    "fillColor": "#e2633c",
                    "fillOpacity": 0.18,
                },
            ).add_to(mapa)
        if st.session_state.etapa == "chat" and not municipios_preview.empty:
            folium.GeoJson(
                municipios_preview[["NM_MUN", "geometry"]],
                name="Municípios do recorte",
                tooltip=folium.GeoJsonTooltip(fields=["NM_MUN"], aliases=["Município"]),
                style_function=lambda _: {
                    "color": "#0c6663",
                    "weight": 1.2,
                    "fillOpacity": 0.02,
                },
            ).add_to(mapa)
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
            st.markdown('<div class="section-kicker">Parâmetros selecionados</div>', unsafe_allow_html=True)
            if st.session_state.etapa == "configuracao":
                if st.session_state.regiao_geojson and not municipios_preview.empty:
                    nomes = sorted(municipios_preview["NM_MUN"].astype(str))
                    nomes_curto = ", ".join(nomes[:5])
                    if len(nomes) > 5:
                        nomes_curto += f" e mais {len(nomes) - 5}"
                    st.markdown(
                        f'<div class="selection-ok"><strong>{len(nomes)} município(s):</strong> '
                        f'{nomes_curto}</div>',
                        unsafe_allow_html=True,
                    )
                elif st.session_state.regiao_geojson:
                    st.error("A região não intersecta nenhum município de São Paulo.")
                else:
                    st.markdown(
                        '<div class="selection-wait">Aguardando uma região no mapa.</div>',
                        unsafe_allow_html=True,
                    )

                st.caption("Anos")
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
                    nomes_curto += f" e mais {len(nomes) - 4}"
                st.markdown(
                    f'<span class="context-pill">📍 {nomes_curto}</span>'
                    f'<span class="context-pill">📅 {", ".join(map(str, st.session_state.anos_selecionados))}</span>'
                    f'<span class="context-pill">🏷️ {st.session_state.topico}</span>',
                    unsafe_allow_html=True,
                )
                contagens = st.session_state.contagens
                metrica1, metrica2, metrica3 = st.columns(3)
                metrica1.metric("Infosiga", f"{contagens['infosiga']:,}".replace(",", "."))
                metrica2.metric("SSP", f"{contagens['ssp']:,}".replace(",", "."))
                metrica3.metric("Notícias", f"{contagens['noticias']:,}".replace(",", "."))

        st.markdown('<div class="section-kicker">Chat</div>', unsafe_allow_html=True)
        if st.session_state.etapa == "configuracao":
            with st.container(border=True):
                st.markdown("#### Faça sua primeira pergunta")
                st.caption("O Gemini classificará a pergunta e aplicará os filtros do notebook.")
                pergunta_inicial = st.text_area(
                    "Pergunta",
                    placeholder="Ex.: Quero saber quantas batidas de carro houve.",
                    height=160,
                    key="pergunta_inicial",
                    label_visibility="collapsed",
                )
                iniciar = st.button(
                    "Iniciar análise",
                    type="primary",
                    use_container_width=True,
                    disabled=not bool(chave_api),
                )
                if not chave_api:
                    st.info("Informe a chave Gemini na barra lateral para iniciar.")

            if iniciar:
                if not st.session_state.regiao_geojson:
                    st.error("Desenhe uma região no mapa antes de continuar.")
                elif municipios_preview.empty:
                    st.error("A região escolhida não contém municípios de São Paulo.")
                elif not anos:
                    st.error("Selecione pelo menos um ano entre 2023 e 2026.")
                elif not pergunta_inicial.strip():
                    st.error("Digite a primeira pergunta.")
                else:
                    try:
                        with st.status("Preparando a análise...", expanded=True) as status:
                            cliente = client_gemini(chave_api)
                            st.write("Classificando a pergunta com a taxonomia do notebook...")
                            topico = classificar_topico(cliente, pergunta_inicial.strip())
                            st.write(f"Tópico identificado: **{topico}**")
                            st.write("Aplicando os filtros originais em Infosiga, SSP e notícias...")
                            infosiga, ssp, noticias = filtrar_dados(
                                municipios_preview,
                                topico,
                                anos,
                            )
                            st.write(
                                f"Encontrados: {len(infosiga)} Infosiga, "
                                f"{len(ssp)} SSP e {len(noticias)} notícias."
                            )
                            contexto = construir_contexto(infosiga, ssp, noticias)
                            st.write("Gerando a primeira resposta...")
                            resposta, interaction_id = responder_inicial(
                                cliente,
                                pergunta_inicial.strip(),
                                contexto,
                            )
                            status.update(label="Análise pronta", state="complete", expanded=False)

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
                                "api_key_sessao": chave_api,
                            }
                        )
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Não foi possível iniciar a análise: {exc}")
        else:
            with st.container(height=430, border=True):
                for mensagem in st.session_state.mensagens:
                    with st.chat_message(mensagem["role"]):
                        st.markdown(mensagem["content"])

            nova_pergunta = st.chat_input(
                "Pergunte sobre o mesmo recorte...",
                key="entrada_chat",
            )
            if nova_pergunta:
                st.session_state.mensagens.append({"role": "user", "content": nova_pergunta})
                with st.chat_message("user"):
                    st.markdown(nova_pergunta)
                with st.chat_message("assistant"):
                    try:
                        with st.spinner("Consultando o Gemini..."):
                            chave_chat = st.session_state.get("api_key_sessao") or chave_api
                            resposta, interaction_id = responder_continuacao(
                                client_gemini(chave_chat),
                                nova_pergunta,
                                st.session_state.interaction_id,
                            )
                        st.markdown(resposta)
                        st.session_state.interaction_id = interaction_id
                        st.session_state.mensagens.append(
                            {"role": "assistant", "content": resposta}
                        )
                    except Exception as exc:
                        st.error(f"Não foi possível obter a resposta: {exc}")
                        st.session_state.mensagens.pop()


if __name__ == "__main__":
    if os.getenv(APP_CHILD_FLAG) == "1":
        _run_app()
    else:
        raise SystemExit(_launch_streamlit())
