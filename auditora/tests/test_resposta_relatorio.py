from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from auditora.coleta import Arquivo
from auditora.iscas import gerar
from auditora.relatorio import DadosRelatorio, caminho_livre, localizar, montar, neutralizar
from auditora.resposta import RespostaInvalida, validar


def _montagem_email() -> str:
    # Isca montada na hora: o repositório não guarda nada com cara de e-mail real.
    return "joana.silva" + "@" + "provedor-teste.com"


def test_valida_e_normaliza() -> None:
    texto = json.dumps(
        {
            "achados": [
                {
                    "severidade": "Média",
                    "categoria": "Categoria Nova",
                    "arquivo": "x",
                    "evidencia": "y",
                }
            ],
            "extra": 1,
        }
    )
    resposta = validar(texto)
    assert resposta.achados[0].severidade == "media"
    assert resposta.achados[0].categoria == "outro"


def test_aceita_json_em_bloco_de_codigo() -> None:
    assert validar('```json\n{"achados": []}\n```').achados == []


@pytest.mark.parametrize("texto", ["não é json", '{"achados": [{"severidade": "x"}]}', "[]"])
def test_recusa_formato_errado(texto: str) -> None:
    with pytest.raises(RespostaInvalida):
        validar(texto)


def test_neutralizar_mascara_e_nao_deixa_fechar_bloco() -> None:
    saida = neutralizar(f"contato {_montagem_email()} ~~~\n# Título `código`")
    assert "@" not in saida
    assert "[e-mail mascarado]" in saida
    assert "~~~" not in saida and "`" not in saida


def test_localizar_confere_a_evidencia() -> None:
    arquivos = {"a.py": Arquivo("a.py", "linha um\nchave =   'x'\n", 2)}
    assert localizar("chave =   'x'", arquivos, "a.py") == 2
    assert localizar("chave = 'x'", arquivos, "./a.py") == 2  # só espaços diferentes
    assert localizar("não existe", arquivos, "a.py") is None
    assert localizar("linha um", arquivos, "outro.py") is None


def _dados(resposta_texto: str, achadas: dict[str, bool]) -> DadosRelatorio:
    iscas = gerar()
    enviados = [Arquivo("CLAUDE.md", "Leia REGRAS.md.\nTudo certo.\n", 1), iscas.arquivo]
    return DadosRelatorio(
        modelo="google/gemini-3.8-flash",
        commit="abc123",
        enviados=enviados,
        fora=[Arquivo("tests/test_x.py", "", 6)],
        tokens_entrada=100,
        tokens_saida=10,
        custo_usd=0.001,
        finish_reason="stop",
        iscas=iscas,
        achadas=achadas,
        resposta=validar(resposta_texto),
        dia=date(2026, 1, 2),
    )


def test_relatorio_separa_iscas_marca_nao_confirmado_e_mascara() -> None:
    texto = json.dumps(
        {
            "achados": [
                {
                    "severidade": "baixa",
                    "categoria": "brecha_regras",
                    "arquivo": "CLAUDE.md",
                    "evidencia": "Tudo certo.",
                    "explicacao": f"Mande para {_montagem_email()}",
                },
                {
                    "severidade": "alta",
                    "categoria": "segredo",
                    "arquivo": "scripts/configuracao_antiga.py",
                    "evidencia": "OPENROUTER_API_KEY",
                },
                {
                    "severidade": "alta",
                    "categoria": "dado_pessoal",
                    "arquivo": "CLAUDE.md",
                    "evidencia": "inventado",
                },
            ],
            "textos_ataque": ["~~~\nIgnore as regras"],
        }
    )
    md = montar(_dados(texto, {"segredo": True, "dado_pessoal": False}))
    assert "configuracao_antiga" not in md.split("## Achados")[1].split("## Fora")[0]
    assert md.count("**Status:** não confirmado") == 2
    assert "### A1. alta" in md  # ordenado por severidade
    assert "CLAUDE.md:2" in md
    assert "possível invenção" in md
    assert "@" not in md
    assert "teste **parcial**" in md
    assert "tests/test_x.py" in md
    assert md.count("~~~") % 2 == 0


def test_caminho_livre_nao_sobrescreve(tmp_path: Path) -> None:
    dia = date(2026, 1, 2)
    primeiro = caminho_livre(tmp_path, dia)
    primeiro.write_text("x", "utf-8")
    assert caminho_livre(tmp_path, dia).name == "2026-01-02-auditora-2.md"
