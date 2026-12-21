"""Visualizacoes e filtros locais do mapa, sem alterar os dados do RAG."""

from __future__ import annotations

from math import isfinite
from typing import Any

import folium
from folium.plugins import FastMarkerCluster, HeatMap
import geopandas as gpd
import pandas as pd


FONTES = ("auto", "infosiga", "ssp", "noticias")
MODOS = ("automatico", "calor", "pontos", "municipios")
FONTES_SEM_POSICAO_EXATA = ("ssp", "noticias")
GRAVIDADES = ("fatal", "grave", "leve", "ileso")


def fonte_tem_posicao_exata(fonte: str) -> bool:
    """Informa se a fonte pode sustentar mapas de calor ou de pontos."""
    return fonte not in FONTES_SEM_POSICAO_EXATA


def modos_permitidos(fonte: str) -> tuple[str, ...]:
    """Retorna modos compatíveis com a granularidade espacial da fonte."""
    if fonte_tem_posicao_exata(fonte):
        return MODOS
    return ("automatico", "municipios")


def configuracao_padrao(anos: list[int] | tuple[int, ...] = ()) -> dict[str, Any]:
    return {
        "fonte": "auto",
        "modo": "automatico",
        "anos": sorted({int(ano) for ano in anos}),
        "municipios": [],
        "turnos": [],
        "dias": [],
        "tipos_via": [],
        "gravidades": [],
        "meses": [],
        "fontes_noticias": [],
    }


def _lista(argumentos: dict[str, Any], chave: str) -> list[Any] | None:
    valor = argumentos.get(chave)
    if valor is None:
        return None
    if isinstance(valor, list):
        return valor
    return [valor]


def atualizar_configuracao(
    atual: dict[str, Any],
    argumentos: dict[str, Any],
    *,
    anos_validos: list[int],
    municipios_validos: list[str],
) -> dict[str, Any]:
    """Valida argumentos vindos da interface ou do agente."""
    nova = configuracao_padrao()
    nova.update(atual or {})

    fonte = str(argumentos.get("fonte", nova["fonte"])).lower()
    modo = str(argumentos.get("modo", nova["modo"])).lower()
    nova["fonte"] = fonte if fonte in FONTES else "auto"
    permitidos = modos_permitidos(nova["fonte"])
    if modo in permitidos:
        nova["modo"] = modo
    elif not fonte_tem_posicao_exata(nova["fonte"]):
        nova["modo"] = "municipios"
    else:
        nova["modo"] = "automatico"

    listas_texto = {
        "municipios": set(municipios_validos),
        "turnos": None,
        "dias": None,
        "tipos_via": None,
        "gravidades": set(GRAVIDADES),
        "fontes_noticias": None,
    }
    for chave, permitidos in listas_texto.items():
        valores = _lista(argumentos, chave)
        if valores is None:
            continue
        limpos = [str(valor).strip() for valor in valores if str(valor).strip()]
        if permitidos is not None:
            limpos = [valor for valor in limpos if valor in permitidos]
        nova[chave] = list(dict.fromkeys(limpos))

    anos = _lista(argumentos, "anos")
    if anos is not None:
        nova["anos"] = sorted(
            {int(ano) for ano in anos if str(ano).isdigit() and int(ano) in anos_validos}
        )
    meses = _lista(argumentos, "meses")
    if meses is not None:
        nova["meses"] = sorted(
            {int(mes) for mes in meses if str(mes).isdigit() and 1 <= int(mes) <= 12}
        )
    return nova


def opcoes_visualizacao(
    dados: dict[str, pd.DataFrame],
) -> dict[str, list[Any]]:
    infosiga = dados.get("infosiga", pd.DataFrame())
    noticias = dados.get("noticias", pd.DataFrame())

    def unicos(frame: pd.DataFrame, coluna: str) -> list[str]:
        if coluna not in frame.columns:
            return []
        return sorted(frame[coluna].dropna().astype(str).unique().tolist())

    return {
        "turnos": unicos(infosiga, "turno"),
        "dias": unicos(infosiga, "dia_da_semana"),
        "tipos_via": unicos(infosiga, "tipo_via"),
        "fontes_noticias": unicos(noticias, "fonte"),
    }


