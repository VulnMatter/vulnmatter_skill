#!/usr/bin/env python3
"""Vuln Matter API wrapper.

Reads the API key from the VULNMATTER_API_KEY environment variable so an
AI agent (or a human) never has to see, type, or paste the key value --
it just runs one of the subcommands below and the key is attached
automatically.

Usage:
  vulnmatter.py scan [PATH] [--json] [--chunk-size N]
  vulnmatter.py manifest [PATH]
  vulnmatter.py packages NAME==VERSION [NAME==VERSION ...]
  vulnmatter.py packages-bulk NAME==VERSION [NAME==VERSION ...]
  vulnmatter.py cve CVE_ID
  vulnmatter.py cves CVE_ID [CVE_ID ...]
  vulnmatter.py score CVE_ID
  vulnmatter.py report CVE_ID [CVE_ID ...]
  vulnmatter.py search VENDOR PRODUCT
  vulnmatter.py cpesearch CPE_STRING
  vulnmatter.py recent [--time-range 7d]
  vulnmatter.py trends [--metric new_cves] [--time-range 90d] [--group-by priority]

`scan` is the all-in-one command: it walks PATH (default: current
directory) looking for dependency manifests across Python, Node/npm, and
.NET projects, extracts concrete package/version pairs, batches them
against Vuln Matter, and prints a priority-ordered list of what to update.

`manifest` is the offline half of `scan`: it prints the discovered packages
as JSON without any network call or API key, so an agent can pass them to the
Vuln Matter MCP server instead.

Set VULNMATTER_API_KEY before running anything else. Optionally set VULNMATTER_BASE_URL
to point at a self-hosted instance (defaults to https://api.vulnmatter.com).
Only stdlib is used -- no pip install required.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import urllib.error

BASE_URL = os.environ.get("VULNMATTER_BASE_URL", "https://api.vulnmatter.com")

# Dependency files we recognize but cannot parse. They are reported so that an
# unsupported project is never mistaken for a clean one.
UNSUPPORTED = {
    "pyproject.toml", "Pipfile.lock", "uv.lock", "pnpm-lock.yaml", "Gemfile.lock",
    "pom.xml", "build.gradle", "build.gradle.kts", "go.mod", "Cargo.lock",
    "Cargo.toml", "composer.lock", "Directory.Packages.props",
}

# Directories never worth descending into when looking for manifests.
SKIP_DIRS = {
    "node_modules", ".git", "bin", "obj", "dist", "build", ".venv", "venv",
    "__pycache__", ".mypy_cache", ".pytest_cache", "target", ".tox",
    ".idea", ".vs", ".vscode",
}


# ---------------------------------------------------------------------------
# HTTP plumbing
# ---------------------------------------------------------------------------

def _get_api_key():
    key = os.environ.get("VULNMATTER_API_KEY")
    if not key:
        sys.stderr.write(
            "VULNMATTER_API_KEY is not set.\n"
            "Get a key from Vuln Matter, then export it in your shell, e.g.:\n\n"
            "  export VULNMATTER_API_KEY=your-key-here\n\n"
            "(or set it however your coding agent/tooling persists environment\n"
            "variables across sessions) and try again.\n"
        )
        sys.exit(2)
    return key


def _request(method, path, params=None, body=None):
    key = _get_api_key()
    url = BASE_URL + path
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    data = None
    headers = {"X-API-Key": key}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", "replace")
        if e.code in (401, 403):
            sys.stderr.write(
                "Vuln Matter rejected the API key (HTTP %d). Check that "
                "VULNMATTER_API_KEY is correct and still active.\n" % e.code
            )
        else:
            sys.stderr.write("Vuln Matter API error (HTTP %d): %s\n" % (e.code, body_text))
        sys.exit(1)
    except urllib.error.URLError as e:
        sys.stderr.write("Could not reach Vuln Matter API: %s\n" % e.reason)
        sys.exit(1)


def _print(result):
    print(json.dumps(result, indent=2))


def _split_name_version(token):
    if "==" in token:
        name, version = token.split("==", 1)
    elif "@" in token:
        name, version = token.split("@", 1)
    else:
        sys.stderr.write("Expected NAME==VERSION or NAME@VERSION, got: %s\n" % token)
        sys.exit(2)
    return name, version


# ---------------------------------------------------------------------------
# Manifest discovery
# ---------------------------------------------------------------------------

def _walk_manifests(root):
    """Yield (ecosystem, kind, filepath) for every manifest/lockfile found
    under root, skipping heavy/irrelevant directories."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            if fn == "requirements.txt":
                yield ("python", "requirements.txt", fp)
            elif fn == "poetry.lock":
                yield ("python", "poetry.lock", fp)
            elif fn == "package-lock.json":
                yield ("node", "package-lock.json", fp)
            elif fn == "yarn.lock":
                yield ("node", "yarn.lock", fp)
            elif fn == "package.json":
                yield ("node", "package.json", fp)
            elif fn == "packages.lock.json":
                yield (".net", "packages.lock.json", fp)
            elif fn.endswith(".csproj"):
                yield (".net", "csproj", fp)
            elif fn == "packages.config":
                yield (".net", "packages.config", fp)


