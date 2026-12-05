# ADR-0002: Uma orquestradora, papéis e servidores MCP de mínimo privilégio

- **Status:** Aceito. Ponto fraco da Verificadora na mesma IA resolvido pelo ADR-0011
- **Data:** 2026-11-30
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 5 e 11

## Contexto

O agente precisa ler arquivos, ler os seus repositórios do GitHub, navegar no LinkedIn com você e escrever textos. Queremos o desenho mais fácil de adaptar e o mais barato em tokens.

## Decisão

1. Uma única IA **orquestradora** conversa com você.
2. Ela troca de **papel** (Redatora ATS, Verificadora de verdade, Analista de palavras-chave, Navegadora assistida, Designer de capa). Papéis são instruções, não programas separados.
3. As capacidades vêm de **quatro servidores MCP**: arquivos do projeto, navegador, GitHub e docs/artefatos privados.
4. Cada servidor tem ferramentas permitidas e alcance definidos na matriz de `docs/arquitetura.md`. O que não está na matriz é proibido.
5. A memória é Markdown em `memoria/`, com índice.
6. Crescimento em camadas: servidor MCP próprio só se a necessidade aparecer, com novo ADR.
7. **Toda regra de segurança tem limite claro e testável.** Para cada proibição, registrar: o que fica bloqueado, onde fica bloqueado (configuração ou só regra) e como se testa. Uma proibição sem teste fica marcada como "só por regra" e é conferida na revisão quinzenal (regra 14).

## Alternativas consideradas

| Opção                                                       | Prós                                                                                      | Contras                                                                                 |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| Vários agentes independentes, cada um com seu processo      | Isolamento forte                                                                          | Caro em tokens, mais difícil de acompanhar, exagero para editar um perfil               |
| Construir já um servidor MCP próprio                        | Controle total                                                                            | Trabalho antes de saber se precisa                                                      |
| Verificadora rodando em outra IA, de outra empresa          | Segunda opinião independente; a mesma injeção dificilmente engana dois modelos diferentes | Serviço externo, chave de API, custo por uso, textos enviados a terceiros; exige código |
| **Orquestradora + papéis + servidores prontos (escolhida)** | Simples, barato, fácil de trocar peças                                                    | Isolamento entre papéis depende das regras, não de processos separados                  |

## Consequências

- Trocar um servidor (ex.: outro navegador) muda só uma linha da matriz.
- A Verificadora sempre revisa o texto antes de chegar a você.
- Como os papéis rodam na mesma IA, a Navegadora (que lê páginas de fora) é a etapa de maior risco de prompt injection: ela só lê e preenche, nunca decide.
- A Verificadora em outra IA continua como evolução: entra com ADR próprio, mandando só texto de perfil (que vai ser público de qualquer jeito), nunca dado pessoal, com a chave fora do repositório.

## Explicação em linguagem simples

Em vez de contratar seis pessoas, temos uma só que troca de avental: redatora, revisora, navegadora. Cada eletrodoméstico (servidor MCP) fica na sua tomada e só faz uma coisa. Se um quebrar, trocamos só ele.
