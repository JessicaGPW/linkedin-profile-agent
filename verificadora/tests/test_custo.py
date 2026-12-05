import pytest

from verificadora.config import Config
from verificadora.custo import custo_maximo_usd, custo_usd, estimar_tokens


def test_estimativa_conservadora() -> None:
    assert estimar_tokens("abcdef") == 2
    assert estimar_tokens("abcdefg") == 3


def test_preco_do_gemini() -> None:
    config = Config()
    assert custo_usd(1_000_000, 0, config) == pytest.approx(0.825)
    assert custo_usd(0, 1_000_000, config) == pytest.approx(4.125)


def test_pior_caso_conta_as_duas_tentativas() -> None:
    config = Config()
    # 10 mil tokens de entrada + 2 mil de saída, duas vezes
    assert custo_maximo_usd(10_000, config) == pytest.approx(2 * (0.00825 + 0.00825))
