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
        "conteudo": "Georeferenced traffic crashes",
        "escala": "Point",
        "periodo": "2023–2026",
    },
    {
        "nome": "SSP-SP",
        "conteudo": "Consolidated crime reports",
        "escala": "Municipality/month",
        "periodo": "2023–2026",
    },
    {
        "nome": "News",
        "conteudo": "News classified by topic and municipality",
        "escala": "Document",
        "periodo": "2023–2026",
    },
    {
        "nome": "IBGE",
        "conteudo": "São Paulo municipal boundaries",
        "escala": "Municipality",
        "periodo": "2025",
    },
)


LIMITACOES = (
    "Results depend on source coverage, updates, and classification.",
    "The spatial selection uses municipal intersections; Infosiga keeps only points inside the selected area.",
    "SSP data are aggregated by municipality and month and do not represent exact positions.",
    "News may contain duplicates, geographic association errors, or editorial biases.",
    "LLM responses are assisted summaries and should be checked against the exported tables.",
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
        papel = "User" if mensagem.get("role") == "user" else "Assistant"
        conversa.append(f"### {papel}\n\n{mensagem.get('content', '').strip()}")

    return f"""# Analysis report — Atlas SP

Generated at: {metadados['gerado_em_utc']}

## Reproducible scope

- Municipalities ({area['quantidade']}): {municipios}
- Years: {', '.join(map(str, metadados['anos']))}
- Taxonomy topic: {metadados['topico']}
- Infosiga: {_numero(registros.get('infosiga', 0))} records
- SSP: {_numero(registros.get('ssp', 0))} aggregated rows
- News: {_numero(registros.get('noticias', 0))} documents

## Method

The region is converted into intersecting municipalities. The topic is classified
using the project taxonomy, which remains in Portuguese, and the notebook filters
are applied to all three sources. Gemini receives an aggregated context and can
query the complete filtered scope through local tools during the conversation.

## Limitations

{chr(10).join(f'- {item}' for item in metadados['limitacoes'])}

## Conversation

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
            "manifest.json",
            json.dumps(metadados, ensure_ascii=False, indent=2),
        )
        arquivo.writestr("report.md", relatorio)
        for nome in ("infosiga", "ssp", "noticias"):
            frame = dados.get(nome, pd.DataFrame())
            csv = _csv_exportavel(frame).to_csv(index=False)
            arquivo.writestr(f"data/{nome}.csv", csv)
    return destino.getvalue()
