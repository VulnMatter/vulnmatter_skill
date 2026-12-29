---
name: top-cves
description: List the most important or most recent CVEs with VulnMatter. Use when the user asks for the top, most common, most critical, most exploited or latest CVEs, what is new, or for a feed of the last day, week or month.
argument-hint: "[24h | 7d | 30d] [severity | vendor]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results.

# Top CVEs

Request: $ARGUMENTS

1. Set the time range: `24h`, `7d` or `30d`. Default to `7d`.
2. Get recently published CVEs. If the user wants a severity, exploited only, a minimum EPSS or a date range, use the operation that filters on the server.
3. Rank with the shared rules and show the top 10 unless asked for another number.

VulnMatter has no "how common" count for a CVE. For "most common" CVEs, rank by exploitation (KEV, then priority, then EPSS) and say so in one line. For the most affected vendors, use the trends operation grouped by vendor.

New CVEs are often unscored. If most results are, say so and list them separately instead of ranking them last.

Ranking only the first page is not a ranking of the period. Use server filters to narrow the set, or fetch all pages if they are few; otherwise state how many of the total you ranked.

Answer with a table: CVE, product, what it allows in a few words, KEV, priority, EPSS, CVSS, published.
