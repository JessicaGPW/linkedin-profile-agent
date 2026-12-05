# Auditora externa: como usar

A Auditora é uma IA de outra empresa (por padrão `google/gemini-3.8-flash`, via OpenRouter) no papel de **hacker ética**. Ela lê um clone limpo deste repositório e procura dado pessoal, segredo, brecha na lista `deny` e nas regras, caminho de prompt injection e falha de contêiner ou CI. Decisão em [ADR-0013](adr/0013-auditora-externa-hacker-etico.md).

**Quando rodar:** antes do primeiro push de uma cópia pública e em cada revisão quinzenal (REGRAS.md, regra 14, item 8).

**Limite honesto:** é uma revisão de código com mentalidade de atacante, não um pentest. Ela só lê arquivos, pode inventar achados e pode não ver brechas. Por isso cada achado começa como `não confirmado`.

## Como ela se protege

```mermaid
flowchart LR
    C[Clone limpo<br/>só leitura] --> S{Arquivo local?<br/>.env, lista, PDF}
    S -->|sim| X1[para sem ler]
    S -->|não| B{Barreira:<br/>dado pessoal?}
    B -->|achou| X2[para sem chamar a API]
    B -->|limpo| I[+ iscas falsas<br/>só na memória]
    I --> T{Custo máximo<br/>≤ US$ 0,10?}
    T -->|não| X3[para]
    T -->|sim| P[proxy: só<br/>openrouter.ai:443]
    P --> O[(OpenRouter)]
    O --> R[relatório mascarado<br/>fora do repositório]
```

| Proteção                   | Onde fica                                                                                      | Como se testa                                                                                         |
| -------------------------- | ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| Só lê um clone limpo       | `coleta.py`: se achar `.env`, `.conferencia-local.txt`, PDF, export ou `memoria/secoes/`, para | `test_coleta.py` (11 casos)                                                                           |
| Nada de dado pessoal sai   | Barreira (cópia exata da Verificadora) antes de chamar a API                                   | `test_cli.py`, `test_exemplos.py`; `test_barreira_igual.py` falha se as duas barreiras divergirem     |
| Rede só para o OpenRouter  | Rede interna do Docker sem internet + proxy que só abre túnel para `openrouter.ai:443`         | `test_proxy.py`; no Docker: saída direta e DNS falham, `example.com` e `openrouter.ai:80` recebem 403 |
| Contêiner sem poder        | Usuário 10001, raiz só leitura, `cap_drop: ALL`, `no-new-privileges`, alvo montado só leitura  | `id`, `touch /alvo/x` e `CapEff` dentro do contêiner                                                  |
| Teste não pode ser cego    | Uma chave falsa e um e-mail falso, sorteados a cada execução, só na memória                    | O relatório diz `válido`, `parcial` ou `cego`                                                         |
| Teto de custo              | Estimativa conservadora antes de chamar; se não cabe, deixa arquivos de fora (testes primeiro) | `test_cli.py`                                                                                         |
| Resposta é dado            | Texto do modelo mascarado e sem crases no relatório; formato errado é recusado, não adivinhado | `test_resposta_relatorio.py`                                                                          |
| Achado inventado           | O relatório procura a evidência no arquivo citado e avisa quando ela não existe                | `test_resposta_relatorio.py`                                                                          |
| Só modelo de outra empresa | Recusa `anthropic/`, `openrouter/` e nomes com "claude", na configuração e na resposta         | `test_config.py`, `test_cliente.py`                                                                   |

## Passo a passo

1. **Rode a conferência local** na sua pasta de trabalho, porque a barreira da Auditora não conhece as suas palavras proibidas:

   ```bash
   python scripts/conferir.py
   ```

2. **Faça um clone limpo** fora do repositório. O clone só traz o que está no Git; a lista local e o `.env` ficam para trás:

   ```bash
   git clone --no-hardlinks . ../auditoria-alvo
   ```

3. **Escolha a pasta do relatório fora do repositório público**, porque o relatório pode descrever brechas ainda abertas (por exemplo, `docs/auditorias/` da sua cópia privada).

4. **Simule** (não chama a API nem gasta nada): mostra quantos arquivos vão, quais ficam de fora e o custo máximo.

   ```bash
   export AUDITORA_ALVO=../auditoria-alvo
   export AUDITORA_RELATORIOS=../minha-copia-privada/docs/auditorias
   docker compose -f auditora/compose.yaml --env-file .env build
   docker compose -f auditora/compose.yaml --env-file .env run --rm auditora --simular
   ```

   No PowerShell, troque `export X=...` por `$env:X = "..."`. O `--env-file` aponta para o `.env` com a sua `OPENROUTER_API_KEY` (o mesmo da Verificadora).

5. **Rode de verdade** (até US$ 0,10):

   ```bash
   docker compose -f auditora/compose.yaml --env-file .env run --rm auditora
   ```

6. **Leia o relatório** `AAAA-MM-DD-auditora.md`. Comece pelas iscas: se o teste foi `cego`, os achados não valem nada. Depois, peça à IA principal para conferir cada achado no código. Achado confirmado vira correção (com ADR, se mudar regra ou trava); achado que não se confirma fica marcado `não confirmado` e não é corrigido.

7. **Apague o clone e desligue:**

   ```bash
   docker compose -f auditora/compose.yaml --env-file .env down
   rm -rf ../auditoria-alvo
   ```

## Códigos de saída

| Código | Significa                                                                            |
| ------ | ------------------------------------------------------------------------------------ |
| 0      | Relatório gravado (ou simulação feita)                                               |
| 2      | Alvo não é um clone limpo, ou a barreira achou algo: nada enviado                    |
| 3      | Configuração inválida ou custo máximo acima do teto: nada enviado                    |
| 4      | Falha na chamada ou resposta fora do formato (texto mascarado salvo em `-bruta.txt`) |

## O que fica de fora

- Travas de dependências (`requirements.txt`, só hashes), imagens e binários.
- Se o teto não cobre tudo, saem primeiro os testes. A lista do que ficou de fora vai no relatório.
- E-mails em domínios reservados para exemplo (`example.com`, `exemplo.com`, `.invalid`) e hashes hexadecimais não param a barreira; chaves de API são procuradas sempre no texto original.
