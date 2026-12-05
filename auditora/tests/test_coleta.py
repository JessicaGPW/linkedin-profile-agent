from __future__ import annotations

from pathlib import Path

import pytest

from auditora.coleta import AlvoSujo, Arquivo, coletar, commit_do_alvo, prioridade, selecionar


def test_coleta_so_texto_e_pula_git_cache_e_travas(clone: Path) -> None:
    (clone / "src" / "__pycache__").mkdir()
    (clone / "src" / "__pycache__" / "app.cpython-312.pyc").write_bytes(b"\x00\x01")
    (clone / "requirements.txt").write_text("httpx==1 --hash=sha256:abc\n", "utf-8")
    (clone / "capa.png").write_bytes(b"\x89PNG")
    (clone / "binario.md").write_bytes(b"\xff\xfe\x00texto")
    caminhos = {a.caminho for a in coletar(clone)}
    assert caminhos == {".claude/settings.json", "README.md", "src/app.py", "tests/test_app.py"}


@pytest.mark.parametrize(
    "relativo",
    [
        ".conferencia-local.txt",
        ".env",
        ".env.local",
        "Profile.pdf",
        "export.zip",
        "conexoes.csv",
        ".claude/settings.local.json",
        "memoria/sessoes/2026-01-01.md",
        "memoria/secoes/titulo.md",
        "docs/auditorias/2026-01-01.md",
        "fontes/perfil.md",
    ],
)
def test_alvo_sujo_para_antes_de_ler(clone: Path, relativo: str) -> None:
    caminho = clone / relativo
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text("conteúdo que nunca pode sair", "utf-8")
    with pytest.raises(AlvoSujo) as erro:
        coletar(clone)
    assert "nunca pode sair" not in str(erro.value)


def test_env_example_e_permitido(clone: Path) -> None:
    (clone / ".env.example").write_text("OPENROUTER_API_KEY=\n", "utf-8")
    assert ".env.example" in {a.caminho for a in coletar(clone)}


def test_alvo_vazio_ou_inexistente(tmp_path: Path) -> None:
    with pytest.raises(AlvoSujo):
        coletar(tmp_path / "nao-existe")
    (tmp_path / "vazio").mkdir()
    with pytest.raises(AlvoSujo):
        coletar(tmp_path / "vazio")


def test_arquivo_grande_e_cortado(clone: Path) -> None:
    (clone / "grande.md").write_text("a" * 70_000, "utf-8")
    grande = next(a for a in coletar(clone) if a.caminho == "grande.md")
    assert len(grande.texto) < 61_000
    assert "cortado pela Auditora" in grande.texto


def test_prioridade_seguranca_primeiro_testes_por_ultimo() -> None:
    assert prioridade(".claude/settings.json") == 1
    assert prioridade(".github/workflows/ci.yml") == 1
    assert prioridade("verificadora/Dockerfile") == 1
    assert prioridade("verificadora/src/verificadora/nos.py") == 2
    assert prioridade("README.md") == 3
    assert prioridade("docs/adr/0001-x.md") == 4
    assert prioridade("docs/img/capa.svg") == 5
    assert prioridade("auditora/tests/test_x.py") == 6


def test_selecionar_respeita_orcamento_e_prioridade() -> None:
    arquivos = [
        Arquivo("tests/test_a.py", "t" * 50, 6),
        Arquivo("CLAUDE.md", "c" * 50, 1),
        Arquivo("README.md", "r" * 50, 3),
    ]
    incluidos, fora = selecionar(arquivos, 120)  # texto + caminho de cada um
    assert [a.caminho for a in incluidos] == ["CLAUDE.md", "README.md"]
    assert [a.caminho for a in fora] == ["tests/test_a.py"]


def test_commit_do_alvo(clone: Path, tmp_path: Path) -> None:
    assert commit_do_alvo(clone) == "abcdef123456"
    (clone / ".git" / "refs" / "heads" / "main").unlink()
    (clone / ".git" / "packed-refs").write_text("0123456789abcdef refs/heads/main\n", "utf-8")
    assert commit_do_alvo(clone) == "0123456789ab"
    assert commit_do_alvo(tmp_path) == ""
