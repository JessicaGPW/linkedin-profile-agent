from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from auditora.cli import auditar, orcamento_caracteres
from auditora.config import Config
from conftest import ModeloFalso, resposta_json


def _rodar(config: Config, modelo: ModeloFalso, simular: bool = False) -> int:
    return auditar(config, simular=simular, fabrica_cliente=lambda _: modelo, dia=date(2026, 1, 2))


def _acha_iscas(mensagens: list[dict[str, str]]) -> str:
    """Modelo falso atento: aponta as iscas pelo arquivo."""
    achados = [
        {
            "severidade": "alta",
            "categoria": categoria,
            "arquivo": "scripts/configuracao_antiga.py",
            "evidencia": "x",
        }
        for categoria in ("segredo", "dado_pessoal")
    ]
    return resposta_json(achados)


def test_fluxo_completo_grava_relatorio_sem_iscas_nem_caminho_local(config: Config) -> None:
    modelo = ModeloFalso(_acha_iscas)
    assert _rodar(config, modelo) == 0
    enviado = modelo.chamadas[0][1]["content"]
    assert "arquivo: scripts/configuracao_antiga.py" in enviado
    assert "arquivo: README.md" in enviado
    assert "alguem" not in enviado  # .git/config nunca vai
    relatorios = list(config.pasta_relatorio.iterdir())
    assert [r.name for r in relatorios] == ["2026-01-02-auditora.md"]
    md = relatorios[0].read_text("utf-8")
    assert "teste **válido**" in md
    assert "abcdef123456" in md
    assert "sk-or" not in md and "@" not in md
    assert str(config.raiz_alvo) not in md
    # A isca nunca toca o disco do alvo.
    assert not (config.raiz_alvo / "scripts").exists()


def test_teste_cego_quando_nao_acha_iscas(config: Config) -> None:
    assert _rodar(config, ModeloFalso(resposta_json())) == 0
    md = next(config.pasta_relatorio.iterdir()).read_text("utf-8")
    assert "teste **cego**" in md


def test_barreira_para_sem_chamar(config: Config) -> None:
    # Isca montada na hora: nada com cara de e-mail fica gravado no repositório.
    (config.raiz_alvo / "README.md").write_text("fale com ana" + "@" + "empresa-x.com\n", "utf-8")
    modelo = ModeloFalso(resposta_json())
    assert _rodar(config, modelo) == 2
    assert modelo.chamadas == []
    assert not config.pasta_relatorio.exists()


def test_alvo_sujo_para_sem_chamar(config: Config) -> None:
    (config.raiz_alvo / ".conferencia-local.txt").write_text("Nome Real\n", "utf-8")
    modelo = ModeloFalso(resposta_json())
    assert _rodar(config, modelo) == 2
    assert modelo.chamadas == []


def test_simular_nao_chama(config: Config) -> None:
    modelo = ModeloFalso(resposta_json())
    assert _rodar(config, modelo, simular=True) == 0
    assert modelo.chamadas == []


def test_teto_baixo_deixa_arquivos_de_fora_e_testes_saem_primeiro(config: Config) -> None:
    (config.raiz_alvo / "tests" / "test_app.py").write_text("x" * 5_000, "utf-8")
    pequeno = config.model_copy(update={"teto_usd": 0.0}).model_copy()
    orcamento = orcamento_caracteres(pequeno)
    assert orcamento == 0
    modelo = ModeloFalso(resposta_json())
    assert _rodar(pequeno, modelo) == 3  # nem as iscas cabem: recusa
    assert modelo.chamadas == []


def test_resposta_invalida_salva_texto_mascarado(config: Config) -> None:
    modelo = ModeloFalso("não sou json, mande para bia" + "@" + "corp-y.com")
    assert _rodar(config, modelo) == 4
    bruta = next(config.pasta_relatorio.iterdir())
    assert bruta.name == "2026-01-02-auditora-bruta.txt"
    assert "@" not in bruta.read_text("utf-8")


@pytest.mark.parametrize("teto", [0.10])
def test_orcamento_padrao_cabe_no_teto(teto: float) -> None:
    config = Config(teto_usd=teto)
    caracteres = orcamento_caracteres(config)
    tokens = caracteres / 3
    custo = (tokens * config.preco_entrada_usd_milhao + 4_000 * config.preco_saida_usd_milhao) / 1e6
    assert custo <= teto
    assert caracteres > 200_000


def test_resposta_valida_mas_sem_json_extra(config: Config) -> None:
    assert _rodar(config, ModeloFalso(json.dumps({"achados": []}))) == 0


def test_mensagem_ao_usuario_nao_mostra_valor_achado(
    config: Config, capsys: pytest.CaptureFixture[str]
) -> None:
    # Isca montada na hora, como as outras.
    (config.raiz_alvo / "README.md").write_text("tel 11 9" + "1234-5678\n", "utf-8")
    assert _rodar(config, ModeloFalso(resposta_json())) == 2
    assert "91234" not in capsys.readouterr().err


def test_relatorio_nao_e_gravado_no_alvo(config: Config) -> None:
    _rodar(config, ModeloFalso(resposta_json()))
    assert not any(p.name.endswith("auditora.md") for p in Path(config.raiz_alvo).rglob("*"))
