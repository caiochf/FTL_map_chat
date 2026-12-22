from __future__ import annotations

from pathlib import Path
import unittest

import geopandas as gpd
import pandas as pd
from streamlit.testing.v1 import AppTest

from main import (
    question_requests_map,
    source_value_label_english,
    tool_arguments_to_internal,
    tool_summary_to_english,
)
from rag_mapa.evidence import metadados_analise, pacote_zip, relatorio_markdown
from rag_mapa.languages import (
    instrucao_idioma_pergunta,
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
    def test_response_language_is_fixed_to_english_and_preserves_source_data(self) -> None:
        instrucao = instrucao_idioma_pergunta()
        self.assertIn("every user-facing conversational response in English", instrucao)
        self.assertIn("regardless of the language of the most recent question", instrucao)
        self.assertIn("<user_question>", instrucao)
        self.assertIn("tool results", instrucao)
        self.assertIn("taxonomic classifications", instrucao)
        self.assertIn("Do not modify exact source identifiers", instrucao)
        self.assertIn("explain those source literals in English", instrucao)

    def test_interface_is_fixed_in_english(self) -> None:
        self.assertEqual(traduzir("chat.first_question", "en"), "Ask your first question")
        self.assertEqual(
            traduzir("chat.first_question", "desconhecido"),
            "Ask your first question",
        )

    def test_interface_translation_does_not_translate_taxonomy_value(self) -> None:
        topico = "ROUBO - OUTROS"
        texto = traduzir("progress.topic", "en", topic=topico)
        self.assertIn(topico, texto)

    def test_english_tool_contract_maps_to_portuguese_internal_identifiers(self) -> None:
        argumentos = tool_arguments_to_internal(
            {
                "source": "news",
                "group_by": "municipality",
                "mode": "heatmap",
                "severities": ["serious", "minor"],
                "weekdays": ["Terça-feira"],
                "municipalities": ["São Paulo"],
            }
        )
        self.assertEqual(argumentos["fonte"], "noticias")
        self.assertEqual(argumentos["agrupar_por"], "municipio")
        self.assertEqual(argumentos["modo"], "calor")
        self.assertEqual(argumentos["gravidades"], ["grave", "leve"])
        self.assertEqual(argumentos["dias"], ["Terça-feira"])
        self.assertEqual(argumentos["municipios"], ["São Paulo"])

        configuracao = atualizar_configuracao(
            {},
            tool_arguments_to_internal(
                {
                    "source": "infosiga",
                    "mode": "heatmap",
                    "years": [2026],
                    "severities": ["serious"],
                }
            ),
            anos_validos=[2026],
            municipios_validos=["São Paulo"],
        )
        self.assertEqual(configuracao["fonte"], "infosiga")
        self.assertEqual(configuracao["modo"], "calor")
        self.assertEqual(configuracao["gravidades"], ["grave"])

    def test_tool_summary_is_english_but_source_values_are_preserved(self) -> None:
        resumo = tool_summary_to_english(
            {
                "configuracao_aplicada": {
                    "fonte": "noticias",
                    "modo": "municipios",
                    "municipios": ["São Paulo"],
                    "dias": ["Terça-feira"],
                    "gravidades": ["grave"],
                },
                "infosiga_eventos": 3,
                "ssp_ocorrencias": 4,
                "noticias": 5,
            }
        )
        self.assertEqual(resumo["applied_configuration"]["source"], "news")
        self.assertEqual(
            resumo["applied_configuration"]["mode"], "municipalities"
        )
        self.assertEqual(
            resumo["applied_configuration"]["municipalities"], ["São Paulo"]
        )
        self.assertEqual(
            resumo["applied_configuration"]["weekdays"], ["Terça-feira"]
        )
        self.assertEqual(
            resumo["applied_configuration"]["severities"], ["serious"]
        )
        self.assertEqual(resumo["news_items"], 5)

    def test_portuguese_source_values_only_change_at_the_display_layer(self) -> None:
        self.assertEqual(source_value_label_english("Terça-feira"), "Tuesday")
        self.assertEqual(source_value_label_english("grave"), "Serious")
        self.assertEqual(source_value_label_english("São Paulo"), "São Paulo")

    def test_map_tool_requires_an_explicit_visual_request(self) -> None:
        self.assertFalse(
            question_requests_map(
                "How many fatal crashes occurred on Tuesday in São Paulo?"
            )
        )
        self.assertTrue(
            question_requests_map("Show fatal crashes as points on the map.")
        )

    def test_model_facing_tool_names_are_english(self) -> None:
        source = (ROOT / "main.py").read_text(encoding="utf-8")
        self.assertIn('"name": "query_filtered_data"', source)
        self.assertIn('"name": "configure_map_view"', source)
        self.assertNotIn('"name": "consultar_dados_filtrados"', source)
        self.assertNotIn('"name": "configurar_visualizacao_mapa"', source)

    def test_streamlit_initial_view_renders_in_english(self) -> None:
        app = AppTest.from_file(str(ROOT / "main.py"), default_timeout=30).run()
        self.assertFalse(app.exception)
        captions = {item.value for item in app.caption}
        self.assertIn(
            "Gemini will classify the question and apply the notebook filters.",
            captions,
        )
        self.assertNotIn("chat.language_caption", captions)
        self.assertFalse(
            any("data and taxonomy remain in Portuguese" in item for item in captions)
        )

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
            contagens={"infosiga": 1234, "ssp": 0, "noticias": 0},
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
        self.assertIn("1,234 records", relatorio)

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
