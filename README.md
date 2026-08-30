# Vuln Matter Skill

A drop-in **skill** that teaches any AI coding agent (Claude, Claude Code, ChatGPT/Codex, or similar) how and when to query the [Vuln Matter](https://www.vulnmatter.com) vulnerability-intelligence API — and how to turn its output into a prioritized, plain-language remediation plan instead of raw JSON.

> Install the skill, set an API key, keep coding normally. The agent brings up Vuln Matter findings when they're relevant, already prioritized and explained.

Not:

> Learn the Vuln Matter API and call it by hand.

---

## Table of contents

- [What this repository contains](#what-this-repository-contains)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation](#installation)
- [Getting started: API key setup](#getting-started-api-key-setup)
- [Configuration](#configuration)
- [Usage](#usage)
  - [As an agent skill](#as-an-agent-skill)
  - [As a standalone CLI](#as-a-standalone-cli)
- [Core workflows](#core-workflows)
- [How findings are prioritized](#how-findings-are-prioritized)
- [API reference (summary)](#api-reference-summary)
- [Security notes](#security-notes)
- [Repository structure](#repository-structure)
- [Compatibility](#compatibility)
- [Project status / known gaps](#project-status--known-gaps)
- [License](#license)

---

## What this repository contains

Vuln Matter is a vulnerability-intelligence API: given packages/versions, CVE IDs, a CPE string, or a vendor+product pair, it returns findings enriched with prioritization signals — Vuln Matter's own priority score, CISA KEV (Known Exploited Vulnerabilities) status, EPSS (exploit prediction), CVSS, affected version ranges, weaknesses/CWE, and references.

This skill does **not** add capabilities to Vuln Matter itself. It packages the knowledge an AI coding agent needs to:

- know **when** it's worth calling Vuln Matter — **unprompted, the first time it touches a project** with dependency manifests (this is the main point of installing it, not an afterthought); reactively, when asked; and proactively, when it notices a dependency change,
- know **what** to send it (packages, CVE IDs, vendor/product, CPE strings),
- **combine** package-level and CVE-level responses into a coherent picture, and
- **explain** the result to a developer in plain language, ordered by real remediation priority — instead of dumping raw API JSON.

Two pieces make this up:

| File | Purpose |
|---|---|
| [`SKILL.md`](./SKILL.md) | The actual skill definition consumed by an AI agent: authentication rules, endpoint reference, the five core workflows (including the unprompted baseline scan), prioritization logic, and how results should be explained. This is the source of truth — read it for full detail. |
| [`scripts/vulnmatter.py`](./scripts/vulnmatter.py) | A zero-dependency Python CLI wrapper around the Vuln Matter API, usable directly by an agent (or a human) without hand-writing HTTP calls. |

## How it works

This skill fires on three triggers. The first is the reason to install it at all: a developer (or a security-conscious corporate client) shouldn't have to remember to ask for a check — opening the project should be enough.

### 1. Baseline scan — unprompted, the first time the agent touches the project

```text
Agent starts substantively working in the project this session
(exploring it, answering a question about it, making a change)
                         |
                         v
       Dependency manifests present?  (plain filesystem check)
                         |
                    no --+-- yes
                    |         |
                 do nothing   v
                       Already scanned this session? --- yes --> skip, keep going
                                     | no
                                     v
                    VULNMATTER_API_KEY set?  (cheap local check, no network call yet)
                                     |
                       no -----------+----------- yes
                       |                            |
                       v                            v
              mention it once,             Vuln Matter package lookup
              briefly, and keep             -> CVE IDs -> CVE prioritization
              going with the task           (KEV, EPSS, CVSS, priority)
                                                     |
                                                     v
                                   Nothing found: one line, done.
                                   Findings, none urgent: short summary,
                                   offer full detail.
                                   Anything CISA KEV / urgent: full explained
                                   write-up immediately, unprompted.
```

This is the moment `VULNMATTER_API_KEY` is actually requested: not at session
start regardless of context, and not hidden inside a failed API call, but
right here — after confirming there's something worth checking, and only
once per session if it's missing. It's also the moment "a package review is
needed" gets detected in the first place: the presence of a manifest file,
checked as soon as the agent is doing real work in the repository, not on a
bare greeting.

### 2. Reactive — the developer asks directly, any time

Same package/CVE lookup and explanation, triggered by a direct question
instead of by opening the project. See the example phrases under
[Usage](#usage) below. This works **on demand, at any point in the
session** — it's not limited to first touch, and an explicit ask always
runs a fresh check against the live API, overriding the "once per session"
throttling on the baseline scan (trigger 1).

### 3. Proactive — a dependency actually changes

```text
Developer changes a dependency (install / upgrade / downgrade / manifest edit)
                         |
                         v
              Agent observes the change
                         |
                         v
        Vuln Matter package lookup (name + resolved version)
                         |
                         v
                Associated CVE IDs
                         |
                         v
         Vuln Matter CVE prioritization (KEV, EPSS, CVSS, priority)
                         |
                         v
     Plain-language, priority-ordered recommendation for the developer
```

This one only fires where the host agent can actually see the change (a
visible diff or edited file) — see [Compatibility](#compatibility).

See [Core workflows](#core-workflows) for the full step-by-step behind each
trigger.

## Requirements

- A Vuln Matter API key (request access from the official site: [https://www.vulnmatter.com](https://www.vulnmatter.com)).
- Python 3 (standard library only — no `pip install` required) if you use `scripts/vulnmatter.py` directly.
- An AI coding agent capable of reading repository-based instructions (Claude Code, Claude, ChatGPT/Codex, or any similar tool) if you want the skill behavior described in `SKILL.md`.

## Installation

1. Clone or copy this repository (or just the two files above) into wherever your agent looks for skills. For example, for Claude Code:

   ```bash
   git clone https://github.com/VulnMatter/vulnmatter_skill.git .claude/skills/vuln-matter
   ```

   For an agent that doesn't have a dedicated "skills" mechanism, simply make sure `SKILL.md` is included in the agent's context/instructions (or in the repository it's operating on).

2. Set your API key as an environment variable (see [Configuration](#configuration)).

3. Keep working normally — the agent will bring up Vuln Matter findings when a workflow in `SKILL.md` applies.

## Getting started: API key setup

Vuln Matter requires an API key for every API request. The skill and CLI both
expect the key in:

```text
VULNMATTER_API_KEY
```

If you do not have a key yet, request access from the official Vuln Matter
website:

```text
https://www.vulnmatter.com
```

LinkedIn can be used as an alternative contact channel for the official Vuln
Matter team.

Set the variable in your environment (examples use placeholders only):

```powershell
# Windows PowerShell
$env:VULNMATTER_API_KEY = "your-api-key-here"
```

```bash
# Linux / macOS
export VULNMATTER_API_KEY="your-api-key-here"
```

```dotenv
# Optional: only if your local tooling/agent loads .env files
VULNMATTER_API_KEY=your-api-key-here
```

Security requirements:

- Never commit API keys to this repository.
- Never include API keys in pull requests, commits, logs, screenshots, or chat.
- If you use `.env`, keep it local and git-ignored.

## Configuration

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `VULNMATTER_API_KEY` | Yes | — | Sent as the `X-API-Key` header on every request. |
| `VULNMATTER_BASE_URL` | No | `https://api.vulnmatter.com` | Override to point the CLI at a self-hosted instance. |

```bash
export VULNMATTER_API_KEY="your-key-here"
# optional, only for self-hosted deployments:
export VULNMATTER_BASE_URL="http://127.0.0.1:8000"
```

If `VULNMATTER_API_KEY` is missing, or a request comes back `401`/`403`, both the skill and the CLI are designed to **stop and say so explicitly** rather than silently skipping the security check.

## Usage

### As an agent skill

Once installed, you don't call anything directly — you just work as usual, and:

- **The first time** the agent does real work in the project this session, if there are dependency manifests, it runs a baseline check on its own and mentions the result briefly (or immediately, in full, if something urgent turns up) — see [How it works](#how-it-works).
- **Any time you ask directly**, e.g.:
  - "Analyze the dependencies in this project" / "Are these packages safe?"
  - "Review my `requirements.txt` / `package.json` / `*.csproj`"
  - "Which vulnerability should I fix first?"
  - "Analyze this CVE" / "What does CVE-2025-XXXXX mean for us?"
  - "Check whether `<vendor>`'s `<product>` is vulnerable"
  - "Review this pull request's dependency changes"
  - "Run the Vuln Matter check again" — always forces a fresh, live re-check, even right after a baseline scan already ran
  - `/vulnmatter` (or `/vulnmatter scan` / `packages ...` / `cve ...` / `search ...`) — an explicit command convention recognized as plain text on any platform, and wired up as a real slash command on Claude Code via [`.claude/commands/vulnmatter.md`](./.claude/commands/vulnmatter.md). See `SKILL.md`'s "Explicit command convention" for the full argument list.
- **Whenever** it notices you installing, upgrading, downgrading, or hand-editing a dependency manifest — the same way it might suggest running a linter — as long as the host environment lets it observe the change (a visible diff or edited file).

### As a standalone CLI

`scripts/vulnmatter.py` has no third-party dependencies — only the Python standard library — so it runs anywhere Python 3 is available.

The all-in-one command is `scan`: point it at a project and it walks the
tree for manifests across **Python** (`requirements.txt`, `poetry.lock`),
**Node/npm** — React apps included — (`package-lock.json`, `yarn.lock`,
`package.json` as a last resort), and **.NET** (`packages.lock.json`,
`*.csproj`, `packages.config`), extracts concrete package/version pairs,
batches them against Vuln Matter, and prints the results already ordered
by priority:

```bash
python scripts/vulnmatter.py scan .
python scripts/vulnmatter.py scan path/to/project --json   # structured output
```

```bash
# Check one or more packages by exact name==version
python scripts/vulnmatter.py packages pymongo==4.6.1 nginx==1.25.1

# Same, but via the bulk POST endpoint (preferred for a full manifest)
python scripts/vulnmatter.py packages-bulk pymongo==4.6.3 nginx==1.25.1

# Full record for one CVE
python scripts/vulnmatter.py cve CVE-2024-22443

# Multiple CVEs at once
python scripts/vulnmatter.py cves CVE-2025-61772 CVE-2025-61771 CVE-2025-59830

# Just the priority signal for one CVE (lighter than the full record)
python scripts/vulnmatter.py score CVE-2024-22443

# Aggregated report across several CVEs
python scripts/vulnmatter.py report CVE-2024-22443 CVE-2025-61772

# Vendor/product search
python scripts/vulnmatter.py search arubanetworks edgeconnect_sd-wan_orchestrator

# CPE 2.3 string search
python scripts/vulnmatter.py cpesearch "cpe:2.3:a:arubanetworks:edgeconnect_sd-wan_orchestrator:*:*:*:*:*:*:*:*"

# What's new
python scripts/vulnmatter.py recent --time-range 7d

# Trend data
python scripts/vulnmatter.py trends --metric new_cves --time-range 90d --group-by priority
```

Every subcommand prints pretty-formatted JSON to stdout. Run the script with no arguments (or an unknown subcommand) to see the full usage text.

## Core workflows

`SKILL.md` defines five workflows an agent follows depending on what triggered it:

0. **Baseline Scan on First Touch** — the unprompted check described in [How it works](#how-it-works): detect manifests, check the API key, run workflow 1, and report — briefly if clean, immediately and in full if something urgent (e.g. CISA KEV) turns up. Runs once per session.
1. **Dependency Security Review** — find every manifest/lockfile in the project (Python, Node/npm, .NET), extract concrete package versions, batch-query Vuln Matter, correlate the returned CVEs, and present findings ordered by remediation priority (not by list order). `scripts/vulnmatter.py scan` implements this end to end.
2. **Proactive Package Change Review** — when a dependency is being installed/upgraded/downgraded/edited, check just the changed package(s) and flag anything the new version introduces that the old one didn't have.
3. **CVE Prioritization** — when CVE IDs are already known (from a scanner, advisory, or ticket), go straight to the CVE endpoints and produce the explained, prioritized write-up.
4. **Vendor / Product Vulnerability Research** — for "is `<product>` affected" questions, search by vendor/product or CPE string, check the project's actual version against the returned affected ranges, then run CVE prioritization on anything relevant.

See `SKILL.md` for the exact endpoint sequence and API calls behind each workflow.

## How findings are prioritized

CVSS alone does not determine remediation order. The skill instructs the agent to weigh, together:

- **Vuln Matter priority** — the platform's own composite signal.
- **CISA KEV status** — actively exploited in the wild; a strong signal to move something up regardless of CVSS.
- **EPSS** — probability of exploitation.
- **CVSS** (base score / severity) — severity *if* exploited, not likelihood.
- **Affected version ranges** — is the project's resolved version actually inside the affected range?
- **Exploitability characteristics** — attack vector, complexity, privileges required, user interaction, when present.
- **Application context** — is the vulnerable code path actually reachable given how the project uses the package (e.g. a server-only CVE in a build-time-only dependency is lower real-world risk)?

The agent is expected to state explicitly which of these signals drove a finding up or down, and to keep **facts from Vuln Matter** (CVE data, CVSS, EPSS, KEV, priority) visibly separate from its **own inferences** about the project (reachability, dev-only vs. shipped, likely breaking changes).

## API reference (summary)

All endpoints require the `X-API-Key` header. Base URL: `https://api.vulnmatter.com`.

| Purpose | Method & path |
|---|---|
| Single package/version | `GET /v1/prioritizer/packages?packages=name==version` |
| Multiple packages (preferred for a full manifest) | `POST /v2/prioritizer/packages` |
| Single CVE, full record | `GET /v1/prioritizer/{cve_id}` |
| Multiple CVEs, with filters | `GET /v1/prioritizer/cves?ids=...` |
| Priority signal only | `GET /v1/prioritizer/score/{cve_id}` |
| Aggregated report | `GET /v1/prioritizer/report/{cve_id},{cve_id2},...` |
| Vendor/product search | `GET /v1/prioritizer/search/{vendor}/{product}` |
| CPE 2.3 string search | `GET /v1/prioritizer/cpesearch/{cpe}` |
| Recently published | `GET /v1/prioritizer/recent?time_range=7d` |
| Vulnerabilities by publish date range | `GET /v1/prioritizer/date?pubStartDate=...&pubEndDate=...` |
| Trend metrics | `GET /v1/prioritizer/trends?metric=new_cves&time_range=90d&group_by=priority` |
| Sightings | `GET /v1/sighting/?vuln_id={cve_id}` |

This table is a summary — see `SKILL.md`'s **Endpoint reference** section for full query parameters, an annotated example CVE response, and notes on which response fields feed into prioritization.

## Security notes

- The API key is read from the `VULNMATTER_API_KEY` environment variable — it is never hardcoded anywhere in this repository or written into a project by the skill.
- **When it's checked**: lazily, right before the first Vuln Matter call of the session — after confirming there's something worth checking (manifests present, or a direct question, or a dependency change), never at session start regardless of context, and never silently. If missing, the agent explains onboarding once, preserves the original request intent, and resumes the pending Vuln Matter workflow after `VULNMATTER_API_KEY` is available.
- The agent is instructed to never print the full key value in chat, logs, or command echoes.
- The agent should never ask you to paste an API key into the conversation.
- Never commit a key to source control. If you use a local `.env` file for development, make sure it's `.gitignore`d.
- Example requests in code, docs, or chat should use a placeholder (`$VULNMATTER_API_KEY` or `<API_KEY>`) — never a real key.
- If the key is missing or rejected, the agent is expected to say so plainly rather than silently presenting a code review as if a vulnerability check had happened.

## Repository structure

```text
vulnmatter_skill/
├── README.md                    # this file — human-facing overview, setup, and usage
├── README.es.md                 # Spanish translation of this file
├── SKILL.md                     # the skill definition consumed by an AI agent
├── .claude/
│   └── commands/
│       └── vulnmatter.md        # native Claude Code slash command (`/vulnmatter`)
└── scripts/
    ├── vulnmatter.py            # zero-dependency CLI wrapper around the Vuln Matter API
    └── README.md                # setup/usage notes specific to the CLI script
```

## Compatibility

This skill is designed to work with any AI coding agent that can read repository-based instructions and make HTTP requests — including, but not limited to, Claude / Claude Code and ChatGPT / Codex. It intentionally does not assume:

- a specific MCP server (not required for this version; may be added later as an additional integration path),
- a universal filesystem watcher or package-manager hook — the change-triggered behavior (trigger 3) only applies where the host agent can actually observe a dependency change.

The baseline scan (trigger 1) only assumes the agent can read files in the project it's working in — true of essentially any coding agent — so it's the one trigger that should work everywhere this skill is installed, regardless of platform-specific hooks.

If you adapt this skill for a specific platform, keep the workflow and prioritization logic in `SKILL.md` unchanged and only adjust how the instructions are packaged or invoked for that platform.

## Project status / known gaps

- The exact response schema for the `packages` / `packages-bulk` endpoints has not yet been captured from a live call — only the single-CVE record schema is confirmed. Verify against a live response and update `SKILL.md` accordingly.
- Worked examples under an `examples/` directory are planned but not yet written.
- The project's Postman collection also documents a `Legacy` variant of the single-CVE lookup (`/v1/prioritizer/?cve=...` as a query param) and a `Local` folder pointed at `http://127.0.0.1:8000` for self-hosted development — both intentionally omitted from the public skill, which targets the hosted endpoints unless `VULNMATTER_BASE_URL` is explicitly overridden.
- `SKILL.md`'s frontmatter references a `LICENSE` file in this repository; it has not been added yet.

## License

See the `LICENSE` file in this repository once added. Until then, no license terms are published — treat the contents as all-rights-reserved by the repository owner.
