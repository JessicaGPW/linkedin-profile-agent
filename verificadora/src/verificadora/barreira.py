"""Barreira de dados pessoais e segredos: nada disso sai do computador (REGRAS.md, regra 2).

Os achados trazem só o tipo e a posição, nunca o valor encontrado.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PADROES: dict[str, re.Pattern[str]] = {
    "e-mail": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "CPF": re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)"),
    "telefone": re.compile(
        r"(?<![\w-])(?:\+\d{1,3}[\s.-]?)?\(?\d{2}\)?[\s.-]?9?\d{4}[\s.-]\d{4}(?![\w-])"
    ),
    "chave de API": re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{16,}|sk-or-v1-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{20,}"
        r"|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}"
        r"|xox[abprs]-[A-Za-z0-9-]{10,})"
    ),
    "ID de servidor MCP": re.compile(
        r"mcp__[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
    ),
}


@dataclass(frozen=True)
class Achado:
    tipo: str
    onde: str
    linha: int

    def como_dict(self) -> dict[str, str]:
        return {"tipo": self.tipo, "onde": self.onde, "linha": str(self.linha)}


def procurar(texto: str, onde: str) -> list[Achado]:
    """Procura cada padrão no texto e devolve os achados, sem o valor."""
    achados: list[Achado] = []
    for tipo, padrao in PADROES.items():
        for encontrado in padrao.finditer(texto):
            linha = texto.count("\n", 0, encontrado.start()) + 1
            achados.append(Achado(tipo=tipo, onde=onde, linha=linha))
    return achados


def procurar_em_tudo(textos: dict[str, str]) -> list[Achado]:
    achados: list[Achado] = []
    for onde, texto in textos.items():
        achados.extend(procurar(texto, onde))
    return achados
