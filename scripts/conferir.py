"""Conferência de dados pessoais antes de cada commit (REGRAS.md, regra 2).

Duas camadas:

1. Checagens genéricas, que não revelam nada e rodam também no CI:
   e-mails, telefones e IDs de servidor MCP no formato mcp__<uuid>.
2. As suas palavras proibidas, lidas de `.conferencia-local.txt`
   (ignorado pelo Git, porque a própria lista diz quem você é).

Formato de `.conferencia-local.txt`, uma entrada por linha:

    # comentário
    Seu Nome                       -> termo proibido (maiúsculas não importam)
    !github.com/seu-usuario/repo   -> trecho permitido (apagado antes da busca)

Uso: python scripts/conferir.py [pasta]   (sai com código 1 se achar algo)
Só usa a biblioteca padrão do Python 3.10+.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ARQUIVO_LOCAL = ".conferencia-local.txt"

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Domínios reservados para exemplos (RFC 2606) e endereços técnicos sem dono.
EMAILS_PERMITIDOS = re.compile(
    r"@(example\.(com|org|net)|exemplo\.com|users\.noreply\.github\.com)$"
    r"|^noreply@anthropic\.com$",
    re.IGNORECASE,
)
# Telefone com separador, nos formatos +DD DD 9XXXX-XXXX, (DD) 9XXXX-XXXX e DD XXXX XXXX.
TELEFONE = re.compile(r"(?<![\w.])(\+\d{1,3}[\s-]?)?\(?\d{2}\)?[\s-]?9?\d{4}[\s-]\d{4}(?![\w.])")
ID_MCP = re.compile(r"mcp__[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


@dataclass(frozen=True)
class Achado:
    arquivo: str
    linha: int
    tipo: str
    trecho: str


def mascarar(texto: str) -> str:
    """Mostra só o começo do achado, para o log não repetir o dado."""
    if len(texto) <= 3:
        return "*" * len(texto)
    return texto[:2] + "*" * (len(texto) - 2)


def ler_lista_local(raiz: Path) -> tuple[list[str], list[str]]:
    caminho = raiz / ARQUIVO_LOCAL
    if not caminho.exists():
        return [], []
    proibidos: list[str] = []
    permitidos: list[str] = []
    for bruta in caminho.read_text(encoding="utf-8").splitlines():
        linha = bruta.strip()
        if not linha or linha.startswith("#"):
            continue
        if linha.startswith("!"):
            permitidos.append(linha[1:].strip())
        else:
            proibidos.append(linha)
    return proibidos, permitidos


def arquivos_do_repositorio(raiz: Path) -> list[Path]:
    """Arquivos versionados e novos ainda não ignorados (o que um commit levaria)."""
    saida = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=raiz,
        capture_output=True,
        check=True,
    ).stdout.decode("utf-8")
    return [raiz / nome for nome in saida.split("\0") if nome]


def conferir_texto(
    nome: str, texto: str, proibidos: list[str], permitidos: list[str]
) -> list[Achado]:
    achados: list[Achado] = []
    for numero, linha in enumerate(texto.splitlines(), start=1):
        limpa = linha
        for trecho in permitidos:
            limpa = re.sub(re.escape(trecho), " ", limpa, flags=re.IGNORECASE)
        for m in EMAIL.finditer(limpa):
            if not EMAILS_PERMITIDOS.search(m.group()):
                achados.append(Achado(nome, numero, "e-mail", m.group()))
        for m in TELEFONE.finditer(limpa):
            achados.append(Achado(nome, numero, "telefone", m.group().strip()))
        for m in ID_MCP.finditer(limpa):
            achados.append(Achado(nome, numero, "ID de servidor MCP", m.group()))
        minuscula = limpa.casefold()
        for termo in proibidos:
            if termo.casefold() in minuscula:
                achados.append(Achado(nome, numero, "termo da lista local", termo))
    return achados


def conferir(raiz: Path) -> tuple[list[Achado], bool]:
    proibidos, permitidos = ler_lista_local(raiz)
    achados: list[Achado] = []
    for caminho in arquivos_do_repositorio(raiz):
        if caminho.name == ARQUIVO_LOCAL or not caminho.is_file():
            continue
        try:
            texto = caminho.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binário (imagem): o gitleaks cobre segredos neles
        nome = caminho.relative_to(raiz).as_posix()
        achados.extend(conferir_texto(nome, texto, proibidos, permitidos))
    return achados, bool(proibidos)


def main(argv: list[str]) -> int:
    # Acentos legíveis também no console do Windows
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raiz = Path(argv[1] if len(argv) > 1 else ".").resolve()
    achados, tem_lista = conferir(raiz)
    if not tem_lista:
        print(
            f"Aviso: {ARQUIVO_LOCAL} não existe ou está vazio; "
            "rodando só as checagens genéricas (e-mail, telefone, IDs MCP)."
        )
    for a in achados:
        print(f"{a.arquivo}:{a.linha}: {a.tipo}: {mascarar(a.trecho)}")
    if achados:
        print(f"\n{len(achados)} achado(s). Não commite antes de corrigir.")
        return 1
    print("Conferência limpa.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
