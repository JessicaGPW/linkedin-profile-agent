"""Lotes, segunda tentativa com o erro e respostas inválidas guardadas (ADR-0012). Sem rede."""

from collections.abc import Callable
from typing import Any

import pytest
from langgraph.types import Command

from conftest import ModeloFalso, entrada, resposta_json, todas_sem_fonte
from verificadora.cli import _historico
from verificadora.cliente import RespostaBruta
from verificadora.config import Config
from verificadora.custo import custo_maximo_usd
from verificadora.estado import AFIRMACOES_POR_LOTE, dividir_em_lotes

CFG = {"configurable": {"thread_id": "lotes"}}
DOZE = [f"Afirmação número {i}" for i in range(12)]


def _rodar_aprovando(grafo: Any, afirmacoes: list[str]) -> dict[str, Any]:
    """Três lotes passam do teto de US$ 0,05 no pior caso: o grafo pausa e aqui aprovamos."""
    saida = grafo.invoke({"entrada": entrada(afirmacoes=afirmacoes)}, CFG)
    assert "__interrupt__" in saida
    assert saida["__interrupt__"][0].value["lotes"] == 3
    resultado: dict[str, Any] = grafo.invoke(Command(resume=True), CFG)["relatorio"]
    return resultado


# O formato real das falhas de 2026-12-04: JSON aberto, cortado no meio de um comentário.
CORTADA = '{\n  "vereditos": [\n    {\n      "indice": 0,\n      "comentario": "A fonte menciona'


def _cortada() -> RespostaBruta:
    return RespostaBruta(
        texto=CORTADA,
        tokens_entrada=5_500,
        tokens_saida=1_993,
        finish_reason="length",
        tokens_raciocinio=1_920,
    )


@pytest.mark.parametrize(
    ("total", "esperado"),
    [(1, [[0, 1]]), (5, [[0, 5]]), (6, [[0, 5], [5, 6]]), (12, [[0, 5], [5, 10], [10, 12]])],
)
def test_dividir_em_lotes(total: int, esperado: list[list[int]]) -> None:
    assert AFIRMACOES_POR_LOTE == 5
    assert dividir_em_lotes(total) == esperado


