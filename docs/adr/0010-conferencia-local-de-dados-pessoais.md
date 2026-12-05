# ADR-0010: Conferência de dados pessoais com lista local antes de cada commit

- **Status:** Aceito
- **Data:** 2026-12-05
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 13 e 14

## Contexto

Este modelo pode ser usado num repositório público, ou nascer de um repositório privado com os seus textos reais. Antes de cada commit é preciso procurar o que não pode sair: seu nome, empresas, instituições, e-mail, telefone e IDs de conectores da sua conta.

O problema: **a própria lista de palavras proibidas vaza dados.** Se ela for para um script ou para o CI do repositório, ela mesma mostra onde você trabalha e estuda.

## Decisão

1. **Duas camadas** em `scripts/conferir.py`:

   | Camada        | O que procura                                                               | Onde roda            |
   | ------------- | --------------------------------------------------------------------------- | -------------------- |
   | Genérica      | E-mails (menos domínios de exemplo e noreply), telefones, IDs `mcp__<uuid>` | Seu computador e CI  |
   | Suas palavras | Termos de `.conferencia-local.txt` (nome, empresas, instituições)           | Só no seu computador |

2. `.conferencia-local.txt` fica **no `.gitignore`** e na lista `deny` de leitura da IA. Uma entrada por linha; linha com `!` na frente é trecho permitido (ex.: o link do próprio repositório).
3. Sem o arquivo, o script avisa e roda só a camada genérica.
4. O script confere o que um commit levaria (arquivos versionados e novos não ignorados) e **mostra os achados mascarados**, para o log não repetir o dado.
5. Se achar algo, sai com código 1 e **não se commita**. O `CLAUDE.md` manda a IA rodar o script antes de cada commit.
6. Os testes (`scripts/test_conferir.py`) usam **iscas montadas na hora**, nunca literais no código, para a conferência não acusar o próprio repositório.
7. O CI roda os testes, a camada genérica, o Prettier e o **gitleaks** (procura segredos em todo o histórico), com ações fixadas por SHA e o gitleaks conferido por hash.

```mermaid
flowchart LR
    A[git ls-files<br/>o que o commit levaria] --> C{conferir.py}
    L[.conferencia-local.txt<br/>ignorado pelo Git] --> C
    C -->|achou| X[mostra mascarado<br/>e não commita]
    C -->|limpo| K[commit local]
    K --> P[push: só você]
    P --> CI[CI: testes, conferência genérica,<br/>Prettier, gitleaks]
```

## Alternativas consideradas

| Opção                                         | Prós                                   | Contras                                   |
| --------------------------------------------- | -------------------------------------- | ----------------------------------------- |
| Lista de palavras no script ou no CI          | Checagem automática completa           | A lista vaza empresa e instituição        |
| **Lista local ignorada pelo Git (escolhida)** | Nada vaza; qualquer pessoa reaproveita | Depende de quem commita ter o arquivo     |
| Só gitleaks                                   | Pronto                                 | Acha segredos, mas não nomes nem empresas |
| Conferir à mão                                | Zero código                            | Esquecível; não roda no CI                |

## Consequências

- Quem usa o modelo cria o próprio `.conferencia-local.txt` antes do primeiro commit.
- A revisão quinzenal (regra 14, item 3) roda o script.
- **Limite honesto:** o script acha o que está na lista e nos padrões. Um apelido, um nome escrito de outro jeito ou uma foto passam. A conferência reduz o risco, não o zera.
- O commit também carrega nome e e-mail do autor: confira com `git config user.email` (o noreply do GitHub resolve).

## Explicação em linguagem simples

Antes de pôr algo na vitrine, alguém confere se não tem nada seu ali. A lista do que procurar fica na sua gaveta, não na vitrine, porque a própria lista diria quem você é. O CI, que é público, só procura o que não revela nada: formato de e-mail, telefone e chaves.
