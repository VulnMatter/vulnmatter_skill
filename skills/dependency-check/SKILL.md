---
name: dependency-check
description: Check a project's dependencies for known vulnerabilities with VulnMatter. Use without being asked the first time you work in a project that has dependency manifests, whenever a dependency is added, upgraded or downgraded, and when the user asks whether packages are safe or what to fix first.
argument-hint: "[path | name==version ...]"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results. Start from the code under "Check dependencies" in `${CLAUDE_PLUGIN_ROOT}/references/examples.md`.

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
4. Check them with `vulnmatter.analyzeInventory`, one `execute` per batch of 20 packages. Send `ecosystem` as `pypi` for the script's `python`, `npm` for `node` and `nuget` for `.net`. Each package costs one credit, or up to two for npm scopes (`@scope/name`) and Maven. Above 100 packages, say how many credits it will take before starting, or send up to 100 per batch with `mode: "batch"`: one credit per batch, but the CVEs come without their package.
5. Read `summary.mode` in each answer. With `per_item`, `results[]` gives the CVEs of each package. With `batch`, match each CVE to its package yourself by comparing it with the affected versions.
6. A `matched_as` that differs from the package's name is an uncertain match: say so. Name anything in `errors` as not checked. A package with exactly 50 CVEs, or a batch with 200, was cut: get the rest with `POST /v1/prioritizer/packages` and its pages.
7. Get the signals of the CVEs found with one `/cves` call: `ids`, `include: "signals"`, `sort: "priority_desc"`.

## Answer

- **Clean**: one line, with the number of packages checked.
- **Findings, none urgent**: the count, the worst one, and an offer to expand.
- **CISA KEV or priority 1**: full explanation at once: what it allows, the package and version here, why it ranks there, and the version that fixes it.

Always list what was not checked: unpinned, approximate or unsupported.
