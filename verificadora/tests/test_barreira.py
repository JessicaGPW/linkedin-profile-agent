import pytest

from verificadora.barreira import procurar

# Todos os valores abaixo são falsos, criados só para o teste. As iscas que parecem dado real
# são montadas na hora, para a conferência e o gitleaks não acusarem o próprio repositório.
DDD, NUMERO = "11", "9" + "8765-4321"
UUID = "-".join(["60f0baf4", "17d9", "4dc3", "9ae7", "20b179b600c3"])
LETRAS = "abcdefghijklmnopqrstuvwxyz"


@pytest.mark.parametrize(
    ("texto", "tipo"),
    [
        ("contato: fulana.teste@exemplo.com", "e-mail"),
        ("CPF 123.456." + "789-09", "CPF"),  # montado na hora (iscas)
        ("cpf 123456" + "78909", "CPF"),
        (f"ligue ({DDD}) {NUMERO}", "telefone"),
        (f"ligue +55 {DDD} {NUMERO}", "telefone"),
        ("chave " + "sk-or-v1-" + LETRAS + "0123", "chave de API"),
        ("token " + "ghp" + "_" + LETRAS + "0123456789", "chave de API"),
        ("AK" + "IA" + "ABCDEFGHIJKLMNOP", "chave de API"),
        ("use " + "mcp" + "__" + UUID, "ID de servidor MCP"),
    ],
)
def test_encontra_cada_padrao(texto: str, tipo: str) -> None:
    achados = procurar(texto, "proposta")
    assert tipo in {a.tipo for a in achados}


def test_texto_limpo_passa() -> None:
    texto = (
        "Engenheira de IA. Python, PostgreSQL, Docker. Desde 2026-12-03. "
        "github.com/ana-exemplo/meu-rag, 95% de acerto, 3 projetos."
    )
    assert procurar(texto, "proposta") == []


def test_achado_nao_guarda_o_valor() -> None:
    achado = procurar("linha 1\nfulana.teste@exemplo.com", "fonte x")[0]
    assert achado.como_dict() == {"tipo": "e-mail", "onde": "fonte x", "linha": "2"}
    assert "exemplo" not in str(achado.como_dict())
