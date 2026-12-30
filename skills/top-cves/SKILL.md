---
name: top-cves
description: List the most important or most recent CVEs with VulnMatter. Use when the user asks for the top, most common, most critical, most exploited or latest CVEs, what is new, or for a feed of the last day, week or month.
argument-hint: "[24h | 7d | 30d] [severity | vendor]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results. Start from the code under "Top CVEs of a period" in `${CLAUDE_PLUGIN_ROOT}/references/examples.md`.

# Top CVEs

Request: $ARGUMENTS

1. Set the time range: `24h`, `7d` or `30d`. Default to `7d`.
2. Call `/cves` with `date_from`, `sort: "priority_desc"` and `include: "signals"`, plus the user's filters: `severity`, `kev`, `epss_min`, `vendor`, `date_to`. The API sorts the whole period, so the first page is the real top. For "latest" or "what is new", use `sort: "published_desc"`.
3. Rank with the shared rules and show the top 10 unless asked for another number.

VulnMatter has no "how common" count for a CVE. For "most common" CVEs, rank by exploitation (KEV, then priority, then EPSS) and say so in one line. For the most affected vendors, use `/facets` with `group_by: "vendor"`.

New CVEs are often unscored. If most results are, say so and list them separately instead of ranking them last.

State how many CVEs the period has (`meta.totalResults`).

Answer with a table: CVE, product, what it allows in a few words, KEV, priority and score, EPSS, CVSS, published.
