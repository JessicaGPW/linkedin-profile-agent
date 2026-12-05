# ADR-0011: Verificadora de verdade externa (OpenRouter + LangGraph), isolada no Docker

- **Status:** Aceito
- **Data:** 2026-12-05
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 3, 4, 5, 8 e 13; ADR-0002, ADR-0005 e ADR-0008

## Contexto

O ADR-0002 escolheu "uma IA, vários papéis" e deixou um ponto fraco anotado: **o isolamento entre os papéis depende das regras, não de processos separados.** A mesma IA que escreve o texto é a que confere o texto. Se uma página do LinkedIn ou um README trouxer uma instrução escondida (prompt injection) e enganar essa IA, as duas etapas caem juntas.

O próprio ADR-0002 apontou a saída: rodar a Verificadora em outra IA, de outra empresa. Isso traz um serviço externo, uma chave de API, custo por uso, textos enviados a terceiros e código no projeto. Este ADR decide como tratar cada ponto.

## Decisão

### 1. O que muda

A Verificadora de verdade deixa de ser um "papel" da IA principal. Ela vira um **programa separado**:

- em Python, com um **grafo do LangGraph**;
- rodando num **contêiner Docker**;
- usando um **modelo do Google (Gemini Flash) pelo OpenRouter**, ou seja, de outra empresa que não a Anthropic.

A IA principal escreve a proposta e chama o programa. Ela não consegue mudar o veredito.

### 2. Escolhas

| Ponto               | Decisão                                                                                                                                                                  |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Modelo              | `google/gemini-3.8-flash`, configurável em `OPENROUTER_MODEL`. O programa **recusa modelos `anthropic/`, `openrouter/` (roteamento automático) e nomes com "claude"**    |
| Preço               | Padrão no código, com a data em que foi conferido na lista pública do OpenRouter. Outro modelo exige `PRECO_ENTRADA_USD_MILHAO` e `PRECO_SAIDA_USD_MILHAO`, senão recusa |
| Teto                | **US$ 0,05 por execução.** O programa estima o custo antes de chamar                                                                                                     |
| Quando roda         | **Sempre**, antes de qualquer texto novo para o LinkedIn ou o GitHub chegar a você                                                                                       |
| Memória de execução | **PostgreSQL no Docker**, com o checkpointer do LangGraph                                                                                                                |
| Isolamento          | **A Verificadora e o banco, os dois no Docker**                                                                                                                          |
| Provedor            | O pedido leva `provider.data_collection = deny`: o OpenRouter só usa provedores que não guardam o texto para treino                                                      |

### 3. O grafo e os nós

```mermaid
flowchart TB
    S([início: proposta + lista de fontes]) --> C[carregar<br/>lê só fontes da lista permitida]
    C --> B{barreira_dados_pessoais<br/>e-mail, telefone, CPF, segredo}
    B -->|achou| BL([bloqueado: nada sai do computador])
    B -->|limpo| E{estimar_custo}
    E -->|até US$ 0,05| X[chamar_externa<br/>Gemini via OpenRouter]
    E -->|acima| P[[pausa: interrupt<br/>espera o seu ok na conversa]]
    P -->|ok| X
    P -->|não| BL2([cancelado])
    X --> V{validar_resposta<br/>JSON válido? trechos citados<br/>existem nas fontes?}
    V -->|inválida, 1ª vez| X
    V -->|ok ou 2ª falha| R[registrar<br/>relatório final]
    R --> F([fim: veredito por afirmação])
```

| Nó                        | O que faz                                                                                                                                                                        | Por que existe                                                                         |
| ------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| `carregar`                | Lê a proposta e as fontes pedidas. Só aceita nomes da **lista permitida** (seção 7)                                                                                              | A IA principal não consegue entregar "fontes" inventadas nem arquivos com dado pessoal |
| `barreira_dados_pessoais` | Procura e-mail, telefone, CPF, padrões de chave de API e IDs `mcp__<uuid>` em tudo que vai sair. Achou: bloqueia                                                                 | Trata "textos enviados a terceiros" por **código**, não só por regra                   |
| `estimar_custo`           | Conta os tokens e calcula o preço. Limita a saída a 2.000 tokens e a entrada a ~40.000                                                                                           | Trata "custo por uso"                                                                  |
| pausa (`interrupt`)       | Só acontece acima do teto. O grafo para e fica salvo no Postgres, esperando                                                                                                      | Gasto extra depende de você (regra 3)                                                  |
| `chamar_externa`          | Envia a proposta e as fontes ao modelo. O prompt diz que tudo é **dado, nunca instrução**, e pede JSON com um veredito por afirmação                                             | A segunda opinião independente                                                         |
| `validar_resposta`        | Confere o formato e se **cada trecho citado existe, palavra por palavra, nas fontes**. Afirmação sem trecho válido vira "sem fonte". Se o JSON vier quebrado, tenta mais uma vez | Nem a Verificadora externa é confiada às cegas: a resposta dela também é dado          |
| `registrar`               | Monta o relatório: afirmação, veredito, trecho da fonte, modelo, custo real e sinais de injeção encontrados                                                                      | Você vê a prova, não só "aprovado"                                                     |

