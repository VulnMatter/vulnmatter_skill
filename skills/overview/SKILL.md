---
name: overview
description: Give an overall picture of the vulnerability landscape with VulnMatter, like the web dashboard. Use when the user asks for an overview, a briefing, a dashboard, a daily or weekly security summary, or what they should know today.
argument-hint: "[24h | 7d | 30d]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results.

# Overview

Request: $ARGUMENTS

Default to `7d`. Make these calls for the same period, in parallel if possible:

1. Trends of new CVEs by severity
2. Trends of new CVEs by vendor
3. CVEs with known exploitation
4. Recently published CVEs

Then answer with:

- **In one sentence**: what matters most in the period
- **Numbers**: new CVEs, exploited, priority 1, and the severity breakdown
- **Fix first**: the top 5, ranked with the shared rules
- **Most affected vendors**: the top 5
- **For this project**: only if a dependency check already ran in this conversation, any overlap with it

If a call fails, give the rest and say what is missing. Never fill in a number you did not get.