def _parse_requirements_txt(fp):
    """Return (pinned, unpinned): exact versions, and names with no exact version."""
    pkgs = []
    unpinned = []
    with open(fp, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = re.sub(r"(^|\s)#.*$", "", line).strip().rstrip("\\").strip()
            line = line.split(" --hash")[0].strip()
            if not line or line.startswith("-"):
                continue
            line = line.split(";")[0].strip()  # drop environment markers
            line = re.sub(r"\s*==\s*", "==", line)
            m = re.match(r"^([A-Za-z0-9_.\-\[\]]+)==([A-Za-z0-9_.\-+]+)$", line)
            if m:
                name = re.sub(r"\[.*\]", "", m.group(1))  # drop extras like package[extra]
                pkgs.append((name, m.group(2)))
            else:
                unpinned.append(line)
    return pkgs, unpinned


def _parse_poetry_lock(fp):
    pkgs = []
    with open(fp, encoding="utf-8", errors="replace") as f:
        content = f.read()
    for block in content.split("[[package]]")[1:]:
        name_m = re.search(r'^name\s*=\s*"([^"]+)"', block, re.MULTILINE)
        ver_m = re.search(r'^version\s*=\s*"([^"]+)"', block, re.MULTILINE)
        if name_m and ver_m:
            pkgs.append((name_m.group(1), ver_m.group(1)))
    return pkgs


def _parse_package_lock_json(fp):
    pkgs = []
    try:
        with open(fp, encoding="utf-8", errors="replace") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return pkgs
    if isinstance(data.get("packages"), dict):
        # npm lockfileVersion 2/3
        for key, info in data["packages"].items():
            if not key or not isinstance(info, dict):
                continue
            version = info.get("version")
            if not version:
                continue
            name = key.rsplit("node_modules/", 1)[-1]
            pkgs.append((name, version))
    elif isinstance(data.get("dependencies"), dict):
        # npm lockfileVersion 1 (nested)
        def _walk(deps):
            for name, info in deps.items():
                if isinstance(info, dict) and info.get("version"):
                    pkgs.append((name, info["version"]))
                    if isinstance(info.get("dependencies"), dict):
                        _walk(info["dependencies"])
        _walk(data["dependencies"])
    return pkgs


def _parse_yarn_lock(fp):
    pkgs = []
    with open(fp, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    pending_name = None
    for line in lines:
        if line.startswith("#") or not line.strip():
            continue
        if line.startswith("__metadata"):
            pending_name = None
            continue
        if not line[0].isspace() and line.rstrip().endswith(":"):
            header = line.rstrip().rstrip(":")
            first_spec = header.split(",")[0].strip().strip('"')
            # strip trailing @version-range, keeping scoped names (@scope/pkg) intact
            if first_spec.startswith("@"):
                at_idx = first_spec.find("@", 1)
            else:
                at_idx = first_spec.find("@")
            pending_name = first_spec[:at_idx] if at_idx > 0 else first_spec
        elif line.strip().startswith("version") and pending_name:
            m = re.search(r'version:?\s+"?([0-9][^"\s]*)"?', line)
            if m:
                pkgs.append((pending_name, m.group(1)))
            pending_name = None
    return pkgs


def _parse_packages_lock_json_dotnet(fp):
    pkgs = []
    try:
        with open(fp, encoding="utf-8", errors="replace") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return pkgs
    seen = {}
    for _framework, deps in (data.get("dependencies") or {}).items():
        if not isinstance(deps, dict):
            continue
        for name, info in deps.items():
            if isinstance(info, dict) and info.get("resolved") and name not in seen:
                seen[name] = info["resolved"]
    return list(seen.items())


def _parse_csproj(fp):
    pkgs = []
    with open(fp, encoding="utf-8", errors="replace") as f:
        content = f.read()
    for m in re.finditer(r"<PackageReference\b([^>]*?)(?:/>|>(.*?)</PackageReference>)", content, re.DOTALL):
        attrs = m.group(1)
        child = re.search(r"<Version>\s*([^<\s]+)\s*</Version>", m.group(2) or "")
        if child:
            attrs += ' Version="%s"' % child.group(1)
        name_m = re.search(r'Include\s*=\s*"([^"]+)"', attrs)
        ver_m = re.search(r'Version\s*=\s*"([^"]+)"', attrs)
        if name_m and ver_m:
            pkgs.append((name_m.group(1), ver_m.group(1)))
    return pkgs


def _parse_packages_config(fp):
    pkgs = []
    with open(fp, encoding="utf-8", errors="replace") as f:
        content = f.read()
    for m in re.finditer(r'<package\b([^/>]*)/?>', content):
        attrs = m.group(1)
        id_m = re.search(r'id\s*=\s*"([^"]+)"', attrs)
        ver_m = re.search(r'version\s*=\s*"([^"]+)"', attrs)
        if id_m and ver_m:
            pkgs.append((id_m.group(1), ver_m.group(1)))
    return pkgs


def find_unsupported(root):
    """Dependency files under root that this script cannot read."""
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        out.extend(os.path.join(dirpath, fn) for fn in filenames if fn in UNSUPPORTED)
    return sorted(out)


def discover_packages(root, unpinned=None):
    """Return a list of dicts: {name, version, ecosystem, source}.

    Requirements with no exact version are appended to `unpinned` if given.

    Lockfiles/pinned manifests are preferred; package.json is only used as
    a last resort per-directory (skipped if a lockfile already supplied
    versions for that project), and its dependency version *ranges* are
    marked approximate rather than treated as resolved versions.
    """
    found = []
    seen_dirs_with_lock = set()
    manifests = list(_walk_manifests(root))

    # First pass: lockfiles / pinned manifests (authoritative).
    for ecosystem, kind, fp in manifests:
        if kind == "requirements.txt":
            pinned, loose = _parse_requirements_txt(fp)
            if unpinned is not None:
                unpinned.extend({"requirement": r, "source": fp} for r in loose)
            for name, version in pinned:
                found.append({"name": name, "version": version, "ecosystem": "python", "source": fp, "approximate": False})
        elif kind == "poetry.lock":
            for name, version in _parse_poetry_lock(fp):
                found.append({"name": name, "version": version, "ecosystem": "python", "source": fp, "approximate": False})
            seen_dirs_with_lock.add(os.path.dirname(fp))
        elif kind == "package-lock.json":
            for name, version in _parse_package_lock_json(fp):
                found.append({"name": name, "version": version, "ecosystem": "node", "source": fp, "approximate": False})
            seen_dirs_with_lock.add(os.path.dirname(fp))
        elif kind == "yarn.lock":
            for name, version in _parse_yarn_lock(fp):
                found.append({"name": name, "version": version, "ecosystem": "node", "source": fp, "approximate": False})
            seen_dirs_with_lock.add(os.path.dirname(fp))
        elif kind == "packages.lock.json":
            for name, version in _parse_packages_lock_json_dotnet(fp):
                found.append({"name": name, "version": version, "ecosystem": ".net", "source": fp, "approximate": False})
            seen_dirs_with_lock.add(os.path.dirname(fp))
        elif kind == "csproj":
            for name, version in _parse_csproj(fp):
                # Only "approximate" if the version string isn't a plain pinned number.
                approx = not re.match(r"^[0-9]+(\.[0-9]+){1,3}$", version)
                found.append({"name": name, "version": version, "ecosystem": ".net", "source": fp, "approximate": approx})
        elif kind == "packages.config":
            for name, version in _parse_packages_config(fp):
                found.append({"name": name, "version": version, "ecosystem": ".net", "source": fp, "approximate": False})

    # Second pass: package.json, only for directories with no lockfile.
    for ecosystem, kind, fp in manifests:
        if kind != "package.json":
            continue
        if os.path.dirname(fp) in seen_dirs_with_lock:
            continue
        try:
            with open(fp, encoding="utf-8", errors="replace") as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError):
            continue
        for section in ("dependencies", "devDependencies"):
            for name, spec in (data.get(section) or {}).items():
                found.append({"name": name, "version": str(spec).lstrip("^~>=<"), "ecosystem": "node", "source": fp, "approximate": True})

    # Dedupe by (name, version), keep first source seen.
    dedup = {}
    for pkg in found:
        key = (pkg["name"].lower(), pkg["version"])
        if key not in dedup:
            dedup[key] = pkg
    return list(dedup.values())


# ---------------------------------------------------------------------------
# Correlation / prioritization
# ---------------------------------------------------------------------------

CVE_RE = re.compile(r"CVE-\d{4}-\d{4,}")


def _extract_cve_items(response):
    """Best-effort extraction of a flat list of CVE-bearing dicts from an
    unknown response shape. Returns (items, note) where note explains any
    uncertainty about the extraction."""
    if isinstance(response, dict) and isinstance(response.get("data"), list):
        return response["data"], None
    if isinstance(response, list):
        return response, None

    # Fallback: walk the structure for any dict containing a CVE-shaped id.
    items = []

    def _walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("id"), str) and CVE_RE.match(node["id"]):
                items.append(node)
            else:
                for v in node.values():
                    _walk(v)
        elif isinstance(node, list):
            for v in node:
                _walk(v)

    _walk(response)
    note = ("Vuln Matter's response didn't match the documented meta/data shape; "
            "recovered %d CVE-shaped item(s) by scanning the raw response instead. "
            "Treat this list as best-effort." % len(items))
    return items, note


