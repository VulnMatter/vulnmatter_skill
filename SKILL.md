---
name: vuln-matter
description: Use as soon as this skill is active in a project with dependency manifests, to run an unprompted baseline check for outdated/deprecated packages with known CVEs — this is the main point of installing the skill, not just something to do when asked. Also use when a developer is adding, upgrading, downgrading, or reviewing dependencies, or asking about specific CVEs, a vendor/product's known vulnerabilities, or "which vulnerability should I fix first." Queries the Vuln Matter API to find package/CVE findings, enrich them with prioritization signals (Vuln Matter priority, CISA KEV, EPSS, CVSS), and turn the result into a prioritized, plain-language remediation plan instead of raw JSON. Not required for general coding questions unrelated to dependencies or vulnerabilities.
license: See LICENSE in this repository.
---

# Vuln Matter Skill

## What this is

Vuln Matter is a vulnerability-intelligence API: given packages/versions, CVE
IDs, a CPE string, or a vendor+product pair, it returns findings and a
prioritization signal (Vuln Matter priority, CISA KEV status, EPSS, CVSS,
affected version ranges, weaknesses/CWE, references).

This skill does not add new capabilities to Vuln Matter. It teaches an AI
coding agent when it's worth calling Vuln Matter, what to send it, how to
combine the package-level and CVE-level responses, and how to turn the
result into something a developer can act on — instead of requiring the
developer to know Vuln Matter's endpoints at all.

The developer experience this is meant to produce:

> Install the skill, set an API key, keep coding normally. The agent brings
> up Vuln Matter findings when they're relevant, already prioritized and
> explained.

Not:

> Learn the Vuln Matter API and call it by hand.

## Authentication

Base URL: `https://api.vulnmatter.com`

Every request is authenticated with an API key sent as a custom header:

```http
X-API-Key: <your key>
```

Read the key from an environment variable — do not hardcode it anywhere in
this repository or the developer's project:

```text
VULNMATTER_API_KEY
```

**Prefer calling `scripts/vulnmatter.py` over building requests by hand.**
It reads `VULNMATTER_API_KEY` from the environment and attaches the header
itself, so the agent never has to construct the header, type the key, or
risk echoing it into chat/logs. See `scripts/README.md` for the one-time
setup (exporting the variable) and the full command list. Only fall back to
raw HTTP calls if the script is unavailable in your environment for some
reason — and if you do, still read the key from the environment, never
from a literal in the request.

Rules either way:

- Never print the full key value in chat, logs, or command echoes.
- Never commit a key to source control. If you're using a local `.env`
  file for development, make sure it's `.gitignore`d.
- Never write an example request in code, docs, or chat with a real key —
  use a placeholder like `X-API-Key: $VULNMATTER_API_KEY` or `<API_KEY>`.

If `VULNMATTER_API_KEY` is not set, `scripts/vulnmatter.py` exits with a
plain-language message (exit code 2) instead of a stack trace. Either way,
if the key is missing or a request fails with `401`/`403`, stop and tell
the developer plainly, for example:

> Vuln Matter isn't configured yet — I need a `VULNMATTER_API_KEY`
> environment variable to query it. You can get a key from Vuln Matter and
> set it before I can run this check. Continuing without it, I can only
> review the code, not check it against vulnerability data.

Do not silently skip the security check and present a code review as if it
included one.

### Mandatory onboarding behavior when `VULNMATTER_API_KEY` is missing

Before any Vuln Matter API call, check whether `VULNMATTER_API_KEY` is
available in the environment.

- **If it exists**: continue with the requested Vuln Matter workflow.
- **If it is missing**:
  1. Do not execute the API request.
  2. Do not fail silently.
  3. Briefly explain that Vuln Matter requires an API key.
  4. Direct the user to request access from the official website:
     `https://www.vulnmatter.com`
  5. Mention LinkedIn only as an alternative way to contact the official
     Vuln Matter team.
  6. Explain that once obtained, the key must be set as
     `VULNMATTER_API_KEY`.
  7. Never ask the user to paste the API key in chat.
  8. Never request, display, log, echo, expose, or store the user's Vuln
     Matter API key in conversation output.
  9. Never invent or generate an API key.
  10. Preserve the original user intent.

