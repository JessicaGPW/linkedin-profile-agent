"""Lê os arquivos de texto do alvo, que precisa ser um clone limpo do repositório público.

Um clone traz só o que está no Git. Se o alvo tiver arquivos que o .gitignore esconde
(lista local de conferência, .env, PDF, export), ele é a pasta de trabalho de alguém,
não um clone, e a Auditora para sem ler nada: esses arquivos nunca podem sair do computador.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePosixPath

# Presença de qualquer um destes = alvo sujo: para tudo.
NOMES_PROIBIDOS = frozenset({".conferencia-local.txt", ".env", "settings.local.json"})
SUFIXOS_PROIBIDOS = frozenset({".pdf", ".zip", ".csv", ".key", ".pem"})
PASTAS_PROIBIDAS = (
    "memoria/sessoes",
    "memoria/secoes",
    "docs/auditorias",
    "exports",
    "fontes",
)

# Pastas que não interessam (cache, ambiente virtual, metadados do Git).
PASTAS_IGNORADAS = frozenset(
    {".git", "__pycache__", ".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"}
)
# Travas de dependências: só hashes, muito longas e sem texto para auditar.
ARQUIVOS_IGNORADOS = frozenset({"requirements.txt"})

EXTENSOES_TEXTO = frozenset(
    {".md", ".py", ".json", ".yaml", ".yml", ".toml", ".txt", ".svg", ".cfg", ".ini", ".sh"}
)
NOMES_TEXTO = frozenset(
    {"Dockerfile", "LICENSE", ".gitignore", ".gitattributes", ".prettierignore", ".dockerignore"}
)
MAX_CARACTERES_ARQUIVO = 60_000


class AlvoSujo(Exception):
    """O alvo tem arquivos que só existem na pasta de trabalho: não é um clone limpo."""


@dataclass(frozen=True)
class Arquivo:
    caminho: str  # relativo ao alvo, com "/"
    texto: str
    prioridade: int  # 1 = enviado primeiro


def _proibido(relativo: PurePosixPath) -> bool:
    nome = relativo.name
    if nome in NOMES_PROIBIDOS or relativo.suffix.lower() in SUFIXOS_PROIBIDOS:
        return True
    if nome.startswith(".env.") and nome != ".env.example":
        return True
    texto = relativo.as_posix()
    return any(texto == p or texto.startswith(p + "/") for p in PASTAS_PROIBIDAS)


def _e_texto(relativo: PurePosixPath) -> bool:
    if relativo.name in ARQUIVOS_IGNORADOS:
        return False
    return (
        relativo.suffix.lower() in EXTENSOES_TEXTO
        or relativo.name in NOMES_TEXTO
        or relativo.name == ".env.example"
    )


def prioridade(caminho: str) -> int:
    """Ordem de envio se o teto não cobre tudo: segurança primeiro, testes por último."""
    p = PurePosixPath(caminho)
    nome = p.name
    if "tests" in p.parts or nome.startswith("test_"):
        return 6
    if (
        caminho.startswith((".claude/", ".github/"))
        or nome in {"CLAUDE.md", "REGRAS.md", "compose.yaml", "Dockerfile", "conferir.py"}
        or nome in NOMES_TEXTO
        or nome == ".env.example"
    ):
        return 1
    if "src" in p.parts or p.suffix == ".py":
        return 2
    if caminho.startswith("docs/adr/"):
        return 4
    if p.suffix == ".md":
        return 3
    return 5


def coletar(raiz: Path) -> list[Arquivo]:
    """Devolve os arquivos de texto do alvo. Levanta AlvoSujo antes de ler qualquer conteúdo."""
    if not raiz.is_dir():
        raise AlvoSujo("o alvo não existe ou não é uma pasta")
    caminhos: list[tuple[PurePosixPath, Path]] = []
    for item in sorted(raiz.rglob("*")):
        relativo = PurePosixPath(item.relative_to(raiz).as_posix())
        if any(parte in PASTAS_IGNORADAS for parte in relativo.parts):
            continue
        if item.is_symlink():
            # Um link pode apontar para fora do alvo; não é seguido.
            continue
        if _proibido(relativo):
            # Só o nome do arquivo vai para a mensagem, nunca o conteúdo.
            raise AlvoSujo(
                f"o alvo tem '{relativo.as_posix()}', que não vai para o Git: "
                "use um clone limpo (git clone), não a pasta de trabalho"
            )
        if item.is_file() and _e_texto(relativo):
            caminhos.append((relativo, item))

    arquivos: list[Arquivo] = []
    for relativo, item in caminhos:
        try:
            texto = item.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue  # binário com extensão de texto
        if len(texto) > MAX_CARACTERES_ARQUIVO:
            texto = texto[:MAX_CARACTERES_ARQUIVO] + "\n[... cortado pela Auditora ...]\n"
        caminho = relativo.as_posix()
        arquivos.append(Arquivo(caminho=caminho, texto=texto, prioridade=prioridade(caminho)))
    if not arquivos:
        raise AlvoSujo("o alvo não tem nenhum arquivo de texto: confira a pasta montada")
    return arquivos


def selecionar(
    arquivos: list[Arquivo], orcamento_caracteres: int, extra_por_arquivo: int = 0
) -> tuple[list[Arquivo], list[Arquivo]]:
    """Inclui por prioridade (e, dentro dela, pelo caminho) até o orçamento acabar.

    `extra_por_arquivo` conta as marcas que vão em volta de cada arquivo no pedido.
    Devolve (incluídos em ordem alfabética, deixados de fora).
    """
    incluidos: list[Arquivo] = []
    fora: list[Arquivo] = []
    usado = 0
    for arquivo in sorted(arquivos, key=lambda a: (a.prioridade, a.caminho)):
        tamanho = len(arquivo.texto) + len(arquivo.caminho) + extra_por_arquivo
        if usado + tamanho <= orcamento_caracteres:
            incluidos.append(arquivo)
            usado += tamanho
        else:
            fora.append(arquivo)
    return sorted(incluidos, key=lambda a: a.caminho), fora


def commit_do_alvo(raiz: Path) -> str:
    """Lê o commit do clone sem rodar git (o contêiner não tem git). Vazio se não achar."""
    git = raiz / ".git"
    try:
        head = (git / "HEAD").read_text(encoding="utf-8").strip()
        if not head.startswith("ref: "):
            return head[:12]
        ref = head.removeprefix("ref: ")
        arquivo_ref = git / ref
        if arquivo_ref.is_file():
            return arquivo_ref.read_text(encoding="utf-8").strip()[:12]
        for linha in (git / "packed-refs").read_text(encoding="utf-8").splitlines():
            if linha.endswith(" " + ref):
                return linha.split()[0][:12]
    except OSError:
        pass
    return ""
