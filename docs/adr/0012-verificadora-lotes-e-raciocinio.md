# ADR-0012: Verificadora em lotes de 5, com raciocínio limitado e respostas inválidas guardadas

- **Status:** Aceito
- **Data:** 2026-12-05
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2, 4, 5 e 8; ADR-0011

## Contexto

Nos primeiros usos da Verificadora (ADR-0011), a maioria das conferências terminou em `resposta_invalida`. O estado salvo no Postgres (checkpointer) mostrou a causa sem nenhuma chamada nova:

- o modelo era cobrado por quase todo o limite de 2.000 tokens de saída, mas só algumas dezenas viravam texto;
- o resto era **raciocínio escondido**: o Gemini "pensa" antes de responder, e esse pensamento conta no limite e no preço;
- a resposta era cortada no meio do primeiro veredito, e o JSON ficava aberto (`finish_reason=length`);
- não era o número de afirmações: com 5 também falhava. As que deram certo couberam por pouco.

## Decisão

1. **Limitar o raciocínio:** o pedido ao OpenRouter leva `reasoning: {effort: "low", exclude: true}`. Configurável em `OPENROUTER_RACIOCINIO` (`minimal`, `low`, `medium`, `high` ou `nenhum`, que não manda o parâmetro).
2. **Lotes de no máximo 5 afirmações por chamada**, dentro do mesmo grafo: `validar_resposta` junta os vereditos com o índice original e volta para `chamar_externa` até o último lote. Se um lote falhar duas vezes, para ali: os lotes anteriores ficam, o resto vira `sem_fonte`, e os lotes seguintes não são pagos.
3. **Segunda tentativa com o erro:** a nova chamada leva uma mensagem dizendo qual foi o erro (ex.: "cortada no limite de 2000 tokens") e pedindo só o JSON. A resposta recusada não volta para o modelo.
4. **Diagnóstico guardado:** o cliente lê `finish_reason` e os tokens de raciocínio. `erro_validacao` diz onde o JSON quebrou (linha, coluna, caractere) ou qual campo está errado, sem repetir o texto do modelo. Cada resposta inválida vai para `respostas_invalidas` no estado, até 4.000 caracteres, e só se a barreira não achar dado pessoal nela. `historico --bruta` mostra essa lista.
5. O prompt pede comentários de no máximo uma frase.
6. A comparação do trecho ignora a marcação Markdown de ênfase e código (`**`, `*`, crases, `_` nas pontas), dos dois lados: o modelo costuma copiar o trecho sem a formatação, e isso não é citação inventada.

## Alternativas consideradas

| Opção                                           | Prós                                                                                      | Contras                                                                                                  |
| ----------------------------------------------- | ----------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| Limitar raciocínio + lotes no grafo (escolhida) | Ataca a causa; a IA principal manda 15 afirmações de uma vez; cada lote fica no histórico | Mais chamadas: a fonte é reenviada em cada lote                                                          |
| Recusar mais de 5 afirmações por chamada        | Código menor                                                                              | A IA principal teria de abrir várias conferências e pedir várias aprovações de custo para um só texto    |
| Só subir o limite para ~8.000 tokens de saída   | Uma linha                                                                                 | Não ataca a causa; o pior caso de uma chamada passaria do teto e toda conferência pararia para aprovação |
| Trocar de modelo                                | Talvez sem raciocínio                                                                     | Exige preço novo e nova conferência de provedor e de política de dados                                   |

## Consequências

- O pior caso de custo agora soma os lotes. Com o preço padrão, cada lote pode custar até ~US$ 0,0165 só de saída (2 tentativas × 2.000 tokens). **Com 3 lotes (11 a 15 afirmações), a estimativa passa do teto de US$ 0,05 e a conferência pausa para você aprovar.** Até 10 afirmações roda direto se cada chamada tiver menos de ~5 mil tokens de entrada.
- Se ainda vier `finish_reason=length`, o histórico mostra quantos tokens foram para o raciocínio, e o próximo passo é `minimal` ou um limite de saída maior.
- O ADR-0011 continua valendo; este ADR muda só a forma de chamar o modelo e o que fica guardado.

## Explicação em linguagem simples

Pedimos à Verificadora uma resposta de até 2.000 "palavras". Ela gastava quase todas pensando em silêncio e começava a escrever quando já estava sem espaço: a folha acabava no meio da primeira frase. Agora pedimos que ela pense pouco, mandamos no máximo 5 afirmações por vez, e, se ela errar, dizemos exatamente o que errou. E, quando der errado, a resposta fica guardada para a gente ver, como a caixa-preta de um avião.
