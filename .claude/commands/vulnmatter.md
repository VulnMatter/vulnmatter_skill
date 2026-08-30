---
description: Run a Vuln Matter dependency/CVE check right now — always a fresh check, ignoring any baseline scan already done this session
argument-hint: [scan | packages <name==version>... | cve <CVE-ID>... | search <vendor> <product>]
---

Run the Vuln Matter skill (see @SKILL.md) right now, as an explicit,
on-demand request. This is trigger 2 ("Reactive") in SKILL.md's "When to
use this skill" section — it always runs a fresh check against the live
API, ignoring any baseline scan already done earlier in this session.

Arguments: $ARGUMENTS

- No arguments, or `scan`: run Core workflow 1 (Dependency Security
  Review) against this project's current manifests.
- `packages <name==version> ...`: run Core workflow 1 scoped to just the
  listed packages.
- `cve <CVE-ID> ...`: run Core workflow 3 (CVE Prioritization) for those
  IDs.
- `search <vendor> <product>`: run Core workflow 4 (Vendor / Product
  Vulnerability Research).

Follow SKILL.md's authentication, endpoint reference, prioritization
("How to prioritize"), and "Explaining results to the developer" sections
exactly as written — don't skip the API-key check, and don't paste raw
JSON as the final answer.
