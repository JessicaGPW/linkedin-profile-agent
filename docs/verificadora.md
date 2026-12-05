# Verificadora externa: como usar

> Decisão em ADR-0011 (lotes e raciocínio: ADR-0012). Código em `verificadora/`, serviços em `compose.yaml`.

## Em uma frase

Um programa separado, num contêiner Docker, confere cada afirmação de um texto novo contra as suas fontes, usando um modelo de outra empresa (Gemini, pelo OpenRouter). Ele só aceita um "confirmada" quando o trecho citado existe, palavra por palavra, na fonte.

```mermaid
flowchart LR
    IA[IA principal] -->|entrada.json pelo stdin| V
    subgraph Docker
        V[verificadora] --- DB[(banco<br/>sem internet)]
    end
    V -->|sem dado pessoal| OR[[OpenRouter]]
    V -->|relatório JSON| IA
```

## Preparar (uma vez)

1. Instalar e abrir o [Docker Desktop](https://docs.docker.com/desktop/).
2. Criar uma chave no [OpenRouter](https://openrouter.ai/) e pôr um **limite de crédito na própria chave** (segunda trava de custo).
3. Copiar `.env.example` para `.env` e preencher `OPENROUTER_API_KEY` e `POSTGRES_PASSWORD` (só letras e números). O `.env` fica fora do Git, e a lista `deny` impede a IA de lê-lo.
4. Criar as pastas de fontes, se ainda não existirem: `fontes/` (seus documentos, em Markdown) e `memoria/secoes/`. O Docker cria uma pasta vazia se ela faltar.
5. Para cada repositório público seu que quiser usar como fonte, clonar ao lado deste projeto e acrescentar uma linha em `compose.yaml` (há um exemplo comentado).
6. Montar a imagem: `docker compose build verificadora`.

## Conferir um texto

A entrada é um JSON com a proposta, a lista de afirmações e os nomes das fontes:

```json
{
  "proposta": "Engenheira de dados que constrói pipelines com Python e PostgreSQL...",
  "afirmacoes": ["Constrói pipelines com Python", "Usa PostgreSQL"],
  "fontes": ["fontes/curriculo.md", "memoria/secoes/titulo.md", "repo:meu-projeto"]
}
```

Enviar pelo stdin, para não deixar arquivo para trás (regra 13):

```text
docker compose run --rm -T verificadora verificar --entrada - < entrada.json
```

O arquivo precisa estar em **UTF-8**. No Windows, um JSON gerado pelo Python com `> entrada.json` pode sair em cp1252, e a entrada é recusada como `bloqueado` ("entrada inválida"). Gere com `PYTHONUTF8=1` ou grave com `open(..., "w", encoding="utf-8")`.

| Comando                                            | Para quê                                                                                                                                |
| -------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| `verificar --entrada <arquivo ou ->`               | Confere. Devolve o `thread` (ID da conferência) e o relatório                                                                           |
| `retomar --thread <id> --aprovar` (ou `--recusar`) | Continua uma conferência que parou por custo acima do teto                                                                              |
| `historico --thread <id> [--bruta]`                | Mostra cada passo: lote, tentativas, `finish_reason`, erro de validação e custo. Com `--bruta`, também as respostas inválidas guardadas |

Todos são precedidos de `docker compose run --rm -T verificadora`.

## Fontes aceitas

| Nome                       | Arquivo                                                                                    |
| -------------------------- | ------------------------------------------------------------------------------------------ |
| `fontes/<nome>.md`         | Seus documentos de fonte da verdade (currículo em texto, notas de projetos), sem subpastas |
| `memoria/secoes/<nome>.md` | Versões salvas das seções do perfil                                                        |
| `repo:<nome>`              | README de um repositório público seu, montado no `compose.yaml`                            |

Qualquer outro nome é recusado. Nomes em minúsculas, números e hífen; só `.md`. Duas travas:

1. **Código:** o nome precisa ter um desses formatos, e o caminho final não pode sair da pasta (nada de `..` ou atalhos).
2. **Docker:** o contêiner só recebe o que está montado, só leitura. Ele não enxerga `.env`, o PDF do perfil nem `memoria/registro-acoes.md`. Um `repo:` sem linha no `compose.yaml` simplesmente não existe para ele.

O PDF do perfil **não** é fonte da Verificadora: ele tem e-mail e contatos. Copie para `fontes/` só o texto, sem dado pessoal. Se escapar algum, a barreira bloqueia antes de qualquer envio.

## Ler o relatório

| `status`               | Significa                                                                                              | O que a IA principal faz                          |
| ---------------------- | ------------------------------------------------------------------------------------------------------ | ------------------------------------------------- |
| `concluido`            | Conferência feita                                                                                      | Usa os vereditos na coluna "Verificadora externa" |
| `aguardando_aprovacao` | Custo estimado acima de US$ 0,05                                                                       | Pergunta a você e roda `retomar`                  |
| `bloqueado`            | Dado pessoal ou segredo, fonte proibida ou entrada grande demais. **Nada saiu do computador**          | Corrige a entrada                                 |
| `cancelado`            | Você recusou o custo                                                                                   | Não conferiu: avisa                               |
| `erro_externo`         | Rede, chave ou crédito                                                                                 | Não conferiu: avisa                               |
| `resposta_invalida`    | O modelo errou o formato duas vezes no mesmo lote. Os lotes anteriores valem; o resto fica `sem_fonte` | Avisa e lê `historico --bruta`                    |

Cada afirmação recebe `confirmada`, `contradita` ou `sem_fonte`, mais a fonte e o trecho. A comparação ignora espaços extras e a marcação Markdown de ênfase e código (`**`, `*`, crases e `_` nas pontas de uma palavra), dos dois lados. Um "confirmada" cujo trecho não existe na fonte é **rebaixado** para `sem_fonte`, e o motivo vai em `comentario`. `sinais_injecao` lista textos das fontes que tentaram dar ordens.

## Lotes e diagnóstico (ADR-0012)

- As afirmações vão em **lotes de até 5 por chamada**; o relatório junta tudo com o índice original e diz `lotes` e `chamadas`.
- O pedido limita o raciocínio escondido do modelo (`OPENROUTER_RACIOCINIO`, padrão `low`). Sem isso, o modelo pode gastar quase todo o limite de 2.000 tokens pensando, e a resposta sai cortada.
- Se a resposta vier inválida, a segunda tentativa diz ao modelo qual foi o erro. `erro_validacao` mostra onde o JSON quebrou ou qual campo está errado; `finish_reason=length` quer dizer que a resposta foi cortada.
- Cada resposta inválida fica guardada no histórico (até 4.000 caracteres), só se a barreira não achar dado pessoal nela.

**Limite honesto:** o código confere que o trecho existe, mas não consegue provar que ele apoia a afirmação. Esse julgamento ainda é do modelo, e você dá a palavra final.

## Custo

- Preço padrão do `google/gemini-3.8-flash` em `verificadora/src/verificadora/config.py`, conferido na lista pública do OpenRouter na data do comentário. **Confira antes de usar**: preço muda. Para outro modelo, informe `PRECO_ENTRADA_USD_MILHAO` e `PRECO_SAIDA_USD_MILHAO` no `.env`, senão o programa recusa.
- Antes de chamar, o programa estima o pior caso: em cada lote, duas tentativas, cada uma com 2.000 tokens de saída. Com o preço padrão, cada lote pode custar ~US$ 0,0165 só de saída, então 11 a 15 afirmações (3 lotes) sempre pausam para aprovação.
- Até US$ 0,05, roda direto. Acima disso, pausa e espera o seu ok. Se uma chamada passar de ~40 mil tokens de entrada, recusa: divida a conferência.
- Segunda trava: o limite de crédito da própria chave no OpenRouter.

## Desligar

1. Revogar a chave no painel do OpenRouter.
2. Apagar `OPENROUTER_API_KEY` do `.env`.
3. `docker compose down -v` (apaga também o histórico das conferências).

## Desenvolver

```text
cd verificadora
python -m venv .venv && .venv/Scripts/python -m pip install -e ".[dev]"
.venv/Scripts/python -m pytest      # sem rede, com modelo falso
.venv/Scripts/ruff check src tests && .venv/Scripts/mypy src
.venv/Scripts/uv pip compile pyproject.toml --python-version 3.12 --python-platform x86_64-unknown-linux-gnu --generate-hashes -o requirements.txt
.venv/Scripts/pip-audit -r requirements.txt --require-hashes --disable-pip
```

No macOS e no Linux, troque `.venv/Scripts/` por `.venv/bin/` e `python` por `python3`.