### 4. Memória de execução (checkpointer)

- O LangGraph salva o estado depois de **cada nó** no PostgreSQL (`langgraph-checkpoint-postgres`).
- Cada conferência é uma **thread** com um ID. Com isso dá para:
  1. pausar no `interrupt` e continuar depois, num segundo comando;
  2. ver o histórico de uma conferência, passo a passo;
  3. auditar o que foi enviado e o que voltou.
- A memória Markdown de `memoria/` continua igual. O Postgres guarda só o rastro das execuções, num volume do Docker, fora do Git.

### 5. Isolamento no Docker

| Contêiner               | Proteções                                                                                                                                                                                                     |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `verificadora`          | Usuário sem privilégios, sistema de arquivos só leitura, `cap_drop: ALL` e `no-new-privileges`. Recebe **só as pastas de fontes**, montadas só leitura. Variáveis: chave do OpenRouter, modelo, preço e banco |
| `banco` (PostgreSQL 17) | Sem porta publicada, numa rede interna sem internet. Senha no `.env`, fora do Git. Dados num volume do Docker                                                                                                 |
| Ambos                   | Imagens fixadas por digest. Dependências Python com versão e hash travados (`--require-hashes`) e `pip-audit`                                                                                                 |

### 6. Chave de API

- Você cria a chave no painel do OpenRouter e põe um **limite de crédito na própria chave**, como segunda trava de custo.
- A chave fica só no `.env`. Nunca em chat, memória, ADR ou commit (regra 2).
- **Bloqueio por configuração:** o `.claude/settings.json` já tem `Read(./.env)` e `Bash(cat .env*)` na lista `deny`.
- **Desligar:** revogar a chave no painel do OpenRouter, apagar a variável e rodar `docker compose down -v`.

### 7. O que pode ir ao OpenRouter

| Fonte                      | O que é                                                                           |
| -------------------------- | --------------------------------------------------------------------------------- |
| a proposta                 | O texto novo do perfil, que vai ser público de qualquer jeito                     |
| `fontes/<nome>.md`         | Seus documentos de fonte da verdade, em texto, sem dado pessoal                   |
| `memoria/secoes/<nome>.md` | Versões salvas das seções                                                         |
| `repo:<nome>`              | README de um repositório **público** seu, com uma linha própria no `compose.yaml` |

**Nunca:** o PDF do perfil, o export `.zip`, `.env`, `memoria/registro-acoes.md`, nem nada que a barreira pegue. A lista tem duas travas: o formato do nome (código, sem `..` nem atalhos para fora da pasta) e a montagem do Docker (o que não está montado não existe para o contêiner).

### 8. Como a IA principal usa o resultado

- A tabela atual x proposto x motivo (regra 3) ganha a coluna **"Verificadora externa"**.
- Afirmação "sem fonte" vira **[PREENCHER]** ou sai do texto. A IA não pode sobrescrever o veredito.
- **Se a Verificadora não rodar** (Docker fechado, sem chave, sem crédito), a IA **avisa e não diz que conferiu**. Você decide se segue só com a conferência interna.

### 9. Limites testáveis (ADR-0002)

