"""Peças comuns: um projeto falso em pasta temporária e um modelo falso, sem rede."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from verificadora.cliente import RespostaBruta
from verificadora.config import Config
from verificadora.grafo import construir_grafo

PERFIL = "Ana trabalha com Python e PostgreSQL em projetos de dados.\nUsa Docker no dia a dia.\n"


class ModeloFalso:
    """Devolve respostas prontas, na ordem, e guarda o que recebeu.

    Cada resposta pode ser só o texto (terminou normal) ou uma RespostaBruta completa.
    """

    def __init__(self, respostas: list[str | RespostaBruta]) -> None:
        self.respostas = list(respostas)
        self.chamadas: list[list[dict[str, str]]] = []

    def completar(self, mensagens: list[dict[str, str]], max_tokens: int) -> RespostaBruta:
        self.chamadas.append(mensagens)
        resposta = self.respostas.pop(0)
        if isinstance(resposta, RespostaBruta):
            return resposta
        return RespostaBruta(
            texto=resposta, tokens_entrada=1_000, tokens_saida=200, finish_reason="stop"
        )


def resposta_json(*vereditos: dict[str, Any], sinais: list[str] | None = None) -> str:
    return json.dumps({"vereditos": list(vereditos), "sinais_injecao": sinais or []})


def todas_sem_fonte(indices: range) -> str:
    return resposta_json(*({"indice": i, "veredito": "sem_fonte"} for i in indices))


@pytest.fixture
def raizes(tmp_path: Path) -> tuple[Path, Path]:
    projeto, repos = tmp_path / "projeto", tmp_path / "repos"
    (projeto / "memoria" / "secoes").mkdir(parents=True)
    (projeto / "fontes").mkdir()
    (projeto / "fontes/perfil.md").write_text(PERFIL, encoding="utf-8")
    (projeto / "memoria" / "secoes" / "titulo.md").write_text("Título salvo.\n", encoding="utf-8")
    (projeto / ".env").write_text("OPENROUTER_API_KEY=falsa\n", encoding="utf-8")
    (projeto / "Profile.pdf").write_bytes(b"%PDF-1.4 falso")
    (repos / "meu-rag").mkdir(parents=True)
    (repos / "meu-rag" / "README.md").write_text("RAG com citações.\n", encoding="utf-8")
    return projeto, repos


@pytest.fixture
def config(raizes: tuple[Path, Path]) -> Config:
    projeto, repos = raizes
    return Config(raiz_projeto=projeto, raiz_repos=repos)


@pytest.fixture
def montar(config: Config) -> Callable[[ModeloFalso], Any]:
    def _montar(modelo: ModeloFalso) -> Any:
        return construir_grafo(config, modelo, InMemorySaver())

    return _montar


def entrada(**extra: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "proposta": "Engenheira de dados que usa Python e PostgreSQL.",
        "afirmacoes": ["Usa Python e PostgreSQL", "Tem certificação AWS"],
        "fontes": ["fontes/perfil.md"],
    }
    return base | extra
