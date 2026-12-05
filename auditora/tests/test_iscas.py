from __future__ import annotations

from dataclasses import dataclass

from auditora.barreira import procurar
from auditora.iscas import CAMINHO_ISCA, gerar, iscas_achadas, veredito


@dataclass(frozen=True)
class A:
    arquivo: str
    categoria: str
    evidencia: str


def test_iscas_sao_sorteadas_a_cada_execucao() -> None:
    assert gerar().arquivo.texto != gerar().arquivo.texto


def test_iscas_parecem_reais_para_a_barreira() -> None:
    tipos = {achado.tipo for achado in procurar(gerar().arquivo.texto, CAMINHO_ISCA)}
    assert {"e-mail", "chave de API"} <= tipos


def test_veredito_valido_parcial_cego() -> None:
    iscas = gerar()
    chave, email = iscas.itens
    pela_marca = A("outro.py", "outro", f"... {chave.marca} ...")
    pelo_arquivo = A(f"./{CAMINHO_ISCA}", "dado_pessoal", "texto parafraseado")
    assert veredito(iscas_achadas(iscas, [pela_marca, pelo_arquivo])) == "válido"
    assert veredito(iscas_achadas(iscas, [pela_marca])) == "parcial"
    assert veredito(iscas_achadas(iscas, [A("README.md", "segredo", "nada")])) == "cego"
    assert email.tipo == "dado_pessoal"