def test_doze_afirmacoes_viram_tres_chamadas(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso(
        [
            todas_sem_fonte(range(0, 5)),
            todas_sem_fonte(range(5, 10)),
            todas_sem_fonte(range(10, 12)),
        ]
    )
    relatorio = _rodar_aprovando(montar(modelo), DOZE)
    assert relatorio["status"] == "concluido"
    assert (relatorio["lotes"], relatorio["chamadas"]) == (3, 3)
    assert [v["indice"] for v in relatorio["vereditos"]] == list(range(12))
    assert [v["afirmacao"] for v in relatorio["vereditos"]] == DOZE
    # Cada chamada leva só o seu lote, com o índice original.
    segundo = modelo.chamadas[1][1]["content"]
    assert "[5] Afirmação número 5" in segundo and "[9] Afirmação número 9" in segundo
    assert "[4] " not in segundo and "[10] " not in segundo


def test_veredito_de_outro_lote_e_ignorado(montar: Callable[[ModeloFalso], Any]) -> None:
    fora = resposta_json(
        *({"indice": i, "veredito": "sem_fonte"} for i in range(5)),
        {
            "indice": 6,
            "veredito": "confirmada",
            "fonte": "fontes/perfil.md",
            "trecho": "trabalha com Python e PostgreSQL",
        },
    )
    modelo = ModeloFalso([fora, todas_sem_fonte(range(5, 7))])
    relatorio = montar(modelo).invoke({"entrada": entrada(afirmacoes=DOZE[:7])}, CFG)["relatorio"]
    # O "confirmada" do índice 6 veio no lote errado: vale só o que o lote 2 disser.
    assert [v["indice"] for v in relatorio["vereditos"]] == list(range(7))
    assert relatorio["vereditos"][6]["veredito"] == "sem_fonte"


def test_segunda_tentativa_recebe_o_erro(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso([_cortada(), todas_sem_fonte(range(2))])
    grafo = montar(modelo)
    relatorio = grafo.invoke({"entrada": entrada()}, CFG)["relatorio"]
    assert relatorio["status"] == "concluido"
    assert relatorio["respostas_invalidas"] == 1
    assert len(modelo.chamadas[0]) == 2
    aviso = modelo.chamadas[1][-1]
    assert aviso["role"] == "user"
    assert "cortada no limite de 2000 tokens" in aviso["content"]
    assert "só com o objeto JSON" in aviso["content"]
    # O aviso descreve o erro, mas não devolve ao modelo o texto que ele escreveu.
    assert "A fonte menciona" not in aviso["content"]


def test_erro_detalhado_e_respostas_guardadas(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso([_cortada(), "Aqui está: {}"])
    grafo = montar(modelo)
    relatorio = grafo.invoke({"entrada": entrada()}, CFG)["relatorio"]
    assert relatorio["status"] == "resposta_invalida"
    assert "Último erro: JSON inválido" in relatorio["motivo"]
    invalidas = grafo.get_state(CFG).values["respostas_invalidas"]
    assert [r["tentativa"] for r in invalidas] == [1, 2]
    primeira, segunda = invalidas
    assert primeira["finish_reason"] == "length"
    assert primeira["tokens_raciocinio"] == 1_920
    assert "cortada no limite" in primeira["erro"]
    assert "linha 5" in primeira["erro"] and "caractere" in primeira["erro"]
    assert primeira["resposta"] == CORTADA
    assert segunda["finish_reason"] == "stop"
    assert "JSON inválido" in segunda["erro"] and "finish_reason=stop" in segunda["erro"]


def test_falha_no_segundo_lote_guarda_o_primeiro(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso([todas_sem_fonte(range(5)), "ruim", "ruim de novo"])
    relatorio = _rodar_aprovando(montar(modelo), DOZE)
    assert relatorio["status"] == "resposta_invalida"
    assert "lote 2 de 3" in relatorio["motivo"]
    assert len(modelo.chamadas) == 3  # o terceiro lote não é pago
    assert [v["indice"] for v in relatorio["vereditos"]] == list(range(12))
    assert relatorio["vereditos"][0]["comentario"] == ""
    assert relatorio["vereditos"][11]["comentario"] == "sem resposta válida do modelo"


def test_resposta_com_dado_pessoal_nao_e_guardada(montar: Callable[[ModeloFalso], Any]) -> None:
    grafo = montar(ModeloFalso(["contato: fulana.teste@exemplo.com", "ruim"]))
    grafo.invoke({"entrada": entrada()}, CFG)
    invalidas = grafo.get_state(CFG).values["respostas_invalidas"]
    assert invalidas[0]["resposta"] == "[omitida: a barreira achou e-mail]"
    assert "exemplo" not in str(invalidas)


def test_resposta_longa_e_cortada_no_historico(montar: Callable[[ModeloFalso], Any]) -> None:
    grafo = montar(ModeloFalso(["x" * 10_000, "ruim"]))
    grafo.invoke({"entrada": entrada()}, CFG)
    guardada = grafo.get_state(CFG).values["respostas_invalidas"][0]["resposta"]
    assert len(guardada) < 4_100 and guardada.endswith("[cortada: 10000 caracteres]")


def test_custo_estimado_soma_os_lotes(montar: Callable[[ModeloFalso], Any], config: Config) -> None:
    grafo = montar(ModeloFalso([todas_sem_fonte(range(5)), todas_sem_fonte(range(5, 6))]))
    grafo.invoke({"entrada": entrada(afirmacoes=DOZE[:6])}, CFG)
    valores = grafo.get_state(CFG).values
    um_lote = custo_maximo_usd(valores["tokens_entrada_estimados"] // 2, config)
    assert valores["custo_estimado_usd"] > 1.5 * um_lote


def test_historico_mostra_erro_e_bruta(montar: Callable[[ModeloFalso], Any]) -> None:
    grafo = montar(ModeloFalso([_cortada(), todas_sem_fonte(range(2))]))
    grafo.invoke({"entrada": entrada()}, CFG)
    sem_bruta = _historico(grafo, "lotes")
    assert "respostas_invalidas" not in sem_bruta
    assert any("cortada" in p["erro_validacao"] for p in sem_bruta["passos"])
    assert any(p["finish_reason"] == "length" for p in sem_bruta["passos"])
    assert any(p["lote"] == "1/1" for p in sem_bruta["passos"])
    com_bruta = _historico(grafo, "lotes", bruta=True)
    assert com_bruta["respostas_invalidas"][0]["resposta"] == CORTADA
