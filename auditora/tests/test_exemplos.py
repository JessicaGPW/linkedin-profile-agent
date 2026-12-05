"""Valores montados na hora: o repositório não guarda nada com cara de dado real."""

from __future__ import annotations

import pytest

from auditora.barreira import procurar
from auditora.exemplos import apagar_exemplos, procurar_sem_exemplos

A = "@"


@pytest.mark.parametrize(
    "texto",
    [
        f"ana{A}exemplo.com",
        f"use pessoa{A}example.com.",
        f"x{A}sub.example.org",
        f"isca{A}teste.invalid",
        f"123+bot{A}users.noreply.github.com",
        "sha256 " + "5bc41815076e" + "6ed6ef8fbecc9d9b75bcae31f39029ceb55da08086315316e3ba",
    ],
)
def test_exemplos_nao_param_a_barreira(texto: str) -> None:
    assert procurar(apagar_exemplos(texto), "x") == []


@pytest.mark.parametrize(
    "texto",
    [
        f"ana{A}gmail.com",
        f"ana{A}exemplo.com.br",
        f"ana{A}example.company",
        f"ana{A}notexample.com",
        "CPF 123.456." + "789-09",
        "tel 11 9" + "1234-5678",
        "chave sk-or-v1-" + "a1" * 20,
    ],
)
def test_resto_continua_barrado(texto: str) -> None:
    assert procurar_sem_exemplos({"x": texto}) != []


def test_chave_hexadecimal_nao_some_com_os_hashes() -> None:
    chave = "sk-or-v1-" + "ab12" * 16
    tipos = {a.tipo for a in procurar_sem_exemplos({"x": f"KEY={chave}"})}
    assert tipos == {"chave de API"}


def test_mantem_as_linhas() -> None:
    texto = f"a\nana{A}exemplo.com\nb"
    assert apagar_exemplos(texto).count("\n") == 2
