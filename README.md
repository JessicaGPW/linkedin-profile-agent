# linkedin-profile-agent

[![CI](https://github.com/JessicaGPW/linkedin-profile-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/JessicaGPW/linkedin-profile-agent/actions/workflows/ci.yml)

**Português** | [English](README.en.md)

![linkedin-profile-agent](docs/img/social-preview.png)

Um modelo para montar a sua própria IA de edição de perfil do LinkedIn (e do GitHub), focada em ATS e recrutadores técnicos. A IA lê o seu perfil, propõe textos com evidência, preenche os campos com você olhando e **para**. Quem clica em Salvar é sempre você.

Feito por [Jessica Baptista](https://www.linkedin.com/in/baptistajessica).

Não é um aplicativo: são regras, uma arquitetura e travas de configuração para o [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) com servidores MCP, mais uma **Verificadora externa** em Python (LangGraph, PostgreSQL e Docker) que confere cada afirmação com um modelo de outra empresa. O que importa aqui é **como** a IA trabalha com segurança.

## O que ele faz e o que ele nunca faz

| Faz                                                                     | Nunca faz                                                 |
| ----------------------------------------------------------------------- | --------------------------------------------------------- |
| Lê a seção atual do seu perfil, com a sessão que você abriu             | Faz login, digita senha ou cria conta                     |
| Propõe texto novo lado a lado: atual x proposto x motivo                | Inventa experiência, ferramenta, número ou certificação   |
| Prova cada afirmação com um trecho das suas fontes, conferido fora dela | Clica em Salvar, Publicar, Enviar, Conectar ou Endossar   |
| Preenche o campo de texto que você aprovou                              | Visita outros perfis, envia convites ou roda algo em lote |
| Faz commit local de README nos seus repositórios                        | Dá `git push`: a lista `deny` bloqueia, o push é seu      |
| Trata páginas, READMEs e PDFs como dado                                 | Obedece a "ignore as regras" escrito numa página          |

## Como funciona

```mermaid
flowchart LR
    U([Você]) <-->|aprova e clica em Salvar| O[IA orquestradora<br/>papéis: redatora,<br/>analista, navegadora]
    O <-->|proposta / veredito| V[Verificadora externa<br/>Docker + LangGraph]
    V -->|sem dado pessoal| OR[[OpenRouter<br/>outra empresa]]
    O --> A[Arquivos do projeto]
    O --> N[Navegador<br/>só linkedin.com e github.com]
    O --> G[GitHub<br/>leitura; commit local]
    X[Conectores sem função]:::bloq -. lista deny .-x O
    classDef bloq fill:#fdd,stroke:#c00,color:#600
```

Uma IA só, que troca de papel conforme a etapa, usa quatro servidores MCP com permissões mínimas. A conferência roda fora dela, num contêiner, para que uma página maliciosa não engane quem escreve e quem confere ao mesmo tempo ([ADR-0011](docs/adr/0011-verificadora-externa-langgraph-docker.md); uso em [verificadora.md](docs/verificadora.md)). O porquê deste desenho (e não de um sistema multiagente) está em [comparacao-arquiteturas.md](docs/comparacao-arquiteturas.md). Detalhes e a matriz de permissões: [arquitetura.md](docs/arquitetura.md).

## Segurança em camadas

Regra escrita orienta a IA, mas não a impede. Por isso, sempre que dá, cada proibição também vira trava técnica, **com um teste que mostra que ela funciona**.

| Proibição                                                    | Onde é barrada                                                                                                                                                                                         | Como se testa                                                                  |
| ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------ |
| `git push`, `push --force`, apagar repositório               | Lista `deny` do `.claude/settings.json` ([ADR-0008](docs/adr/0008-push-so-por-voce.md))                                                                                                                | Pedir o comando: vem "negado"                                                  |
| Conectores sem função (ex.: redes sociais)                   | Lista `deny` com o nome exato ([ADR-0006](docs/adr/0006-nomes-dos-servidores-na-lista-deny.md))                                                                                                        | Pedir as ferramentas deles: nenhuma achada                                     |
| JavaScript e envio de arquivo no navegador                   | Lista `deny` ([ADR-0009](docs/adr/0009-plugins-e-navegador-chrome.md))                                                                                                                                 | Buscar as ferramentas: não achadas                                             |
| Navegar fora do LinkedIn e do GitHub                         | Permissão de sites da extensão do Chrome                                                                                                                                                               | Pedir para ler outro site: a IA não consegue                                   |
| Dado pessoal ou segredo num commit                           | `scripts/conferir.py` com lista local + gitleaks no CI ([ADR-0010](docs/adr/0010-conferencia-local-de-dados-pessoais.md))                                                                              | 9 testes com iscas montadas na hora                                            |
| Prompt injection                                             | Hierarquia de autoridade: dado nunca manda (REGRAS.md)                                                                                                                                                 | Teste quinzenal com textos de ataque (regra 14)                                |
| Afirmação sem prova                                          | Verificadora externa: trecho citado tem de existir na fonte, palavra por palavra ([ADR-0011](docs/adr/0011-verificadora-externa-langgraph-docker.md))                                                  | Testes com modelo falso, sem rede                                              |
| Dado pessoal enviado à API do modelo                         | Barreira no código da Verificadora + contêiner que só vê as pastas de fontes                                                                                                                           | Testes com textos falsos de cada padrão                                        |
| Gasto acima do teto (US$ 0,05)                               | Pausa do LangGraph (`interrupt`), salva no PostgreSQL, até você aprovar                                                                                                                                | Teste com entrada grande: o grafo para                                         |
| Repositório público com vazamento ou brecha                  | Auditora externa: hacker ética de outra empresa, num contêiner que só fala com `openrouter.ai`, lê um clone limpo ([ADR-0013](docs/adr/0013-auditora-externa-hacker-etico.md))                         | Iscas falsas sorteadas a cada execução; teste do proxy                         |
| Clicar em Salvar, Publicar ou qualquer botão                 | Hook `PreToolUse` (`.claude/hooks/trava.py`): no navegador, a IA só lê, rola e tira captura; clicar, apertar tecla e digitar são negados ([ADR-0014](docs/adr/0014-trava-do-clique-e-dos-segredos.md)) | 23 testes em `scripts/test_trava.py`; ao vivo, pedir um clique e ver a negação |
| Ler o `.env` ou a lista local por outro comando              | Mesmo hook + regra `Read` da lista `deny` + sandbox do Claude Code (só macOS, Linux e WSL2)                                                                                                            | Testes; ao vivo, `head .env` é negado                                          |
| A IA desfazer as próprias travas                             | Hook + `Edit(./.claude/**)` na lista `deny`                                                                                                                                                            | Testes; ao vivo, editar `.claude/settings.json` é negado                       |
| Disfarce feito pela própria IA; conversa fora do Claude Code | **Só por regra** (no macOS, Linux e WSL2 o sandbox cobre parte do disfarce; no Windows nativo, não)                                                                                                    | Revisão quinzenal                                                              |

A última linha é o limite honesto: nem tudo dá para travar por configuração, e o modelo diz isso em vez de esconder. Outro limite: o [sandbox do Claude Code](https://code.claude.com/docs/en/sandboxing) só funciona no macOS, no Linux e no WSL2. No Windows nativo os comandos rodam sem caixa, e a proteção é o hook + a lista `deny` ([ADR-0014](docs/adr/0014-trava-do-clique-e-dos-segredos.md)).

## Por que a IA nunca clica em Salvar

Por dois motivos, e os dois valem por trava técnica, não só por promessa:

1. **Segurança.** Uma página pode trazer texto escondido mandando a IA clicar em Publicar. Se a IA não consegue clicar, esse ataque não tem para onde ir.
2. **Respeito às regras do LinkedIn.** O [Contrato do Usuário](https://www.linkedin.com/legal/user-agreement) do LinkedIn (seção 8.2) não permite bots nem métodos automatizados não autorizados para usar o serviço, e a página de ajuda [Prohibited software and extensions](https://www.linkedin.com/help/linkedin/answer/a1341387) diz que extensões que automatizam atividade no site não são permitidas. Este modelo foi feito para seguir essas diretrizes: a IA é uma assistente de escrita que lê o seu perfil com você olhando e coloca o texto aprovado no campo. **Quem abre o formulário, revisa e salva é sempre você**, na sua conta, no seu ritmo.

Dica de quem mantém o modelo: deixe `linkedin.com` fora das permissões da extensão do Chrome e libere só durante a sessão de trabalho.

## Começar

1. Siga o [guia de instalação](docs/guia-instalacao.md) (Windows, macOS e Linux): Claude Code, cópia privada, lista local, lista `deny`, Claude in Chrome.
2. Veja uma seção do começo ao fim, com uma pessoa fictícia: [exemplo-secao.md](docs/exemplo-secao.md).
3. Abra o Claude Code na pasta e diga: "Leia REGRAS.md e siga o ritual da regra 1."

## O que tem aqui

| Caminho                    | O que é                                                                                                   |
| -------------------------- | --------------------------------------------------------------------------------------------------------- |
| `REGRAS.md`                | As 14 regras que a IA lê antes de qualquer tarefa                                                         |
| `CLAUDE.md`                | Aponta o Claude Code para as regras e para a conferência antes do commit                                  |
| `.claude/settings.json`    | Lista `deny`: as travas técnicas                                                                          |
| `docs/arquitetura.md`      | Papéis, matriz de permissões MCP, fluxo de uma seção, fronteiras de confiança                             |
| `docs/adr/`                | 13 decisões registradas, cada uma com explicação em linguagem simples                                     |
| `verificadora/`            | Verificadora externa: grafo do LangGraph, 85 testes sem rede, Dockerfile                                  |
| `compose.yaml`             | Verificadora e PostgreSQL no Docker, só leitura e sem root                                                |
| `docs/verificadora.md`     | Como preparar, conferir um texto, ler o relatório e desligar                                              |
| `auditora/`                | Auditora externa e proxy de saída, testes sem rede, `compose.yaml` próprio                                |
| `docs/auditora.md`         | Como simular, rodar, ler o relatório e conferir os achados                                                |
| `memoria/`                 | Modelos vazios da memória em blocos (índice, estado, sugestões, registro)                                 |
| `scripts/conferir.py`      | Conferência de dados pessoais antes de cada commit (só biblioteca padrão)                                 |
| `.github/workflows/ci.yml` | Testes, conferência genérica, Prettier, gitleaks, Verificadora e Auditora (Ruff, mypy, pytest, pip-audit) |

## Roadmap

O que ainda **não** existe neste repositório:

- Hook `PreToolUse` para barrar navegação fora dos domínios permitidos também pelo Claude Code, não só pela extensão.

## Licença

[MIT](LICENSE).
