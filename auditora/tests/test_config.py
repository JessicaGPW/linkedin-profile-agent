from __future__ import annotations

import pytest

from auditora.config import ErroConfig, carregar_config


def test_padroes() -> None:
    config = carregar_config({})
    assert config.modelo == "google/gemini-3.8-flash"
    assert config.teto_usd == 0.10
    assert config.proxy is None


@pytest.mark.parametrize("modelo", ["anthropic/claude-x", "openrouter/auto", "algum/claude-y"])
def test_recusa_modelos_da_anthropic(modelo: str) -> None:
    with pytest.raises(ErroConfig):
        carregar_config(
            {
                "OPENROUTER_MODEL": modelo,
                "PRECO_ENTRADA_USD_MILHAO": "1",
                "PRECO_SAIDA_USD_MILHAO": "1",
            }
        )


def test_outro_modelo_exige_precos() -> None:
    with pytest.raises(ErroConfig):
        carregar_config({"OPENROUTER_MODEL": "outra/empresa"})


def test_le_proxy_e_raciocinio() -> None:
    config = carregar_config(
        {"AUDITORA_PROXY": "http://proxy:8080", "OPENROUTER_RACIOCINIO": "nenhum"}
    )
    assert config.proxy == "http://proxy:8080"
    assert config.esforco_raciocinio is None
