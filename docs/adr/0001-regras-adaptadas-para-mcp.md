# ADR-0001: Regras de um agente anterior, adaptadas para MCP

- **Status:** Aceito
- **Data:** 2026-11-30
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, todas

## Contexto

Este modelo nasceu de um conjunto de regras já testado em outro projeto, um agente de vagas em Python: segurança, aprovação humana, verdade, economia de tokens, memória, ADRs, ensino e higiene. O agente de perfil tem outro objetivo (otimizar o perfil do LinkedIn) e usa servidores MCP em vez de um programa próprio. Algumas regras de origem falavam de coisas que não existem aqui (banco cifrado, linter, guarda técnica em código, filtros de vaga, limite de candidaturas).

## Decisão

Manter a essência e as 14 regras na mesma ordem, mudando só o que o novo contexto exige:

| Regra        | Projeto de origem                                            | Este modelo                                                                                                                                                         |
| ------------ | ------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 Ritual     | Ler regras, índice, estado                                   | Igual, mais "listar os servidores MCP da tarefa"                                                                                                                    |
| 2 Segurança  | Dados cifrados no banco, guarda técnica, domínios permitidos | Mínimo privilégio **por servidor e por ferramenta MCP**, matriz de permissões, saída de MCP é dado, servidor novo só com ADR, export `.zip` nunca sai do computador |
| 2 LinkedIn   | Nunca acessar o site                                         | Navegação assistida, sem robô nem login automático (ADR-0003)                                                                                                       |
| 3 Aprovação  | Autorização de 24h, uso único                                | Igual fora do LinkedIn; no LinkedIn quem clica em Salvar/Publicar/Enviar é sempre você; "atual x proposto x motivo" antes de mudar                                  |
| 4 Verdade    | Perfil-mestre                                                | Fonte da verdade = PDF do perfil, seus repositórios e o que você disser; [PREENCHER]; nomes das ferramentas como nas vagas                                          |
| 5 Tokens     | Não reprocessar vagas                                        | Carregar só as ferramentas MCP necessárias; ler texto em vez de captura de tela; uma seção por vez                                                                  |
| 12 Filtros   | Filtros de vaga                                              | Sugestões de palavras-chave e textos em `memoria/sugestoes.md`                                                                                                      |
| 13 Higiene   | Linter, testes                                               | Sem servidor MCP ou permissão sem uso; Prettier no Markdown, JSON e YAML                                                                                            |
| 14 Auditoria | Roteiro técnico do código                                    | Revisão quinzenal de servidores MCP, permissões, dados expostos e tentativas de injeção                                                                             |

Regras 6 a 11 ficam praticamente iguais.

## Alternativas consideradas

| Opção                      | Prós                                           | Contras                                                                                   |
| -------------------------- | ---------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Copiar as regras sem mudar | Rápido                                         | Cita arquivos e ferramentas que não existem; proíbe o LinkedIn que o projeto precisa usar |
| Escrever regras do zero    | Sob medida                                     | Perde o que já foi testado                                                                |
| **Adaptar (escolhida)**    | Mantém o que funciona e cobre os riscos do MCP | Exige ADR para o conflito do LinkedIn (ADR-0003)                                          |

## Consequências

- A segurança passa a depender da matriz de permissões em `docs/arquitetura.md`, que precisa ser mantida.
- Diferente de um programa próprio, aqui não há guarda técnica em código: parte das proteções depende das permissões do cliente MCP (ADR-0005) e da disciplina das regras. Isso é tratado como risco na revisão quinzenal.

## Explicação em linguagem simples

É como mudar de casa levando os mesmos combinados de convivência. Os importantes continuam (não mentir, nada sai sem você autorizar, proteger seus dados). O que muda é que agora a IA usa "tomadas" (servidores MCP) para mexer em ferramentas, então escrevemos quais tomadas ela pode usar e para quê.
