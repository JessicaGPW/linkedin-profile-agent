"""A barreira da Auditora é cópia exata da Verificadora: uma correção numa vale para a outra."""

from __future__ import annotations

from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
AUDITORA = RAIZ / "auditora" / "src" / "auditora" / "barreira.py"
VERIFICADORA = RAIZ / "verificadora" / "src" / "verificadora" / "barreira.py"


@pytest.mark.skipif(not VERIFICADORA.exists(), reason="fora do repositório completo")
def test_barreira_identica_a_da_verificadora() -> None:
    assert AUDITORA.read_bytes() == VERIFICADORA.read_bytes(), (
        "as barreiras divergiram: copie a versão corrigida para as duas pastas"
    )
