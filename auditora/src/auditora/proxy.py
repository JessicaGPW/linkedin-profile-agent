"""Proxy de saída da Auditora: só deixa abrir túnel para openrouter.ai na porta 443.

A Auditora fica numa rede do Docker sem internet. O único caminho para fora é este proxy,
que recusa qualquer outro destino. Ele não vê o conteúdo: o túnel é HTTPS de ponta a ponta,
e o proxy só lê o nome do destino no pedido CONNECT.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import os
from collections.abc import Awaitable, Callable

PERMITIDOS_PADRAO = frozenset({("openrouter.ai", 443)})
Atendente = Callable[[asyncio.StreamReader, asyncio.StreamWriter], Awaitable[None]]
MAX_CABECALHO = 8_192
TEMPO_CABECALHO = 10.0
TEMPO_CONEXAO = 15.0

log = logging.getLogger("proxy-auditora")


def destino_permitido(
    primeira_linha: str, permitidos: frozenset[tuple[str, int]] = PERMITIDOS_PADRAO
) -> tuple[str, int] | None:
    """Devolve (host, porta) se o pedido for um CONNECT para um destino da lista; senão None."""
    partes = primeira_linha.strip().split(" ")
    if len(partes) != 3 or partes[0] != "CONNECT" or not partes[2].startswith("HTTP/1."):
        return None
    host, separador, porta_texto = partes[1].rpartition(":")
    if not separador or not porta_texto.isdigit():
        return None
    destino = (host.lower().rstrip("."), int(porta_texto))
    return destino if destino in permitidos else None


async def _copiar(origem: asyncio.StreamReader, destino: asyncio.StreamWriter) -> None:
    try:
        while dados := await origem.read(65_536):
            destino.write(dados)
            await destino.drain()
    except (ConnectionError, asyncio.IncompleteReadError):
        pass
    finally:
        with contextlib.suppress(Exception):
            destino.close()


async def _responder(escritor: asyncio.StreamWriter, status: str) -> None:
    escritor.write(f"HTTP/1.1 {status}\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".encode())
    with contextlib.suppress(Exception):
        await escritor.drain()
        escritor.close()


def criar_atendente(permitidos: frozenset[tuple[str, int]] = PERMITIDOS_PADRAO) -> Atendente:
    async def atender(leitor: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
        try:
            cabecalho = await asyncio.wait_for(
                leitor.readuntil(b"\r\n\r\n"), timeout=TEMPO_CABECALHO
            )
        except (TimeoutError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            await _responder(escritor, "400 Bad Request")
            return
        primeira = cabecalho.split(b"\r\n", 1)[0].decode("latin-1")
        destino = destino_permitido(primeira, permitidos)
        if destino is None:
            log.warning("recusado: %s", primeira[:120])
            await _responder(escritor, "403 Forbidden")
            return
        try:
            leitor_destino, escritor_destino = await asyncio.wait_for(
                asyncio.open_connection(*destino), timeout=TEMPO_CONEXAO
            )
        except (TimeoutError, OSError):
            await _responder(escritor, "502 Bad Gateway")
            return
        log.info("túnel aberto: %s:%s", *destino)
        escritor.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
        await escritor.drain()
        await asyncio.gather(_copiar(leitor, escritor_destino), _copiar(leitor_destino, escritor))

    return atender


async def servir(
    host: str = "0.0.0.0",  # noqa: S104 - só dentro da rede interna do Docker, sem porta publicada
    porta: int = 8080,
    permitidos: frozenset[tuple[str, int]] = PERMITIDOS_PADRAO,
) -> asyncio.Server:
    return await asyncio.start_server(criar_atendente(permitidos), host, porta, limit=MAX_CABECALHO)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(name)s: %(message)s")
    porta = int(os.environ.get("PROXY_PORTA", "8080"))

    async def rodar() -> None:
        servidor = await servir(porta=porta)
        log.info("ouvindo na porta %s; destinos permitidos: %s", porta, sorted(PERMITIDOS_PADRAO))
        async with servidor:
            await servidor.serve_forever()

    asyncio.run(rodar())


if __name__ == "__main__":
    main()