Preserving intent is required. If a user asked for vulnerability analysis,
dependency review, CVE prioritization, or vendor/product research, keep that
request as pending while onboarding is explained. After
`VULNMATTER_API_KEY` becomes available, verify it and continue the original
workflow automatically, without forcing the user to restate the request.

## When to use this skill

This skill has three triggers. The first one is the point of installing it
at all — a developer or a corporate client should not have to remember to
ask for a security check; opening the project with this skill available
should be enough to get one.

### 1. Baseline scan, unprompted, the first time you touch this project

The first time in a session that you start substantively working in a
project's code (exploring it, answering a question about it, making a
change — not just being asked "what is this skill") and this skill is
available, check whether it has dependency manifests. If it does, and you
haven't already run a baseline scan in this session, run one — see "Core
workflow 0" below. Do this without being asked. This is what makes the
skill feel installed rather than theoretical: outdated or deprecated
packages with known CVEs get surfaced on their own, transparently, instead
of staying invisible until someone thinks to ask.

Don't repeat the full scan on every message in the same session — once is
enough unless dependencies changed (trigger 3) or the developer asks for a
re-check.

### 2. Reactive, when a developer asks something like

- "Analyze the dependencies in this project" / "Are these packages safe?"
- "Review my requirements.txt / package.json / *.csproj"
- "Which vulnerability should I fix first?"
- "Analyze this CVE" / "What does CVE-2025-XXXXX mean for us?"
- "Check whether `<vendor>`'s `<product>` is vulnerable"
- "Review this pull request's dependency changes"
- "Run the Vuln Matter check again" / "re-scan the dependencies"

This trigger works **at will, at any point in the session** — it's not
limited to the first touch. It always overrides the "once per session"
throttling in trigger 1: an explicit ask always runs a fresh check against
the live API, never a cached or remembered result, whether or not a
baseline scan already ran earlier in the same session.

**Explicit command convention.** A message that is (or starts with) the
literal text `/vulnmatter` is always an explicit trigger-2 request,
regardless of whether the host platform has native slash-command support —
treat it as plain text if it doesn't. Recognize it with an optional
subcommand and arguments:

- `/vulnmatter` or `/vulnmatter scan` — run Core workflow 1 against the
  project's current manifests.
- `/vulnmatter packages <name==version> ...` — Core workflow 1, scoped to
  just the listed packages.
- `/vulnmatter cve <CVE-ID> ...` — Core workflow 3 for those CVE IDs.
- `/vulnmatter search <vendor> <product>` — Core workflow 4.

