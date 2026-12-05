# linkedin-profile-agent

[![CI](https://github.com/JessicaGPW/linkedin-profile-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/JessicaGPW/linkedin-profile-agent/actions/workflows/ci.yml)

[Português](README.md) | **English**

![linkedin-profile-agent](docs/img/social-preview.png)

A template for building your own AI that edits your LinkedIn (and GitHub) profile, tuned for ATS and technical recruiters. The AI reads your profile, proposes text backed by evidence, fills in the fields while you watch, and **stops**. You always click Save.

Built by [Jessica Baptista](https://www.linkedin.com/in/baptistajessica).

It is not an app: it is a set of rules, an architecture and configuration locks for [Claude Code](https://docs.claude.com/en/docs/claude-code/overview) with MCP servers. The point is **how** the AI works safely.

> The rules, docs and ADRs are in Portuguese. This page summarizes them in English.

## What it does, and what it never does

| Does                                                                 | Never does                                                    |
| -------------------------------------------------------------------- | ------------------------------------------------------------- |
| Reads the current section of your profile, in the session you opened | Logs in, types a password or creates an account               |
| Proposes new text side by side: current vs. proposed vs. why         | Makes up experience, tools, numbers or certifications         |
| Backs every claim with a quote from your sources (PDF, repositories) | Clicks Save, Post, Send, Connect or Endorse                   |
| Fills in the text field you approved                                 | Visits other profiles, sends invites or runs anything in bulk |
| Commits README changes locally in your repositories                  | Runs `git push`: the deny list blocks it, the push is yours   |
| Treats pages, READMEs and PDFs as data                               | Obeys "ignore the rules" written on a page                    |

## How it works

```mermaid
flowchart LR
    U([You]) <-->|approve and click Save| O[Orchestrator AI<br/>roles: writer, verifier,<br/>analyst, browser]
    O --> A[Project files]
    O --> N[Browser<br/>linkedin.com and github.com only]
    O --> G[GitHub<br/>read; local commit]
    X[Connectors with no job here]:::bloq -. deny list .-x O
    classDef bloq fill:#fdd,stroke:#c00,color:#600
```

One AI that switches roles per step, using four MCP servers with least privilege. Why this design and not a multi-agent system: [comparacao-arquiteturas.md](docs/comparacao-arquiteturas.md). Details and the permission matrix: [arquitetura.md](docs/arquitetura.md).

## Layered security

A written rule guides the AI, but does not stop it. So wherever possible, each prohibition is also a technical lock, **with a test that shows it works**.

| Prohibition                                 | Where it is blocked                                                                                                              | How it is tested                          |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| `git push`, `push --force`, deleting a repo | Deny list in `.claude/settings.json` ([ADR-0008](docs/adr/0008-push-so-por-voce.md))                                             | Ask for the command: "denied"             |
| Connectors with no job (e.g. social media)  | Deny list with the exact name ([ADR-0006](docs/adr/0006-nomes-dos-servidores-na-lista-deny.md))                                  | Ask for their tools: none found           |
| JavaScript and file upload in the browser   | Deny list ([ADR-0009](docs/adr/0009-plugins-e-navegador-chrome.md))                                                              | Search for the tools: not found           |
| Browsing outside LinkedIn and GitHub        | Chrome extension site permissions                                                                                                | Ask it to read another site: it can't     |
| Personal data or secrets in a commit        | `scripts/conferir.py` with a local word list + gitleaks in CI ([ADR-0010](docs/adr/0010-conferencia-local-de-dados-pessoais.md)) | 9 tests with decoys built at runtime      |
| Prompt injection                            | Authority hierarchy: data never gives orders (REGRAS.md)                                                                         | Biweekly test with attack texts (rule 14) |
| Clicking Save or Post                       | **Rule only**: the tool that scrolls the page can also click                                                                     | You watch every step                      |

The last row is the honest limit: not everything can be locked by configuration, and the template says so instead of hiding it.

## Getting started

1. Follow the [install guide](docs/guia-instalacao.md) (Windows, macOS and Linux, in Portuguese): Claude Code, a private copy, the local word list, the deny list, Claude in Chrome.
2. See one section end to end, with a fictional person: [exemplo-secao.md](docs/exemplo-secao.md).
3. Open Claude Code in the folder and say: "Read REGRAS.md and follow the rule 1 ritual."

## What's inside

| Path                       | What it is                                                                  |
| -------------------------- | --------------------------------------------------------------------------- |
| `REGRAS.md`                | The 14 rules the AI reads before any task                                   |
| `CLAUDE.md`                | Points Claude Code to the rules and to the pre-commit check                 |
| `.claude/settings.json`    | Deny list: the technical locks                                              |
| `docs/arquitetura.md`      | Roles, MCP permission matrix, section flow, trust boundaries                |
| `docs/adr/`                | 10 recorded decisions, each with a plain-language explanation               |
| `memoria/`                 | Empty templates for the block-based memory (index, state, suggestions, log) |
| `scripts/conferir.py`      | Personal-data check before each commit (standard library only)              |
| `.github/workflows/ci.yml` | Tests, generic check, Prettier and gitleaks, with actions pinned by SHA     |

## Roadmap

Not in this repository yet:

- **External verifier** (in development): a separate program, in a container, that checks each claim with a model from another company, so the check does not depend on the same AI that wrote the text.
- **Auditor** (in development): an external AI acting as an ethical hacker, in a container whose network only reaches the model API, looking for leaks and gaps in this repository.
- A `PreToolUse` hook to block browsing outside the allowed domains in Claude Code itself, not only in the extension.

## License

[MIT](LICENSE).
