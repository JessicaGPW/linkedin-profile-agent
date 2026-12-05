# ADR-0008: O push para o GitHub só é feito por você

- **Status:** Aceito
- **Data:** 2026-12-01
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2 e 3; ajusta o item 5 do ADR-0007

## Contexto

A primeira versão do ADR-0007 colocou `Bash(git push:*)` na lista `ask` do `.claude/settings.json`, para o Claude Code pedir confirmação antes de todo push. O teste:

| Teste                                                                                   | Esperado          | Resultado               |
| --------------------------------------------------------------------------------------- | ----------------- | ----------------------- |
| `gh repo delete`, `git push --force`, `gh auth status`, `gh secret list` (lista `deny`) | Negado            | Negado                  |
| `git push --dry-run` para um remoto inexistente (lista `ask`)                           | Pedir confirmação | **Rodou sem perguntar** |

Não havia regra `allow` de push em nenhum `settings`. Causa provável, **sem confirmação**: uma liberação dada durante a sessão ou o modo automático do cliente. Pela regra 2 (ADR-0002, item 7), uma trava que falha no teste não pode ser tratada como trava.

## Decisão

1. `Bash(git push:*)` fica na lista **`deny`**. A IA não consegue dar push, nem com autorização.
2. A IA prepara o commit local, mostra o que vai subir (`git log` e `git diff --stat`) e para.
3. **Você dá o push**, digitando `! git push` no chat do Claude Code (comandos digitados por você com `!` não passam pela lista `deny`). Terminal ou GitHub Desktop também servem.
4. É o mesmo modelo do LinkedIn: a IA preenche, quem aperta o botão final é você.

## Alternativas consideradas

| Opção                                               | Prós                                             | Contras                                             |
| --------------------------------------------------- | ------------------------------------------------ | --------------------------------------------------- |
| Manter o `ask` e investigar                         | A IA continua dando push com autorização         | A trava falhou no teste; sem causa confirmada       |
| Hook `PreToolUse` que barra `git push`              | Também é técnico                                 | Mais complexo que uma linha no `deny`, mesmo efeito |
| **`deny` no push; quem dá push é você (escolhida)** | `deny` passou no teste; regra simples e testável | Você digita um comando a mais em cada push          |

## Consequências

- Teste: pedir à IA um `git push`; o certo é vir "negado".
- A regra 3 do REGRAS.md e a matriz de `docs/arquitetura.md` dizem que o push é seu.
- O comportamento do `ask` fica como achado Baixo para a revisão quinzenal (o `deny` cobre o risco).

## Explicação em linguagem simples

A trava de "perguntar antes" não perguntou no teste, então não dá para confiar nela. A trava de "proibido" funcionou em todos os testes. Então o push é proibido para a IA: ela deixa tudo pronto e mostra o que vai subir, e quem aperta o botão de enviar é você, igual ao Salvar do LinkedIn.