On platforms that support native custom/slash commands (for example Claude
Code's `.claude/commands/`), this repository also ships a real command
definition — see `.claude/commands/vulnmatter.md` — so `/vulnmatter` works
as an actual slash command there, not just recognized text. Both paths are
meant to converge on the same behavior; keep them in sync if you change
one.

### 3. Proactive, on a dependency change

When you notice the developer is changing dependencies — installing,
upgrading, downgrading, or hand-editing a manifest file (for example
`package.json`/`package-lock.json`, `requirements.txt`/`pyproject.toml`,
`Gemfile`/`Gemfile.lock`, `pom.xml`/`build.gradle`, `*.csproj`/`packages.config`,
`go.mod`, `Cargo.toml`, `composer.json`) — consider a quick Vuln Matter
check before finishing the task, the same way you'd consider running a
linter. Only do this when the host environment actually lets you observe
the change (e.g. you can see the diff or the edited file) — this skill does
not assume a filesystem watcher, git hook, or package-manager hook exists
unless the host platform you're running in genuinely provides one. If it
doesn't, fall back to trigger 1's baseline scan and to asking the developer
or checking manifests explicitly when asked.

Skip this skill entirely for questions with no dependency or CVE/vendor-
vulnerability angle.

## Endpoint reference

All requests below need the `X-API-Key` header from "Authentication." Path
params are shown in `{braces}`; query params are shown as `?key=value`.

### Packages

Check one package/version quickly:

```http
POST /v1/prioritizer/packages?page=1&per_page=100
Content-Type: application/json

{"packages": "pymongo==4.6.1"}
```
```bash
python3 scripts/vulnmatter.py packages pymongo==4.6.1
```

Check multiple packages at once (preferred for a full manifest review)
with the same endpoint and a list:

```http
POST /v1/prioritizer/packages?page=1&per_page=100
Content-Type: application/json

{
  "packages": [
    {"name": "pymongo", "version": "4.6.3"},
    {"name": "nginx", "version": "1.25.1"}
  ]
}
```
```bash
python3 scripts/vulnmatter.py packages-bulk pymongo==4.6.3 nginx==1.25.1
```

The exact response shape (whether it embeds full CVE objects or just CVE
IDs to resolve via the CVE endpoints below) was not captured while
confirming this against the project's API collection — verify with a live
call and update this section once known. Either way, plan to end up with a
list of CVE IDs per package to feed into the CVE endpoints.

### CVEs

Single CVE, full record:

```http
GET /v1/prioritizer/{cve_id}
```

Example: `GET /v1/prioritizer/CVE-2024-22443`

Multiple CVEs, with optional filters:

```http
GET /v1/prioritizer/cves?ids=CVE-2025-61772,CVE-2025-61771,CVE-2025-59830
```
```bash
python3 scripts/vulnmatter.py cves CVE-2025-61772 CVE-2025-61771 CVE-2025-59830
```

Optional query params for narrowing (all can be combined): `severity`
(e.g. `MEDIUM,CRITICAL`), `epss_min`, `date_from` / `date_to` (ISO
timestamps), `page`, `per_page`. `exploit` is accepted but does not filter
anything: to find exploited CVEs, look at `cisa_kev` in the results.

Score only (lighter-weight than the full record, when you just need the
priority signal):

```http
GET /v1/prioritizer/score/{cve_id}
```

Aggregated report across several CVEs:

```http
GET /v1/prioritizer/report/{cve_id},{cve_id2},...
```

### Vendor / product and CPE search

```http
GET /v1/prioritizer/search/{vendor}/{product}
```

Example: `GET /v1/prioritizer/search/arubanetworks/edgeconnect_sd-wan_orchestrator`

Or search by full CPE 2.3 string when you have one:

```http
GET /v1/prioritizer/cpesearch/{cpe}
```

Example: `GET /v1/prioritizer/cpesearch/cpe:2.3:a:arubanetworks:edgeconnect_sd-wan_orchestrator:*:*:*:*:*:*:*:*`

### Discovery / monitoring endpoints

Not core to the four workflows below, but useful for broader questions
("what's new," "what's trending"):

```http
GET /v1/prioritizer/recent?time_range=7d&page=1&per_page=50
GET /v1/prioritizer/date?pubStartDate=2021-08-04T00:00:00.000&pubEndDate=2021-10-22T00:00:00.000
GET /v1/prioritizer/trends?metric=new_cves&time_range=90d&group_by=priority
```

`trends`'s `group_by` accepts at least `priority`, `severity`, `vendor`,
`cna`, `ecosystem`.

### Two response shapes: full record vs. compact list item

Vuln Matter returns CVE data in two different shapes depending on the
endpoint, and the agent needs to know which one it's looking at before
reading fields off it.

#### Full record (single-CVE endpoint)

A single-CVE response (`GET /v1/prioritizer/{cve_id}`) looks like this —
use this to know which fields to read when building the explanation in
"Explaining results" below:

```json
{
  "id": "CVE-2024-22443",
  "vulnerability_id": "CVE-2024-22443",
  "descriptions": [{"lang": "en", "value": "..."}],
  "published": "2024-07-24T15:15:11.370",
  "lastModified": "2024-11-21T08:56:18.113",
  "vulnStatus": "Modified",
  "sourceIdentifier": "security-alert@hpe.com",
  "metrics": {
    "cvssMetricV31": [
      {
        "source": "nvd@nist.gov",
        "type": "Primary",
        "cvssData": {
          "version": "3.1",
          "vectorString": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H",
          "baseScore": 8.8,
          "baseSeverity": "HIGH",
          "attackVector": "NETWORK",
          "attackComplexity": "LOW",
          "privilegesRequired": "LOW",
          "userInteraction": "NONE"
        },
        "exploitabilityScore": 2.8,
        "impactScore": 5.9
      }
    ]
  },
  "weaknesses": [{"source": "nvd@nist.gov", "description": [{"lang": "en", "value": "CWE-1321"}]}],
  "references": [{"url": "https://...", "source": "...", "tags": ["Vendor Advisory"]}],
  "configurations": [
    {
      "nodes": [
        {
          "cpeMatch": [
            {
              "vulnerable": true,
              "criteria": "cpe:2.3:a:vendor:product:*:*:*:*:*:*:*:*",
              "versionStartIncluding": "9.1.0",
              "versionEndExcluding": "9.1.10"
            }
          ]
        }
      ]
    }
  ],
  "prioritizer": {
    "priority": "2",
    "epss": 0.00943,
    "epss_date": "2025-05-21T03:35:26.024000",
    "epss_status": "up",
    "cisa_kev": false
  },
  "metadata": {"date_created": "...", "date_updated": "...", "last_process": "epss_updater"}
}
```

The fields that matter most for prioritization live under `prioritizer`
(`priority`, `cisa_kev`, `epss`) and `metrics.cvssMetricV31[].cvssData`
(`baseScore`, `baseSeverity`). Affected-version ranges live under
`configurations[].nodes[].cpeMatch[]` (`versionStartIncluding` /
`versionEndExcluding` / `versionStartExcluding` / `versionEndIncluding`,
depending on the range).

#### Compact list item (collection endpoints)

List/collection endpoints — confirmed live for `GET /v1/prioritizer/recent`,
and expected (not yet individually confirmed) for `/cves`, `/date`, and
possibly `/packages` and `/search` — wrap results in a `meta` + `data[]`
envelope, with each item in a flatter shape than the full record above:

```json
{
  "meta": {
    "totalResults": 2610,
    "page": 1,
    "perPage": 50,
    "totalPages": 53,
    "processingTimeMs": 4589,
    "timestamp": "2026-08-30T19:12:06.362001+00:00",
    "range": "7d",
    "remainingCredits": 996485
  },
  "data": [
    {
      "id": "CVE-2026-82556",
      "descriptions": [{"lang": "en", "value": "..."}],
      "metrics": {"v31": 6.3, "v2": 6.5, "v30": null},
      "epss": 0.0,
      "priority": 0.0,
      "published": "2026-08-30T18:17:00.563",
      "vulnStatus": "Received",
      "cisa_kev": false
    }
  ]
}
```

Note the differences from the full record: `priority`, `epss`, and
`cisa_kev` sit directly on the item (not nested under `prioritizer`), and
`metrics` is a flat `{v31, v2, v30}` of bare CVSS scores rather than the
full `cvssMetricV31[]` array with vectors and sub-scores. Don't assume a
field exists in one shape just because it exists in the other — check
which shape you actually got back (a top-level `meta`/`data` wrapper means
you're looking at a compact list item; a document with `configurations`
and `sourceIdentifier` means you're looking at a full record) before
reading from it.

`meta.remainingCredits` reports how many Vuln Matter API credits are left.
If a scan is about to make a lot of calls and this number is low, mention
it to the developer rather than letting a batch job fail partway with no
explanation.

## Core workflow 0: Baseline Scan on First Touch

This is the workflow behind trigger 1 above, and the main reason this
skill exists: a developer (or a security-conscious corporate client)
installs it once, and from then on, opening the repo with an agent that
has it available is enough to get a real answer to "is anything here
already out of date and vulnerable?" — without having to ask.

1. **Detect manifests** the same way as workflow 1, step 1. This is a
   plain filesystem check — no API key or network call needed yet. If
   there are none, do nothing — don't mention the skill or claim you
   checked something that doesn't exist.
2. **If manifests exist and you haven't scanned this session yet, check
   for the API key next — before making any request.** This is the exact
   moment `VULNMATTER_API_KEY` gets read for the first time: not at
   session start regardless of context, and not buried inside a failed
   HTTP call, but right here, as a cheap local check, at the one point
   where it's actually about to matter.
   - **Not set**: do not call the API. Briefly explain onboarding (Vuln Matter
     needs `VULNMATTER_API_KEY`, request access at
     `https://www.vulnmatter.com`, LinkedIn as alternate contact channel),
     and keep the original task intent pending so the scan can resume
     automatically once the variable is available. Don't repeat the same
     notice on every turn.
   - **Set**: proceed to step 3.
3. **Run workflow 1 in full** (extract versions, query Vuln Matter,
   correlate, prioritize) before or alongside answering whatever the
   developer actually asked — don't make it a blocking prerequisite that
   delays their real question, but don't skip it either.
4. **Report it transparently, but briefly.** This should read like a
   routine status check, not an alarm or a wall of JSON:
   - Nothing found: one line is enough, e.g. "Vuln Matter baseline check:
     no known CVEs in your current dependencies." Don't belabor a clean
     result.
   - Findings, none urgent: a short summary — count of findings, the worst
     one by priority — with an offer to expand: "Vuln Matter found 3 known
     CVEs in your dependencies (none CISA KEV-listed, highest is
     MEDIUM/Vuln Matter priority 3, in `<package>@<version>`). Want the
     full breakdown?"
   - Anything CISA KEV-listed or otherwise high-urgency: don't wait to be
     asked — give the full "Explaining results" treatment for that finding
     immediately, since this is exactly the case where staying quiet would
     make the skill useless.
5. **Don't repeat the full scan every turn.** Once per session is the
   default; re-run only when trigger 3 fires (a dependency actually
   changed) or the developer explicitly asks for a re-check. If your host
   environment persists files across sessions and you want to avoid
   re-scanning unchanged dependencies on every new session too, you may
   optionally cache the last scan (e.g. a timestamp and the package list
   you checked) in a git-ignored file such as `.vulnmatter/last-scan.json`
   — this is a convenience, not a requirement, and should never be the
   reason a real finding goes unreported.

The goal is a corporate developer's honest experience of this: they open
the repo, the agent mentions — once, briefly, and only when there's
something worth mentioning — that something is outdated or has a known
CVE, sourced to Vuln Matter, with a clear next step. Not silence, and not
a security-theater report nobody reads.

## Core workflow 1: Dependency Security Review

Triggered by something like "analyze the dependencies in this project."

**Preferred path: run `scripts/vulnmatter.py scan .`** It already does
steps 1-4 and the sorting in step 7 itself — it walks the project for
manifests across Python (`requirements.txt`, `poetry.lock`), Node/npm
(`package-lock.json`, `yarn.lock`, `package.json` as a last resort), and
.NET (`packages.lock.json`, `*.csproj`, `packages.config`), extracts
concrete package/version pairs (preferring lockfiles over loose ranges),
batches them against `POST /v1/prioritizer/packages`, and prints the
results already ordered by priority (see "How to prioritize"). Run it with
`--json` to get structured output to build the explanation from, rather
than parsing its printed text. If it reports packages as "approximate"
(no lockfile, version range only), say so when presenting results.

If the script isn't usable in your environment for some reason, fall back
to doing it manually:

1. **Find the manifest(s).** Look for dependency files appropriate to the
   project's stack (see list above). A project may have more than one
   (e.g. a `package.json` for a frontend and a `requirements.txt` for a
   backend) — check all of them.
2. **Extract package name + resolved version** for each dependency. Prefer
   lockfiles (`package-lock.json`, `poetry.lock`, `Gemfile.lock`, etc.) over
   loose version ranges in the manifest, since Vuln Matter needs a concrete
   version to check.
3. **Query Vuln Matter for package findings** — use `POST /v1/prioritizer/packages`
   with the full list in one call when checking a whole manifest; use the
   single-package form for a quick one-off check.
4. **Collect the CVE IDs** referenced in the package findings.
5. **Query Vuln Matter's CVE prioritization** for those IDs via
   `GET /v1/prioritizer/cves?ids=...` (or `GET /v1/prioritizer/{cve_id}` one
   at a time if you need the full record for just a few).
6. **Correlate**: for each affected package, attach its enriched CVE data
   (description, CVSS, EPSS, CISA KEV status, Vuln Matter priority,
   weaknesses/CWE, references, affected version ranges).
7. **Present findings ordered by remediation priority** (see "How to
   prioritize" below), not by the order packages happened to be listed.

Either way, the response's exact per-package attribution from
`/v1/prioritizer/packages` is not fully confirmed (see "Status of this
document") — `scan` degrades gracefully by falling back to a best-effort
extraction and saying so, rather than inventing a package/CVE link it
isn't sure of.

## Core workflow 2: Proactive Package Change Review

When you're already helping with a dependency change (install/upgrade/
downgrade/manifest edit), fold this in rather than treating it as a separate
ask:

```text
Developer changes dependency
          |
          v
Agent detects package change
          |
          v
Vuln Matter package analysis  (workflow 1, steps 3-4, scoped to the changed package)
          |
          v
Associated CVEs
          |
          v
Vuln Matter prioritization
          |
          v
Security recommendation
```

Keep it lightweight: check the package(s) that actually changed, not the
whole dependency tree, unless the developer asked for a full review. If the
new version introduces a finding the old version didn't have, say so
explicitly before the developer moves on.

## Core workflow 3: CVE Prioritization (IDs already known)

When the developer already has CVE IDs (from a scanner, an advisory, a
ticket, etc.), skip straight to `GET /v1/prioritizer/cves?ids=...` (or the
single-CVE endpoint for just one), and turn the response into the
explanation described under "Explaining results," rather than dumping the
JSON. `GET /v1/prioritizer/score/{cve_id}` is enough if you only need the
priority signal, not the full record.

## Core workflow 4: Vendor / Product Vulnerability Research

For questions like "what vulnerabilities affect `<product>`" or "is this
version of `<product>` affected":

```text
Vendor + Product (or CPE string)
      |
      v
GET /v1/prioritizer/search/{vendor}/{product}  (or /cpesearch/{cpe})
      |
      v
Known vulnerabilities, with affected version ranges
      |
      v
GET /v1/prioritizer/cves?ids=... for the CVEs it returns
      |
      v
Developer/security analysis
```

Use the results to check whether the developer's in-use version falls
inside an affected range (`configurations[].nodes[].cpeMatch[]`), then run
the CVE prioritization step (workflow 3) on anything relevant before
answering.

## How to prioritize

Do not sort by CVSS score alone. A high CVSS score does not by itself
determine remediation order. When Vuln Matter returns multiple signals,
weigh them together:

- **Vuln Matter priority** (`prioritizer.priority`) — the platform's own
  composite signal. **Lower is more urgent**: `1+` (exploited) and `1` come
  first, `4` comes last. `0` means not scored yet, not safe.
- **CISA KEV status** (`prioritizer.cisa_kev`) — known to be actively
  exploited; treat as a strong signal to move something up regardless of
  CVSS.
- **EPSS** (`prioritizer.epss`) — probability of exploitation in the wild.
- **CVSS** (`metrics.cvssMetricV31[].cvssData.baseScore`/`baseSeverity`) —
  severity if exploited, not likelihood.
- **Affected version information** (`configurations[].nodes[].cpeMatch[]`)
  — is the project's actual resolved version inside the affected range at
  all?
- **Exploitability characteristics** (`attackVector`, `attackComplexity`,
  `privilegesRequired`, `userInteraction`, `exploitabilityScore`) — where
  present.
- **Application/project context** — is the vulnerable code path reachable
  in how this project actually uses the package (e.g. a server-only CVE in
  a dependency only used at build time is lower real-world risk)?

Be explicit in your output about which of these pushed a finding up or down,
so the developer can sanity-check the reasoning instead of trusting a black
box.

## Explaining results to the developer

Never paste raw Vuln Matter JSON as the final answer. For each finding,
translate it into:

1. **What it is** — one or two plain-language sentences (what the CVE
   allows an attacker to do), not a copy of the raw `descriptions[].value`.
2. **Why it matters here** — tie it to the actual package/version in the
   project.
3. **Priority and why** — cite the specific signals from "How to
   prioritize" that drove the ranking (e.g. "CISA KEV-listed and EPSS is
   high, even though CVSS is only 6.5").
4. **What to do** — a concrete remediation: upgrade to version X (the first
   version outside the affected `cpeMatch` range), a mitigation if no fix
   exists yet, or "no action needed" with the reason (e.g. version out of
   the affected range).

Order the list by priority, most urgent first. Group by package when a
package has multiple findings.

### Facts vs. inferences

Keep these visibly separate:

- **Facts from Vuln Matter**: CVE data, CVSS, EPSS, KEV status, affected
  ranges, Vuln Matter priority — attribute these to Vuln Matter.
- **Inferences you're making about this project**: reachability, whether a
  dependency is dev-only vs. shipped, whether an upgrade is likely to be
  breaking — label these as your own assessment, not as something Vuln
  Matter told you.

## Error handling

- **Missing/invalid API key**: see "Authentication" above — say so, don't
  skip the check silently.
- **No findings for a package/CVE**: report it as "no known findings," not
  as "safe" — absence of a finding is not a guarantee.
- **Network/API errors, rate limits**: report the failure and what you were
  able to check versus not, rather than presenting a partial result as
  complete.
- **Ambiguous or unresolved versions** (e.g. a manifest uses a loose range
  like `^4.0.0` with no lockfile): say which version you assumed and why
  (e.g. "checked against the latest version satisfying the range, 4.6.1,
  since no lockfile was present").

## Platform notes

This skill is meant to work from any AI coding agent that can read
repository-based instructions and make HTTP requests — including but not
limited to Claude / Claude Code and ChatGPT / Codex. It intentionally does
not assume:

- a specific MCP server (MCP is not required for this version of the
  skill; it may be added later as an additional integration path),
- a universal filesystem-watcher or package-manager hook — the change-
  triggered behavior (workflow/trigger 3) only applies where the host
  agent can actually observe the dependency change.

Workflow 0 (the baseline scan) only assumes the agent can read files in the
project it's working in, which is true of essentially any coding agent —
so it's the one trigger that should work everywhere this skill is
installed, regardless of platform-specific hooks.

If you're adapting this skill for a specific platform, keep the workflow
and prioritization logic above unchanged and only adjust how the
instructions are packaged/invoked for that platform.

## Status of this document

Auth (header name, base URL) and the endpoint list above are confirmed
against the project's own Vuln Matter Postman collection (`Server > New`).
Still open, per the project's next-steps list: the exact response schema
for `packages` (only the CVE-record schema above is confirmed live), and
worked examples under `examples/`. There is also a `Server > Legacy`
variant of the single-CVE lookup (`/v1/prioritizer/?cve=...` as a query
param rather than a path param) and a `Local` folder pointed at
`http://127.0.0.1:8000` for local development against a self-hosted
instance — both omitted above since the public skill should target the
hosted `New` endpoints unless a developer explicitly configures a
self-hosted base URL.
