"""Lista permitida de fontes (ADR-0011, seção 7). Qualquer outro arquivo é recusado.

Nomes aceitos:
- "fontes/<nome>.md": os seus documentos de fonte da verdade, em texto, sem dado pessoal;
- "memoria/secoes/<nome>.md": as versões salvas das seções do perfil;
- "repo:<nome>": o README de um repositório público que você montou no compose.yaml.

Duas travas: o nome precisa ter um destes formatos (código) e o arquivo precisa estar
montado no contêiner (compose.yaml, só leitura). O que não foi montado não existe para ele.
"""

from __future__ import annotations

import re
from pathlib import Path

DOCUMENTO = re.compile(r"(fontes|memoria/secoes)/[a-z0-9][a-z0-9-]*\.md")
REPO = re.compile(r"repo:([A-Za-z0-9][A-Za-z0-9_.-]*)")
TAMANHO_MAXIMO = 200_000  # bytes por fonte


class FonteRecusada(Exception):
    """Fonte fora da lista permitida, inexistente ou grande demais."""


def resolver(nome: str, raiz_projeto: Path, raiz_repos: Path) -> Path:
    """Traduz o nome da fonte para um caminho, sem nunca sair das pastas montadas."""
    if repo := REPO.fullmatch(nome):
        if ".." in repo.group(1):
            raise FonteRecusada(f"'{nome}': nome de repositório inválido")
        raiz, relativo = raiz_repos, f"{repo.group(1)}/README.md"
    elif DOCUMENTO.fullmatch(nome):
        raiz, relativo = raiz_projeto, nome
    else:
        raise FonteRecusada(f"'{nome}': fora da lista permitida")

    base = raiz.resolve()
    caminho = (base / relativo).resolve()  # resolve atalhos (symlinks) antes de conferir
    if not caminho.is_relative_to(base):
        raise FonteRecusada(f"'{nome}': caminho sai da pasta permitida")
    return caminho


def carregar(nomes: list[str], raiz_projeto: Path, raiz_repos: Path) -> dict[str, str]:
    fontes: dict[str, str] = {}
    for nome in dict.fromkeys(nomes):  # sem repetidos, na ordem pedida
        caminho = resolver(nome, raiz_projeto, raiz_repos)
        if not caminho.is_file():
            raise FonteRecusada(f"'{nome}': arquivo não encontrado (montado no compose.yaml?)")
        if caminho.stat().st_size > TAMANHO_MAXIMO:
            raise FonteRecusada(f"'{nome}': maior que {TAMANHO_MAXIMO} bytes")
        fontes[nome] = caminho.read_text(encoding="utf-8")
    return fontes
