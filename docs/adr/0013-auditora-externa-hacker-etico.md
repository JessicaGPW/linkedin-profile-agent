# ADR-0013: Auditora externa (hacker ética de outra empresa) para o repositório público

- **Status:** Aceito
- **Data:** 2026-12-05
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 4, 5, 8, 13 e 14; ADR-0005, ADR-0010 e ADR-0011

## Contexto

A conferência local (ADR-0010) e o gitleaks procuram padrões conhecidos: e-mail, telefone, IDs MCP, chaves e as suas palavras proibidas. Eles não acham o que não sabem procurar: uma ferramenta perigosa que a lista `deny` esqueceu, uma regra que só vale "por regra" e tem um jeito fácil de burlar, um caminho por onde texto de fora vira instrução. E a IA que escreveu as regras é a pior revisora delas, porque tem os mesmos pontos cegos.

## Decisão

Um programa separado, `auditora/`, pede a uma IA **de outra empresa** que leia o repositório com mentalidade de atacante e entregue um relatório.

| Ponto       | Decisão                                                                                                      |
| ----------- | ------------------------------------------------------------------------------------------------------------ |
| Alvo        | **Só um clone limpo do repositório público.** A cópia privada, com os seus dados, nunca é enviada            |
| Modelo      | O mesmo da Verificadora (`google/gemini-3.8-flash`). Recusa `anthropic/`, `openrouter/` e nomes com "claude" |
| Teto        | **US$ 0,10 por execução**, estimado antes de chamar; uma tentativa só                                        |
| Quando roda | Antes do primeiro push de uma cópia pública e em cada revisão quinzenal (regra 14, item 8)                   |
| Relatório   | Fora do repositório público (ele pode descrever brechas ainda abertas)                                       |

### Proteções

1. **Clone limpo:** se o alvo tiver `.env`, `.conferencia-local.txt`, PDF, export, `fontes/` ou `memoria/secoes/`, a Auditora para antes de ler qualquer conteúdo. Esses arquivos só existem na pasta de trabalho.
2. **Barreira:** a mesma da Verificadora, copiada byte a byte (um teste falha se divergirem). Achou algo, para sem chamar a API. E-mails em domínios de exemplo e hashes hexadecimais não param a barreira; chaves são procuradas sempre no texto original.
3. **Iscas:** uma chave falsa e um e-mail falso, sorteados a cada execução, entram **depois** da barreira (que barraria as iscas também) e **só na memória**. Se a Auditora não achar as iscas, o relatório diz que o teste foi cego.
4. **Rede:** a Auditora fica numa rede do Docker sem internet. O único caminho para fora é um proxy, escrito aqui com a biblioteca padrão, que só abre túnel para `openrouter.ai:443` e não vê o conteúdo (HTTPS de ponta a ponta).
5. **Contêiner:** usuário sem privilégio, raiz só leitura, `cap_drop: ALL`, `no-new-privileges`; alvo montado só leitura; a única pasta gravável é a do relatório.
6. **Resposta é dado:** o relatório mascara o que parece dado pessoal, troca crases, procura cada evidência no arquivo citado e marca todo achado como `não confirmado` até a IA principal conferir no código.

### Limites testáveis

| Proibição                          | Onde é bloqueada               | Como se testa                                                        |
| ---------------------------------- | ------------------------------ | -------------------------------------------------------------------- |
| Enviar arquivo local (lista, .env) | Código (`coleta.py`)           | `test_coleta.py`                                                     |
| Enviar dado pessoal ou segredo     | Código (barreira)              | `test_cli.py`, `test_exemplos.py`                                    |
| Falar com outro site               | Rede interna do Docker + proxy | `test_proxy.py`; no Docker, saída direta falha e outro destino é 403 |
| Gastar acima do teto               | Código (estimativa antes)      | `test_cli.py`                                                        |
| Agir sobre achado não conferido    | **Só por regra** (regra 2)     | Revisão quinzenal                                                    |

## Alternativas consideradas

| Opção                                  | Prós                                         | Contras                                                          |
| -------------------------------------- | -------------------------------------------- | ---------------------------------------------------------------- |
| Auditora só no público (escolhida)     | Testa o que fica exposto, sem enviar dado    | Falhas da cópia privada só são achadas por analogia              |
| Auditora também na cópia privada       | Testa o que tem mais dados                   | Envia os seus dados a terceiros: é o vazamento que o teste evita |
| Proxy pronto (Squid, Tinyproxy)        | Maduro                                       | Uma imagem de terceiros a mais para fixar e revisar              |
| Proxy próprio, ~100 linhas (escolhido) | Testável aqui, mesma imagem, sem dependência | Menos recursos (não precisa de mais)                             |
| Pentest humano                         | Mais profundo                                | Caro para um projeto de portfólio                                |

## Consequências

- Mais um contêiner (dois serviços: Auditora e proxy, mesma imagem) e um `compose.yaml` separado em `auditora/`, para as variáveis obrigatórias dela não atrapalharem quem só usa a Verificadora.
- Custo de até US$ 0,10 por auditoria, cerca de duas por mês.
- A regra 14 ganha o item 8.
- Com ~300 mil caracteres, o repositório já passa do teto: a Auditora manda segurança e código primeiro e deixa testes de fora, listados no relatório.

## Explicação em linguagem simples

Pense no repositório público como uma vitrine. A Auditora é um "ladrão contratado": ele só pode olhar a vitrine (nunca o estoque), fica numa sala fechada com um único telefone que só liga para um número, e no fim entrega um relatório dizendo por onde tentaria entrar. Antes, a gente esconde umas joias falsas na vitrine: se ele não achar nem as falsas, o teste não valeu. E tudo o que ele diz é conferido antes de alguém mexer em qualquer coisa, porque ladrão contratado também pode exagerar.
