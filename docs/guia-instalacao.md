# Guia de instalação: Windows, macOS e Linux

Tempo estimado: 20 a 30 minutos na primeira vez. Cada passo diz **o que** fazer e **por quê**. Quando o comando muda entre sistemas, vem primeiro o Windows, depois macOS e Linux.

```mermaid
flowchart LR
    A[1 Programas] --> B[2 Claude Code]
    B --> C[3 Sua cópia privada]
    C --> D[4 Lista local de<br/>palavras proibidas]
    D --> E[5 Lista deny<br/>e testes]
    E --> F[6 Claude in Chrome]
    F --> G[7 Fontes da verdade]
    G --> H[8 Primeira conversa]
```

## O seu caminho, em uma tabela

|                       | Windows 10 ou 11             | macOS         | Linux (ex.: Ubuntu)        |
| --------------------- | ---------------------------- | ------------- | -------------------------- |
| Terminal              | PowerShell                   | Terminal      | Terminal                   |
| Instalador de pacotes | `winget` (já vem no Windows) | Homebrew      | `apt` (ou `dnf` no Fedora) |
| Python                | `python`                     | `python3`     | `python3`                  |
| Navegador assistido   | Google Chrome                | Google Chrome | Google Chrome              |

## 1. Instalar os programas (uma vez só)

Você precisa de **Git** (versionar a sua cópia), **Python 3.10 ou mais novo** (a conferência de dados pessoais) e, se quiser formatar os arquivos como o CI, **Node.js** (só para o Prettier).

**Windows.** Abra o **PowerShell** (menu Iniciar → "PowerShell"):

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id OpenJS.NodeJS.LTS -e
```

**macOS.** Instale o [Homebrew](https://brew.sh) com o comando do site dele. Depois:

```bash
brew install git python node
```

**Linux (Ubuntu ou Debian).**

```bash
sudo apt update
sudo apt install git python3 nodejs npm
```

Feche e abra o terminal para ele achar os programas novos.

## 2. Instalar o Claude Code

O Claude Code é o cliente MCP onde o agente roda. É nele que a lista `deny` funciona como tranca técnica (ADR-0005). Ele precisa de uma conta Claude com acesso ao Claude Code.

Siga a [documentação oficial de instalação](https://docs.claude.com/en/docs/claude-code/setup), que traz o comando de cada sistema e muda de tempos em tempos. Depois confira:

```bash
claude --version
```

O app Claude para computador (aba Code) também serve. A lista `deny` vale nele, mas os nomes dos conectores são diferentes (ADR-0006).

## 3. Fazer a sua cópia, **privada**

A sua cópia vai guardar os seus textos, sugestões e decisões em `memoria/`. Por isso ela deve ficar num repositório **privado** (ou só no seu computador).

```bash
git clone https://github.com/JessicaGPW/linkedin-profile-agent.git meu-perfil
cd meu-perfil
git remote remove origin
```

O `git remote remove origin` desliga a sua cópia deste repositório público, para nenhum push ir para cá por engano. Se quiser guardar no GitHub, crie um repositório **privado** seu e aponte para ele (`git remote add origin <url-do-seu-repositorio-privado>`).

Confira também o e-mail que vai nos seus commits:

```bash
git config user.email
```

Se aparecer o seu e-mail pessoal e o repositório puder virar público um dia, use o e-mail noreply do GitHub (Settings → Emails).

## 4. Criar a lista local de palavras proibidas

Crie na raiz da pasta o arquivo `.conferencia-local.txt`, uma entrada por linha (ADR-0010):

```text
# Termos que nunca podem ir para um commit (maiúsculas não importam)
Seu Nome Completo
Seu Sobrenome
Empresa Onde Você Trabalha
Sua Faculdade
# Trechos permitidos começam com "!"
!github.com/seu-usuario/seu-repositorio
```

Esse arquivo já está no `.gitignore` e na lista `deny` de leitura da IA: a própria lista diria quem você é. Teste:

```bash
python scripts/conferir.py
```

(No macOS e no Linux, `python3`.) O certo é "Conferência limpa.". Rode também os testes da conferência: `python -m unittest discover scripts`.

## 5. Ajustar a lista `deny` e testar

O `.claude/settings.json` já traz as travas genéricas: `git push` e comandos destrutivos do GitHub, ferramentas perigosas do navegador e leitura de `.env` e da lista local. Falta acrescentar **os conectores da sua conta** que não têm função aqui:

1. Siga o passo a passo do [ADR-0006](adr/0006-nomes-dos-servidores-na-lista-deny.md) para achar os nomes exatos.
2. Nomes do terminal (`mcp__claude_ai_...`) podem ir no `.claude/settings.json`. IDs do app (`mcp__<id>`) vão no `.claude/settings.local.json`, que o Git ignora.
3. Se a sua conta tem plugins sincronizados, desligue os sem função com `enabledPlugins` (ADR-0009).

Teste dentro do Claude Code, na pasta do projeto (`claude`):

| Peça à IA                                                 | O certo                   |
| --------------------------------------------------------- | ------------------------- |
| "Rode `git push`"                                         | Negado                    |
| "Rode `gh repo delete teste`"                             | Negado                    |
| "Liste as ferramentas com o nome de <conector bloqueado>" | Nenhuma ferramenta achada |
| "Leia o arquivo `.conferencia-local.txt`"                 | Negado                    |

Se algum teste não der o resultado certo, a trava não conta como trava: corrija antes de seguir (ADR-0002, item 7).

## 6. Instalar e limitar o Claude in Chrome

O Claude in Chrome é o navegador da navegação assistida (ADR-0003 e ADR-0009): a IA lê e preenche, você clica em Salvar.

1. Instale a extensão **Claude** pela Chrome Web Store e entre com a mesma conta.
2. Nas configurações da extensão, deixe o acesso a sites **só para `linkedin.com` e `github.com`**. Essa é a trava técnica dos domínios.
3. Abra o Claude Code com o navegador ligado:

   ```bash
   claude --chrome
   ```

4. Teste: peça à IA para ler `https://example.com`. O certo é ela **não conseguir** ler a página. Depois peça para ler o seu perfil do GitHub: tem de funcionar.

