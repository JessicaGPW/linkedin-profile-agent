"""Configuração lida do ambiente. Recusa modelos da Anthropic, como a Verificadora (ADR-0011)."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, SecretStr, field_validator

MODELO_PADRAO = "google/gemini-3.8-flash"
# Preço conferido na lista pública do OpenRouter em 2026-12-03 (US$ por milhão de tokens).
PRECO_ENTRADA_PADRAO = 0.825
PRECO_SAIDA_PADRAO = 4.125

# "openrouter/" fica fora porque o roteamento automático pode escolher um modelo da Anthropic.
PREFIXOS_PROIBIDOS = ("anthropic/", "openrouter/")

ESFORCOS = ("minimal", "low", "medium", "high")
ESFORCO_PADRAO = "low"


class ErroConfig(Exception):
    """Configuração inválida: o programa não roda."""


class Config(BaseModel):
    model_config = ConfigDict(frozen=True)

    openrouter_api_key: SecretStr | None = None
    modelo: str = MODELO_PADRAO
    raiz_alvo: Path = Path("/alvo")
    pasta_relatorio: Path = Path("/relatorio")
    # Endereço do proxy que só deixa passar openrouter.ai (compose da Auditora).
    proxy: str | None = None
    teto_usd: float = 0.10
    preco_entrada_usd_milhao: float = PRECO_ENTRADA_PADRAO
    preco_saida_usd_milhao: float = PRECO_SAIDA_PADRAO
    max_tokens_saida: int = 4_000
    esforco_raciocinio: str | None = ESFORCO_PADRAO

    @field_validator("esforco_raciocinio")
    @classmethod
    def _esforco_conhecido(cls, valor: str | None) -> str | None:
        if valor is not None and valor not in ESFORCOS:
            raise ValueError(f"esforço de raciocínio '{valor}' inválido: use {ESFORCOS} ou nenhum")
        return valor

    @field_validator("modelo")
    @classmethod
    def _modelo_de_outra_empresa(cls, valor: str) -> str:
        normalizado = valor.strip().lower()
        if normalizado.startswith(PREFIXOS_PROIBIDOS) or "claude" in normalizado:
            raise ValueError(
                f"modelo '{valor}' recusado: a Auditora precisa ser de outra empresa "
                "que não a Anthropic, para não repetir os pontos cegos da IA principal"
            )
        return valor.strip()


def carregar_config(env: Mapping[str, str] | None = None) -> Config:
    """Monta a configuração a partir das variáveis de ambiente."""
    env = os.environ if env is None else env
    modelo = env.get("OPENROUTER_MODEL", "").strip() or MODELO_PADRAO
    dados: dict[str, object] = {"modelo": modelo}

    if chave := env.get("OPENROUTER_API_KEY", "").strip():
        dados["openrouter_api_key"] = chave
    if alvo := env.get("AUDITORA_ALVO_INTERNO", "").strip():
        dados["raiz_alvo"] = Path(alvo)
    if relatorio := env.get("AUDITORA_RELATORIO_INTERNO", "").strip():
        dados["pasta_relatorio"] = Path(relatorio)
    if proxy := env.get("AUDITORA_PROXY", "").strip():
        dados["proxy"] = proxy
    if esforco := env.get("OPENROUTER_RACIOCINIO", "").strip().lower():
        dados["esforco_raciocinio"] = None if esforco == "nenhum" else esforco

    preco_e = env.get("PRECO_ENTRADA_USD_MILHAO", "").strip()
    preco_s = env.get("PRECO_SAIDA_USD_MILHAO", "").strip()
    if modelo != MODELO_PADRAO and not (preco_e and preco_s):
        raise ErroConfig(
            "modelo diferente do padrão: informe PRECO_ENTRADA_USD_MILHAO e "
            "PRECO_SAIDA_USD_MILHAO para o teto de custo continuar valendo"
        )
    try:
        if preco_e:
            dados["preco_entrada_usd_milhao"] = float(preco_e)
        if preco_s:
            dados["preco_saida_usd_milhao"] = float(preco_s)
        return Config.model_validate(dados)
    except ValueError as erro:  # inclui pydantic.ValidationError
        raise ErroConfig(str(erro)) from erro