def _filtrar_infosiga(
    frame: gpd.GeoDataFrame,
    config: dict[str, Any],
    municipios: gpd.GeoDataFrame,
) -> gpd.GeoDataFrame:
    resultado = frame.copy()
    if resultado.empty:
        return resultado
    datas = pd.to_datetime(resultado["data_sinistro"], errors="coerce", dayfirst=True)
    if config.get("anos"):
        resultado = resultado[datas.dt.year.isin(config["anos"])]
    for chave, coluna in (
        ("turnos", "turno"),
        ("dias", "dia_da_semana"),
        ("tipos_via", "tipo_via"),
    ):
        if config.get(chave) and coluna in resultado.columns:
            resultado = resultado[resultado[coluna].isin(config[chave])]
    colunas_gravidade = [
        f"qtd_gravidade_{gravidade}"
        for gravidade in config.get("gravidades", [])
        if f"qtd_gravidade_{gravidade}" in resultado.columns
    ]
    if colunas_gravidade:
        mascara = pd.Series(False, index=resultado.index)
        for coluna in colunas_gravidade:
            mascara |= pd.to_numeric(resultado[coluna], errors="coerce").fillna(0) > 0
        resultado = resultado[mascara]

    nomes = config.get("municipios", [])
    if nomes and not resultado.empty:
        recorte = municipios[municipios["NM_MUN"].isin(nomes)][["NM_MUN", "geometry"]]
        if not recorte.empty:
            recorte = recorte.to_crs(resultado.crs)
            resultado = gpd.sjoin(resultado, recorte, how="inner", predicate="within")
            resultado = resultado.drop(columns=["index_right", "NM_MUN"], errors="ignore")
    return resultado.copy()


