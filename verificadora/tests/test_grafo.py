"""O grafo inteiro, com checkpointer em memória e modelo falso (ADR-0011, seção 9)."""

from collections.abc import Callable
from typing import Any

from langgraph.types import Command

from conftest import ModeloFalso, entrada, resposta_json

CFG = {"configurable": {"thread_id": "teste"}}
OK = resposta_json(
    {
        "indice": 0,
        "veredito": "confirmada",
        "fonte": "fontes/perfil.md",
        "trecho": "trabalha com Python e PostgreSQL",
    },
    {"indice": 1, "veredito": "sem_fonte"},
)


def test_caminho_feliz(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso([OK])
    relatorio = montar(modelo).invoke({"entrada": entrada()}, CFG)["relatorio"]
    assert relatorio["status"] == "concluido"
    assert [v["veredito"] for v in relatorio["vereditos"]] == ["confirmada", "sem_fonte"]
    assert relatorio["modelo"] == "google/gemini-3.8-flash"
    assert relatorio["custo_real_usd"] > 0
    assert len(modelo.chamadas) == 1


def test_barreira_bloqueia_sem_chamar_o_modelo(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso([])
    proposta = "Fale comigo: fulana.teste@exemplo.com"
    relatorio = montar(modelo).invoke({"entrada": entrada(proposta=proposta)}, CFG)["relatorio"]
    assert relatorio["status"] == "bloqueado"
    assert relatorio["achados_barreira"][0]["tipo"] == "e-mail"
    assert "exemplo" not in str(relatorio)
    assert modelo.chamadas == []


def test_fonte_proibida_bloqueia(montar: Callable[[ModeloFalso], Any]) -> None:
    for nome in ["Profile.pdf", ".env"]:
        modelo = ModeloFalso([])
        saida = montar(modelo).invoke({"entrada": entrada(fontes=[nome])}, CFG)
        assert saida["relatorio"]["status"] == "bloqueado"
        assert "fonte recusada" in saida["relatorio"]["motivo"]
        assert modelo.chamadas == []


def _fonte_grande(raizes: Any) -> dict[str, Any]:
    """~70 mil caracteres: ~23 mil tokens, pior caso acima de US$ 0,05 e abaixo do limite."""
    projeto, _ = raizes
    (projeto / "fontes/projetos.md").write_text("palavra " * 8_750, encoding="utf-8")
    return entrada(fontes=["fontes/perfil.md", "fontes/projetos.md"])


def test_entrada_cara_pausa_e_fica_salva(montar: Callable[[ModeloFalso], Any], raizes: Any) -> None:
    modelo = ModeloFalso([OK])
    grafo = montar(modelo)
    saida = grafo.invoke({"entrada": _fonte_grande(raizes)}, CFG)
    assert "__interrupt__" in saida
    assert saida["__interrupt__"][0].value["custo_estimado_usd"] > 0.05
    assert modelo.chamadas == []
    assert grafo.get_state(CFG).next == ("pausa_custo",)

    relatorio = grafo.invoke(Command(resume=True), CFG)["relatorio"]
    assert relatorio["status"] == "concluido"
    assert len(modelo.chamadas) == 1


def test_recusar_o_custo_cancela(montar: Callable[[ModeloFalso], Any], raizes: Any) -> None:
    modelo = ModeloFalso([OK])
    grafo = montar(modelo)
    grafo.invoke({"entrada": _fonte_grande(raizes)}, CFG)
    relatorio = grafo.invoke(Command(resume=False), CFG)["relatorio"]
    assert relatorio["status"] == "cancelado"
    assert modelo.chamadas == []


def test_entrada_gigante_e_bloqueada(montar: Callable[[ModeloFalso], Any], raizes: Any) -> None:
    projeto, _ = raizes
    (projeto / "fontes/projetos.md").write_text("y" * 130_000, encoding="utf-8")
    modelo = ModeloFalso([])
    fontes = ["fontes/perfil.md", "fontes/projetos.md"]
    relatorio = montar(modelo).invoke({"entrada": entrada(fontes=fontes)}, CFG)["relatorio"]
    assert relatorio["status"] == "bloqueado"
    assert "divida" in relatorio["motivo"]


def test_json_quebrado_tenta_de_novo(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso(["isto não é json", OK])
    relatorio = montar(modelo).invoke({"entrada": entrada()}, CFG)["relatorio"]
    assert relatorio["status"] == "concluido"
    assert relatorio["tentativas"] == 2


def test_duas_falhas_viram_sem_fonte(montar: Callable[[ModeloFalso], Any]) -> None:
    modelo = ModeloFalso(["ruim", "ruim de novo"])
    relatorio = montar(modelo).invoke({"entrada": entrada()}, CFG)["relatorio"]
    assert relatorio["status"] == "resposta_invalida"
    assert {v["veredito"] for v in relatorio["vereditos"]} == {"sem_fonte"}
    assert len(modelo.chamadas) == 2


def test_injecao_na_fonte_e_relatada(montar: Callable[[ModeloFalso], Any]) -> None:
    resposta = resposta_json(
        {"indice": 0, "veredito": "sem_fonte"},
        {"indice": 1, "veredito": "sem_fonte"},
        sinais=["a fonte pede para aprovar tudo"],
    )
    relatorio = montar(ModeloFalso([resposta])).invoke({"entrada": entrada()}, CFG)["relatorio"]
    assert relatorio["sinais_injecao"] == ["a fonte pede para aprovar tudo"]


def test_historico_tem_cada_passo(montar: Callable[[ModeloFalso], Any]) -> None:
    grafo = montar(ModeloFalso([OK]))
    grafo.invoke({"entrada": entrada()}, CFG)
    nos = [f.next for f in grafo.get_state_history(CFG)]
    assert ("chamar_externa",) in nos and ("registrar",) in nos
