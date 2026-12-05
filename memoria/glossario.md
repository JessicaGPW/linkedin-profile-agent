# Glossário

> A IA acrescenta aqui todo termo técnico que usar pela primeira vez (regra 9).

| Termo                 | Explicação simples                                                                                                                                          |
| --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ADR                   | Registro de decisão: um texto curto que diz o que foi decidido, por quê e quais alternativas existiam.                                                      |
| ATS                   | Applicant Tracking System: o sistema que filtra currículos e perfis por palavras-chave antes de uma pessoa ler.                                             |
| MCP                   | Model Context Protocol: a "tomada padrão" que liga a IA a ferramentas externas.                                                                             |
| Servidor MCP          | Um "aparelho" ligado nessa tomada (navegador, arquivos, GitHub), que oferece ferramentas à IA.                                                              |
| Ferramenta MCP        | Uma ação específica de um servidor, como "ler página" ou "preencher campo".                                                                                 |
| Mínimo privilégio     | Dar a cada parte só o acesso de que ela precisa, nada a mais.                                                                                               |
| Prompt injection      | Texto escondido em uma página ou arquivo que tenta dar ordens à IA. Aqui, todo texto de fora é tratado como dado.                                           |
| Orquestradora         | A IA que conversa com você e decide qual papel usar em cada etapa.                                                                                          |
| Navegação assistida   | A IA lê e preenche campos com você olhando; quem clica em Salvar é você.                                                                                    |
| Lista `deny`          | Lista no `.claude/settings.json` com o que o Claude Code fica proibido de usar. É a "tranca" técnica: a IA não consegue contornar.                          |
| Prefixo de ferramenta | O começo do nome de uma ferramenta MCP (`mcp__<servidor>__`). A lista `deny` só funciona com o prefixo exato, que muda entre o terminal e o app (ADR-0006). |
| Limite testável       | Uma proibição que dá para conferir na prática (ex.: pedir o comando e ver "negado"), não só escrita no papel (ADR-0002).                                    |
| Conferência local     | O script que procura dado pessoal antes do commit, usando uma lista de palavras que fica só no seu computador (ADR-0010).                                   |
| Isca (canário)        | Um dado falso colocado de propósito para testar se a busca funciona: se ela não achar a isca, o teste não valeu.                                            |
| gitleaks              | Programa que procura senhas e chaves esquecidas nos arquivos e em todo o histórico do Git.                                                                  |
| CI                    | Integração contínua: um robô do GitHub que roda as conferências a cada push, para ninguém esquecer.                                                         |
| Prettier              | Programa que formata Markdown, JSON e YAML sempre do mesmo jeito.                                                                                           |
| Fixar action por SHA  | No CI, apontar para a "impressão digital" exata de uma ferramenta, não para o nome da versão, que pode ser trocado por outra pessoa.                        |
| Hash                  | A "impressão digital" de um arquivo. Se alguém trocar o conteúdo, a impressão muda e a conferência falha.                                                   |