def _filtrar_ssp(frame: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    resultado = frame.copy()
    if config.get("anos") and "ANO" in resultado.columns:
        resultado = resultado[resultado["ANO"].isin(config["anos"])]
    if config.get("municipios") and "MUNICIPIO" in resultado.columns:
        resultado = resultado[resultado["MUNICIPIO"].isin(config["municipios"])]
    if config.get("meses") and "MES" in resultado.columns:
        resultado = resultado[resultado["MES"].isin(config["meses"])]
    return resultado.copy()


def _filtrar_noticias(frame: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    resultado = frame.copy()
    if config.get("anos") and "ano" in resultado.columns:
        resultado = resultado[resultado["ano"].isin(config["anos"])]
    if config.get("municipios") and "municipios_sp_relacionados" in resultado.columns:
        resultado = resultado[
            resultado["municipios_sp_relacionados"].isin(config["municipios"])
        ]
    if config.get("fontes_noticias") and "fonte" in resultado.columns:
        resultado = resultado[resultado["fonte"].isin(config["fontes_noticias"])]
    return resultado.copy()


def filtrar_visualizacao(
    dados: dict[str, pd.DataFrame],
    config: dict[str, Any],
    municipios: gpd.GeoDataFrame,
) -> dict[str, pd.DataFrame]:
    return {
        "infosiga": _filtrar_infosiga(dados["infosiga"], config, municipios),
        "ssp": _filtrar_ssp(dados["ssp"], config),
        "noticias": _filtrar_noticias(dados["noticias"], config),
    }


def visualizacao_tem_resultado(
    dados: dict[str, pd.DataFrame],
    config: dict[str, Any],
    municipios: gpd.GeoDataFrame,
) -> bool:
    """Informa se a fonte escolhida possui ao menos um registro após os filtros."""
    filtrados = filtrar_visualizacao(dados, config, municipios)
    fonte = config.get("fonte", "auto")
    if fonte == "auto":
        return any(not frame.empty for frame in filtrados.values())
    frame = filtrados.get(fonte)
    return frame is not None and not frame.empty


def resumo_visualizacao(
    dados: dict[str, pd.DataFrame],
    config: dict[str, Any],
    municipios: gpd.GeoDataFrame,
) -> dict[str, Any]:
    filtrados = filtrar_visualizacao(dados, config, municipios)
    return _resumo_filtrados(filtrados, config)


def _resumo_filtrados(
    filtrados: dict[str, pd.DataFrame],
    config: dict[str, Any],
) -> dict[str, Any]:
    quantidade_ssp = pd.to_numeric(
        filtrados["ssp"].get("quantidade", pd.Series(dtype=float)), errors="coerce"
    ).fillna(0).sum()
    return {
        "configuracao_aplicada": config,
        "infosiga_eventos": len(filtrados["infosiga"]),
        "ssp_ocorrencias": int(quantidade_ssp),
        "noticias": len(filtrados["noticias"]),
    }


def _pontos_infosiga(frame: gpd.GeoDataFrame) -> list[list[float]]:
    if frame.empty:
        return []
    wgs84 = frame.to_crs(epsg=4326)
    if len(wgs84) > 5_000:
        passo = max(1, len(wgs84) // 5_000)
        wgs84 = wgs84.iloc[::passo].head(5_000)
    coordenadas = [
        [geometria.y, geometria.x]
        for geometria in wgs84.geometry
        if geometria is not None and not geometria.is_empty
    ]
    return coordenadas


def _contagens_municipais(
    fonte: str,
    dados: dict[str, pd.DataFrame],
    municipios: gpd.GeoDataFrame,
) -> pd.Series:
    if fonte == "infosiga":
        frame = dados["infosiga"]
        if frame.empty:
            return pd.Series(dtype=float)
        pontos = frame.to_crs(municipios.crs)
        associados = gpd.sjoin(
            pontos,
            municipios[["NM_MUN", "geometry"]],
            how="inner",
            predicate="within",
        )
        return associados.groupby("NM_MUN").size().astype(float)
    if fonte == "ssp":
        frame = dados["ssp"]
        if frame.empty:
            return pd.Series(dtype=float)
        valores = pd.to_numeric(frame["quantidade"], errors="coerce").fillna(0)
        return valores.groupby(frame["MUNICIPIO"]).sum()
    frame = dados["noticias"]
    if frame.empty:
        return pd.Series(dtype=float)
    return frame.groupby("municipios_sp_relacionados").size().astype(float)


def _adicionar_municipios(
    mapa: folium.Map,
    fonte: str,
    dados: dict[str, pd.DataFrame],
    municipios: gpd.GeoDataFrame,
    rotulos: dict[str, str],
) -> None:
    contagens = _contagens_municipais(fonte, dados, municipios)
    if contagens.empty:
        return
    camada = municipios[["NM_MUN", "geometry"]].copy()
    camada["registros"] = camada["NM_MUN"].map(contagens).fillna(0)
    maximo = max(float(camada["registros"].max()), 1.0)

    def estilo(feature: dict[str, Any]) -> dict[str, Any]:
        valor = float(feature["properties"].get("registros", 0))
        intensidade = valor / maximo
        if intensidade >= 0.67:
            cor = "#dc3e42"
        elif intensidade >= 0.34:
            cor = "#d98218"
        elif intensidade > 0:
            cor = "#f1bd62"
        else:
            cor = "#eef1f4"
        return {
            "color": "#687585",
            "weight": 1,
            "fillColor": cor,
            "fillOpacity": 0.68 if valor else 0.18,
        }

    folium.GeoJson(
        camada.to_crs(epsg=4326),
        name=rotulos["distribuicao_municipal"].format(source=fonte),
        style_function=estilo,
        tooltip=folium.GeoJsonTooltip(
            fields=["NM_MUN", "registros"],
            aliases=[rotulos["municipio"], rotulos["registros"]],
        ),
    ).add_to(mapa)


def _limites_com_margem(
    frame: gpd.GeoDataFrame,
    *,
    extensao_minima: float = 0.02,
    margem: float = 0.08,
) -> list[list[float]] | None:
    """Converte geometrias em limites WGS84 sem gerar zoom extremo."""
    if frame.empty or "geometry" not in frame.columns:
        return None
    geometrias = frame[frame.geometry.notna() & ~frame.geometry.is_empty]
    if geometrias.empty:
        return None
    oeste, sul, leste, norte = map(float, geometrias.to_crs(epsg=4326).total_bounds)
    if not all(isfinite(valor) for valor in (oeste, sul, leste, norte)):
        return None

    centro_x = (oeste + leste) / 2
    centro_y = (sul + norte) / 2
    largura = max(leste - oeste, extensao_minima)
    altura = max(norte - sul, extensao_minima)
    margem_x = max(largura * margem, 0.004)
    margem_y = max(altura * margem, 0.004)
    return [
        [centro_y - altura / 2 - margem_y, centro_x - largura / 2 - margem_x],
        [centro_y + altura / 2 + margem_y, centro_x + largura / 2 + margem_x],
    ]


def limites_visualizacao(
    fonte: str,
    modo: str,
    dados: dict[str, pd.DataFrame],
    municipios: gpd.GeoDataFrame,
    config: dict[str, Any],
) -> list[list[float]] | None:
    """Calcula o enquadramento dos elementos efetivamente exibidos."""
    if fonte == "infosiga" and modo in {"calor", "pontos"}:
        pontos = dados["infosiga"]
        if isinstance(pontos, gpd.GeoDataFrame) and not pontos.empty:
            return _limites_com_margem(pontos)

    contagens = _contagens_municipais(fonte, dados, municipios)
    nomes_com_dados: list[str] = []
    if not contagens.empty:
        valores = pd.to_numeric(contagens, errors="coerce").fillna(0)
        nomes_com_dados = valores[valores > 0].index.astype(str).tolist()

    nomes = nomes_com_dados or [str(nome) for nome in config.get("municipios", [])]
    if not nomes:
        return None
    camada = municipios[municipios["NM_MUN"].astype(str).isin(nomes)]
    return _limites_com_margem(camada)


def adicionar_visualizacao(
    mapa: folium.Map,
    dados: dict[str, pd.DataFrame],
    config: dict[str, Any],
    municipios: gpd.GeoDataFrame,
    rotulos: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Adiciona a camada solicitada e devolve as contagens exibidas."""
    rotulos = {
        "distribuicao_municipal": "Distribuição municipal — {source}",
        "municipio": "Município",
        "registros": "Registros",
        "densidade_sinistros": "Densidade de sinistros",
        "sinistros": "Sinistros",
        **(rotulos or {}),
    }
    filtrados = filtrar_visualizacao(dados, config, municipios)
    fonte = config.get("fonte", "auto")
    if fonte == "auto":
        fonte = next(
            (nome for nome in ("infosiga", "ssp", "noticias") if not filtrados[nome].empty),
            "infosiga",
        )
    modo = config.get("modo", "automatico")
    if modo == "automatico":
        modo = "calor" if fonte == "infosiga" else "municipios"
    if not fonte_tem_posicao_exata(fonte):
        modo = "municipios"

    if fonte == "infosiga" and modo in {"calor", "pontos"}:
        pontos = _pontos_infosiga(filtrados["infosiga"])
        if pontos and modo == "calor":
            HeatMap(
                pontos,
                name=rotulos["densidade_sinistros"],
                radius=15,
                blur=18,
                min_opacity=0.25,
            ).add_to(mapa)
        elif pontos:
            FastMarkerCluster(pontos, name=rotulos["sinistros"]).add_to(mapa)
    else:
        _adicionar_municipios(mapa, fonte, filtrados, municipios, rotulos)

    enquadramento = limites_visualizacao(
        fonte,
        modo,
        filtrados,
        municipios,
        config,
    )
    if enquadramento:
        mapa.fit_bounds(
            enquadramento,
            padding=(28, 28),
            max_zoom=12,
        )

    folium.LayerControl(collapsed=True).add_to(mapa)
    resumo = _resumo_filtrados(filtrados, config)
    resumo.update(
        {
            "fonte_exibida": fonte,
            "modo_exibido": modo,
            "enquadramento": enquadramento,
        }
    )
    return resumo
