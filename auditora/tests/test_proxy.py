"""Proxy de saída: só abre túnel para o destino da lista. Testes só em 127.0.0.1, sem internet."""

from __future__ import annotations

import asyncio

import pytest

from auditora.proxy import destino_permitido, servir


@pytest.mark.parametrize(
    ("linha", "esperado"),
    [
        ("CONNECT openrouter.ai:443 HTTP/1.1", ("openrouter.ai", 443)),
        ("CONNECT OpenRouter.AI.:443 HTTP/1.1", ("openrouter.ai", 443)),
        ("CONNECT openrouter.ai:80 HTTP/1.1", None),
        ("CONNECT evil.openrouter.ai:443 HTTP/1.1", None),
        ("CONNECT openrouter.ai.evil.com:443 HTTP/1.1", None),
        ("CONNECT 104.18.2.115:443 HTTP/1.1", None),
        ("CONNECT [::1]:443 HTTP/1.1", None),
        ("CONNECT openrouter.ai HTTP/1.1", None),
        ("GET http://openrouter.ai/ HTTP/1.1", None),
        ("CONNECT openrouter.ai:443", None),
        ("CONNECT openrouter.ai:443 HTTP/1.1 extra", None),
        ("", None),
    ],
)
def test_destino_permitido(linha: str, esperado: tuple[str, int] | None) -> None:
    assert destino_permitido(linha) == esperado


async def _pedir(porta: int, pedido: bytes) -> bytes:
    leitor, escritor = await asyncio.open_connection("127.0.0.1", porta)
    escritor.write(pedido)
    await escritor.drain()
    resposta = await asyncio.wait_for(leitor.read(200), timeout=5)
    escritor.close()
    return resposta


def test_recusa_destino_fora_da_lista_e_get() -> None:
    async def cenario() -> None:
        servidor = await servir("127.0.0.1", 0)
        porta = servidor.sockets[0].getsockname()[1]
        async with servidor:
            fora = await _pedir(porta, b"CONNECT example.com:443 HTTP/1.1\r\n\r\n")
            get = await _pedir(porta, b"GET http://example.com/ HTTP/1.1\r\nHost: x\r\n\r\n")
            assert fora.startswith(b"HTTP/1.1 403")
            assert get.startswith(b"HTTP/1.1 403")

    asyncio.run(cenario())


def test_cabecalho_gigante_e_recusado() -> None:
    async def cenario() -> None:
        servidor = await servir("127.0.0.1", 0)
        porta = servidor.sockets[0].getsockname()[1]
        async with servidor:
            resposta = await _pedir(porta, b"CONNECT " + b"a" * 20_000 + b"\r\n\r\n")
            assert resposta.startswith(b"HTTP/1.1 400")

    asyncio.run(cenario())


def test_tunel_para_destino_permitido() -> None:
    """Um servidor de eco local faz o papel do openrouter.ai na lista de permitidos."""

    async def cenario() -> None:
        async def eco(leitor: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
            escritor.write(await leitor.read(100))
            await escritor.drain()
            escritor.close()

        destino = await asyncio.start_server(eco, "127.0.0.1", 0)
        porta_destino = destino.sockets[0].getsockname()[1]
        servidor = await servir("127.0.0.1", 0, frozenset({("127.0.0.1", porta_destino)}))
        porta = servidor.sockets[0].getsockname()[1]
        async with destino, servidor:
            leitor, escritor = await asyncio.open_connection("127.0.0.1", porta)
            escritor.write(f"CONNECT 127.0.0.1:{porta_destino} HTTP/1.1\r\n\r\n".encode())
            await escritor.drain()
            assert (await leitor.readuntil(b"\r\n\r\n")).startswith(b"HTTP/1.1 200")
            escritor.write(b"ola")
            await escritor.drain()
            assert await asyncio.wait_for(leitor.read(10), timeout=5) == b"ola"
            escritor.close()

    asyncio.run(cenario())
