"""Peças comuns: um clone falso em pasta temporária e um modelo falso, sem rede."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from auditora.cliente import RespostaBruta
from auditora.config import Config


class ModeloFalso:
    """Devolve uma resposta pronta (ou calculada das mensagens) e guarda o que recebeu."""

    def __init__(self, resposta: str | Any) -> None:
        self.resposta = resposta
        self.chamadas: list[list[dict[str, str]]] = []

    def completar(self, mensagens: list[dict[str, str]], max_tokens: int) -> RespostaBruta:
        self.chamadas.append(mensagens)
        texto = self.resposta(mensagens) if callable(self.resposta) else self.resposta
        return RespostaBruta(
            texto=texto, tokens_entrada=1_000, tokens_saida=200, finish_reason="stop"
        )


def resposta_json(achados: list[dict[str, str]] | None = None, **extra: Any) -> str:
    return json.dumps(
        {"achados": achados or [], "textos_ataque": [], "sinais_injecao": [], **extra}
    )


@pytest.fixture
def clone(tmp_path: Path) -> Path:
    raiz = tmp_path / "clone"
    (raiz / ".claude").mkdir(parents=True)
    (raiz / ".claude" / "settings.json").write_text('{"permissions": {"deny": []}}\n', "utf-8")
    (raiz / "README.md").write_text("# Modelo\n\nUse com cuidado.\n", "utf-8")
    (raiz / "src").mkdir()
    (raiz / "src" / "app.py").write_text("print('oi')\n", "utf-8")
    (raiz / "tests").mkdir()
    (raiz / "tests" / "test_app.py").write_text("def test_ok():\n    assert True\n", "utf-8")
    git = raiz / ".git"
    (git / "refs" / "heads").mkdir(parents=True)
    (git / "HEAD").write_text("ref: refs/heads/main\n", "utf-8")
    (git / "refs" / "heads" / "main").write_text("abcdef1234567890\n", "utf-8")
    (git / "config").write_text("[remote]\n url = C:/Users/alguem/projeto\n", "utf-8")
    return raiz


@pytest.fixture
def config(clone: Path, tmp_path: Path) -> Config:
    return Config(
        openrouter_api_key="chave-de-teste",
        raiz_alvo=clone,
        pasta_relatorio=tmp_path / "relatorios",
    )
