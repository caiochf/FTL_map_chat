from __future__ import annotations

from pathlib import Path
import unittest

import geopandas as gpd
import pandas as pd

from rag_mapa.evidence import metadados_analise, pacote_zip, relatorio_markdown
from rag_mapa.languages import (
    IDIOMAS_INTERFACE,
    IDIOMA_PADRAO,
    instrucao_idioma_pergunta,
    rotulo_idioma,
    traduzir,
)
from rag_mapa.map_visuals import (
    atualizar_configuracao,
    limites_visualizacao,
    modos_permitidos,
    visualizacao_tem_resultado,
)


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


class DataContractTests(unittest.TestCase):
    def test_response_language_instruction_preserves_portuguese_data(self) -> None:
        instrucao = instrucao_idioma_pergunta()
        self.assertIn("mesmo idioma predominante da pergunta", instrucao)
        self.assertIn("<pergunta_usuario>", instrucao)
        self.assertIn("classificações taxonômicas", instrucao)
        self.assertIn("não os traduza", instrucao)

    def test_unknown_interface_language_uses_safe_default(self) -> None:
        self.assertEqual(rotulo_idioma("desconhecido"), rotulo_idioma(IDIOMA_PADRAO))
        self.assertEqual(
            traduzir("chat.first_question", "desconhecido"),
            traduzir("chat.first_question", IDIOMA_PADRAO),
        )

    def test_every_supported_language_translates_the_page(self) -> None:
        labels = {
            codigo: traduzir("language.label", codigo)
            for codigo in IDIOMAS_INTERFACE
        }
        self.assertEqual(set(IDIOMAS_INTERFACE), {"pt-BR", "en"})
        self.assertEqual(len(set(labels.values())), len(IDIOMAS_INTERFACE))
        self.assertEqual(traduzir("chat.first_question", "en"), "Ask your first question")

    def test_interface_translation_does_not_translate_taxonomy_value(self) -> None:
        topico = "ROUBO - OUTROS"
        texto = traduzir("progress.topic", "en", topic=topico)
        self.assertIn(topico, texto)

    def test_required_files_exist(self) -> None:
        for nome in (
            "municipios_sp.parquet",
            "infosiga.parquet",
            "ssp.csv",
            "noticias.csv",
            "taxonomia.csv",
        ):
            self.assertTrue((DATA / nome).is_file(), nome)

    def test_tabular_contracts(self) -> None:
        contratos = {
            "ssp.csv": {"NATUREZA2", "MUNICIPIO", "MES", "ANO", "quantidade"},
            "noticias.csv": {
                "ano",
                "titulo",
                "resumo",
                "municipios_sp_relacionados",
                "topicos_rag",
            },
            "taxonomia.csv": {
                "topico",
                "classificacoes_ssp",
                "classificacoes_infosiga",
            },
        }
        for nome, obrigatorias in contratos.items():
            colunas = set(pd.read_csv(DATA / nome, nrows=5).columns)
            self.assertTrue(obrigatorias <= colunas, f"{nome}: {obrigatorias - colunas}")

    def test_geospatial_contracts(self) -> None:
        municipios = gpd.read_parquet(DATA / "municipios_sp.parquet", columns=["NM_MUN", "geometry"])
        infosiga = gpd.read_parquet(
            DATA / "infosiga.parquet",
            columns=["data_sinistro", "tp_sinistro_primario", "geometry"],
        )
        self.assertEqual(len(municipios), 645)
        self.assertIsNotNone(municipios.crs)
        self.assertIsNotNone(infosiga.crs)
        self.assertFalse(infosiga.empty)

    def test_export_is_self_describing(self) -> None:
        metadados = metadados_analise(
            municipios=["São Paulo"],
            anos=[2026],
            topico="TESTE",
            contagens={"infosiga": 1, "ssp": 0, "noticias": 0},
            uso_tokens={"total": 10},
            pergunta_inicial="Pergunta de teste",
        )
        relatorio = relatorio_markdown(
            metadados,
            [{"role": "user", "content": "Pergunta de teste"}],
        )
        dados = {
            "infosiga": gpd.GeoDataFrame(
                {"valor": [1]}, geometry=gpd.points_from_xy([-46.63], [-23.55]), crs=4326
            ),
            "ssp": pd.DataFrame(),
            "noticias": pd.DataFrame(),
        }
        pacote = pacote_zip(dados, metadados, relatorio)
        self.assertTrue(pacote.startswith(b"PK"))
        self.assertIn("São Paulo", relatorio)

    def test_aggregated_sources_reject_exact_position_modes(self) -> None:
        for fonte in ("ssp", "noticias"):
            self.assertEqual(modos_permitidos(fonte), ("automatico", "municipios"))
            config = atualizar_configuracao(
                {},
                {"fonte": fonte, "modo": "pontos"},
                anos_validos=[2026],
                municipios_validos=["São Paulo"],
            )
            self.assertEqual(config["modo"], "municipios")

    def test_infosiga_accepts_exact_position_modes(self) -> None:
        config = atualizar_configuracao(
            {},
            {"fonte": "infosiga", "modo": "calor"},
            anos_validos=[2026],
            municipios_validos=["São Paulo"],
        )
        self.assertEqual(config["modo"], "calor")

    def test_visualization_bounds_expand_a_single_point(self) -> None:
        municipios = gpd.GeoDataFrame(
            {"NM_MUN": ["São Paulo"]},
            geometry=gpd.points_from_xy([-46.63], [-23.55]).buffer(0.1),
            crs=4326,
        )
        dados = {
            "infosiga": gpd.GeoDataFrame(
                {"valor": [1]},
                geometry=gpd.points_from_xy([-46.63], [-23.55]),
                crs=4326,
            ),
            "ssp": pd.DataFrame(),
            "noticias": pd.DataFrame(),
        }
        limites = limites_visualizacao(
            "infosiga",
            "pontos",
            dados,
            municipios,
            {"municipios": []},
        )
        self.assertIsNotNone(limites)
        self.assertGreater(limites[1][0] - limites[0][0], 0.02)
        self.assertGreater(limites[1][1] - limites[0][1], 0.02)

    def test_visualization_bounds_follow_filtered_municipality(self) -> None:
        municipios = gpd.GeoDataFrame(
            {"NM_MUN": ["A", "B"]},
            geometry=gpd.points_from_xy([-46.6, -48.0], [-23.5, -22.0]).buffer(0.1),
            crs=4326,
        )
        dados = {
            "infosiga": gpd.GeoDataFrame(geometry=[], crs=4326),
            "ssp": pd.DataFrame(
                {"MUNICIPIO": ["A"], "quantidade": [12], "ANO": [2026], "MES": [1]}
            ),
            "noticias": pd.DataFrame(),
        }
        limites = limites_visualizacao(
            "ssp",
            "municipios",
            dados,
            municipios,
            {"municipios": ["A"]},
        )
        self.assertIsNotNone(limites)
        longitude_central = (limites[0][1] + limites[1][1]) / 2
        self.assertAlmostEqual(longitude_central, -46.6, places=1)

    def test_result_availability_respects_selected_source_and_filters(self) -> None:
        municipios = gpd.GeoDataFrame(
            {"NM_MUN": ["A", "B"]},
            geometry=gpd.points_from_xy([-46.6, -48.0], [-23.5, -22.0]).buffer(0.1),
            crs=4326,
        )
        dados = {
            "infosiga": gpd.GeoDataFrame(geometry=[], crs=4326),
            "ssp": pd.DataFrame(
                {"MUNICIPIO": ["A"], "quantidade": [12], "ANO": [2026], "MES": [1]}
            ),
            "noticias": pd.DataFrame(),
        }
        self.assertFalse(
            visualizacao_tem_resultado(
                dados,
                {**configuracao_padrao_teste(), "fonte": "infosiga"},
                municipios,
            )
        )
        self.assertTrue(
            visualizacao_tem_resultado(
                dados,
                {**configuracao_padrao_teste(), "fonte": "ssp", "municipios": ["A"]},
                municipios,
            )
        )
        self.assertFalse(
            visualizacao_tem_resultado(
                dados,
                {**configuracao_padrao_teste(), "fonte": "ssp", "municipios": ["B"]},
                municipios,
            )
        )


def configuracao_padrao_teste() -> dict[str, object]:
    return {
        "fonte": "auto",
        "modo": "automatico",
        "anos": [2026],
        "municipios": [],
        "turnos": [],
        "dias": [],
        "tipos_via": [],
        "gravidades": [],
        "meses": [],
        "fontes_noticias": [],
    }


if __name__ == "__main__":
    unittest.main()
