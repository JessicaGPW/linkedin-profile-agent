"""Monta o grafo do LangGraph (ADR-0011, seção 3).

Qualquer nó que defina "status" encerra o fluxo e vai direto para "registrar".
"""

from __future__ import annotations

from typing import Any, cast

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from verificadora.cliente import ClienteModelo
from verificadora.config import Config
from verificadora.estado import Estado
from verificadora.nos import Nos


def _seguir_ou_registrar(proximo: str) -> Any:
    def rota(estado: Estado) -> str:
        return "registrar" if estado.get("status") else proximo

    return rota


def _depois_do_custo(teto: float) -> Any:
    def rota(estado: Estado) -> str:
        if estado.get("status"):
            return "registrar"
        return "pausa_custo" if estado["custo_estimado_usd"] > teto else "chamar_externa"

    return rota


def _depois_da_validacao(estado: Estado) -> str:
    return "registrar" if estado.get("status") else "chamar_externa"


def construir_grafo(
    config: Config,
    cliente: ClienteModelo,
    checkpointer: BaseCheckpointSaver[Any],
) -> CompiledStateGraph[Any, Any, Any, Any]:
    nos = Nos(config, cliente)
    grafo = StateGraph(Estado)
    acoes = {
        "carregar": nos.carregar,
        "barreira_dados_pessoais": nos.barreira_dados_pessoais,
        "estimar_custo": nos.estimar_custo,
        "pausa_custo": nos.pausa_custo,
        "chamar_externa": nos.chamar_externa,
        "validar_resposta": nos.validar_resposta,
        "registrar": nos.registrar,
    }
    for nome, acao in acoes.items():
        # cast: os stubs do LangGraph pedem o parâmetro "state"; aqui ele se chama "estado".
        grafo.add_node(nome, cast(Any, acao))

    grafo.add_edge(START, "carregar")
    grafo.add_conditional_edges(
        "carregar",
        _seguir_ou_registrar("barreira_dados_pessoais"),
        ["barreira_dados_pessoais", "registrar"],
    )
    grafo.add_conditional_edges(
        "barreira_dados_pessoais",
        _seguir_ou_registrar("estimar_custo"),
        ["estimar_custo", "registrar"],
    )
    grafo.add_conditional_edges(
        "estimar_custo",
        _depois_do_custo(config.teto_usd),
        ["pausa_custo", "chamar_externa", "registrar"],
    )
    grafo.add_conditional_edges(
        "pausa_custo", _seguir_ou_registrar("chamar_externa"), ["chamar_externa", "registrar"]
    )
    grafo.add_conditional_edges(
        "chamar_externa",
        _seguir_ou_registrar("validar_resposta"),
        ["validar_resposta", "registrar"],
    )
    grafo.add_conditional_edges(
        "validar_resposta", _depois_da_validacao, ["chamar_externa", "registrar"]
    )
    grafo.add_edge("registrar", END)
    return grafo.compile(checkpointer=checkpointer)
