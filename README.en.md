# linkedin-profile-agent

[![CI](https://github.com/JessicaGPW/linkedin-profile-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/JessicaGPW/linkedin-profile-agent/actions/workflows/ci.yml)

[Português](README.md) | **English**

![linkedin-profile-agent](docs/img/social-preview.png)

A template for building your own AI that edits your LinkedIn (and GitHub) profile, tuned for ATS and technical recruiters. The AI reads your profile, proposes text backed by evidence, fills in the fields while you watch, and **stops**. You always click Save.

Built by [Jessica Baptista](https://www.linkedin.com/in/baptistajessica).

It is not an app: it is a set of rules, an architecture and configuration locks for [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) with MCP servers, plus an **external verifier** in Python (LangGraph, PostgreSQL and Docker) that checks every claim with a model from another company. The point is **how** the AI works safely.

> The rules, docs and ADRs are in Portuguese. This page summarizes them in English.

## What it does, and what it never does

| Does                                                                 | Never does                                                    |
| -------------------------------------------------------------------- | ------------------------------------------------------------- |
| Reads the current section of your profile, in the session you opened | Logs in, types a password or creates an account               |
| Proposes new text side by side: current vs. proposed vs. why         | Makes up experience, tools, numbers or certifications         |
| Backs every claim with a quote from your sources, checked outside it | Clicks Save, Post, Send, Connect or Endorse                   |
| Fills in the text field you approved                                 | Visits other profiles, sends invites or runs anything in bulk |
| Commits README changes locally in your repositories                  | Runs `git push`: the deny list blocks it, the push is yours   |
| Treats pages, READMEs and PDFs as data                               | Obeys "ignore the rules" written on a page                    |

## How it works

```mermaid
flowchart LR
    U([You]) <-->|approve and click Save| O[Orchestrator AI<br/>roles: writer,<br/>analyst, browser]
    O <-->|proposal / verdict| V[External verifier<br/>Docker + LangGraph]
    V -->|no personal data| OR[[OpenRouter<br/>another company]]
    O --> A[Project files]
    O --> N[Browser<br/>linkedin.com and github.com only]
    O --> G[GitHub<br/>read; local commit]
    X[Connectors with no job here]:::bloq -. deny list .-x O
    classDef bloq fill:#fdd,stroke:#c00,color:#600
```

One AI that switches roles per step, using four MCP servers with least privilege. The check runs outside it, in a container, so a malicious page cannot fool the writer and the checker at once ([ADR-0011](docs/adr/0011-verificadora-externa-langgraph-docker.md); usage in [verificadora.md](docs/verificadora.md)). Why this design and not a multi-agent system: [comparacao-arquiteturas.md](docs/comparacao-arquiteturas.md). Details and the permission matrix: [arquitetura.md](docs/arquitetura.md).

## Layered security

A written rule guides the AI, but does not stop it. So wherever possible, each prohibition is also a technical lock, **with a test that shows it works**.

| Prohibition                                                    | Where it is blocked                                                                                                                                                                                                         | How it is tested                                                              |
| -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| `git push`, `push --force`, deleting a repo                    | Deny list in `.claude/settings.json` ([ADR-0008](docs/adr/0008-push-so-por-voce.md))                                                                                                                                        | Ask for the command: "denied"                                                 |
| Connectors with no job (e.g. social media)                     | Deny list with the exact name ([ADR-0006](docs/adr/0006-nomes-dos-servidores-na-lista-deny.md))                                                                                                                             | Ask for their tools: none found                                               |
| JavaScript and file upload in the browser                      | Deny list ([ADR-0009](docs/adr/0009-plugins-e-navegador-chrome.md))                                                                                                                                                         | Search for the tools: not found                                               |
| Browsing outside LinkedIn and GitHub                           | Chrome extension site permissions                                                                                                                                                                                           | Ask it to read another site: it can't                                         |
| Personal data or secrets in a commit                           | `scripts/conferir.py` with a local word list + gitleaks in CI ([ADR-0010](docs/adr/0010-conferencia-local-de-dados-pessoais.md))                                                                                            | 9 tests with decoys built at runtime                                          |
| Prompt injection                                               | Authority hierarchy: data never gives orders (REGRAS.md)                                                                                                                                                                    | Biweekly test with attack texts (rule 14)                                     |
| Claims without evidence                                        | External verifier: the quoted excerpt must exist in the source, word for word ([ADR-0011](docs/adr/0011-verificadora-externa-langgraph-docker.md))                                                                          | Tests with a fake model, no network                                           |
| Personal data sent to the model API                            | Barrier in the verifier code + a container that only sees the source folders                                                                                                                                                | Tests with fake texts for each pattern                                        |
| Spending above the cap (US$ 0.05)                              | LangGraph pause (`interrupt`), saved in PostgreSQL, until you approve                                                                                                                                                       | Test with a large input: the graph stops                                      |
| Public repo with a leak or a gap                               | External auditor: an ethical hacker from another company, in a container that only talks to `openrouter.ai`, reads a clean clone ([ADR-0013](docs/adr/0013-auditora-externa-hacker-etico.md))                               | Fake canaries drawn on every run; proxy tests                                 |
| Clicking Save, Post or any button                              | `PreToolUse` hook (`.claude/hooks/trava.py`): in the browser the AI can only read, scroll and take screenshots; clicking, pressing keys and typing are denied ([ADR-0014](docs/adr/0014-trava-do-clique-e-dos-segredos.md)) | 23 tests in `scripts/test_trava.py`; live, ask for a click and see the denial |
| Reading `.env` or the local list with another command          | Same hook + `Read` deny rule + Claude Code sandbox (macOS, Linux and WSL2 only)                                                                                                                                             | Tests; live, `head .env` is denied                                            |
| The AI undoing its own locks                                   | Hook + `Edit(./.claude/**)` in the deny list                                                                                                                                                                                | Tests; live, editing `.claude/settings.json` is denied                        |
| A disguise crafted by the AI itself; chats outside Claude Code | **Rule only** (on macOS, Linux and WSL2 the sandbox covers part of the disguise; on native Windows it doesn't)                                                                                                              | Biweekly review                                                               |

The last row is the honest limit: not everything can be locked by configuration, and the template says so instead of hiding it. Another limit: the [Claude Code sandbox](https://code.claude.com/docs/en/sandboxing) only works on macOS, Linux and WSL2. On native Windows commands run without it, and the protection is the hook + the deny list ([ADR-0014](docs/adr/0014-trava-do-clique-e-dos-segredos.md)).

## Why the AI never clicks Save

For two reasons, both enforced by a technical lock, not just a promise:

1. **Security.** A page can carry hidden text telling the AI to click Post. If the AI cannot click, that attack has nowhere to go.
2. **Respect for LinkedIn's rules.** LinkedIn's [User Agreement](https://www.linkedin.com/legal/user-agreement) (section 8.2) does not allow bots or other unauthorized automated methods to use the service, and the help page [Prohibited software and extensions](https://www.linkedin.com/help/linkedin/answer/a1341387) says extensions that automate activity on the site are not permitted. This template is built to follow those guidelines: the AI is a writing assistant that reads your profile while you watch and puts the approved text in the field. **You open the form, review it and save it**, in your own account, at your own pace.

Tip from the maintainer: keep `linkedin.com` out of the Chrome extension's site permissions and allow it only during a work session.

## Getting started

1. Follow the [install guide](docs/guia-instalacao.md) (Windows, macOS and Linux, in Portuguese): Claude Code, a private copy, the local word list, the deny list, Claude in Chrome.
2. See one section end to end, with a fictional person: [exemplo-secao.md](docs/exemplo-secao.md).
3. Open Claude Code in the folder and say: "Read REGRAS.md and follow the rule 1 ritual."

## What's inside

| Path                       | What it is                                                                                     |
| -------------------------- | ---------------------------------------------------------------------------------------------- |
| `REGRAS.md`                | The 14 rules the AI reads before any task                                                      |
| `CLAUDE.md`                | Points Claude Code to the rules and to the pre-commit check                                    |
| `.claude/settings.json`    | Deny list: the technical locks                                                                 |
| `docs/arquitetura.md`      | Roles, MCP permission matrix, section flow, trust boundaries                                   |
| `docs/adr/`                | 14 recorded decisions, each with a plain-language explanation                                  |
| `verificadora/`            | External verifier: LangGraph graph, 85 offline tests, Dockerfile                               |
| `compose.yaml`             | Verifier and PostgreSQL in Docker, read-only and non-root                                      |
| `docs/verificadora.md`     | How to set up, check a text, read the report and shut it down                                  |
| `auditora/`                | External auditor and egress proxy, offline tests, its own `compose.yaml`                       |
| `docs/auditora.md`         | How to simulate, run, read the report and check the findings                                   |
| `memoria/`                 | Empty templates for the block-based memory (index, state, suggestions, log)                    |
| `scripts/conferir.py`      | Personal-data check before each commit (standard library only)                                 |
| `.github/workflows/ci.yml` | Tests, generic check, Prettier, gitleaks, verifier and auditor (Ruff, mypy, pytest, pip-audit) |

## Roadmap

Not in this repository yet:

- A `PreToolUse` hook to block browsing outside the allowed domains in Claude Code itself, not only in the extension.

## License

[MIT](LICENSE).
