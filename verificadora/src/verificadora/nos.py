"""Os nós do grafo (ADR-0011, seção 3). Cada nó recebe o estado e devolve só o que mudou.

As afirmações vão ao modelo em lotes de até AFIRMACOES_POR_LOTE (ADR-0012). O grafo não muda:
`validar_resposta` avança o lote e volta para `chamar_externa` até o último.
"""

from __future__ import annotations

import json
import re
import secrets
from typing import Any

from langgraph.types import interrupt
from pydantic import ValidationError

from verificadora import barreira, custo, fontes
from verificadora.cliente import RETENTATIVA, ClienteModelo, ErroCliente, montar_mensagens
from verificadora.config import Config
from verificadora.estado import (
    MAX_TENTATIVAS,
    Entrada,
    Estado,
    RespostaModelo,
    dividir_em_lotes,
)

TRECHO_MINIMO = 10  # caracteres: um trecho curto demais "existe" em qualquer texto
CERCA_JSON = re.compile(r"^```(?:json)?\s*|\s*```$")
MAX_RESPOSTA_GUARDADA = 4_000  # caracteres de cada resposta inválida guardada no histórico
MAX_ERROS_LISTADOS = 3


class RespostaInvalida(Exception):
    """O modelo não devolveu um JSON no formato pedido. A mensagem diz o que estava errado."""


# Marcação Markdown de ênfase e código: negrito/itálico com * e crases sempre; _ só nas pontas
# de uma palavra (_assim_), para não juntar nomes como max_tokens.
MARCACAO_MD = re.compile(r"[*`]|(?<!\w)_+|_+(?!\w)")


def _normalizar(texto: str) -> str:
    """Compara sem espaços extras e sem marcação Markdown, dos dois lados (fonte e trecho)."""
    return " ".join(MARCACAO_MD.sub("", texto).split())


def _descrever_erro(erro: json.JSONDecodeError | ValidationError, tamanho: int) -> str:
    if isinstance(erro, json.JSONDecodeError):
        return (
            f"JSON inválido: {erro.msg} na linha {erro.lineno}, coluna {erro.colno} "
            f"(caractere {erro.pos} de {tamanho})"
        )
    # include_input=False: a mensagem não repete o texto que o modelo escreveu.
    problemas = [
        f"{'.'.join(str(p) for p in e['loc']) or 'raiz'}: {e['msg']}"
        for e in erro.errors(include_input=False, include_url=False)
    ]
    resumo = "; ".join(problemas[:MAX_ERROS_LISTADOS])
    if len(problemas) > MAX_ERROS_LISTADOS:
        resumo += f"; e mais {len(problemas) - MAX_ERROS_LISTADOS}"
    return f"formato errado ({erro.error_count()} erro(s)): {resumo}"


def validar_texto(
    texto: str,
    entrada: Entrada,
    textos_fontes: dict[str, str],
    indices: range | None = None,
) -> Estado:
    """Confere o formato e se cada trecho citado existe, palavra por palavra, na fonte citada.

    Só olha as afirmações de `indices` (todas, se omitido). A resposta do modelo também é dado:
    um "confirmada" sem trecho válido vira "sem_fonte".
    """
    faixa = indices if indices is not None else range(len(entrada.afirmacoes))
    limpo = CERCA_JSON.sub("", texto.strip())
    try:
        resposta = RespostaModelo.model_validate(json.loads(limpo))
    except (json.JSONDecodeError, ValidationError) as erro:
        raise RespostaInvalida(_descrever_erro(erro, len(limpo))) from erro

    por_indice = {v.indice: v for v in resposta.vereditos if v.indice in faixa}
    normalizadas = {nome: _normalizar(t) for nome, t in textos_fontes.items()}
    vereditos: list[dict[str, Any]] = []
    for indice in faixa:
        item: dict[str, Any] = {"indice": indice, "afirmacao": entrada.afirmacoes[indice]}
        modelo = por_indice.get(indice)
        if modelo is None:
            item |= {
                "veredito": "sem_fonte",
                "fonte": "",
                "trecho": "",
                "comentario": "o modelo não deu veredito para esta afirmação",
            }
        elif modelo.veredito == "sem_fonte":
            item |= {
                "veredito": "sem_fonte",
                "fonte": "",
                "trecho": "",
                "comentario": modelo.comentario,
            }
        else:
            trecho = _normalizar(modelo.trecho)
            fonte = normalizadas.get(modelo.fonte)
            if fonte is None:
                problema = f"fonte '{modelo.fonte}' não foi enviada"
            elif len(trecho) < TRECHO_MINIMO:
                problema = "trecho curto demais para servir de prova"
            elif trecho not in fonte:
                problema = "trecho citado não existe na fonte"
            else:
                problema = ""
            if problema:
                item |= {
                    "veredito": "sem_fonte",
                    "fonte": modelo.fonte,
                    "trecho": modelo.trecho,
                    "comentario": f"rebaixada de '{modelo.veredito}': {problema}",
                }
            else:
                item |= {
                    "veredito": modelo.veredito,
                    "fonte": modelo.fonte,
                    "trecho": modelo.trecho,
                    "comentario": modelo.comentario,
                }
        vereditos.append(item)
    return {"vereditos": vereditos, "sinais_injecao": resposta.sinais_injecao}