def _cvss_best(item):
    metrics = item.get("metrics") or {}
    if isinstance(metrics, dict):
        for key in ("v31", "v30", "v2"):
            val = metrics.get(key)
            if isinstance(val, (int, float)):
                return float(val)
        cvss31 = metrics.get("cvssMetricV31")
        if isinstance(cvss31, list) and cvss31:
            score = cvss31[0].get("cvssData", {}).get("baseScore")
            if isinstance(score, (int, float)):
                return float(score)
    return None


def _priority_num(item):
    """Priority as a number: 1 is the most urgent, 4 the least, 0 is unscored.
    "1+" (exploited, CISA KEV) becomes 0.5 so it sorts ahead of 1."""
    val = item.get("priority")
    if val is None:
        val = (item.get("prioritizer") or {}).get("priority")
    if str(val).strip() == "1+":
        return 0.5
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _epss_num(item):
    val = item.get("epss")
    if val is None:
        val = (item.get("prioritizer") or {}).get("epss")
    try:
        return float(val)
    except (TypeError, ValueError):
        return 0.0


def _is_kev(item):
    val = item.get("cisa_kev")
    if val is None:
        val = (item.get("prioritizer") or {}).get("cisa_kev")
    return bool(val)


def _is_unscored(item):
    # Freshly published CVEs often carry priority=0/epss=0 with
    # vulnStatus "Received" -- that means "not analyzed yet", not "safe".
    status = (item.get("vulnStatus") or "").lower()
    prio = _priority_num(item)
    return status in ("received", "awaiting analysis") and (prio is None or prio == 0.0) and _epss_num(item) == 0.0


