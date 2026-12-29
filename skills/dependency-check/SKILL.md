---
name: dependency-check
description: Check a project's dependencies for known vulnerabilities with VulnMatter. Use without being asked the first time you work in a project that has dependency manifests, whenever a dependency is added, upgraded or downgraded, and when the user asks whether packages are safe or what to fix first.
argument-hint: "[path | name==version ...]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results.

# Dependency check

Request: $ARGUMENTS

## When to run

- **First work in a project**: once per session, if it has dependency manifests. Do it alongside the user's task, without delaying it.
- **A dependency changes**: check only the packages that changed, and say if the new version adds a finding the old one lacked.
- **The user asks**: always run a fresh check.

## Steps

1. If the request names packages, use those. Otherwise list the project's packages, which needs no key or network:
   `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/vulnmatter.py" manifest <path>`
2. Read all three parts of the output: `packages`, `unpinned` (no exact version) and `unsupported_files`. For unsupported files, read the lockfile yourself and extract names and exact versions.
3. If there are no dependency files, stay silent unless the user asked.
4. Send the packages to VulnMatter in bulk, in batches of 50, and fetch every page.
5. If findings come back as bare CVE IDs, look those CVEs up together.
6. Match each CVE to its package. If the response does not make the match clear, compare it with the affected versions, and say when a match is uncertain.

## Answer

- **Clean**: one line, with the number of packages checked.
- **Findings, none urgent**: the count, the worst one, and an offer to expand.
- **CISA KEV or priority 1**: full explanation at once: what it allows, the package and version here, why it ranks there, and the version that fixes it.

Always list what was not checked: unpinned, approximate or unsupported.
