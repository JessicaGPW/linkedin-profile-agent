"""Linha de comando da Auditora.

Ordem (ADR-0013): coleta do clone limpo → barreira → iscas → teto de custo → chamada →
validação → relatório. Qualquer etapa que falhe para antes de chamar a API.

Códigos de saída: 0 ok; 2 alvo sujo ou barreira; 3 configuração ou teto; 4 chamada ou resposta.
"""

from __future__ import annotations

import argparse
import math
import secrets
import sys
from collections.abc import Callable
from datetime import date

from auditora import coleta, iscas, relatorio
from auditora.cliente import (
    INSTRUCOES,
    ClienteModelo,
    ClienteOpenRouter,
    ErroCliente,
    montar_mensagens,
)
from auditora.config import Config, ErroConfig, carregar_config
from auditora.exemplos import procurar_sem_exemplos
from auditora.resposta import RespostaInvalida, validar

# Conservador: ~3 caracteres por token (português gasta mais tokens que inglês).
CARACTERES_POR_TOKEN = 3
# Marcas em volta de cada arquivo (INICIO-..., FIM-... e separadores), em caracteres.
MARCAS_POR_ARQUIVO = 60


def custo_usd(tokens_entrada: int, tokens_saida: int, config: Config) -> float:
    return (
        tokens_entrada * config.preco_entrada_usd_milhao
        + tokens_saida * config.preco_saida_usd_milhao
    ) / 1_000_000


def orcamento_caracteres(config: Config) -> int:
    """Quantos caracteres de arquivos cabem no teto, com a saída no limite (uma tentativa só)."""
    sobra = config.teto_usd - custo_usd(0, config.max_tokens_saida, config)
    tokens = sobra * 1_000_000 / config.preco_entrada_usd_milhao
    return max(0, int(tokens * CARACTERES_POR_TOKEN) - len(INSTRUCOES))


def _escrever(texto: str) -> None:
    print(texto, file=sys.stderr)


def auditar(
    config: Config,
    simular: bool = False,
    fabrica_cliente: Callable[[Config], ClienteModelo] | None = None,
    dia: date | None = None,
) -> int:
    try:
        arquivos = coleta.coletar(config.raiz_alvo)
    except coleta.AlvoSujo as erro:
        _escrever(f"Alvo recusado: {erro}")
        return 2

    achados = procurar_sem_exemplos({a.caminho: a.texto for a in arquivos})
    if achados:
        _escrever("Barreira: o alvo tem algo que parece dado pessoal ou segredo. Nada foi enviado.")
        for achado in achados:
            _escrever(f"- {achado.tipo} em {achado.onde}, linha {achado.linha}")
        return 2

    isca = iscas.gerar()
    orcamento = orcamento_caracteres(config) - len(isca.arquivo.texto) - MARCAS_POR_ARQUIVO * 2
    enviados, fora = coleta.selecionar(arquivos, orcamento, MARCAS_POR_ARQUIVO)
    enviados = sorted([*enviados, isca.arquivo], key=lambda a: a.caminho)

    delimitador = secrets.token_hex(8)
    mensagens = montar_mensagens(enviados, delimitador)
    caracteres = sum(len(m["content"]) for m in mensagens)
    tokens_estimados = math.ceil(caracteres / CARACTERES_POR_TOKEN)
    custo_maximo = custo_usd(tokens_estimados, config.max_tokens_saida, config)

    _escrever(
        f"Arquivos: {len(enviados) - 1} enviados, {len(fora)} fora desta rodada. "
        f"Estimativa: ~{tokens_estimados} tokens de entrada; custo máximo US$ {custo_maximo:.4f} "
        f"(teto US$ {config.teto_usd:.2f})."
    )
    for arquivo in fora:
        _escrever(f"  fora: {arquivo.caminho}")
    if custo_maximo > config.teto_usd:
        _escrever("Custo máximo acima do teto. Nada foi enviado.")
        return 3
    if simular:
        _escrever("Simulação: nada foi enviado.")
        return 0

    cliente = (fabrica_cliente or _cliente_real)(config)
    try:
        bruta = cliente.completar(mensagens, config.max_tokens_saida)
    except ErroCliente as erro:
        _escrever(f"Falha na chamada: {erro}")
        return 4

    hoje = dia or date.today()
    config.pasta_relatorio.mkdir(parents=True, exist_ok=True)
    custo_real = custo_usd(bruta.tokens_entrada, bruta.tokens_saida, config)
    try:
        resposta = validar(bruta.texto)
    except RespostaInvalida as erro:
        destino = relatorio.caminho_livre(config.pasta_relatorio, hoje, "auditora-bruta", ".txt")
        destino.write_text(relatorio.mascarar(bruta.texto), encoding="utf-8")
        _escrever(
            f"Resposta inválida ({erro}, fim: {bruta.finish_reason or '?'}); "
            f"custo US$ {custo_real:.4f}. Texto mascarado salvo em {destino.name}."
        )
        return 4

    achadas = iscas.iscas_achadas(isca, list(resposta.achados))
    dados = relatorio.DadosRelatorio(
        modelo=config.modelo,
        commit=coleta.commit_do_alvo(config.raiz_alvo),
        enviados=enviados,
        fora=fora,
        tokens_entrada=bruta.tokens_entrada,
        tokens_saida=bruta.tokens_saida,
        custo_usd=custo_real,
        finish_reason=bruta.finish_reason,
        iscas=isca,
        achadas=achadas,
        resposta=resposta,
        dia=hoje,
    )
    destino = relatorio.caminho_livre(config.pasta_relatorio, hoje)
    destino.write_text(relatorio.montar(dados), encoding="utf-8")
    _escrever(
        f"Relatório: {destino.name}. Iscas: teste {iscas.veredito(achadas)}. "
        f"Custo US$ {custo_real:.4f}."
    )
    return 0


def _cliente_real(config: Config) -> ClienteModelo:
    return ClienteOpenRouter(
        chave=config.openrouter_api_key,
        modelo=config.modelo,
        proxy=config.proxy,
        esforco_raciocinio=config.esforco_raciocinio,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="auditora",
        description="Hacker ética externa: procura vazamentos e brechas no clone público.",
    )
    parser.add_argument(
        "--simular",
        action="store_true",
        help="coleta, barreira, iscas e estimativa de custo, sem chamar a API",
    )
    args = parser.parse_args(argv)
    try:
        config = carregar_config()
    except ErroConfig as erro:
        _escrever(f"Configuração inválida: {erro}")
        return 3
    return auditar(config, simular=args.simular)
