"""Estimativa de custo antes de chamar o modelo (ADR-0011, seção 3)."""

from __future__ import annotations

import math

from verificadora.config import Config
from verificadora.estado import MAX_TENTATIVAS

# Conservador: ~3 caracteres por token (português gasta mais tokens que inglês).
CARACTERES_POR_TOKEN = 3


def estimar_tokens(texto: str) -> int:
    return math.ceil(len(texto) / CARACTERES_POR_TOKEN)


def custo_usd(tokens_entrada: int, tokens_saida: int, config: Config) -> float:
    return (
        tokens_entrada * config.preco_entrada_usd_milhao
        + tokens_saida * config.preco_saida_usd_milhao
    ) / 1_000_000


def custo_maximo_usd(tokens_entrada: int, config: Config) -> float:
    """Pior caso: todas as tentativas, cada uma com a saída no limite."""
    return MAX_TENTATIVAS * custo_usd(tokens_entrada, config.max_tokens_saida, config)
