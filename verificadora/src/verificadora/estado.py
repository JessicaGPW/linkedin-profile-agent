"""Formato da entrada, da resposta do modelo e do estado do grafo."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from pydantic import BaseModel, ConfigDict, Field

MAX_TENTATIVAS = 2
# Afirmações por chamada. Com mais, a resposta cresce e o risco de corte no limite de saída também.
AFIRMACOES_POR_LOTE = 5

TipoVeredito = Literal["confirmada", "contradita", "sem_fonte"]


class Entrada(BaseModel):
    """O que a IA principal entrega: a proposta, as afirmações e os nomes das fontes."""

    model_config = ConfigDict(extra="forbid")

    proposta: str = Field(min_length=1, max_length=20_000)
    afirmacoes: list[str] = Field(min_length=1, max_length=50)
    fontes: list[str] = Field(min_length=1, max_length=20)


class VereditoModelo(BaseModel):
    indice: int = Field(ge=0)
    veredito: TipoVeredito
    fonte: str = ""
    trecho: str = ""
    comentario: str = ""


class RespostaModelo(BaseModel):
    vereditos: list[VereditoModelo]
    sinais_injecao: list[str] = Field(default_factory=list)


class Estado(TypedDict, total=False):
    """Tudo aqui é salvo no checkpointer depois de cada nó. Nunca guardar a chave da API."""

    entrada: dict[str, Any]
    fontes: dict[str, str]
    delimitador: str
    status: str
    motivo: str
    achados_barreira: list[dict[str, str]]
    tokens_entrada_estimados: int
    custo_estimado_usd: float
    aprovado_acima_do_teto: bool
    lotes: list[list[int]]  # [início, fim) dos índices das afirmações de cada chamada
    lote_atual: int
    tentativas: int  # tentativas no lote atual
    chamadas: int  # chamadas pagas no total
    resposta_bruta: str
    ultima_chamada: dict[str, Any]  # finish_reason, tokens_saida e tokens_raciocinio
    erro_validacao: str
    respostas_invalidas: list[dict[str, Any]]
    tokens_entrada: int
    tokens_saida: int
    custo_real_usd: float
    vereditos: list[dict[str, Any]]
    sinais_injecao: list[str]
    relatorio: dict[str, Any]


def dividir_em_lotes(total: int, tamanho: int = AFIRMACOES_POR_LOTE) -> list[list[int]]:
    """Divide os índices 0..total-1 em faixas [início, fim) de no máximo `tamanho`."""
    return [[inicio, min(inicio + tamanho, total)] for inicio in range(0, total, tamanho)]
