"""Idiomas permitidos para as respostas do chat.

Os identificadores ficam separados dos rótulos da interface para que apenas
valores conhecidos sejam interpolados na instrução enviada ao modelo.
"""

from __future__ import annotations


IDIOMAS_RESPOSTA = {
    "pt-BR": "Português (Brasil)",
    "en": "English",
    "es": "Español",
    "fr": "Français",
}

IDIOMA_PADRAO = "pt-BR"

_NOMES_PARA_PROMPT = {
    "pt-BR": "português brasileiro",
    "en": "inglês",
    "es": "espanhol",
    "fr": "francês",
}


def rotulo_idioma(codigo: str) -> str:
    """Retorna um rótulo seguro, usando português como fallback."""
    return IDIOMAS_RESPOSTA.get(codigo, IDIOMAS_RESPOSTA[IDIOMA_PADRAO])


def instrucao_idioma(codigo: str) -> str:
    """Monta a regra de idioma sem alterar nem traduzir os dados do RAG."""
    nome = _NOMES_PARA_PROMPT.get(codigo, _NOMES_PARA_PROMPT[IDIOMA_PADRAO])
    return (
        f"Escreva a resposta conversacional em {nome}. "
        "Mantenha literalmente em português os nomes de campos, categorias, "
        "valores e classificações taxonômicas provenientes dos dados; não os traduza."
    )
