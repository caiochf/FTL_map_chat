"""Filtros do notebook, expostos como funcoes para a aplicacao."""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DEFAULT_TAXONOMY = DATA_DIR / "taxonomia.csv"
DEFAULT_INFOSIGA = DATA_DIR / "infosiga.parquet"
DEFAULT_SSP = DATA_DIR / "ssp.csv"
DEFAULT_NEWS = DATA_DIR / "noticias.csv"


def _classificacoes(
    topico: str,
    coluna: str,
    taxonomia: str | Path,
) -> list[str]:
    """Le a mesma correspondencia de taxonomia utilizada no notebook."""
    correspondencias = pd.read_csv(taxonomia)
    valor = correspondencias.loc[correspondencias["topico"] == topico, coluna]
    if valor.empty or pd.isna(valor.iloc[0]):
        return []
    return [item.strip() for item in str(valor.iloc[0]).split(",")]


def filtrar_infosiga(
    geopandas_municipios_selecionados: gpd.GeoDataFrame,
    classificacao_do_crime: str,
    referencia: str | Path = DEFAULT_INFOSIGA,
    taxonomia: str | Path = DEFAULT_TAXONOMY,
    anos: list[int] | tuple[int, ...] = (2023, 2024, 2025, 2026),
) -> gpd.GeoDataFrame:
    """Replica: read_file -> sjoin within -> ano -> classificacao."""
    muni_referencia = gpd.read_parquet(referencia)
    municipios = geopandas_municipios_selecionados.to_crs(muni_referencia.crs)

    filtrado = gpd.sjoin(
        muni_referencia,
        municipios,
        how="inner",
        predicate="within",
    )
    filtrado["data_sinistro"] = pd.to_datetime(
        filtrado["data_sinistro"], dayfirst=True, errors="coerce"
    )
    filtrado = filtrado[filtrado["data_sinistro"].dt.year.isin(anos)]

    classificacoes = _classificacoes(
        classificacao_do_crime,
        "classificacoes_infosiga",
        taxonomia,
    )
    if not classificacoes:
        return filtrado.iloc[0:0].copy()
    filtrado = filtrado[filtrado["tp_sinistro_primario"].isin(classificacoes)]

    colunas = [
        "data_sinistro",
        "hora_sinistro",
        "dia_da_semana",
        "turno",
        "tipo_via",
        "tp_sinistro_primario",
        "qtd_pedestre",
        "qtd_bicicleta",
        "qtd_motocicleta",
        "qtd_automovel",
        "qtd_onibus",
        "qtd_caminhao",
        "qtd_veic_outros",
        "qtd_veic_nao_disponivel",
        "qtd_gravidade_fatal",
        "qtd_gravidade_grave",
        "qtd_gravidade_leve",
        "qtd_gravidade_ileso",
        "qtd_gravidade_nao_disponivel",
        "geometry",
    ]
    return filtrado[colunas].copy()


def filtrar_ssp(
    geopandas_municipios_selecionados: gpd.GeoDataFrame,
    classificacao_do_crime: str,
    referencia: str | Path = DEFAULT_SSP,
    taxonomia: str | Path = DEFAULT_TAXONOMY,
    anos: list[int] | tuple[int, ...] = (2023, 2024, 2025, 2026),
) -> pd.DataFrame:
    """Replica os filtros por NM_MUN, ano e NATUREZA2 do notebook."""
    muni_referencia = pd.read_csv(referencia)
    filtrado = muni_referencia[
        muni_referencia["MUNICIPIO"].isin(geopandas_municipios_selecionados["NM_MUN"])
    ]
    filtrado = filtrado[filtrado["ANO"].isin(anos)]

    classificacoes = _classificacoes(classificacao_do_crime, "classificacoes_ssp", taxonomia)
    if not classificacoes:
        return filtrado.iloc[0:0].copy()
    return filtrado[filtrado["NATUREZA2"].isin(classificacoes)].copy()


def filtrar_noticias(
    geopandas_municipios_selecionados: gpd.GeoDataFrame,
    classificacao_do_crime: str,
    referencia: str | Path = DEFAULT_NEWS,
    taxonomia: str | Path = DEFAULT_TAXONOMY,
    anos: list[int] | tuple[int, ...] = (2023, 2024, 2025, 2026),
) -> pd.DataFrame:
    """Replica os filtros por NM_MUN, ano e topicos_rag do notebook."""
    del taxonomia  # A fonte de noticias ja contem o topico RAG final.
    muni_referencia = pd.read_csv(referencia)
    filtrado = muni_referencia[
        muni_referencia["municipios_sp_relacionados"].isin(
            geopandas_municipios_selecionados["NM_MUN"]
        )
    ]
    filtrado = filtrado[filtrado["ano"].isin(anos)]
    filtrado = filtrado[filtrado["topicos_rag"] == classificacao_do_crime]

    colunas = [
        "ano",
        "data_publicacao",
        "titulo",
        "link",
        "fonte",
        "resumo",
        "municipios_sp_relacionados",
        "topicos_rag",
    ]
    return filtrado[colunas].copy()
