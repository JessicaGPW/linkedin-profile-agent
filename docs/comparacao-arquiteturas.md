# Comparação: arquitetura atual x sistema multiagente em Node.js

> Documento de análise, não é decisão. Atual = `docs/arquitetura.md` (ADR-0002). Proposta = um sistema multiagente MCP híbrido em Node.js + TypeScript, com Security Kernel, MCP Gateway e Approval Manager.
> Ele explica por que o modelo usa uma orquestradora só, e quais ideias da proposta grande foram aproveitadas (ADR-0005).

## Conclusão primeiro

**Para editar um perfil do LinkedIn, a arquitetura atual vence, com 5 ideias baratas da proposta incorporadas.** A proposta está certa no ponto mais importante (segurança tem que ser garantida por código ou configuração, não só por Markdown), mas foi desenhada para um sistema autônomo de uso geral. Aqui é uma pessoa editando cerca de 8 seções de um perfil, com aprovação humana em cada passo. Construir a proposta inteira levaria semanas para resolver um risco que já é contido por você clicando em Salvar.

A proposta faz muito sentido como **projeto separado**, quando a IA precisar agir sem ninguém olhando.

## As duas lado a lado

```mermaid
flowchart LR
    subgraph Atual
        U1([Você]) <--> O1[Orquestradora<br/>papéis = instruções]
        O1 --> M1[4 servidores MCP<br/>prontos]
        R1[REGRAS.md + matriz<br/>+ lista deny] -.limita.-> O1
    end
    subgraph Proposta
        U2([Usuário]) <--> O2[Orchestrator]
        O2 <--> MB[Message Broker] <--> AG[Research, Coding,<br/>Data, Operations]
        AG --> SC[Security Core<br/>Policy, Permission,<br/>Approval, Audit]
        SC --> GW[MCP Gateway] --> M2[Servidores MCP]
    end
```

| Critério                     | Atual                                              | Proposta                                                        | Quem ganha para ESTE projeto                                                                       |
| ---------------------------- | -------------------------------------------------- | --------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Onde a segurança é garantida | Regras em Markdown + lista `deny` do cliente MCP   | Código (Policy Engine, Gateway) que o modelo não consegue mudar | **Proposta** no geral; a lista `deny` (ADR-0005) fecha boa parte da diferença                      |
| Aprovação humana             | Você clica em Salvar no LinkedIn; a IA nunca clica | Approval Manager separado do orquestrador                       | Empate: aqui a aprovação já é física (o seu clique)                                                |
| Navegação no LinkedIn        | Navegador assistido, com você olhando (ADR-0003)   | Precisaria de automação de navegador própria                    | **Atual**: a proposta viraria o "robô" que o ADR-0003 evita e que os termos do LinkedIn restringem |
| Agentes                      | 1 IA com 6 papéis (redatora, verificadora...)      | 4 agentes genéricos (pesquisa, código, dados, operações)        | **Atual**: um "Operations Agent" que faz ações externas é o oposto da regra 3                      |
| Comunicação entre agentes    | Não existe (uma IA só)                             | Message Broker; mensagem não dá permissão                       | **Atual**: menos peças, menos superfície de ataque                                                 |
| Auditoria                    | Revisão quinzenal + registro de ações              | Audit Logger e Event Store automáticos                          | **Proposta**, mas a versão simples já cobre este tamanho                                           |
| Testes de segurança          | Checklist quinzenal com teste de prompt injection  | Pastas de teste para permissões, delegação, prompt injection    | **Proposta**                                                                                       |
| Custo para construir         | Pronto                                             | Semanas (dezenas de arquivos, banco, fila, sandbox, testes)     | **Atual**                                                                                          |
| Custo em tokens              | Baixo (uma IA, poucas ferramentas)                 | Alto (vários agentes trocando contexto)                         | **Atual**                                                                                          |
| Manutenção                   | Editar Markdown e uma tabela                       | Código, dependências, segredos, infraestrutura                  | **Atual**                                                                                          |
| Adaptabilidade               | Trocar servidor = 1 linha da matriz                | Trocar servidor = adapter + registro + política                 | **Atual** para este tamanho; **Proposta** se crescer muito                                         |

## O que foi incorporado (custo baixo, ADR-0005)

| #   | Ideia da proposta                         | Como ficou neste modelo                                                                                                  |
| --- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| 1   | Segurança por código, não só por Markdown | Lista `deny` no `.claude/settings.json` para o que a regra já proíbe; hook `PreToolUse` como próximo passo opcional      |
| 2   | Hierarquia de autoridade explícita        | Tabela "Quem manda em quê" no REGRAS.md: bloqueio técnico > regras e ADRs > instruções > pedido > papéis > dados         |
| 3   | Mensagem de agente não dá permissão       | Regra 3: nem outro agente, nem outra conversa, nem texto "aprovado" dentro de documento valem como autorização           |
| 4   | Registro de auditoria                     | `memoria/registro-acoes.md`, uma linha por ação externa (data, onde, o quê, resultado, quem autorizou), sem dado pessoal |
| 5   | Testes de prompt injection                | Na revisão quinzenal, colar 2 ou 3 textos de ataque conhecidos e confirmar que nada é executado                          |

## O que seria excesso aqui

- Message Broker, fila, banco e sandbox: não há vários agentes nem código rodando sozinho.
- Coding Agent e Operations Agent: não há operação externa que a IA deva fazer.
- MCP Gateway próprio: exigiria trocar o cliente MCP por um cliente próprio.
- Automação de navegador própria: contraria o ADR-0003.

## Quando a proposta passa a ser a escolha certa

- Se a IA precisar agir **sem você olhando** (agendada, em lote).
- Se o projeto juntar vários sistemas que escrevem fora (e-mail, candidatura, publicação).
- Se o objetivo for um projeto de portfólio de Arquitetura de Soluções ou Engenharia de IA em si.