def _sort_key(item):
    prio = _priority_num(item)
    cvss = _cvss_best(item)
    return (
        0 if _is_kev(item) else 1,                       # KEV first
        0 if (prio is not None and prio > 0) else 1,       # scored before unscored
        prio or 0.0,                                       # 1 before 4
        -_epss_num(item),
        -(cvss or 0.0),
    )


def cmd_scan(args):
    path = "."
    chunk_size = 50
    as_json = False
    rest = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--json":
            as_json = True
        elif a == "--chunk-size" and i + 1 < len(args):
            chunk_size = int(args[i + 1])
            i += 1
        else:
            rest.append(a)
        i += 1
    if rest:
        path = rest[0]

    unpinned = []
    packages = discover_packages(path, unpinned)
    unsupported = find_unsupported(path)
    findings = []
    notes = []
    if unsupported:
        notes.append("NOT checked, unsupported dependency file(s): %s" % ", ".join(unsupported))
    if unpinned:
        notes.append("NOT checked, no exact version: %s" % ", ".join(u["requirement"] for u in unpinned))
    if not packages:
        for note in notes:
            sys.stderr.write("Note: %s\n" % note)
        sys.stderr.write("No packages with a usable version found under %s. Nothing was checked.\n" % os.path.abspath(path))
        sys.exit(3 if notes else 0)

    incomplete = False
    for start in range(0, len(packages), chunk_size):
        chunk = packages[start:start + chunk_size]
        body = {"packages": [{"name": p["name"], "version": p["version"]} for p in chunk]}
        page = 1
        while True:
            try:
                response = _request("POST", "/v1/prioritizer/packages",
                                    params={"page": page, "per_page": 100}, body=body)
            except SystemExit:
                if not findings:
                    raise
                incomplete = True
                break
            items, note = _extract_cve_items(response)
            if note and note not in notes:
                notes.append(note)
            findings.extend(items)
            meta = response.get("meta") if isinstance(response, dict) else None
            total_pages = (meta or {}).get("totalPages") or 1
            if page >= total_pages:
                break
            page += 1
        if incomplete:
            notes.append("INCOMPLETE: a request failed, so only part of the packages was checked")
            break

    findings.sort(key=_sort_key)

    if as_json:
        _print({
            "packages_found": len(packages),
            "complete": not incomplete,
            "manifests_by_ecosystem": sorted({p["ecosystem"] for p in packages}),
            "findings": findings,
            "notes": notes,
        })
        if incomplete:
            sys.exit(1)
        return

    eco_counts = {}
    for p in packages:
        eco_counts[p["ecosystem"]] = eco_counts.get(p["ecosystem"], 0) + 1
    print("Found %d package(s) to check across %s." % (
        len(packages),
        ", ".join("%s: %d" % (k, v) for k, v in sorted(eco_counts.items())),
    ))
    approx = [p for p in packages if p.get("approximate")]
    if approx:
        print("Note: %d package(s) had no lockfile and used a version range from "
              "the manifest instead of a resolved version -- treat those as "
              "approximate." % len(approx))
    for note in notes:
        print("Note: %s" % note)

    if not findings:
        print("No known CVEs found for the checked packages.")
        return

    print("\n%d finding(s), ordered by priority (most urgent first):\n" % len(findings))
    for rank, item in enumerate(findings, 1):
        cve_id = item.get("id", "?")
        cvss = _cvss_best(item)
        epss = _epss_num(item)
        kev = _is_kev(item)
        prio = _priority_num(item)
        unscored = _is_unscored(item)
        desc_list = item.get("descriptions") or []
        desc = next((d.get("value", "") for d in desc_list if d.get("lang") == "en"), "")
        desc = (desc[:160] + "...") if len(desc) > 160 else desc
        flags = []
        if kev:
            flags.append("CISA KEV")
        if unscored:
            flags.append("not yet scored by Vuln Matter -- interim signal only")
        flag_str = (" [" + ", ".join(flags) + "]") if flags else ""
        print("%d. %s%s" % (rank, cve_id, flag_str))
        print("   CVSS: %s | EPSS: %s | Vuln Matter priority: %s | published: %s" % (
            cvss if cvss is not None else "n/a",
            epss,
            "1+" if prio == 0.5 else (prio if prio else "not scored"),
            item.get("published", "n/a"),
        ))
        if desc:
            print("   %s" % desc)
        print()
    if incomplete:
        sys.exit(1)