def _guardavel(texto: str) -> str:
    """A resposta inválida só vai para o histórico se a barreira não achar dado pessoal nela."""
    achados = barreira.procurar(texto, "resposta do modelo")
    if achados:
        tipos = sorted({a.tipo for a in achados})
        return f"[omitida: a barreira achou {', '.join(tipos)}]"
    if len(texto) > MAX_RESPOSTA_GUARDADA:
        return texto[:MAX_RESPOSTA_GUARDADA] + f"... [cortada: {len(texto)} caracteres]"
    return texto


class Nos:
    def __init__(self, config: Config, cliente: ClienteModelo) -> None:
        self.config = config
        self.cliente = cliente

    def _entrada(self, estado: Estado) -> Entrada:
        return Entrada.model_validate(estado["entrada"])

    @staticmethod
    def _faixa(estado: Estado) -> range:
        inicio, fim = estado["lotes"][estado["lote_atual"]]
        return range(inicio, fim)

    def carregar(self, estado: Estado) -> Estado:
        try:
            entrada = Entrada.model_validate(estado.get("entrada", {}))
            textos = fontes.carregar(
                entrada.fontes, self.config.raiz_projeto, self.config.raiz_repos
            )
        except ValidationError as erro:
            return {
                "status": "bloqueado",
                "motivo": f"entrada inválida: {erro.error_count()} erro(s)",
            }
        except fontes.FonteRecusada as erro:
            return {"status": "bloqueado", "motivo": f"fonte recusada: {erro}"}
        return {
            "entrada": entrada.model_dump(),
            "fontes": textos,
            "delimitador": secrets.token_hex(8),
            "lotes": dividir_em_lotes(len(entrada.afirmacoes)),
            "lote_atual": 0,
            "tentativas": 0,
            "chamadas": 0,
            "custo_real_usd": 0.0,
            "vereditos": [],
            "respostas_invalidas": [],
        }

    def barreira_dados_pessoais(self, estado: Estado) -> Estado:
        entrada = self._entrada(estado)
        textos = {
            "proposta": entrada.proposta,
            "afirmacoes": "\n".join(entrada.afirmacoes),
            **{f"fonte {nome}": texto for nome, texto in estado["fontes"].items()},
        }
        achados = barreira.procurar_em_tudo(textos)
        if achados:
            return {
                "status": "bloqueado",
                "motivo": "dado pessoal ou segredo encontrado: nada saiu do computador",
                "achados_barreira": [a.como_dict() for a in achados],
            }
        return {"achados_barreira": []}

    def estimar_custo(self, estado: Estado) -> Estado:
        """Pior caso: cada lote com todas as tentativas, a segunda já com o aviso de erro."""
        entrada = self._entrada(estado)
        aviso = custo.estimar_tokens(RETENTATIVA.format(erro="x" * 300))
        total = 0
        maior = 0
        custo_maximo = 0.0
        for inicio, fim in estado["lotes"]:
            mensagens = montar_mensagens(
                entrada, estado["fontes"], estado["delimitador"], range(inicio, fim)
            )
            tokens = custo.estimar_tokens("".join(m["content"] for m in mensagens))
            total += tokens
            maior = max(maior, tokens + aviso)
            custo_maximo += custo.custo_maximo_usd(tokens + aviso, self.config)
        resultado: Estado = {
            "tokens_entrada_estimados": total,
            "custo_estimado_usd": round(custo_maximo, 6),
        }
        if maior > self.config.max_tokens_entrada:
            resultado |= {
                "status": "bloqueado",
                "motivo": f"cada chamada estimada em até {maior} tokens, acima do limite de "
                f"{self.config.max_tokens_entrada}: divida a conferência",
            }
        return resultado

    def pausa_custo(self, estado: Estado) -> Estado:
        resposta = interrupt(
            {
                "pergunta": "Custo estimado acima do teto. Você aprova esta execução?",
                "custo_estimado_usd": estado["custo_estimado_usd"],
                "teto_usd": self.config.teto_usd,
                "lotes": len(estado["lotes"]),
            }
        )
        if resposta is True:
            return {"aprovado_acima_do_teto": True}
        return {
            "aprovado_acima_do_teto": False,
            "status": "cancelado",
            "motivo": "custo acima do teto não aprovado",
        }

    def chamar_externa(self, estado: Estado) -> Estado:
        tentativas = estado.get("tentativas", 0) + 1
        mensagens = montar_mensagens(
            self._entrada(estado),
            estado["fontes"],
            estado["delimitador"],
            self._faixa(estado),
            erro_anterior=estado.get("erro_validacao", "") if tentativas > 1 else "",
        )
        try:
            resposta = self.cliente.completar(mensagens, self.config.max_tokens_saida)
        except ErroCliente as erro:
            return {"tentativas": tentativas, "status": "erro_externo", "motivo": str(erro)}
        gasto = custo.custo_usd(resposta.tokens_entrada, resposta.tokens_saida, self.config)
        return {
            "tentativas": tentativas,
            "chamadas": estado.get("chamadas", 0) + 1,
            "resposta_bruta": resposta.texto,
            "ultima_chamada": {
                "finish_reason": resposta.finish_reason,
                "tokens_saida": resposta.tokens_saida,
                "tokens_raciocinio": resposta.tokens_raciocinio,
            },
            "tokens_entrada": estado.get("tokens_entrada", 0) + resposta.tokens_entrada,
            "tokens_saida": estado.get("tokens_saida", 0) + resposta.tokens_saida,
            "custo_real_usd": round(estado.get("custo_real_usd", 0.0) + gasto, 6),
        }

    def _erro_detalhado(self, erro: RespostaInvalida, ultima: dict[str, Any]) -> str:
        if ultima.get("finish_reason") == "length":
            return (
                f"resposta cortada no limite de {self.config.max_tokens_saida} tokens de saída "
                f"(finish_reason=length; {ultima.get('tokens_raciocinio', 0)} tokens gastos em "
                f"raciocínio): {erro}"
            )
        return f"{erro} (finish_reason={ultima.get('finish_reason') or 'desconhecido'})"

    def validar_resposta(self, estado: Estado) -> Estado:
        entrada = self._entrada(estado)
        faixa = self._faixa(estado)
        anteriores = estado.get("vereditos", [])
        try:
            resultado = validar_texto(estado["resposta_bruta"], entrada, estado["fontes"], faixa)
        except RespostaInvalida as erro:
            ultima = estado.get("ultima_chamada", {})
            detalhe = self._erro_detalhado(erro, ultima)
            invalidas = [
                *estado.get("respostas_invalidas", []),
                {
                    "lote": estado["lote_atual"] + 1,
                    "afirmacoes": [faixa.start, faixa.stop - 1],
                    "tentativa": estado["tentativas"],
                    "erro": detalhe,
                    **ultima,
                    "resposta": _guardavel(estado["resposta_bruta"]),
                },
            ]
            if estado["tentativas"] < MAX_TENTATIVAS:
                return {"erro_validacao": detalhe, "respostas_invalidas": invalidas}
            restantes = range(faixa.start, len(entrada.afirmacoes))
            return {
                "erro_validacao": detalhe,
                "respostas_invalidas": invalidas,
                "status": "resposta_invalida",
                "motivo": f"lote {estado['lote_atual'] + 1} de {len(estado['lotes'])}: o modelo "
                f"devolveu resposta inválida {MAX_TENTATIVAS} vezes. Último erro: {detalhe}",
                "vereditos": [
                    *anteriores,
                    *(
                        {
                            "indice": i,
                            "afirmacao": entrada.afirmacoes[i],
                            "veredito": "sem_fonte",
                            "fonte": "",
                            "trecho": "",
                            "comentario": "sem resposta válida do modelo",
                        }
                        for i in restantes
                    ),
                ],
            }
        vereditos = [*anteriores, *resultado["vereditos"]]
        sinais = [*estado.get("sinais_injecao", []), *resultado["sinais_injecao"]]
        proximo = estado["lote_atual"] + 1
        if proximo < len(estado["lotes"]):
            return {
                "vereditos": vereditos,
                "sinais_injecao": sinais,
                "lote_atual": proximo,
                "tentativas": 0,
                "erro_validacao": "",
            }
        return {
            "vereditos": vereditos,
            "sinais_injecao": sinais,
            "erro_validacao": "",
            "status": "concluido",
        }

    def registrar(self, estado: Estado) -> Estado:
        relatorio: dict[str, Any] = {
            "status": estado.get("status", "desconhecido"),
            "motivo": estado.get("motivo", ""),
            "modelo": self.config.modelo,
            "custo_estimado_usd": estado.get("custo_estimado_usd"),
            "custo_real_usd": estado.get("custo_real_usd", 0.0),
            "lotes": len(estado.get("lotes", [])),
            "chamadas": estado.get("chamadas", 0),
            "tentativas": estado.get("tentativas", 0),
            "respostas_invalidas": len(estado.get("respostas_invalidas", [])),
            "vereditos": estado.get("vereditos", []),
            "sinais_injecao": estado.get("sinais_injecao", []),
            "achados_barreira": estado.get("achados_barreira", []),
        }
        return {"relatorio": relatorio}
