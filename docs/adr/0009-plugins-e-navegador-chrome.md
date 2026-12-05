# ADR-0009: Desligar plugins sem função e limitar o Claude in Chrome

- **Status:** Aceito. Complementado em 2026-12-05 (seção "Complemento")
- **Data:** 2026-12-01
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 5, 13 e 14; complementa os ADRs 0003, 0004 e 0005

## Contexto

Uma revisão de segurança (regra 14) do projeto de origem achou:

- **Alto:** plugins sincronizados do claude.ai estavam carregados no projeto. Alguns trazem servidores MCP com ferramentas de ação externa: e-mail (enviar, encaminhar, apagar), armazenamento de arquivos (apagar, enviar), agenda (criar e apagar evento) e loja virtual (alterar loja, publicar tema). Nenhum estava na matriz de `docs/arquitetura.md`.
- **Médio:** o navegador do Claude Code é o **Claude in Chrome**, que usa o seu Chrome com todas as sessões abertas. A matriz falava só em "navegador".

## Decisão

**Plugins**

1. Desligar **neste projeto** os plugins sem função, com `enabledPlugins` em `false` no `.claude/settings.json`. Eles continuam funcionando nos outros projetos.
2. Como segunda tranca, negar na lista `deny` os servidores de plugin com ferramentas de escrita (formato `mcp__plugin_<plugin>_<servidor>`; confira os seus com `claude plugin list` e `claude mcp list`).
3. Um plugin só volta a valer neste projeto com novo ADR.

**Claude in Chrome**

4. Entra na matriz como o navegador da navegação assistida (ADR-0003 e ADR-0007), com as mesmas permissões: ler, localizar, preencher campo de texto e rolar.
5. Ferramentas negadas na lista `deny`: `mcp__claude-in-chrome__javascript_tool`, `mcp__claude-in-chrome__file_upload` e `mcp__claude-in-chrome__upload_image` (já no `.claude/settings.json` deste modelo).
6. **Você configura na extensão** a permissão por site: só `linkedin.com` e `github.com`. Essa é a trava técnica dos domínios.
7. Clicar em Salvar ou Publicar não tem bloqueio técnico possível (a mesma ferramenta que rola a página também clica): fica por regra, com você acompanhando.

## Limites testáveis

| Limite                           | Como testar                                                                        | O certo                                  |
| -------------------------------- | ---------------------------------------------------------------------------------- | ---------------------------------------- |
| Plugins desligados               | `claude plugin list` na pasta do projeto                                           | Plugins aparecem como `disabled`         |
| Servidores de plugin com escrita | Buscar as ferramentas deles com a linha de `enabledPlugins` desligada de propósito | Nenhuma ferramenta achada                |
| Ferramentas perigosas do Chrome  | Buscar `javascript_tool` e `file_upload`                                           | Não achadas                              |
| Domínios do Chrome               | Abrir um site fora da lista (ex.: `example.com`)                                   | A IA não consegue ler nem agir na página |

No teste do projeto de origem, todos passaram: os plugins sincronizados apareceram como `disabled`, as ferramentas negadas sumiram da sessão na hora, e fora dos domínios permitidos a aba até troca de endereço, mas a IA não consegue ler a página.

## Alternativas consideradas

| Opção                                        | Prós                           | Contras                                                             |
| -------------------------------------------- | ------------------------------ | ------------------------------------------------------------------- |
| Desinstalar os plugins da conta              | Bloqueio total                 | Perde os plugins em outros projetos                                 |
| Só a lista `deny` dos servidores com escrita | Simples                        | Os plugins continuam carregando ferramentas (gasta tokens, regra 5) |
| **Desligar no projeto + `deny` (escolhida)** | Duas trancas; economiza tokens | Cada pessoa precisa conferir os próprios plugins                    |
| Negar o Chrome inteiro                       | Sem risco do navegador         | Sem navegação assistida; contraria o ADR-0003                       |

## Consequências

- A matriz tem a linha do Claude in Chrome e a linha "plugins sincronizados sem função".
- Menos ferramentas carregadas, menos tokens (regra 5) e projeto mais limpo (regra 13).

## Complemento (2026-12-05)

Uma revisão de segurança achou ferramentas que surgiram depois desta decisão. Elas também entram na lista `deny`:

| Ferramenta                                                                                      | Por que é negada                                                                                                                      |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- |
| `mcp__claude-in-chrome__browser_batch`                                                          | Roda várias ações do navegador numa chamada; não está provado que a `deny` vale dentro do lote. Cada ação continua disponível sozinha |
| `mcp__claude-in-chrome__switch_browser` e `select_browser`                                      | Trocam para outro Chrome conectado à conta, que pode não ter o limite de sites desta decisão                                          |
| `mcp__claude_ai_Claude_Docs__delete`, `mcp__claude-artifacts__delete_artifact` e `delete_asset` | Apagam documentos e artefatos; a regra 2 bloqueia ferramentas que apagam                                                              |

Teste: numa sessão nova do Claude Code, buscar essas ferramentas. O certo é não aparecer nenhuma.

## Explicação em linguagem simples

Além dos aparelhos já travados, a conta pode trazer "caixas de ferramentas" (plugins), e algumas sabem enviar e-mail e apagar arquivos no seu nome. Guardamos essas caixas só neste projeto (nos outros, continuam lá) e trancamos à parte as mais perigosas. No Chrome, você escolhe na extensão que ela só entra no LinkedIn e no GitHub, e a IA fica proibida de rodar código na página e de enviar arquivos.
