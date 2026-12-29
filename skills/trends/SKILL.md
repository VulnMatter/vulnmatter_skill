---
name: trends
description: Show vulnerability trends over time with VulnMatter. Use when the user asks for trends, statistics, how many CVEs were published, the severity breakdown, or which vendors or ecosystems have the most vulnerabilities.
argument-hint: "[24h | 7d | 30d | 90d] [severity | priority | vendor | ecosystem]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results.

# Trends

Request: $ARGUMENTS

1. Choose the options. Defaults: metric `new_cves`, range `30d`, grouped by `severity`.
   - Range: `24h`, `7d`, `30d`, `90d`
   - Group: `severity`, `priority`, `vendor`, `cna`, `ecosystem`
   - Other metrics, if the tool accepts them: `exploit_mentions`, `avg_epss`
2. Call the trends operation. Time groupings return `series` with one entry per interval. Grouping by vendor returns `vendors` with a `cve_count` each.
3. Add up the series for totals, and compare the first and second half of the period for direction. The last interval may be incomplete, so do not read a drop into it.

Answer with the direction and total first, then a table. Draw a chart if the app can show one: stacked bars over time for severity, horizontal bars for vendors.

A vendor with more CVEs is not necessarily less secure: it may publish more products or report more openly.
