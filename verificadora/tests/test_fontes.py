from pathlib import Path

import pytest

from verificadora.fontes import FonteRecusada, carregar


def test_carrega_fontes_permitidas(raizes: tuple[Path, Path]) -> None:
    projeto, repos = raizes
    textos = carregar(
        ["fontes/perfil.md", "memoria/secoes/titulo.md", "repo:meu-rag"], projeto, repos
    )
    assert set(textos) == {
        "fontes/perfil.md",
        "memoria/secoes/titulo.md",
        "repo:meu-rag",
    }


@pytest.mark.parametrize(
    "nome",
    [
        "Profile.pdf",
        ".env",
        "memoria/registro-acoes.md",
        "../projeto/.env",
        "memoria/secoes/../../.env",
        "memoria/secoes/Titulo.md",
        "repo:../projeto",
        "repo:..",
        "repo:.env/../..",
        "repo:",
        "fontes/../.env",
        "fontes/perfil.pdf",
        "fontes/sub/perfil.md",
        "/etc/passwd",
    ],
)
def test_recusa_fonte_fora_da_lista(raizes: tuple[Path, Path], nome: str) -> None:
    projeto, repos = raizes
    with pytest.raises(FonteRecusada):
        carregar([nome], projeto, repos)


def test_repositorio_nao_montado_nao_existe(raizes: tuple[Path, Path]) -> None:
    """Nome válido, mas sem linha no compose.yaml: o contêiner não enxerga o README."""
    projeto, repos = raizes
    with pytest.raises(FonteRecusada, match="não encontrado"):
        carregar(["repo:repo-privado"], projeto, repos)


def test_recusa_fonte_inexistente(raizes: tuple[Path, Path]) -> None:
    projeto, repos = raizes
    with pytest.raises(FonteRecusada, match="não encontrado"):
        carregar(["fontes/projetos.md"], projeto, repos)


def test_recusa_fonte_grande(raizes: tuple[Path, Path]) -> None:
    projeto, repos = raizes
    (projeto / "fontes/projetos.md").write_text("a" * 200_001, encoding="utf-8")
    with pytest.raises(FonteRecusada, match="maior"):
        carregar(["fontes/projetos.md"], projeto, repos)
