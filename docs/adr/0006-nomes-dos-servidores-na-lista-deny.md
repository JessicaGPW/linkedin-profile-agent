# ADR-0006: Como achar o nome exato dos servidores MCP para a lista `deny`

- **Status:** Aceito
- **Data:** 2026-12-01
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2 e 14; complementa o ADR-0005

## Contexto

O primeiro teste do bloqueio do ADR-0005 falhou: as ferramentas continuavam disponíveis. Dois motivos:

1. Uma regra `mcp__<servidor>` só bloqueia se `<servidor>` for **exatamente** o nome do servidor. Nomes "parecidos" (`mcp__Metricool`, `mcp__Grafana_Cloud`) não bloqueiam nada.
2. Conectores que vêm do claude.ai têm nomes diferentes conforme o lugar onde o Claude Code roda:

| Onde roda                                   | Como o servidor aparece                       | Prefixo das ferramentas                              |
| ------------------------------------------- | --------------------------------------------- | ---------------------------------------------------- |
| Claude Code no terminal (`claude mcp list`) | `claude.ai Metricool Social Media Management` | `mcp__claude_ai_Metricool_Social_Media_Management__` |
| Claude Code no terminal                     | `claude.ai HeyGen`                            | `mcp__claude_ai_HeyGen__`                            |
| App Claude (aba Code)                       | O mesmo conector, pelo ID dele                | `mcp__<id-do-conector>__`                            |

No terminal, espaços e pontos viram `_`. No app, o servidor é identificado pelo ID do conector, não pelo nome.

## Decisão

A lista `deny` leva **os dois formatos** de cada servidor bloqueado, para valer tanto no terminal quanto no app.

**Passo a passo para montar a sua:**

1. No terminal, na pasta do projeto: `claude mcp list`. Anote o nome de cada conector sem função (ex.: `claude.ai HeyGen`) e troque espaços e pontos por `_`, com `mcp__` na frente: `mcp__claude_ai_HeyGen`.
2. No app Claude (aba Code), peça à IA: "liste os prefixos das ferramentas MCP que têm HeyGen no nome ou na descrição". O prefixo vem como `mcp__<id>__`; use `mcp__<id>` na lista.
3. Coloque as entradas em `permissions.deny` do `.claude/settings.json`.
4. **Não versione os IDs do app num repositório público.** Eles identificam a sua conta. Use o `.claude/settings.local.json` (ignorado pelo Git) para eles.
5. Teste (abaixo). Se não passar, a trava não conta como trava.

## Como testar

| Teste                                                                             | O certo                                                        |
| --------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| No app, com o `settings.json` salvo, pedir as ferramentas com o nome do conector  | Nenhuma ferramenta achada                                      |
| No terminal, `claude -p` pedindo as ferramentas com o nome do conector            | Nenhuma ferramenta achada                                      |
| Controle: o mesmo pedido com `--setting-sources user` (sem o settings do projeto) | As ferramentas aparecem (prova que o bloqueio é o que esconde) |

Só liste as ferramentas no teste; não chame nenhuma.

## Alternativas consideradas

| Opção                                 | Prós              | Contras                                        |
| ------------------------------------- | ----------------- | ---------------------------------------------- |
| Só o formato do terminal              | Nomes legíveis    | Não bloqueia no app                            |
| Só o formato do app (ID)              | Bloqueia no app   | Não bloqueia no terminal; ID é da sua conta    |
| **Os dois formatos (escolhida)**      | Bloqueia nos dois | Mais linhas; os IDs ficam fora do repositório  |
| Desconectar os conectores globalmente | Bloqueio total    | Perde o conector em outros projetos (ADR-0004) |

## Consequências

- **Risco:** se você remover e reconectar um conector, o ID pode mudar e o bloqueio no app deixa de valer. A revisão quinzenal (regra 14, item 7) confere os prefixos de novo.
- Em conversas na nuvem, a proteção continua sendo por regra (ADR-0005).
- A conferência (`scripts/conferir.py`) acusa IDs no formato `mcp__<uuid>` em qualquer arquivo versionado.

## Explicação em linguagem simples

A lista de bloqueio procura o nome exato do aparelho, e cada lugar dá um nome diferente para o mesmo aparelho: no terminal é "claude_ai_HeyGen", no app é um código comprido. Então a lista leva os dois nomes. E o código comprido fica numa gaveta só sua, porque ele aponta para a sua conta.