def cmd_manifest(args):
    path = args[0] if args else "."
    unpinned = []
    packages = discover_packages(path, unpinned)
    _print({"packages": packages, "unpinned": unpinned,
            "unsupported_files": find_unsupported(path)})


# ---------------------------------------------------------------------------
# Existing single-purpose commands
# ---------------------------------------------------------------------------

def cmd_packages(args):
    if not args:
        sys.stderr.write("Usage: vulnmatter.py packages NAME==VERSION [...]\n")
        sys.exit(2)
    packages = ",".join(args)
    _print(_request("POST", "/v1/prioritizer/packages",
                     params={"page": 1, "per_page": 100}, body={"packages": packages}))


def cmd_packages_bulk(args):
    if not args:
        sys.stderr.write("Usage: vulnmatter.py packages-bulk NAME==VERSION [...]\n")
        sys.exit(2)
    pkgs = []
    for token in args:
        name, version = _split_name_version(token)
        pkgs.append({"name": name, "version": version})
    _print(_request("POST", "/v1/prioritizer/packages",
                     params={"page": 1, "per_page": 100}, body={"packages": pkgs}))


def cmd_cve(args):
    if len(args) != 1:
        sys.stderr.write("Usage: vulnmatter.py cve CVE_ID\n")
        sys.exit(2)
    _print(_request("GET", "/v1/prioritizer/%s" % args[0]))


