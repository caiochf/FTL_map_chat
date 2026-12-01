"""Evidencias e exportacoes reproduziveis da analise.

Este modulo nao filtra nem transforma os dados usados pelo RAG. Ele somente
serializa uma copia do recorte ja produzido pela aplicacao.
"""

from __future__ import annotations

from datetime import datetime, timezone
from io import BytesIO
import json
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile

import geopandas as gpd
import pandas as pd


FONTES_DADOS = (
    {
        "nome": "Infosiga",
        "conteudo": "Sinistros de trânsito georreferenciados",
        "escala": "Ponto",
        "periodo": "2023–2026",
    },
    {
        "nome": "SSP-SP",
        "conteudo": "Ocorrências criminais consolidadas",
        "escala": "Município/mês",
        "periodo": "2023–2026",
    },
    {
        "nome": "Notícias",
        "conteudo": "Notícias classificadas por tópico e município",
        "escala": "Documento",
        "periodo": "2023–2026",
    },
    {
        "nome": "IBGE",
        "conteudo": "Malha dos municípios paulistas",
        "escala": "Município",
        "periodo": "2025",
    },
)


LIMITACOES = (
    "O resultado depende da cobertura, da atualização e da classificação das fontes.",
    "A seleção espacial usa interseção municipal; o Infosiga conserva apenas pontos dentro do recorte.",
    "Dados da SSP são agregados por município e mês e não representam posições exatas.",
    "Notícias podem conter duplicidades, erros de associação geográfica ou vieses editoriais.",
    "Respostas da LLM são sínteses assistidas e devem ser conferidas nas tabelas exportadas.",
)


def _numero(valor: int) -> str:
    return f"{int(valor):,}".replace(",", ".")


def metadados_analise(
    *,
    municipios: list[str],
    anos: list[int],
    topico: str,
    contagens: dict[str, int],
    uso_tokens: dict[str, int],
    pergunta_inicial: str,
) -> dict[str, Any]:
    """Monta um manifesto pequeno, independente da resposta da LLM."""
    return {
        "gerado_em_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "area": {"municipios": list(municipios), "quantidade": len(municipios)},
        "anos": [int(ano) for ano in anos],
        "topico": topico,
        "pergunta_inicial": pergunta_inicial,
        "registros": {chave: int(valor) for chave, valor in contagens.items()},
        "tokens": {chave: int(valor) for chave, valor in uso_tokens.items()},
        "fontes": list(FONTES_DADOS),
        "limitacoes": list(LIMITACOES),
    }


def relatorio_markdown(
    metadados: dict[str, Any],
    mensagens: list[dict[str, str]],
) -> str:
    """Cria um relatório legível para documentação ou demonstração."""
    area = metadados["area"]
    registros = metadados["registros"]
    municipios = ", ".join(area["municipios"])
    conversa = []
    for mensagem in mensagens:
        papel = "Usuário" if mensagem.get("role") == "user" else "Assistente"
        conversa.append(f"### {papel}\n\n{mensagem.get('content', '').strip()}")

    return f"""# Relatório da análise — Atlas SP

Gerado em: {metadados['gerado_em_utc']}

## Recorte reproduzível

- Municípios ({area['quantidade']}): {municipios}
- Anos: {', '.join(map(str, metadados['anos']))}
- Tópico da taxonomia: {metadados['topico']}
- Infosiga: {_numero(registros.get('infosiga', 0))} registros
- SSP: {_numero(registros.get('ssp', 0))} linhas agregadas
- Notícias: {_numero(registros.get('noticias', 0))} documentos

## Método

A região é convertida em municípios intersectados. O tópico é classificado na
taxonomia do projeto e os mesmos filtros do notebook são aplicados às três
fontes. O Gemini recebe um contexto agregado e pode consultar o recorte completo
por ferramentas locais durante a conversa.

## Limitações

{chr(10).join(f'- {item}' for item in metadados['limitacoes'])}

## Conversa

{chr(10).join(conversa)}
"""


def _csv_exportavel(frame: pd.DataFrame) -> pd.DataFrame:
    """Converte geometria em latitude/longitude sem alterar o frame original."""
    if not isinstance(frame, gpd.GeoDataFrame) or "geometry" not in frame.columns:
        return frame.copy()
    exportavel = frame.to_crs(epsg=4326).copy()
    exportavel["longitude"] = exportavel.geometry.x
    exportavel["latitude"] = exportavel.geometry.y
    return pd.DataFrame(exportavel.drop(columns="geometry"))


def pacote_zip(
    dados: dict[str, pd.DataFrame],
    metadados: dict[str, Any],
    relatorio: str,
) -> bytes:
    """Empacota cópias dos dados filtrados, manifesto e relatório."""
    destino = BytesIO()
    with ZipFile(destino, mode="w", compression=ZIP_DEFLATED) as arquivo:
        arquivo.writestr(
            "manifesto.json",
            json.dumps(metadados, ensure_ascii=False, indent=2),
        )
        arquivo.writestr("relatorio.md", relatorio)
        for nome in ("infosiga", "ssp", "noticias"):
            frame = dados.get(nome, pd.DataFrame())
            csv = _csv_exportavel(frame).to_csv(index=False)
            arquivo.writestr(f"dados/{nome}.csv", csv)
    return destino.getvalue()
