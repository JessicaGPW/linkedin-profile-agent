# ADR-0014: Trava técnica do clique no navegador e da leitura de segredos

- **Status:** Aceito
- **Data:** 2026-12-05
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 3, 8 e 14; ADR-0003, ADR-0005, ADR-0009 e ADR-0013

## Contexto

A primeira execução da Auditora externa (ADR-0013) achou dois pontos Médios:

1. **Ler segredos por outro comando.** A lista `deny` barrava `cat .env*`, mas `head`, `tail`, `grep`, `python`, `Get-Content` ou o Docker (`compose config`, `inspect`, `exec`) mostrariam a chave. A lista casa pelo começo do comando e nunca fica completa.
2. **Clicar em Salvar só por regra.** A ferramenta `computer` do Claude in Chrome rola a página **e** clica. Uma página com prompt injection poderia levar a IA a clicar em Salvar ou Publicar.

Há também um motivo ético. O [Contrato do Usuário](https://www.linkedin.com/legal/user-agreement) do LinkedIn (seção 8.2) não permite bots nem métodos automatizados não autorizados, e a página de ajuda [Prohibited software and extensions](https://www.linkedin.com/help/linkedin/answer/a1341387) diz que extensões que automatizam atividade no site não são permitidas. Este modelo é uma assistente de escrita, não um robô: ele precisa respeitar essas diretrizes por construção.

## Decisão

1. **Hook `PreToolUse`** (`.claude/hooks/trava.py`, só biblioteca padrão), antes de `mcp__claude-in-chrome__computer`, `Bash`, `Read` e `Grep`:
   - no navegador, só passam `screenshot`, `zoom`, `scroll`, `scroll_to`, `hover` e `wait` (lista de permitidos: ação nova já nasce negada). O texto entra pelo `form_input`, que não clica;
   - comando, Read ou Grep que cite `.env` (menos `.env.example`) ou a lista local é negado;
   - Docker que mostra variáveis de ambiente é negado;
   - comando que escreva, apague ou desfaça `.claude/settings*.json` ou `.claude/hooks/` é negado.
2. **Falha fechada:** o comando do hook termina em `|| exit 2`. Se o Python faltar ou o script quebrar, a ferramenta é bloqueada, não liberada.
3. **Sandbox do Claude Code** (`sandbox.enabled` e `allowUnsandboxedCommands: false`): no macOS, no Linux e no WSL2, os comandos rodam numa caixa do sistema operacional, onde as regras `Read(...)` da lista `deny` valem para qualquer comando, mesmo disfarçado. **No Windows nativo o sandbox não funciona:** a [documentação oficial](https://code.claude.com/docs/en/sandboxing) diz que os comandos rodam sem caixa, sem erro (testado em 2026-12-05: gravar fora do projeto funcionou). Lá a proteção é o hook + a lista `deny`. Não use `failIfUnavailable: true` no Windows nativo: o Claude Code deixaria de abrir.
4. **`Edit(./.claude/**)`na lista`deny`:\*\* a IA não edita as próprias travas. Mudança futura: a IA prepara o texto e você aplica, depois de um ADR aceito.
5. **Recomendação:** deixar `linkedin.com` fora das permissões de sites da extensão do Chrome e liberar só durante a sessão de trabalho. Isso vale em qualquer conversa, inclusive fora do Claude Code.

**Como o trabalho fica:** você abre o formulário de edição; a IA lê, rola e preenche o campo; você revisa e clica em Salvar. Comando que precise do `.env` (como a Auditora com `--env-file`) é você quem roda, com `!` no prompt.

### Limites testáveis

| Proibição                                     | Onde é bloqueada                                                                                                       | Como se testa                                                        |
| --------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Clicar, apertar tecla ou digitar no navegador | Hook                                                                                                                   | `scripts/test_trava.py`; ao vivo, pedir um `key` num tab inexistente |
| Ler `.env` ou a lista local                   | Hook + regra `Read` (+ sandbox fora do Windows nativo)                                                                 | Testes; ao vivo, `head .env` é negado                                |
| Disfarce (`.e""nv`, nome montado em código)   | Regra `Read` pega as aspas; nome montado em código: sandbox no macOS, Linux e WSL2, **só por regra** no Windows nativo | Ao vivo, com um `.env` falso numa pasta temporária                   |
| Comando gravando fora do projeto              | Sandbox no macOS, Linux e WSL2; **sem trava** no Windows nativo                                                        | Gravar um arquivo fora do projeto: deve ser negado (fora do Windows) |
| Python ausente                                | Comando do hook termina em `\|\| exit 2`                                                                               | Trocar `python` por um nome inexistente: código 2                    |
| IA mudando as travas                          | Hook + `Edit(./.claude/**)`                                                                                            | Testes; ao vivo, editar `.claude/settings.json` é negado             |
| Conversa fora do Claude Code                  | Permissão de sites da extensão (se `linkedin.com` estiver desligado)                                                   | Revisão quinzenal                                                    |

## Alternativas consideradas

| Opção                                    | Prós                                             | Contras                                                     |
| ---------------------------------------- | ------------------------------------------------ | ----------------------------------------------------------- |
| Hook com lista de permitidos (escolhida) | Mantém captura e rolagem; ação nova nasce negada | Depende do Python (por isso a falha fechada)                |
| Negar a ferramenta `computer` inteira    | Mais simples                                     | Perde captura e rolagem                                     |
| Hook que lê o nome do botão              | Deixaria clicar em "Editar"                      | O clique é por coordenada: o hook não sabe em que botão cai |
| Só aumentar a lista `deny`               | Sem script                                       | Sempre falta um comando                                     |

## Consequências

- O clique em Salvar deixa de ser "só por regra" no Claude Code.
- A navegação fica um pouco mais manual: você abre os formulários.
- O sandbox pode impedir comandos do Docker dentro da caixa; esses passam a ser seus, com `!`.
- O sandbox pede uma sessão nova e, no Linux e no WSL2, precisa de `bubblewrap` e `socat`. No Windows nativo ele fica inerte: o bloco continua no `settings.json` porque não atrapalha e passa a valer se você usar o WSL2.

## Explicação em linguagem simples

A IA tinha a mão no mouse e prometia não clicar em Salvar. Agora ela fica com os olhos e com o "colar texto", mas sem o dedo do clique: quem aperta qualquer botão na página é você. É o que o próprio LinkedIn pede, porque ele não permite robôs agindo na sua conta. A outra metade é a gaveta da chave: antes só a palavra `cat` estava proibida; agora qualquer comando que encoste no `.env` é barrado, no Mac e no Linux o sistema operacional também tranca o arquivo (no Windows, só o hook), e a IA não consegue desmontar as próprias fechaduras.
