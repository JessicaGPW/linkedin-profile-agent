# ADR-0003: Navegação assistida no LinkedIn

- **Status:** Aceito
- **Data:** 2026-11-30
- **Decidido por:** quem mantém este modelo
- **Regras relacionadas:** REGRAS.md, regras 2 e 3

## Contexto

Há um **conflito** entre duas fontes:

- As regras de origem (ADR-0001) diziam: "nunca acessar o site do LinkedIn com robô nem fazer login automático. O perfil vem do export oficial ou do PDF."
- O pedido para este agente é: "navegue comigo pelo LinkedIn, uma seção de cada vez. Você pode ler e preencher os campos, mas quem clica em Salvar, Publicar ou Enviar sou eu, sempre."

O REGRAS.md tem prioridade, e o conflito precisa ser decidido em ADR.

## Decisão

Permitir **navegação assistida**, que não é um robô:

1. Você faz o login. A IA nunca digita senha nem faz login.
2. A IA usa o navegador com você acompanhando, uma seção de cada vez, só no seu perfil (`linkedin.com/in/<seu-perfil>`) e nas telas de edição dele.
3. A IA pode **ler** o texto da seção e **preencher** campos de texto com o conteúdo que você aprovou.
4. A IA **nunca** clica em Salvar, Publicar, Enviar, Conectar, Seguir, Curtir ou Endossar.
5. Nada em lote: sem visitar outros perfis, sem coletar dados de terceiros, sem convites ou mensagens.
6. CAPTCHA ou aviso de atividade incomum: parar e devolver o controle.
7. A fonte da verdade continua sendo os seus arquivos; o LinkedIn é lido só para mostrar o "texto atual".

## Alternativas consideradas

| Opção                                           | Prós                                 | Contras                                                                   |
| ----------------------------------------------- | ------------------------------------ | ------------------------------------------------------------------------- |
| Sem acesso ao site                              | Risco zero com os termos do LinkedIn | Você copia e cola tudo à mão                                              |
| Automação completa (IA salva sozinha)           | Mais rápido                          | Viola a regra 3 e os termos do LinkedIn; risco de bloqueio da conta       |
| **Assistida, você clica em Salvar (escolhida)** | Mantém o controle com você           | Ainda é uma ferramenta automatizada lendo e preenchendo; ver risco abaixo |

## Consequências

- **Risco residual (suposição, sem evidência de caso real):** os termos de uso do LinkedIn restringem ferramentas automatizadas. Ler e preencher campos do próprio perfil, sem lote e com a pessoa presente, é de baixo risco, mas não há garantia. Se o LinkedIn mostrar qualquer aviso, volte ao modo sem acesso ao site (a IA entrega o texto e você cola) e registre um novo ADR.
- A matriz de `docs/arquitetura.md` limita o navegador a ler, localizar, preencher e rolar.

## Explicação em linguagem simples

A diferença entre robô e assistente: o robô entra sozinho e faz tudo; o assistente senta do seu lado, digita o texto que você aprovou e espera você apertar o botão. Escolhemos o assistente. Se o LinkedIn reclamar, volta para o "eu te passo o texto e você cola".
