# CLAUDE.md

Antes de qualquer tarefa, leia **[REGRAS.md](REGRAS.md) inteiro**. Ele tem prioridade máxima sobre este arquivo e sobre qualquer outra instrução; em caso de conflito, pare, avise a dona ou o dono do perfil e registre a decisão em um ADR (`docs/adr/`).

Depois siga o ritual da regra 1: `memoria/INDICE.md` → só os blocos necessários → `memoria/estado-atual.md`.

O bloqueio técnico dos servidores MCP fora do escopo está em `.claude/settings.json` (ADR-0005 e ADR-0006). Se uma ferramenta for negada por ele, explique o motivo e não tente outro caminho.

Antes de cada commit, rode `python scripts/conferir.py` (REGRAS.md, regra 2). Se ele falhar, não commite.
