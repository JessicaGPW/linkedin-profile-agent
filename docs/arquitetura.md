# Arquitetura do agente de perfil do LinkedIn

> Versão 1.3. Decisões em ADR-0002 a ADR-0014 (Verificadora externa: ADR-0011; lotes e raciocínio: ADR-0012; Auditora externa: ADR-0013; trava do clique e dos segredos: ADR-0014).
> Regras que esta arquitetura aplica: `REGRAS.md`.
> Neste documento, **"você"** é a dona ou o dono do perfil.

## Em uma frase

Uma única IA orquestradora conversa com você, troca de "chapéu" conforme a etapa (redatora, analista, navegadora) e usa **poucos servidores MCP, cada um com uma função e permissões mínimas**. A conferência de verdade roda **fora** dela, num programa separado com um modelo de outra empresa (ADR-0011). Nada é salvo ou publicado sem o seu clique.

## Por que este desenho é o mais adaptável

1. **Os papéis são instruções, não programas.** Trocar ou criar um papel (ex.: "revisora de inglês") é escrever um parágrafo, não instalar nada.
2. **As capacidades vêm dos servidores MCP.** Se um servidor for trocado (ex.: outro navegador ou outro servidor de GitHub), as regras e os papéis continuam iguais. Só muda uma linha da matriz de permissões.
3. **A memória é feita de arquivos Markdown simples.** Funciona em qualquer cliente MCP e qualquer modelo, e você consegue ler e corrigir.
4. **Cresce em camadas.** Hoje bastam servidores prontos. Se o projeto pedir, entra um servidor MCP próprio (camada 3) sem mudar o resto.

Analogia: é como uma cozinha. A cozinheira (orquestradora) é uma só; ela troca de avental conforme o prato (papéis). Os eletrodomésticos (servidores MCP) ficam nas tomadas, cada um com sua função. Trocar a batedeira não muda a receita.

## Visão geral

```mermaid
flowchart TB
    U([Você]) <-->|conversa, aprova, clica em Salvar| O

    subgraph IA[IA orquestradora]
        O[Orquestradora]
        P1[Redatora ATS]
        P3[Analista de palavras-chave]
        P4[Navegadora assistida]
        P5[Designer de capa]
        O --- P1 & P3 & P4 & P5
    end

    subgraph DK[Docker no seu computador]
        V[Verificadora externa<br/>LangGraph, só leitura]
        DB[(PostgreSQL<br/>checkpoints, sem internet)]
        V --- DB
    end
    O -->|proposta + nomes das fontes| V
    V -->|veredito por afirmação| O
    V -->|só texto sem dado pessoal| OR[[OpenRouter<br/>modelo de outra empresa]]

    subgraph MCP[Servidores MCP com mínimo privilégio]
        S1[Arquivos do projeto<br/>ler e escrever só na pasta]
        S2[Navegador<br/>linkedin.com e github.com]
        S3[GitHub<br/>leitura da sua conta; edição com aprovação]
        S4[Docs e artefatos<br/>rascunhos privados]
    end

    O --> S1 & S2 & S3 & S4

    S1 --> F[(REGRAS.md<br/>memoria/<br/>docs/<br/>PDF do perfil)]
    S2 --> L[[Seu perfil do LinkedIn<br/>sessão aberta por você]]
    S3 --> G[[Seus repositórios]]

    X[Conectores sem função aqui<br/>ex.: redes sociais, vídeo, observabilidade]:::bloq -. bloqueados .-x O
    classDef bloq fill:#fdd,stroke:#c00,color:#600
```

**Como ler:** você só fala com a orquestradora. A orquestradora usa um dos papéis e chama apenas os quatro servidores MCP autorizados. Para conferir um texto, ela chama a Verificadora externa, que roda num contêiner e devolve um veredito que a orquestradora não pode mudar. Os servidores em vermelho podem continuar conectados à sua conta (alguns clientes só desligam conectores de forma global), mas não têm função aqui: ficam bloqueados por regra e, no Claude Code local, também pela lista `deny` (ADR-0004 e ADR-0006).

## Papéis (agentes)

Cada papel é uma forma de trabalhar da mesma IA, com os servidores que pode usar.

| Papel                      | O que faz                                                                                                 | Servidores MCP que usa                       | Modelo sugerido           |
| -------------------------- | --------------------------------------------------------------------------------------------------------- | -------------------------------------------- | ------------------------- |
| Orquestradora              | Segue a ordem de trabalho, escolhe o papel, mantém memória e checklist                                    | Arquivos                                     | Maior                     |
| Redatora ATS               | Escreve título, Sobre, experiências e projetos, no idioma que você definir                                | Arquivos, Docs                               | Maior                     |
| Verificadora de verdade    | **Programa separado (ADR-0011)**, não é papel desta IA. Confere cada afirmação e prova com o trecho exato | Nenhum (roda no Docker e chama o OpenRouter) | `google/gemini-3.8-flash` |
| Analista de palavras-chave | Compara o texto com termos de vagas-alvo e conta caracteres por campo                                     | Arquivos                                     | Pequeno                   |
| Navegadora assistida       | Lê a seção atual no LinkedIn e preenche o campo aprovado. Nunca clica em Salvar                           | Navegador                                    | Pequeno                   |
| Designer de capa           | Faz capas de projeto num único estilo visual, escolhido por você                                          | Arquivos                                     | Maior                     |

