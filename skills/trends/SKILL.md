---
name: trends
description: Show vulnerability trends over time with VulnMatter. Use when the user asks for trends, statistics, how many CVEs were published, the severity breakdown, or which vendors or ecosystems have the most vulnerabilities.
argument-hint: "[24h | 7d | 30d | 90d] [severity | priority | vendor | ecosystem]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results. Start from the code under "Trend over time" in `${CLAUDE_PLUGIN_ROOT}/references/examples.md`.

# Trends

Request: $ARGUMENTS

1. Choose the options. Defaults: metric `new_cves`, range `30d`, grouped by `severity`.
   - Range: `24h`, `7d`, `30d`, `90d`
   - Group: `severity`, `priority`, `vendor`, `cna`, `ecosystem`
   - Other metric: `avg_epss`, without a group. `exploit_mentions` has no data and always returns 0.
2. Call `/trends`. It returns `series`, one entry per interval: `date` plus a count per group, or `value` without a group. For `vendor` and `ecosystem`, each entry has only its own top 10, so do not add them up: take the totals from `/facets` with the same `group_by` and `time_range`. With `priority`, `1+` includes the CVEs of priority 1.
3. For severity and priority, add up the series for totals, and compare the first and second half of the period for direction. The last interval may be incomplete, so do not read a drop into it.

Answer with the direction and total first, then a table. Draw a chart if the app can show one: stacked bars over time for severity, horizontal bars for vendors.

A vendor with more CVEs is not necessarily less secure: it may publish more products or report more openly.