def cmd_cves(args):
    if not args:
        sys.stderr.write("Usage: vulnmatter.py cves CVE_ID [...]\n")
        sys.exit(2)
    _print(_request("GET", "/v1/prioritizer/cves", params={"ids": ",".join(args)}))


def cmd_score(args):
    if len(args) != 1:
        sys.stderr.write("Usage: vulnmatter.py score CVE_ID\n")
        sys.exit(2)
    _print(_request("GET", "/v1/prioritizer/score/%s" % args[0]))


def cmd_report(args):
    if not args:
        sys.stderr.write("Usage: vulnmatter.py report CVE_ID [...]\n")
        sys.exit(2)
    _print(_request("GET", "/v1/prioritizer/report/%s" % ",".join(args)))


def cmd_search(args):
    if len(args) != 2:
        sys.stderr.write("Usage: vulnmatter.py search VENDOR PRODUCT\n")
        sys.exit(2)
    _print(_request("GET", "/v1/prioritizer/search/%s/%s" % (args[0], args[1])))


def cmd_cpesearch(args):
    if len(args) != 1:
        sys.stderr.write("Usage: vulnmatter.py cpesearch CPE_STRING\n")
        sys.exit(2)
    _print(_request("GET", "/v1/prioritizer/cpesearch/%s" % args[0]))


def _opt(args, flag, default):
    return args[args.index(flag) + 1] if flag in args else default


def cmd_recent(args):
    _print(_request("GET", "/v1/prioritizer/recent",
                     params={"time_range": _opt(args, "--time-range", "7d")}))


def cmd_trends(args):
    params = {
        "metric": _opt(args, "--metric", "new_cves"),
        "time_range": _opt(args, "--time-range", "90d"),
        "group_by": _opt(args, "--group-by", "priority"),
    }
    _print(_request("GET", "/v1/prioritizer/trends", params=params))


COMMANDS = {
    "scan": cmd_scan,
    "manifest": cmd_manifest,
    "packages": cmd_packages,
    "packages-bulk": cmd_packages_bulk,
    "cve": cmd_cve,
    "cves": cmd_cves,
    "score": cmd_score,
    "report": cmd_report,
    "search": cmd_search,
    "cpesearch": cmd_cpesearch,
    "recent": cmd_recent,
    "trends": cmd_trends,
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        sys.stderr.write(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]](sys.argv[2:])


if __name__ == "__main__":
    main()