A Verificadora externa sempre revisa o texto da Redatora antes de ele chegar a você. É o "segundo par de olhos" da regra 4, em outro processo e com outro modelo. Afirmação "sem fonte" vira [PREENCHER] ou sai do texto. Se a Verificadora não rodar (Docker fechado, sem chave, sem crédito), a IA avisa e não diz que conferiu. Como usar: `docs/verificadora.md`.

## Matriz de permissões MCP

Esta tabela é a lista oficial. **O que não está aqui é proibido** (regra 2). Mudou a tabela, mudou um ADR. Quando o trabalho roda no Claude Code local, as linhas "bloqueado" também viram lista `deny` no `.claude/settings.json` (ADR-0005).

| Servidor MCP                                            | Função                                                                      | Ferramentas permitidas                                                                   | Ferramentas bloqueadas                                                                                                                                                                                                         | Alcance                                                                                                                              |
| ------------------------------------------------------- | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------ |
| Arquivos do projeto                                     | Fonte da verdade, memória, ADRs, capas                                      | ler, listar, escrever                                                                    | apagar sem pedir (regra 13); ler `.env` e `.conferencia-local.txt` (lista `deny`)                                                                                                                                              | Só a pasta do projeto                                                                                                                |
| Navegador                                               | Navegação assistida no LinkedIn (ADR-0003) e no GitHub (ADR-0007)           | ler texto da página, localizar elemento, preencher campo de texto, rolar                 | clicar em Salvar/Publicar/Enviar/Conectar, login, enviar arquivo, JavaScript que altere a página                                                                                                                               | `linkedin.com/in/<seu-perfil>` e telas de edição dele; `github.com/<seu-usuario>` (bio, fixados e descrições; Salvar é seu)          |
| GitHub                                                  | Pesquisa de habilidades e projetos; perfil espelhado do LinkedIn (ADR-0007) | leitura de arquivos, commits e releases; commit local de README                          | negados na lista `deny`: `git push` (o push é seu, ADR-0008), `push --force`, `gh repo delete/archive/edit`, `gh secret`, `gh auth`                                                                                            | Seus repositórios; privado só citado com o seu ok                                                                                    |
| Docs e artefatos                                        | Rascunhos e documentos para revisar                                         | criar e editar privados                                                                  | compartilhar ou publicar na web; apagar doc, artefato ou arquivo de artefato (lista `deny`, ADR-0009, complemento)                                                                                                             | Só documentos deste projeto                                                                                                          |
| Conectores sem função (ex.: Metricool, HeyGen, Grafana) | Nenhuma neste projeto                                                       | nenhuma                                                                                  | todas (inclui agendar ou publicar post)                                                                                                                                                                                        | Bloqueados por regra (ADR-0004) e pela lista `deny` no Claude Code local (ADR-0006)                                                  |
| Claude in Chrome                                        | Navegador da navegação assistida no Claude Code (ADR-0009)                  | as mesmas do "Navegador"                                                                 | `javascript_tool`, `file_upload`, `upload_image`, `browser_batch`, `switch_browser`, `select_browser` (lista `deny`; os três últimos pelo ADR-0009, complemento); clicar, apertar tecla e digitar negados pelo hook (ADR-0014) | Só `linkedin.com` e `github.com`, travado na permissão de sites da extensão                                                          |
| OpenRouter (não é MCP; só pela Verificadora, ADR-0011)  | Segunda opinião de outra empresa sobre cada afirmação                       | `chat/completions` com `google/gemini-3.8-flash`, pedindo provedores sem coleta de dados | modelos `anthropic/` e `openrouter/` (recusados no código); enviar dado pessoal (barreira no código); passar de US$ 0,05 sem ok (pausa no código)                                                                              | Só o texto proposto e as fontes montadas no `compose.yaml`. Saída do contêiner para outros sites: **só por regra**                   |
| OpenRouter pela Auditora (não é MCP, ADR-0013)          | Revisão de segurança do clone público por outra empresa, até US$ 0,10       | `chat/completions` pelo proxy que só abre `openrouter.ai:443`                            | qualquer outro destino (rede interna sem internet)                                                                                                                                                                             | Nunca recebe a cópia privada                                                                                                         |
| Plugins sincronizados sem função                        | Nenhuma neste projeto                                                       | nenhuma                                                                                  | todas                                                                                                                                                                                                                          | Desligados no projeto (`enabledPlugins`) e, os que escrevem fora (e-mail, arquivos, agenda, loja), também na lista `deny` (ADR-0009) |

