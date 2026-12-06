"""Testes da trava do Claude Code (.claude/hooks/trava.py, ADR-0014). Só biblioteca padrão."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "trava.py"
_spec = importlib.util.spec_from_file_location("trava", HOOK)
assert _spec and _spec.loader
trava = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(trava)

NAVEGADOR = "mcp__claude-in-chrome__computer"
ENV = "." + "env"  # montado na hora, como as outras iscas


def negado(ferramenta: str, **dados: object) -> bool:
    return trava.decidir({"tool_name": ferramenta, "tool_input": dados}) is not None


class TestNavegador(unittest.TestCase):
    def test_acoes_que_agem_sao_negadas(self) -> None:
        for acao in (
            "left_click",
            "right_click",
            "double_click",
            "triple_click",
            "left_click_drag",
            "key",
            "type",
            "acao_nova_qualquer",
            "",
        ):
            with self.subTest(acao=acao):
                self.assertTrue(negado(NAVEGADOR, action=acao, tabId=1))

    def test_acoes_que_so_olham_passam(self) -> None:
        for acao in ("screenshot", "zoom", "scroll", "scroll_to", "hover", "wait"):
            with self.subTest(acao=acao):
                self.assertFalse(negado(NAVEGADOR, action=acao, tabId=1))

    def test_motivo_cita_o_linkedin(self) -> None:
        resposta = trava.decidir({"tool_name": NAVEGADOR, "tool_input": {"action": "left_click"}})
        self.assertIn("8.2", resposta["hookSpecificOutput"]["permissionDecisionReason"])

    def test_outras_ferramentas_do_navegador_seguem(self) -> None:
        self.assertFalse(negado("mcp__claude-in-chrome__form_input", ref="ref_1", value="x"))
        self.assertFalse(negado("mcp__claude-in-chrome__get_page_text", tabId=1))


class TestSegredos(unittest.TestCase):
    def test_comandos_que_leem_o_env_sao_negados(self) -> None:
        for comando in (
            f"head {ENV}",
            f"tail -n 5 {ENV}.local",
            f"python -c \"print(open('{ENV}').read())\"",
            f"grep KEY {ENV}*",
            f"Get-Content ..\\projeto\\{ENV}",
            f'docker compose --env-file "C:/x/{ENV}" run app',
            "type .conferencia-local.txt",
        ):
            with self.subTest(comando=comando):
                self.assertTrue(negado("Bash", command=comando))

    def test_exemplo_e_environ_passam(self) -> None:
        for comando in (
            f"cat {ENV}.example",
            "grep -r os.environ src",
            "python scripts/conferir.py",
            "git show HEAD:docs/adr/0016-publico-verificadora-auditora-e-conferencia-local.md",
            "git status",
            "docker compose run --rm verificadora --help",
        ):
            with self.subTest(comando=comando):
                self.assertFalse(negado("Bash", command=comando))

    def test_docker_que_mostra_ambiente_e_negado(self) -> None:
        for comando in (
            "docker inspect meu-container",
            "docker exec -it app sh",
            "docker compose -f x.yaml config",
            "printenv",
        ):
            with self.subTest(comando=comando):
                self.assertTrue(negado("Bash", command=comando))

    def test_read_e_grep(self) -> None:
        self.assertTrue(negado("Read", file_path=f"C:/projeto/{ENV}"))
        self.assertTrue(negado("Grep", pattern="KEY", path=f"./{ENV}.local"))
        self.assertTrue(negado("Read", file_path="C:/p/.conferencia-local.txt"))
        self.assertFalse(negado("Read", file_path=f"C:/p/{ENV}.example"))
        self.assertFalse(negado("Grep", pattern="env", path="src"))


class TestPropriasTravas(unittest.TestCase):
    def test_comando_nas_travas_e_negado(self) -> None:
        for comando in (
            "sed -i 's/deny//' .claude/settings.json",
            "rm .claude/hooks/trava.py",
            "echo {} > .claude\\settings.local.json",
            "git checkout -- .claude/settings.json",
            "python -c \"open('.claude/hooks/trava.py','w')\"",
        ):
            with self.subTest(comando=comando):
                self.assertTrue(negado("Bash", command=comando))

    def test_citar_as_travas_segue_livre(self) -> None:
        for comando in (
            "git add .claude/settings.json .claude/hooks/trava.py",
            "git diff .claude/settings.json",
            "git commit -F msg.txt",
            "python -m json.tool .claude/settings.json",
        ):
            with self.subTest(comando=comando):
                self.assertFalse(negado("Bash", command=comando))

    def test_palavras_soltas_nao_disparam_a_trava_do_docker(self) -> None:
        self.assertFalse(negado("Bash", command="git log --grep 'docker inspect e compose config'"))


class TestProcesso(unittest.TestCase):
    """Roda o script como o Claude Code roda: JSON na entrada padrão."""

    def rodar(self, entrada: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(  # noqa: S603 - executa só o próprio hook
            [sys.executable, str(HOOK)], input=entrada, capture_output=True, text=True, check=False
        )

    def test_nega_com_json(self) -> None:
        r = self.rodar(json.dumps({"tool_name": NAVEGADOR, "tool_input": {"action": "key"}}))
        self.assertEqual(r.returncode, 0)
        saida = json.loads(r.stdout)
        self.assertEqual(saida["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_permite_sem_saida(self) -> None:
        r = self.rodar(json.dumps({"tool_name": "Bash", "tool_input": {"command": "ls"}}))
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_entrada_ilegivel_bloqueia(self) -> None:
        for entrada in ("não é json", "[]", ""):
            with self.subTest(entrada=entrada):
                self.assertEqual(self.rodar(entrada).returncode, 2)


if __name__ == "__main__":
    unittest.main()