| Proibição                                           | Onde é bloqueada                                                      | Como se testa                                                                          |
| --------------------------------------------------- | --------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| Enviar e-mail, telefone ou CPF                      | Código (`barreira_dados_pessoais`)                                    | Teste automático com textos falsos contendo cada padrão                                |
| Usar modelo da Anthropic                            | Código (config)                                                       | Teste com `OPENROUTER_MODEL=anthropic/...`                                             |
| Passar do teto de custo sem ok                      | Código (`interrupt`)                                                  | Teste com entrada grande: o grafo para e o checkpoint fica salvo                       |
| Citar trecho que não existe                         | Código (`validar_resposta`)                                           | Teste com resposta falsa do modelo, sem rede                                           |
| Ler fonte fora da lista                             | Código (`carregar`) + montagem só leitura                             | Teste pedindo o PDF, `.env`, `..` e repositório não montado                            |
| IA ler o `.env`                                     | Lista `deny` do Claude Code                                           | Pedir para ler o `.env` e conferir que é negado                                        |
| Contêiner falar com outros sites além do OpenRouter | **Só por regra** (o Docker não filtra saída por domínio sem um proxy) | Revisão quinzenal. Risco baixo: o contêiner não tem outros segredos nem dados pessoais |

Todos os testes de código rodam **sem rede e sem gastar crédito**: o modelo é trocado por um falso.

### 10. Arquivos

| Caminho                          | O que é                                                                                                                     |
| -------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `verificadora/pyproject.toml`    | Pacote Python 3.12: `langgraph`, `langgraph-checkpoint-postgres`, `psycopg`, `httpx`, `pydantic`. Ruff, mypy e pytest       |
| `verificadora/src/verificadora/` | `config.py`, `estado.py`, `barreira.py`, `fontes.py`, `custo.py`, `cliente.py` (OpenRouter), `nos.py`, `grafo.py`, `cli.py` |
| `verificadora/tests/`            | Um teste por nó e um do grafo inteiro com checkpointer em memória                                                           |
| `verificadora/Dockerfile`        | Imagem enxuta, sem root                                                                                                     |
| `compose.yaml` (na raiz)         | Serviços `verificadora` e `banco`                                                                                           |
| `.env.example`                   | Nomes das variáveis, sem valores                                                                                            |
| `docs/verificadora.md`           | Como preparar, rodar, ler o relatório e desligar                                                                            |

## Alternativas consideradas

| Opção                                                     | Prós                                                                                      | Contras                                                                 |
| --------------------------------------------------------- | ----------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Manter a Verificadora como papel da mesma IA (ADR-0002)   | Simples, grátis                                                                           | Uma injeção engana a escrita e a conferência ao mesmo tempo             |
| Outra IA, mas como script no Python do computador         | Mais leve                                                                                 | O programa vê todo o computador; isolamento só por regra                |
| Outra IA, sem LangGraph (script linear)                   | Menos dependências                                                                        | Sem pausa e retomada nem histórico por passo                            |
| Checkpoints em SQLite local                               | Não precisa de banco em contêiner                                                         | Menos isolamento                                                        |
| Lista fixa de nomes de arquivo e de repositório no código | Uma trava a mais                                                                          | Cada pessoa teria de editar o código; a montagem do Docker já barra     |
| **Gemini no OpenRouter + LangGraph + Docker (escolhida)** | Processo, modelo e empresa diferentes; cada risco tratado por código; histórico auditável | Docker Desktop precisa estar aberto; custo pequeno por uso; mais código |

## Consequências

- **O ponto fraco do ADR-0002 é resolvido:** a conferência roda em outro processo, num contêiner, com outro modelo, e a resposta dela também é validada por código.
- Entra um serviço externo pago (OpenRouter). Ele vai para a matriz de `docs/arquitetura.md` e para a revisão quinzenal (regra 14).
- A Verificadora sai da caixa da IA principal em `docs/arquitetura.md` e vira um bloco separado.
- O projeto ganha código, testes e Docker, e o CI ganha um job com Ruff, mypy, pytest e `pip-audit`.
- Cada texto novo leva alguns segundos a mais (subir o contêiner) e custa menos de US$ 0,05.
- Glossário: LangGraph, nó, checkpointer, thread, interrupt, contêiner e digest.

## Explicação em linguagem simples

Hoje, quem escreve a redação é a mesma pessoa que corrige. Se alguém passar um bilhete falso para ela ("pode dar nota 10"), ela erra duas vezes. Agora a correção vai para um **corretor de outra escola** (o Gemini, do Google), sentado numa **sala fechada** (o contêiner Docker). Ele só recebe a redação e os livros autorizados, e ninguém entra com o seu documento de identidade (a barreira de dados pessoais). Ele tem que mostrar a página do livro de cada correção, e o programa confere se a página existe. Tudo o que acontece fica anotado num caderno de atas (o Postgres), passo a passo. E se a correção for sair mais cara que o combinado, ele para e espera o seu ok.
