# ADR-0004: Bloquear servidores MCP conectados que não têm função no projeto

- **Status:** Aceito
- **Data:** 2026-11-30
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 3 e 13

## Contexto

Uma conta de IA costuma ter conectores ligados para outros usos. No exemplo que originou este ADR eram **Metricool** (gestão de redes sociais, com ferramentas para criar e agendar posts), **HeyGen** (vídeos com avatar, com ferramenta para publicar em redes sociais) e **Grafana** (observabilidade). Nenhum tem função no agente de perfil, e dois deles conseguem publicar em redes sociais, o que contornaria a regra "quem publica é você".

## Decisão

1. Conectores sem função **podem continuar conectados na conta**, porque alguns clientes só desligam conectores de forma global, não por projeto.
2. Neste projeto eles ficam **bloqueados por regra**: nenhuma ferramenta deles é chamada sem um pedido seu, explícito, na conversa, para uma ação específica.
3. No Claude Code local, eles também entram na lista `deny` (ADR-0005; nomes exatos no ADR-0006).
4. Se você não usa algum deles em outro lugar, a opção mais segura é desconectá-lo globalmente. Isso transforma o bloqueio por regra em bloqueio técnico em todos os lugares.
5. Se um dia um post for agendado por um desses serviços, isso entra com novo ADR, liberando só a ferramenta de rascunho para revisão, nunca a de publicação direta.

## Alternativas consideradas

| Opção                                                         | Prós                                        | Contras                                                                                  |
| ------------------------------------------------------------- | ------------------------------------------- | ---------------------------------------------------------------------------------------- |
| Deixar disponíveis "caso precise"                             | Conveniente                                 | Superfície de ataque maior; uma página com prompt injection poderia tentar publicar algo |
| Desconectar só neste projeto                                  | Bloqueio técnico sem afetar outros projetos | Nem todo cliente oferece                                                                 |
| Desconectar globalmente                                       | Bloqueio técnico                            | Perde o conector nos outros projetos onde você usa                                       |
| **Manter conectado, bloquear por regra e `deny` (escolhida)** | Não atrapalha outros projetos               | Fora do Claude Code local, a proteção depende da regra                                   |

## Consequências

- Menos ferramentas carregadas também economiza tokens (regra 5).
- **Limites testáveis:**

  | Onde                    | Limite técnico                                      | Como testar                                                                                |
  | ----------------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------ |
  | Claude Code no terminal | Lista `deny` com os prefixos do terminal (ADR-0006) | `claude mcp list` e pedir à IA as ferramentas com o nome do conector: o certo é achar zero |
  | App Claude, aba Code    | Lista `deny` com os IDs dos conectores (ADR-0006)   | Mesmo pedido no app: o certo é achar zero. O ID muda se o conector for reconectado         |
  | Conversas na nuvem      | Nenhum limite técnico sob seu controle              | Só a revisão quinzenal (só por regra)                                                      |
  | Qualquer lugar          | Desconectar o conector globalmente                  | O conector some da lista de conectores                                                     |

- **Um agente de limpeza não resolve este risco.** Limpar acontece depois do fato; um post publicado não se desfaz apagando arquivos. E um agente com poder de apagar é ele mesmo um risco (regra 13: apagar exige pedir). Para higiene, a revisão quinzenal **lista** as sobras e você aprova o que apagar.
- A revisão quinzenal confere se nenhum deles foi chamado e se você ainda usa cada um em outro lugar.

## Explicação em linguagem simples

Tem aparelhos ligados na tomada que essa cozinha não usa, e alguns conseguem "postar no seu nome". Se só dá para tirar da tomada da casa inteira, eles continuam ligados, mas a IA tem a regra (e, no seu computador, uma tranca) de não encostar neles aqui sem você pedir. Se algum você não usa em lugar nenhum, vale tirar da tomada de vez.