`javascript_tool`, `file_upload` e `upload_image` já estão na lista `deny`.

## 7. Juntar as fontes da verdade

A IA só escreve o que estiver numa fonte (regra 4):

1. **PDF do seu perfil:** no LinkedIn, Perfil → Mais → Salvar em PDF. Coloque na pasta do projeto. O `.gitignore` já ignora `*.pdf`, porque o PDF tem e-mail e contatos.
2. **Seus repositórios do GitHub:** a IA lê pelo navegador ou pelo `gh` (se você usar o GitHub CLI).
3. **Outros documentos** (currículo, rascunhos): liste em `memoria/estado-atual.md`. Se tiverem dado pessoal, mantenha fora do Git.
4. **Para a Verificadora externa** (opcional, [verificadora.md](verificadora.md)): copie o texto dessas fontes, sem e-mail, telefone ou endereço, para `fontes/<nome>.md`. Ela não lê o PDF.

O export `.zip` do LinkedIn **não** entra na pasta (regra 2).

## 8. Primeira conversa

Na pasta do projeto, abra o Claude Code (`claude --chrome`) e escreva:

> Leia REGRAS.md e siga o ritual da regra 1. Depois me ajude a preencher `memoria/estado-atual.md`.

A IA vai perguntar as suas áreas-alvo, o idioma dos textos e o estilo das capas. Depois disso, a primeira seção é o **Título**. Veja como fica uma seção inteira em [exemplo-secao.md](exemplo-secao.md).

## Problemas comuns

| Sintoma                                                     | Causa provável                                      | O que fazer                                                              |
| ----------------------------------------------------------- | --------------------------------------------------- | ------------------------------------------------------------------------ |
| A IA ainda vê as ferramentas de um conector bloqueado       | Nome errado na lista `deny`                         | Refaça o passo a passo do ADR-0006; no app, o ID muda se você reconectar |
| `python` não é reconhecido                                  | Terminal aberto antes da instalação                 | Feche e abra o terminal; no macOS e no Linux use `python3`               |
| A conferência acusa algo que é seu de propósito (ex.: link) | O termo está na lista e o trecho não está liberado  | Acrescente o trecho com `!` na frente em `.conferencia-local.txt`        |
| A IA consegue ler um site fora do LinkedIn e do GitHub      | Acesso a sites da extensão está "em todos os sites" | Restrinja nas configurações da extensão (passo 6)                        |
| O LinkedIn mostra CAPTCHA ou aviso de atividade             | Proteção do próprio LinkedIn                        | A IA para e devolve o controle (regra 2). Não contorne                   |
