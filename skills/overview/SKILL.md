---
name: overview
description: Give an overall picture of the vulnerability landscape with VulnMatter, like the web dashboard. Use when the user asks for an overview, a briefing, a dashboard, a daily or weekly security summary, or what they should know today.
argument-hint: "[24h | 7d | 30d]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results. Start from the code under "Overview of a period" in `${CLAUDE_PLUGIN_ROOT}/references/examples.md`.

# Overview

Request: $ARGUMENTS

Default to `7d`. Make these calls for the same period in one `execute`, with `Promise.all`:

1. `/trends` with `group_by: "severity"`
2. `/facets` with `group_by: "vendor"`, for the most affected vendors
3. `/cves` with `date_from` and `kev: true`, for the exploited ones
4. `/cves` with `date_from`, `sort: "priority_desc"` and `include: "signals"`, for the ones to fix first
5. `/cves` with `date_from`, `priority: "1"` and `per_page: 1`: `meta.totalResults` is the count

Catch the error of each call, so that one failure does not lose the others.

Then answer with:

- **In one sentence**: what matters most in the period
- **Numbers**: new CVEs, exploited, priority 1, and the severity breakdown
- **Fix first**: the top 5, ranked with the shared rules
- **Most affected vendors**: the top 5
- **For this project**: only if a dependency check already ran in this conversation, any overlap with it

If a call fails, give the rest and say what is missing. Never fill in a number you did not get.