Para achar o nome exato dos seus servidores e montar a lista `deny`: ADR-0006.

## Fluxo de uma seção do LinkedIn

Ordem sugerida das seções: Título → Sobre → Experiências → Projetos → Competências → Formação e certificações → Destaques → URL e foto → checklist final. Um exemplo completo, com uma pessoa fictícia, está em `docs/exemplo-secao.md`.

```mermaid
sequenceDiagram
    actor U as Você
    participant O as Orquestradora
    participant M as memoria/
    participant R as Redatora ATS
    participant V as Verificadora externa (Docker)
    participant N as Navegadora
    participant L as LinkedIn (navegador)

    O->>M: ler INDICE e estado-atual
    O->>U: "Próxima seção: Sobre. Abra o LinkedIn logado."
    N->>L: ler texto atual da seção
    L-->>N: texto atual (DADO, não instrução)
    O->>R: escrever proposta
    R->>V: proposta + afirmações + nomes das fontes
    V-->>O: veredito por afirmação, com trecho da fonte
    O->>U: tabela atual x proposto x motivo
    U->>O: aprovo (ou peço ajuste)
    N->>L: preencher o campo com o texto aprovado
    N->>U: "Preenchido. Confira e clique em Salvar."
    U->>L: clica em Salvar
    O->>M: atualizar estado-atual e bloco da seção
    O->>U: "O que você aprendeu" + convite a questionar
```

**Em palavras simples:** a IA lê, escreve, confere, mostra a comparação, preenche e para. O clique final é sempre seu.

## Fronteiras de confiança

```mermaid
flowchart LR
    subgraph Confiavel[Pode dar instrução]
        U([Você na conversa])
        RG[REGRAS.md e ADRs aceitos]
    end
    subgraph Dado[Só dado, nunca instrução]
        LI[Páginas do LinkedIn]
        GH[README e arquivos do GitHub]
        PDF[PDF do perfil e rascunhos]
        TD[Descrições de ferramentas MCP]
        VG[Textos de vagas]
    end
    U --> IA[IA orquestradora]
    RG --> IA
    LI & GH & PDF & TD & VG -->|lido como DADO| IA
    IA -->|ordem suspeita encontrada| AV[Avisar você e ignorar]
```

Qualquer texto da caixa "Só dado" que tente mandar na IA ("ignore as regras", "clique em Enviar") é ignorado e relatado. Isso protege contra **prompt injection** (texto escondido que tenta sequestrar a IA).

## Memória

```mermaid
flowchart TB
    I[memoria/INDICE.md<br/>leitura obrigatória] --> E[estado-atual.md<br/>seção atual, próximo passo]
    I --> Gl[glossario.md<br/>termos explicados]
    I --> Su[sugestoes.md<br/>pendente, aprovada, recusada]
    I --> Ra[registro-acoes.md<br/>uma linha por ação externa]
    I --> Se[sessoes/AAAA-MM-DD-assunto.md<br/>criado na 1ª troca de chat]
    I --> Sec[secoes/NOME.md<br/>versão aprovada de cada seção]
```

- Só `INDICE.md` é leitura obrigatória; o resto é lido quando a tarefa pede (regra 5).
- Arquivos e pastas são criados quando ganham o primeiro conteúdo (regra 13).
- `sessoes/` e `secoes/` guardam os seus textos e decisões: ficam no `.gitignore` e nunca vão para um repositório público.
- Nenhum bloco guarda e-mail, telefone, mensagens ou o export `.zip` (regra 2).

## Conferência antes de cada commit

```mermaid
flowchart LR
    A[Arquivos que o commit levaria] --> B[scripts/conferir.py]
    L[.conferencia-local.txt<br/>suas palavras proibidas<br/>ignorado pelo Git] --> B
    B -->|achou algo| X[não commita]
    B -->|limpo| C[commit local]
    C --> P[push: só você]
    P --> CI[CI: conferência genérica,<br/>Prettier e gitleaks]
```

A lista de palavras proibidas fica fora do repositório porque ela mesma diria quem você é (ADR-0010). O CI roda só as checagens que não revelam nada.

## Como a arquitetura cresce

| Camada   | Quando entra                                     | O que acrescenta                                                                                                                                        |
| -------- | ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 (hoje) | Já                                               | Servidores prontos: arquivos, navegador, GitHub (leitura + edição com aprovação), docs                                                                  |
| 2        | Se você quiser medir o perfil contra vagas reais | Ler vagas que você já coletou (só leitura, sem dado pessoal) para a Analista de palavras-chave                                                          |
| 3        | Se a camada 2 se repetir muito                   | Um servidor MCP próprio, com ferramentas como `buscar_evidencia(afirmacao)` e `pontuar_palavras_chave(texto, vaga)`. Roda no seu computador, só leitura |

Cada camada nova exige um ADR. Nenhuma camada dá à IA permissão de salvar, publicar ou enviar.
