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
| LangGraph             | Biblioteca Python que organiza um programa de IA como um fluxograma: cada caixa é um passo, e as setas dizem para onde ir depois (ADR-0011).                |
| Nó                    | Uma caixa do fluxograma do LangGraph: um passo com uma tarefa só (ex.: `barreira_dados_pessoais`).                                                          |
| Checkpointer          | O "caderno de atas" do LangGraph: salva o estado depois de cada nó (aqui, no PostgreSQL), para pausar, continuar e auditar.                                 |
| Thread                | Uma conferência inteira, identificada por um ID. Com o ID dá para retomar ou ver o histórico dela.                                                          |
| Interrupt             | Pausa do LangGraph: o fluxo para, fica salvo e espera uma decisão (aqui, o seu ok quando o custo passa do teto).                                            |
| Contêiner             | Uma "sala fechada" do Docker onde o programa roda, isolado do resto do computador e vendo só o que foi entregue a ele.                                      |
| Digest                | A "impressão digital" de uma imagem Docker. Se alguém trocar o conteúdo, a impressão muda e a instalação falha.                                             |
| OpenRouter            | Serviço que dá acesso, por uma única chave, a modelos de IA de várias empresas. Aqui serve para a Verificadora usar um modelo que não é o da IA principal.  |
| Tokens de raciocínio  | O "rascunho escondido" que alguns modelos escrevem antes de responder. Não aparece na resposta, mas conta no limite de tamanho e no preço (ADR-0012).       |
| `finish_reason`       | O motivo de o modelo ter parado de escrever: `stop` (terminou) ou `length` (bateu no limite e foi cortado no meio).                                         |
| Lote                  | Um pedaço da lista enviado por vez: a Verificadora manda no máximo 5 afirmações por chamada.                                                                |
| Hacker ética          | Quem tenta invadir um sistema com autorização, para achar as falhas antes de alguém mal-intencionado. Aqui é a Auditora externa.                            |
| Isca (canário)        | Um dado falso escondido de propósito. Se quem procura não acha nem a isca, a busca não valeu.                                                               |
| Proxy                 | Um "porteiro" no meio do caminho da rede. O da Auditora só deixa passar ligações para `openrouter.ai`.                                                      |
| Clone limpo           | Uma cópia do repositório feita com `git clone`: traz só o que está no Git, sem os arquivos locais ignorados.                                                |
