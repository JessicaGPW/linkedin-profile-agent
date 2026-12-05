import pytest

from verificadora.config import MODELO_PADRAO, ErroConfig, carregar_config


def test_padrao_e_gemini() -> None:
    config = carregar_config({})
    assert config.modelo == MODELO_PADRAO
    assert config.openrouter_api_key is None


@pytest.mark.parametrize(
    "modelo",
    ["anthropic/claude-opus-5-5", "Anthropic/claude-haiku-5-5", "openrouter/auto", "x/claude-copy"],
)
def test_recusa_modelo_da_anthropic_ou_roteador(modelo: str) -> None:
    env = {
        "OPENROUTER_MODEL": modelo,
        "PRECO_ENTRADA_USD_MILHAO": "1",
        "PRECO_SAIDA_USD_MILHAO": "1",
    }
    with pytest.raises(ErroConfig, match="recusado"):
        carregar_config(env)


def test_outro_modelo_exige_precos() -> None:
    with pytest.raises(ErroConfig, match="PRECO_ENTRADA"):
        carregar_config({"OPENROUTER_MODEL": "openai/gpt-x"})
    config = carregar_config(
        {
            "OPENROUTER_MODEL": "openai/gpt-x",
            "PRECO_ENTRADA_USD_MILHAO": "2",
            "PRECO_SAIDA_USD_MILHAO": "8",
        }
    )
    assert config.preco_saida_usd_milhao == 8


def test_chave_nao_aparece_no_texto() -> None:
    config = carregar_config({"OPENROUTER_API_KEY": "sk-or-v1-segredo"})
    assert "segredo" not in repr(config)


def test_raciocinio_baixo_por_padrao_e_configuravel() -> None:
    assert carregar_config({}).esforco_raciocinio == "low"
    assert carregar_config({"OPENROUTER_RACIOCINIO": "nenhum"}).esforco_raciocinio is None
    assert carregar_config({"OPENROUTER_RACIOCINIO": "Medium"}).esforco_raciocinio == "medium"
    with pytest.raises(ErroConfig, match="esforço"):
        carregar_config({"OPENROUTER_RACIOCINIO": "turbo"})
