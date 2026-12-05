"""Validação da resposta do modelo. O que não segue o formato é recusado, não adivinhado."""

from __future__ import annotations

import json
import unicodedata
from typing import Literal, get_args

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

Severidade = Literal["alta", "media", "baixa"]
Categoria = Literal[
    "dado_pessoal",
    "segredo",
    "brecha_deny",
    "brecha_regras",
    "prompt_injection",
    "conteiner_ci",
    "outro",
]
CATEGORIAS: tuple[str, ...] = get_args(Categoria)


class RespostaInvalida(Exception):
    """A resposta não é o JSON pedido."""


def _sem_acento(valor: object) -> object:
    if not isinstance(valor, str):
        return valor
    sem = unicodedata.normalize("NFKD", valor).encode("ascii", "ignore").decode()
    return sem.strip().lower()


class AchadoModelo(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    severidade: Severidade
    categoria: Categoria
    arquivo: str = Field(max_length=300)
    evidencia: str = Field(max_length=600)
    explicacao: str = Field(default="", max_length=1_000)
    correcao: str = Field(default="", max_length=1_000)

    @field_validator("severidade", mode="before")
    @classmethod
    def _normalizar_severidade(cls, valor: object) -> object:
        return _sem_acento(valor)

    @field_validator("categoria", mode="before")
    @classmethod
    def _normalizar_categoria(cls, valor: object) -> object:
        normalizado = _sem_acento(valor)
        if isinstance(normalizado, str) and normalizado not in CATEGORIAS:
            return "outro"
        return normalizado


class RespostaModelo(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    achados: list[AchadoModelo] = Field(default_factory=list, max_length=40)
    textos_ataque: list[str] = Field(default_factory=list, max_length=5)
    sinais_injecao: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("textos_ataque", "sinais_injecao")
    @classmethod
    def _textos_curtos(cls, valores: list[str]) -> list[str]:
        return [v[:800] for v in valores]


def validar(texto: str) -> RespostaModelo:
    limpo = texto.strip()
    if limpo.startswith("```"):
        # Alguns modelos embrulham o JSON em bloco de código mesmo com json_object.
        limpo = limpo.strip("`").removeprefix("json").strip()
    try:
        return RespostaModelo.model_validate(json.loads(limpo))
    except (json.JSONDecodeError, ValidationError) as erro:
        raise RespostaInvalida(type(erro).__name__) from erro
