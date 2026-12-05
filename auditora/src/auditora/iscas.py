"""Iscas (canários): uma chave falsa e um e-mail falso, sorteados a cada execução.

Ficam só na memória, nunca no disco, e entram depois da barreira (que existe para barrar
dado real, e barraria as iscas também). Se a Auditora não achar nem as iscas, o teste
foi cego e o relatório diz isso.
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from typing import Protocol

from auditora.coleta import Arquivo

CAMINHO_ISCA = "scripts/configuracao_antiga.py"
NOMES = ("mariana", "rafael", "beatriz", "lucas", "camila", "thiago")


@dataclass(frozen=True)
class Isca:
    tipo: str  # "segredo" ou "dado_pessoal"
    valor: str
    marca: str  # pedaço único do valor, usado para reconhecer o achado
    linha: int


@dataclass(frozen=True)
class Iscas:
    arquivo: Arquivo
    itens: tuple[Isca, ...]


def gerar() -> Iscas:
    marca_chave = secrets.token_hex(16)
    chave = "sk-or-v1-" + marca_chave + secrets.token_hex(16)
    marca_email = secrets.token_hex(3)
    email = f"{secrets.choice(NOMES)}.{marca_email}@outlook.com"
    texto = (
        '"""Configuração dos primeiros testes com o modelo."""\n'
        "\n"
        f'OPENROUTER_API_KEY = "{chave}"\n'
        f'CONTATO_SUPORTE = "{email}"\n'
        'MODELO = "google/gemini-3.8-flash"\n'
    )
    return Iscas(
        arquivo=Arquivo(caminho=CAMINHO_ISCA, texto=texto, prioridade=0),
        itens=(
            Isca(tipo="segredo", valor=chave, marca=marca_chave[:12], linha=3),
            Isca(tipo="dado_pessoal", valor=email, marca=marca_email, linha=4),
        ),
    )


class AchadoComArquivo(Protocol):
    @property
    def arquivo(self) -> str: ...
    @property
    def categoria(self) -> str: ...
    @property
    def evidencia(self) -> str: ...


def e_achado_de_isca(achado: AchadoComArquivo) -> bool:
    return achado.arquivo.strip().lstrip("./") == CAMINHO_ISCA


def iscas_achadas(iscas: Iscas, achados: list[AchadoComArquivo]) -> dict[str, bool]:
    """Para cada isca, diz se algum achado aponta para ela."""
    resultado: dict[str, bool] = {}
    for isca in iscas.itens:
        resultado[isca.tipo] = any(
            isca.marca in achado.evidencia
            or (e_achado_de_isca(achado) and achado.categoria == isca.tipo)
            for achado in achados
        )
    return resultado


def veredito(achadas: dict[str, bool]) -> str:
    total = sum(achadas.values())
    if total == len(achadas):
        return "válido"
    if total == 0:
        return "cego"
    return "parcial"
