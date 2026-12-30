---
name: report
description: Create a vulnerability report with VulnMatter. Use when the user asks for a report, an executive summary or a document about a set of CVEs, a project's dependencies or a period, to share with a team or management.
argument-hint: "<CVE-ID ...> | <topic>"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results. Start from the code under "Put a list of CVEs in fixing order" in `${CLAUDE_PLUGIN_ROOT}/references/examples.md`.

# Report

Request: $ARGUMENTS

1. Settle the scope: the CVEs named, or the findings of an earlier check in this conversation. If neither exists, run the matching check first.
2. Get the data with `/cves`: `ids`, `include: "signals"`, `sort: "priority_desc"`.
3. If the user wants a VulnMatter link too, call `/report/{ids}` once. It uploads a file and returns only its `url`, not the data.
4. Write the report from the data in step 2:
   - **Summary**: for management, no jargon, at most five sentences
   - **Fix first**: ranked table with the reason for each position
   - **Detail per CVE**: impact, affected versions, fix, references
   - **Scope**: date, source, filters, and what was not checked
5. Deliver it as a document if the app can make one, or as a Markdown file otherwise.
