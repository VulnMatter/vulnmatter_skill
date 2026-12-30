---
name: product-search
description: Find known vulnerabilities in a vendor's product with VulnMatter. Use when the user asks whether a product or a specific version is vulnerable, wants the CVEs of a vendor, or gives a CPE string.
argument-hint: "<vendor> <product> [version] | <CPE>"
---

Read `${CLAUDE_PLUGIN_ROOT}/references/guide.md` first. It covers how to call VulnMatter and how to rank and explain results. Start from the code under "Is this product version affected?" in `${CLAUDE_PLUGIN_ROOT}/references/examples.md`.

# Product search

Request: $ARGUMENTS

1. Get the vendor and product as they appear in CPE: lower case, underscores for spaces, such as `arubanetworks` and `edgeconnect_sd-wan_orchestrator`. If unsure, find the exact names with `/facets` (free): `group_by: "vendor"` or `"product"`, and part of the name in `q`. With a full CPE string, use `/cpesearch`, which matches it exactly.
2. If nothing comes back, try the likely alternative names (`apache` / `http_server` for Apache httpd) before reporting no results, and say which names you tried.
3. With a version, keep only CVEs whose affected range includes it. Check both ends, and whether each is inclusive or exclusive.
4. Get the signals of those CVEs with one `/cves` call (`ids`, `include: "signals"`) and rank with the shared rules.

With a version, answer first with yes, no or unclear, then the CVEs that apply and the lowest version that fixes all of them. Without one, give the total, the top 10, and ask for the version.
