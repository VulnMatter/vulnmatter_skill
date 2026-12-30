---
name: threat-activity
description: Investigate real-world exploitation with VulnMatter. Use when the user asks which CVEs are being exploited, about CISA KEV or ransomware use, or whether a CVE is being exploited.
argument-hint: "[CVE-ID | time range]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results. Start from the code under "One CVE, with its reasons, fix and movement" and "Top CVEs of a period" in `${CLAUDE_PLUGIN_ROOT}/references/examples.md`.

# Threat activity

Request: $ARGUMENTS

- **A CVE**: get `/score/{cve_id}` and `/history/{cve_id}` with `time_range: "90d"` in one `execute`. From `signals` and `reasons`, report whether it is in CISA KEV and since when, ransomware use, public exploits (`nuclei_templates`, `ssvc_exploitation`), and EPSS and its direction. Points marked `estimated` in the history were rebuilt, not recorded that day.
- **What is being exploited now**: call `/cves` with `kev: true`, `date_from` (30 days by default), `sort: "priority_desc"` and `include: "signals"`. The dates are publication dates: older CVEs that started being exploited recently are not in that list, so say it.
- **A threat actor, or where a CVE was seen**: VulnMatter has no actor data or sightings yet. Say so, and offer the exploitation signals instead.

No exploitation signal does not mean no exploitation. Do not attribute activity to an actor from your own knowledge as if VulnMatter had said it.

Give defensive advice only: patch, mitigate, detect. Do not provide exploit code.
