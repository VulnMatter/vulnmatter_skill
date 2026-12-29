---
name: threat-activity
description: Investigate real-world exploitation with VulnMatter. Use when the user asks which CVEs are being exploited, about CISA KEV, about a threat actor or ransomware group, or for sightings of a CVE.
argument-hint: "[CVE-ID | actor | time range]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results.

# Threat activity

Request: $ARGUMENTS

- **A CVE**: get its record and its sightings. Report whether it is in CISA KEV, its EPSS and its direction, and when and where it was seen.
- **A threat actor**: the CVE filter takes an actor ID. Look for a tool that finds the ID from the name. If there is none, ask for the ID. Never guess one.
- **What is being exploited now**: filter CVEs by exploit and date, 30 days by default, and rank with the shared rules.

A sighting is a mention or observation, not proof of an attack on the user. No sightings does not mean no exploitation. Do not attribute activity to an actor unless VulnMatter's data does.

Give defensive advice only: patch, mitigate, detect. Do not provide exploit code.
