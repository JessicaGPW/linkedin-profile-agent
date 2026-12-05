"""Testes da conferência com iscas falsas. Rode: python -m unittest discover scripts"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from conferir import conferir, conferir_texto, mascarar  # noqa: E402

# As iscas são montadas em tempo de execução para a conferência do próprio
# repositório não acusar este arquivo.
ARROBA = "@"
UUID = "mcp" + "__" + "12345678-abcd-4ef0-9abc-1234567890ab"
EMAIL_ISCA = "fulana.teste" + ARROBA + "gmail.com"


def tipos(texto: str, proibidos: list[str] | None = None, permitidos: list[str] | None = None):
    return [a.tipo for a in conferir_texto("x.md", texto, proibidos or [], permitidos or [])]


class ChecagensGenericas(unittest.TestCase):
    def test_acha_email_real(self) -> None:
        self.assertEqual(tipos(f"fale com {EMAIL_ISCA}"), ["e-mail"])

    def test_ignora_email_de_exemplo(self) -> None:
        self.assertEqual(tipos("use pessoa@example.com ou n@exemplo.com"), [])

    def test_acha_telefones(self) -> None:
        for partes in (("+55 11", "91234-5678"), ("(11)", "91234-5678"), ("11 1234", "5678")):
            numero = " ".join(partes)
            with self.subTest(numero=numero):
                self.assertEqual(tipos(f"ligue {numero} hoje"), ["telefone"])

    def test_nao_confunde_versao_nem_hash(self) -> None:
        self.assertEqual(tipos("prettier@3.8.1, sha 5bc41815076e6ed6, 2026-12-05"), [])

    def test_acha_id_mcp(self) -> None:
        self.assertEqual(tipos(f'"{UUID}"'), ["ID de servidor MCP"])


class ListaLocal(unittest.TestCase):
    def test_termo_proibido_sem_diferenciar_maiusculas(self) -> None:
        self.assertEqual(tipos("Trabalho na ACME Ltda", ["acme"]), ["termo da lista local"])

    def test_trecho_permitido_e_apagado_antes(self) -> None:
        texto = "https://github.com/fulana/linkedin-profile-agent"
        self.assertEqual(tipos(texto, ["fulana"], ["github.com/fulana/linkedin-profile-agent"]), [])
        self.assertEqual(tipos("a fulana disse", ["fulana"], ["github.com/fulana/x"]), ["termo da lista local"])

    def test_mascara_nao_repete_o_dado(self) -> None:
        self.assertEqual(mascarar("segredo"), "se*****")


class RepositorioComIscas(unittest.TestCase):
    """Isca: o script tem que achar o que um commit levaria e ignorar o que o Git ignora."""

    def test_iscas_em_repositorio_temporario(self) -> None:
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            subprocess.run(["git", "init", "-q"], cwd=raiz, check=True)
            (raiz / ".gitignore").write_text(".conferencia-local.txt\nignorado.md\n", encoding="utf-8")
            (raiz / ".conferencia-local.txt").write_text("# lista\nFulana Isca\n", encoding="utf-8")
            (raiz / "novo.md").write_text(f"Fulana Isca\n{UUID}\n", encoding="utf-8")
            (raiz / "ignorado.md").write_text(EMAIL_ISCA + "\n", encoding="utf-8")
            (raiz / "img.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\xfe")

            achados, tem_lista = conferir(raiz)

            self.assertTrue(tem_lista)
            self.assertEqual(
                sorted((a.arquivo, a.tipo) for a in achados),
                [("novo.md", "ID de servidor MCP"), ("novo.md", "termo da lista local")],
            )


if __name__ == "__main__":
    unittest.main()
