"""Trava técnica do Claude Code (hook PreToolUse, ADR-0014).

Roda antes de cada ferramenta listada no `matcher` do `.claude/settings.json` e nega:

1. no navegador (Claude in Chrome), toda ação que clica, arrasta, aperta tecla ou digita.
   A IA lê, rola, aponta e tira captura; o texto entra pelo `form_input`; quem clica em
   Salvar, Publicar ou Enviar é sempre você. Além da segurança, o LinkedIn não permite
   automação de atividade (Contrato do Usuário, seção 8.2);
2. leitura do `.env` e da lista local de conferência por comando, Read ou Grep;
3. comandos do Docker que mostram variáveis de ambiente (onde mora a chave da API);
4. comando que escreva, apague ou desfaça as próprias travas (`.claude/settings*.json`
   e `.claude/hooks/`). Citar o caminho (git add, git diff, cat) segue livre.

Na dúvida, nega: entrada ilegível ou erro inesperado também bloqueia (código 2).
Só usa a biblioteca padrão do Python.
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

FERRAMENTA_NAVEGADOR = "mcp__claude-in-chrome__computer"
# Ações que só olham ou movem a vista. Qualquer outra (inclusive nova) é negada.
ACOES_PERMITIDAS = frozenset({"screenshot", "zoom", "scroll", "scroll_to", "hover", "wait"})

# ".env", ".env.local", ".env*"; não pega ".env.example" nem "os.environ".
ENV = re.compile(r"\.env(?![A-Za-z0-9_])(?!\.example(?![A-Za-z0-9_.]))")
# Só o arquivo da lista (".conferencia-local.txt"), não nomes que contenham a expressão.
LISTA_LOCAL = re.compile(r"\.conferencia-local", re.IGNORECASE)

# Início de um comando: começo da linha ou depois de ; & | ( e espaços.
_INICIO = r"(?:^|[;&|(]\s*)"
DOCKER_MOSTRA_AMBIENTE = re.compile(
    _INICIO + r"(?:docker\s+(?:container\s+)?(?:inspect|exec)\b"
    r"|docker[\s-]+compose\b[^;&|]*\sconfig\b|printenv\b)",
    re.IGNORECASE | re.MULTILINE,
)

# Comando que escreve, apaga ou desfaz. Junto com o caminho das travas, é negado.
# Editar pelas ferramentas Edit/Write fica na lista deny (Edit(./.claude/**)).
ESCREVE = re.compile(
    r"\bsed\b[^;&|]*\s-i|>|\btee\b|\b(?:rm|mv|cp|del|move|copy|ren|truncate)\b"
    r"|Set-Content|Add-Content|Out-File|Remove-Item|Move-Item|Copy-Item|Rename-Item"
    r"|\bgit\s+(?:checkout|restore|reset|rm|mv|stash|clean)\b|open\([^)]*['\"][wa]",
    re.IGNORECASE,
)
PROPRIAS_TRAVAS = re.compile(r"\.claude[\\/]+(?:settings[^\\/\s\"']*\.json|hooks)", re.IGNORECASE)


def _negar(motivo: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": motivo,
        }
    }


def _segredo(texto: str) -> str | None:
    if ENV.search(texto):
        return "arquivo .env (segredos)"
    if LISTA_LOCAL.search(texto):
        return "lista local de conferência"
    return None


def decidir(entrada: dict[str, Any]) -> dict[str, Any] | None:
    """Devolve a resposta de negação, ou None para deixar a ferramenta seguir."""
    ferramenta = str(entrada.get("tool_name", ""))
    dados = entrada.get("tool_input") or {}
    if not isinstance(dados, dict):
        return _negar("Trava: entrada da ferramenta em formato inesperado.")

    if ferramenta == FERRAMENTA_NAVEGADOR:
        acao = str(dados.get("action", ""))
        if acao in ACOES_PERMITIDAS:
            return None
        return _negar(
            f"Trava: a ação '{acao}' no navegador está bloqueada (ADR-0014). A IA só lê, rola "
            "e preenche campos com form_input; quem clica, inclusive em Salvar, é você. "
            "O LinkedIn também não permite automação de atividade (Contrato do Usuário, 8.2)."
        )

    if ferramenta == "Bash":
        comando = str(dados.get("command", ""))
        if alvo := _segredo(comando):
            return _negar(
                f"Trava: comando que cita {alvo} está bloqueado (ADR-0014). Se precisar rodar "
                "algo com o .env (ex.: --env-file), quem roda é você, com '!' no prompt."
            )
        if DOCKER_MOSTRA_AMBIENTE.search(comando):
            return _negar(
                "Trava: comandos do Docker que mostram variáveis de ambiente (inspect, exec, "
                "compose config, printenv) estão bloqueados (ADR-0014)."
            )
        if PROPRIAS_TRAVAS.search(comando) and ESCREVE.search(comando):
            return _negar(
                "Trava: a IA não mexe nas próprias travas por comando (ADR-0014). Mudança na "
                "lista deny ou nos hooks é feita por você, depois de um ADR aceito."
            )
        return None

    if ferramenta in {"Read", "Grep"}:
        campos = " ".join(str(dados.get(c, "")) for c in ("file_path", "path", "glob"))
        if alvo := _segredo(campos):
            return _negar(f"Trava: leitura de {alvo} está bloqueada (ADR-0014).")
        return None

    return None


def main() -> int:
    try:
        entrada = json.load(sys.stdin)
        if not isinstance(entrada, dict):
            raise ValueError("entrada não é um objeto JSON")
        resposta = decidir(entrada)
    except Exception as erro:  # noqa: BLE001 - na dúvida, nega
        print(f"Trava: erro ao ler a entrada ({type(erro).__name__}); bloqueado.".encode(
            "ascii", "replace").decode(), file=sys.stderr)
        return 2
    if resposta is not None:
        # ensure_ascii: acentos viram \uXXXX e o JSON não se corrompe no console do Windows.
        print(json.dumps(resposta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
