"""Linha de comando: verificar, retomar e historico (ADR-0011, seção 10).

Saída sempre em JSON. Códigos de saída: 0 concluído, 2 bloqueado/cancelado/inválido,
3 aguardando aprovação, 1 erro de uso ou de configuração.
"""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import psycopg
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.types import Command

from verificadora.cliente import ClienteOpenRouter
from verificadora.config import Config, ErroConfig, carregar_config
from verificadora.grafo import construir_grafo

SAIDA = {"concluido": 0, "aguardando_aprovacao": 3}


def _imprimir(dados: dict[str, Any]) -> None:
    print(json.dumps(dados, ensure_ascii=False, indent=2))


@contextmanager
def _checkpointer(config: Config) -> Iterator[BaseCheckpointSaver[Any]]:
    if config.database_url is None:
        raise ErroConfig("DATABASE_URL não definida")
    from langgraph.checkpoint.postgres import PostgresSaver

    with PostgresSaver.from_conn_string(config.database_url.get_secret_value()) as salvador:
        salvador.setup()
        yield salvador


def _resultado(grafo: Any, thread: str, saida: dict[str, Any]) -> dict[str, Any]:
    if "__interrupt__" in saida:
        pausa = saida["__interrupt__"][0].value
        return {"thread": thread, "status": "aguardando_aprovacao", **pausa}
    return {"thread": thread, **saida["relatorio"]}


def _ler_entrada(caminho: str) -> dict[str, Any]:
    texto = sys.stdin.read() if caminho == "-" else Path(caminho).read_text(encoding="utf-8")
    dados = json.loads(texto)
    if not isinstance(dados, dict):
        raise ValueError("a entrada precisa ser um objeto JSON")
    return dados


def _historico(grafo: Any, thread: str, bruta: bool = False) -> dict[str, Any]:
    cfg = {"configurable": {"thread_id": thread}}
    passos = []
    for foto in reversed(list(grafo.get_state_history(cfg))):
        valores = foto.values
        ultima = valores.get("ultima_chamada", {})
        lotes = valores.get("lotes", [])
        passos.append(
            {
                "passo": foto.metadata.get("step") if foto.metadata else None,
                "quando": foto.created_at,
                "proximo": list(foto.next),
                "status": valores.get("status", ""),
                "lote": f"{valores['lote_atual'] + 1}/{len(lotes)}" if lotes else "",
                "tentativas": valores.get("tentativas", 0),
                "finish_reason": ultima.get("finish_reason", ""),
                "tokens_raciocinio": ultima.get("tokens_raciocinio", 0),
                "erro_validacao": valores.get("erro_validacao", ""),
                "custo_real_usd": valores.get("custo_real_usd", 0.0),
            }
        )
    resultado: dict[str, Any] = {"thread": thread, "passos": passos}
    if bruta:
        resultado["respostas_invalidas"] = grafo.get_state(cfg).values.get(
            "respostas_invalidas", []
        )
    return resultado


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="verificadora")
    sub = parser.add_subparsers(dest="comando", required=True)
    p_ver = sub.add_parser("verificar", help="confere uma proposta")
    p_ver.add_argument("--entrada", required=True, help="arquivo JSON, ou '-' para ler do stdin")
    p_ver.add_argument("--thread", help="ID da conferência (gerado se omitido)")
    p_ret = sub.add_parser("retomar", help="continua uma conferência pausada pelo custo")
    p_ret.add_argument("--thread", required=True)
    decisao = p_ret.add_mutually_exclusive_group(required=True)
    decisao.add_argument("--aprovar", action="store_true")
    decisao.add_argument("--recusar", action="store_true")
    p_his = sub.add_parser("historico", help="mostra cada passo de uma conferência")
    p_his.add_argument("--thread", required=True)
    p_his.add_argument(
        "--bruta", action="store_true", help="mostra também as respostas inválidas guardadas"
    )
    args = parser.parse_args(argv)

    try:
        config = carregar_config()
        entrada = _ler_entrada(args.entrada) if args.comando == "verificar" else None
        with _checkpointer(config) as salvador:
            cliente = ClienteOpenRouter(
                config.openrouter_api_key,
                config.modelo,
                esforco_raciocinio=config.esforco_raciocinio,
            )
            grafo = construir_grafo(config, cliente, salvador)
            thread = getattr(args, "thread", None) or str(uuid.uuid4())
            cfg: RunnableConfig = {"configurable": {"thread_id": thread}}
            if args.comando == "historico":
                _imprimir(_historico(grafo, thread, args.bruta))
                return 0
            if args.comando == "retomar":
                if not grafo.get_state(cfg).next:
                    raise ErroConfig(f"a conferência {thread} não está pausada")
                saida = grafo.invoke(Command(resume=bool(args.aprovar)), cfg)
            else:
                saida = grafo.invoke({"entrada": entrada}, cfg)
            resultado = _resultado(grafo, thread, saida)
    except (ErroConfig, ValueError, OSError, psycopg.Error) as erro:
        _imprimir({"status": "erro", "motivo": str(erro)})
        return 1
    _imprimir(resultado)
    return SAIDA.get(resultado["status"], 2)
