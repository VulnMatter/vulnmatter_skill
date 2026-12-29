# scripts/vulnmatter.py

A thin, dependency-free (stdlib only) wrapper around the Vuln Matter API.
Its whole point is to keep the API key out of the agent's hands: the agent
runs a subcommand, the script reads `VULNMATTER_API_KEY` from the
environment and attaches the `X-API-Key` header itself, and the result
comes back as plain JSON on stdout. The model never has to know the header
name, build a request, or see the key value.

## Setup (once, by the developer — not the agent)

Get an API key from Vuln Matter, then persist `VULNMATTER_API_KEY` wherever
your coding agent's shell picks up environment variables. This is a
one-time, per-machine (or per-project) step; after that, every agent
session just inherits it:

- **Any shell / Claude Code / most terminal-based agents**: export it in
  your shell profile (`~/.bashrc`, `~/.zshrc`) or in a per-project `.env`
  file loaded by a tool like `direnv`:

  ```bash
  export VULNMATTER_API_KEY="your-key-here"
  ```

- **Codex CLI**: set it in the environment the CLI is launched from, or in
  its config's environment-passthrough settings, if it offers one — check
  Codex's current docs, since this changes between versions.

- **CI / containers**: set it as a secret/environment variable in the
  runner or container config, not in a checked-in file.

Never put the real key in this repository, in `SKILL.md`, in an example, or
in a chat transcript. If a `.env` file is used locally, make sure it's
listed in `.gitignore`.

## Usage

The all-in-one command is `scan`: point it at a project directory (default:
the current directory) and it does the whole pipeline itself -- find every
manifest it recognizes across Python, Node/npm, and .NET, extract concrete
package/version pairs, batch-query Vuln Matter, and print the results
already sorted by priority (CISA KEV first, then Vuln Matter priority,
EPSS, and CVSS as a fallback for anything not yet scored):

```bash
python3 scripts/vulnmatter.py scan .
python3 scripts/vulnmatter.py scan path/to/project --json   # machine-readable output
```

It recognizes: `requirements.txt` and `poetry.lock` (Python);
`package-lock.json`, `yarn.lock`, and `package.json` as a last resort
(Node/npm); `packages.lock.json`, `*.csproj` `PackageReference` entries,
and `packages.config` (.NET). Lockfiles are preferred whenever present;
versions pulled from a manifest with no lockfile (e.g. a bare range in
`package.json`) are flagged as approximate in the output rather than
treated as a resolved version.

`manifest` lists the packages without contacting Vuln Matter, so it needs no
key. The plugin uses it to pass packages to the MCP server:

```bash
python3 scripts/vulnmatter.py manifest .
```

`scan` names the dependency files it can't read and the requirements that have
no exact version. It exits with `3` when that left nothing to check, and with
`1` when a request failed and the results are incomplete.

The other subcommands are for a single lookup rather than a whole-project
scan:

```bash
python3 scripts/vulnmatter.py packages pymongo==4.6.1
python3 scripts/vulnmatter.py packages-bulk pymongo==4.6.3 nginx==1.25.1
python3 scripts/vulnmatter.py cve CVE-2024-22443
python3 scripts/vulnmatter.py cves CVE-2025-61772 CVE-2025-61771
python3 scripts/vulnmatter.py score CVE-2024-22443
python3 scripts/vulnmatter.py report CVE-2024-22443 CVE-2024-31971
python3 scripts/vulnmatter.py search arubanetworks edgeconnect_sd-wan_orchestrator
python3 scripts/vulnmatter.py cpesearch "cpe:2.3:a:arubanetworks:edgeconnect_sd-wan_orchestrator:*:*:*:*:*:*:*:*"
python3 scripts/vulnmatter.py recent --time-range 7d
python3 scripts/vulnmatter.py trends --metric new_cves --time-range 90d --group-by priority
```

If `VULNMATTER_API_KEY` isn't set, the script exits with status `2` and a
plain-language message instead of a stack trace or a raw 401 — `SKILL.md`
tells the agent to relay that message to the developer rather than
guessing or skipping the check.

Optional: set `VULNMATTER_BASE_URL` to point at a self-hosted instance
instead of `https://api.vulnmatter.com`.
