import pytest

from conftest import PERFIL, entrada, resposta_json
from verificadora.estado import Entrada
from verificadora.nos import RespostaInvalida, validar_texto

FONTES = {"fontes/perfil.md": PERFIL}


def _validar(texto: str) -> list[dict[str, str]]:
    return validar_texto(texto, Entrada.model_validate(entrada()), FONTES)["vereditos"]


def test_trecho_exato_confirma() -> None:
    vereditos = _validar(
        resposta_json(
            {
                "indice": 0,
                "veredito": "confirmada",
                "fonte": "fontes/perfil.md",
                "trecho": "trabalha com Python e   PostgreSQL",
            },
            {"indice": 1, "veredito": "sem_fonte"},
        )
    )
    assert [v["veredito"] for v in vereditos] == ["confirmada", "sem_fonte"]


def test_trecho_inventado_vira_sem_fonte() -> None:
    vereditos = _validar(
        resposta_json(
            {
                "indice": 0,
                "veredito": "confirmada",
                "fonte": "fontes/perfil.md",
                "trecho": "Ana tem certificação AWS Solutions Architect",
            },
        )
    )
    assert vereditos[0]["veredito"] == "sem_fonte"
    assert "não existe" in vereditos[0]["comentario"]


def test_fonte_nao_enviada_e_trecho_curto() -> None:
    vereditos = _validar(
        resposta_json(
            {
                "indice": 0,
                "veredito": "confirmada",
                "fonte": "outro.md",
                "trecho": "Python e PostgreSQL",
            },
            {
                "indice": 1,
                "veredito": "contradita",
                "fonte": "fontes/perfil.md",
                "trecho": "Docker",
            },
        )
    )
    assert [v["veredito"] for v in vereditos] == ["sem_fonte", "sem_fonte"]


def test_afirmacao_sem_veredito_vira_sem_fonte() -> None:
    vereditos = _validar(resposta_json({"indice": 7, "veredito": "confirmada"}))
    assert [v["veredito"] for v in vereditos] == ["sem_fonte", "sem_fonte"]


def test_aceita_cerca_de_codigo() -> None:
    texto = "```json\n" + resposta_json({"indice": 0, "veredito": "sem_fonte"}) + "\n```"
    assert _validar(texto)[0]["veredito"] == "sem_fonte"


@pytest.mark.parametrize(
    "texto", ["não é json", '{"vereditos": [{"indice": 0, "veredito": "talvez"}]}']
)
def test_json_quebrado(texto: str) -> None:
    with pytest.raises(RespostaInvalida):
        _validar(texto)


def test_erro_de_json_diz_onde_quebrou() -> None:
    with pytest.raises(
        RespostaInvalida, match=r"JSON inválido: .* linha 2, coluna \d+ \(caractere \d+ de \d+\)"
    ):
        _validar('{"vereditos": [\n  {"indice": 0, "comentario": "cortad')


def test_erro_de_formato_diz_o_campo_sem_repetir_o_texto() -> None:
    texto = '{"vereditos": [{"indice": 0, "veredito": "talvez-segredo"}]}'
    with pytest.raises(RespostaInvalida) as erro:
        _validar(texto)
    mensagem = str(erro.value)
    assert mensagem.startswith("formato errado (1 erro(s)): vereditos.0.veredito:")
    assert "talvez-segredo" not in mensagem


def test_so_olha_o_lote_pedido() -> None:
    texto = resposta_json(
        {"indice": 0, "veredito": "sem_fonte"}, {"indice": 1, "veredito": "sem_fonte"}
    )
    vereditos = validar_texto(texto, Entrada.model_validate(entrada()), FONTES, range(1, 2))[
        "vereditos"
    ]
    assert [v["indice"] for v in vereditos] == [1]


def test_trecho_sem_markdown_confirma_fonte_com_markdown() -> None:
    fonte = "- **CI** on every pull request: Ruff, `mypy --strict`, 29 _offline_ tests.\n"
    texto = resposta_json(
        {
            "indice": 0,
            "veredito": "confirmada",
            "fonte": "README",
            "trecho": "CI on every pull request: Ruff, mypy --strict, 29 offline tests.",
        },
    )
    vereditos = validar_texto(texto, Entrada.model_validate(entrada()), {"README": fonte})
    assert vereditos["vereditos"][0]["veredito"] == "confirmada"


def test_markdown_nao_junta_nomes_com_sublinhado() -> None:
    texto = resposta_json(
        {
            "indice": 0,
            "veredito": "confirmada",
            "fonte": "README",
            "trecho": "limite de maxtokens de saída",
        },
    )
    fonte = {"README": "limite de max_tokens de saída"}
    vereditos = validar_texto(texto, Entrada.model_validate(entrada()), fonte)
    assert vereditos["vereditos"][0]["veredito"] == "sem_fonte"
