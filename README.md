<p align="center">
  <a href="https://vulnmatter.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./assets/logo-dark.svg">
      <img src="./assets/logo.svg" alt="VulnMatter" width="340">
    </picture>
  </a>
</p>

<p align="center"><strong>Prioritize what matters in the vulnerability chaos, from Claude.</strong></p>

<p align="center"><a href="./README.es.md">Español</a> · <a href="https://vulnmatter.com">Website</a> · <a href="#install">Install</a> · <a href="#examples">Examples</a></p>

---

The VulnMatter plugin connects Claude to VulnMatter's vulnerability intelligence. Ask in plain language, and Claude queries VulnMatter, ranks the results by real risk and explains what to do.

It bundles two things:

- **The connection** to the VulnMatter MCP server, which gives Claude the whole VulnMatter API through two tools: `search`, to find an operation, and `execute`, to call it
- **Eight skills**, one per use case, that tell Claude which operations to use and how to read the results

## Install

You need [Claude Code](https://code.claude.com/docs) and a VulnMatter API key, which you can request at [vulnmatter.com](https://vulnmatter.com).

In a Claude Code session, run:

```text
/plugin marketplace add VulnMatter/vulnmatter_skill
/plugin install vulnmatter@vulnmatter
```

Claude Code asks for your API key and keeps it in its credential store. Then run `/reload-plugins`, and check with `/mcp` that `vulnmatter` is connected.

To install from a local copy, use the folder's path in the first command:

```text
/plugin marketplace add C:\path\to\vulnmatter_skill
```

To change the key later, run `/plugin configure vulnmatter@vulnmatter`.

## What you can do

| Skill | Use it to | Command |
|---|---|---|
| Overview | See the whole picture for a period, like the web dashboard | `/vulnmatter:overview 7d` |
| Top CVEs | List the most important or most recent CVEs | `/vulnmatter:top-cves 7d critical` |
| Trends | See how many CVEs appear, by severity, vendor or ecosystem | `/vulnmatter:trends 30d vendor` |
| CVE lookup | Understand a CVE, or put a list in fixing order | `/vulnmatter:cve-lookup CVE-2024-22443` |
| Product search | Check if a product or version is affected | `/vulnmatter:product-search apache http_server 2.4.58` |
| Dependency check | Review your project's packages | `/vulnmatter:dependency-check` |
| Threat activity | See what is being exploited, and the exploitation signals of a CVE | `/vulnmatter:threat-activity CVE-2024-31971` |
| Report | Prepare a report for your team or management | `/vulnmatter:report CVE-2025-61772 CVE-2025-61771` |

You don't need the commands. Claude picks the skill from what you ask, and it checks dependencies on its own the first time it works in a project that has them.

## Examples

### Start the day

> What should I know about vulnerabilities this week?

Claude combines trends, exploited CVEs and recent publications, and answers with the key point, the numbers, five CVEs to fix first and the most affected vendors.

### Find the CVEs that matter

> Give me the most critical CVEs from the last 24 hours

> Which CVEs published this month are already being exploited?

You get a ranked table with the product, what the CVE allows, and its signals. VulnMatter does not count how common a CVE is, so "most common" is ranked by exploitation.

### Follow the trends

> How have critical CVEs changed over the last 90 days?

> Which vendors had the most new CVEs this month?

You get the direction, the totals and a table, plus a chart where the app can draw one.

### Understand a CVE

> What does CVE-2024-22443 mean for us?

VulnMatter returned these signals for that CVE in May 2025:

| CISA KEV | Priority | EPSS | CVSS |
|---|---|---|---|
| No | 2 | 0.9% | 8.8 High |

The severity is high but exploitation is unlikely, so it goes behind any CVE that is already being exploited, even one with a lower CVSS. Claude explains this, checks your version against the affected range and gives the fix.

### Put a scanner's list in order

> Which of these do I fix first? CVE-2025-61772, CVE-2025-61771, CVE-2025-59830

### Check a product

> Is Apache HTTP Server 2.4.58 vulnerable?

You get a yes, no or unclear, the CVEs that apply to that version, and the lowest version that fixes them all.

### Check your project

> Are my dependencies safe?

> I'm upgrading pymongo to 4.6.3. Does it bring anything new?

Claude reads your dependency files, queries VulnMatter in bulk, and says which packages to update and which could not be checked.

### Share the results

> Write an executive summary of these findings for management

## How findings are ranked

CVSS alone does not decide the order. Claude looks at these signals, in this order:

1. **CISA KEV**: the vulnerability is known to be exploited
2. **VulnMatter priority**: `1+` and `1` are the most urgent, `4` the least, and `0` means not scored yet
3. **VulnMatter score**: from 0 to 100, orders the CVEs that share a priority
4. **EPSS**: the probability of exploitation
5. **CVSS**: the severity if it is exploited

It also considers your version and how your project uses the package, and says which parts are its own assessment.

## Supported dependency files

| Ecosystem | Read automatically |
|---|---|
| Python | `requirements.txt`, `poetry.lock` |
| Node.js | `package-lock.json`, `yarn.lock`, and `package.json` when there is no lockfile |
| .NET | `packages.lock.json`, `*.csproj`, `packages.config` |

For others, such as `go.mod`, `pom.xml` or `Cargo.lock`, the script reports the file as not read and Claude reads it directly. Reading the files automatically requires Python 3, with no extra packages.

## Command line

The script also works without Claude. It calls the VulnMatter API directly and takes the key from an environment variable:

```bash
export VULNMATTER_API_KEY="your-api-key"        # PowerShell: $env:VULNMATTER_API_KEY = "your-api-key"

python scripts/vulnmatter.py scan .              # check a project
python scripts/vulnmatter.py scan . --json       # the same, as JSON
python scripts/vulnmatter.py manifest .          # list packages only, no key needed
python scripts/vulnmatter.py cve CVE-2024-22443
python scripts/vulnmatter.py recent --time-range 7d
python scripts/vulnmatter.py trends --time-range 90d --group-by vendor
```

See [scripts/README.md](./scripts/README.md) for every command.

## Security and privacy

- Your API key is sent only to the VulnMatter MCP server. It is not in the plugin's files, and Claude does not ask for it in chat.
- The plugin sends VulnMatter what you look up: package names and versions, CVE IDs, and vendor or product names. It does not send your source code.
- "No known findings" does not mean that a package is safe.

## Troubleshooting

| Problem | What to do |
|---|---|
| `vulnmatter` is not connected, or error 401 or 403 | Check the key with `/plugin configure vulnmatter@vulnmatter` |
| The skills don't appear | Run `/reload-plugins`, or start a new session |
| `python3` is not found on Windows | Install Python 3. Claude can use `python` instead |
| Many CVEs show as not scored | They were just published. Check again later |

## Compatibility

| App | Status |
|---|---|
| Claude Code | Full support |
| Claude chat and Cowork | The skills load, but the connection needs OAuth sign-in, which the MCP server does not offer yet |
| Other agents | Use [SKILL.md](./SKILL.md), a standalone version that works with the script |

## What's inside

```text
.claude-plugin/   plugin and marketplace manifests, and the MCP connection
skills/           one skill per use case
references/       rules and code examples shared by the skills
scripts/          command-line tool
assets/           logo
SKILL.md          standalone version for other agents
```

## License

No license has been published yet. Until then, all rights are reserved by the owner of this repository.
