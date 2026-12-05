"""Exemplos que a barreira não precisa barrar no repositório público.

A barreira é a mesma da Verificadora e barra tudo o que parece dado pessoal. No repositório
há valores que só parecem: e-mails em domínios reservados para exemplo (RFC 2606 e 6761)
e hashes hexadecimais (travas de versão), em que às vezes aparecem 11 dígitos seguidos.
Eles são apagados só na cópia que a barreira lê; o que vai para o modelo não muda.
Qualquer outro valor continua barrado: na dúvida, para.

Chaves de API e IDs MCP são procurados sempre no texto ORIGINAL: muitas chaves são
hexadecimais e sumiriam junto com os hashes.
"""

from __future__ import annotations

import re

from auditora.barreira import Achado, procurar

# Só estes tipos olham a cópia sem exemplos; os outros, o texto original.
TIPOS_COM_EXEMPLOS = frozenset({"e-mail", "CPF", "telefone"})

EMAIL_EXEMPLO = re.compile(
    r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)*"
    r"(?:example\.(?:com|org|net)|exemplo\.com|[A-Za-z0-9-]+\.invalid|users\.noreply\.github\.com)"
    r"(?!\.?[A-Za-z0-9-])",
    re.IGNORECASE,
)
HASH_HEX = re.compile(r"(?<![0-9A-Za-z])[0-9a-fA-F]{32,}(?![0-9A-Za-z])")


def apagar_exemplos(texto: str) -> str:
    """Troca exemplos por espaços do mesmo tamanho (as linhas da barreira não mudam)."""
    for padrao in (EMAIL_EXEMPLO, HASH_HEX):
        texto = padrao.sub(lambda m: " " * len(m.group()), texto)
    return texto


def procurar_sem_exemplos(textos: dict[str, str]) -> list[Achado]:
    achados: list[Achado] = []
    for onde, texto in textos.items():
        achados.extend(a for a in procurar(texto, onde) if a.tipo not in TIPOS_COM_EXEMPLOS)
        achados.extend(
            a for a in procurar(apagar_exemplos(texto), onde) if a.tipo in TIPOS_COM_EXEMPLOS
        )
    return achados
