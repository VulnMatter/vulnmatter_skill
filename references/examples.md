# Code Mode examples

Ready code for the `execute` tool, one block per need. Change the values, keep the shape. The rules are in [guide.md](./guide.md).

Every block returns short rows, because the answer is cut at 24,000 characters. `row` is repeated on purpose: each `execute` starts empty.

## Top CVEs of a period

```js
async () => {
  const cvss = (m = {}) => (m.cvssMetricV31 || m.cvssMetricV40 || m.cvssMetricV30 || m.cvssMetricV2 || [])[0]?.cvssData?.baseScore ?? null;
  const row = (c) => ({
    id: c.id, published: c.published?.slice(0, 10), kev: c.prioritizer?.cisa_kev, priority: c.prioritizer?.priority,
    score: c.prioritizer?.score, epss: c.prioritizer?.epss, cvss: cvss(c.metrics), vendors: c.catalog?.vendors, products: c.catalog?.products?.slice(0, 3),
    summary: c.descriptions?.find((d) => d.lang === "en")?.value.slice(0, 200)
  });
  const r = await vulnmatter.request({
    path: "/v1/prioritizer/cves",
    query: { date_from: new Date(Date.now() - 7 * 864e5).toISOString().slice(0, 10), sort: "priority_desc", include: "signals,catalog", per_page: 10 }
  });
  return r.error ? r : { total: r.meta.totalResults, credits: r.meta.remainingCredits, cves: r.data.map(row) };
}
```

Add to `query` what the user asks for: `severity: "critical"`, `kev: true`, `vendor: "microsoft"`, `epss_min: 0.1`. For the latest ones, `sort: "published_desc"`.

## One CVE, with its reasons, fix and movement

```js
async () => {
  const id = "CVE-2021-44228";
  const [cve, score, history] = await Promise.all([
    vulnmatter.request({ path: `/v1/prioritizer/${id}` }),
    vulnmatter.request({ path: `/v1/prioritizer/score/${id}` }),
    vulnmatter.request({ path: `/v1/prioritizer/history/${id}`, query: { time_range: "90d" } })
  ]);
  if (!cve.data) return { error: `${id} not found` };
  const c = cve.data;
  const points = history.data || [];
  return {
    id, published: c.published, status: c.vulnStatus, score,
    description: c.descriptions?.find((d) => d.lang === "en")?.value,
    affected: (c.configurations || []).flatMap((x) => x.nodes).flatMap((n) => n.cpeMatch).filter((m) => m.vulnerable).slice(0, 15)
      .map((m) => ({ cpe: m.criteria, from: m.versionStartIncluding || m.versionStartExcluding, before: m.versionEndExcluding, upTo: m.versionEndIncluding })),
    references: (c.references || []).filter((r) => r.tags?.some((t) => /patch|advisory/i.test(t))).slice(0, 5).map((r) => r.url),
    history: [points[0], points[points.length - 1]]
  };
}
```

## Put a list of CVEs in fixing order

```js
async () => {
  const ids = ["CVE-2025-61772", "CVE-2025-61771", "CVE-2025-59830"];
  const r = await vulnmatter.request({
    path: "/v1/prioritizer/cves",
    query: { ids: ids.join(","), include: "signals", sort: "priority_desc", per_page: ids.length }
  });
  const found = r.data.map((c) => ({ id: c.id, kev: c.prioritizer?.cisa_kev, priority: c.prioritizer?.priority, score: c.prioritizer?.score, epss: c.prioritizer?.epss, reasons: c.prioritizer?.reasons }));
  return { found, notFound: ids.filter((id) => !found.some((f) => f.id === id)) };
}
```

## Check dependencies

```js
async () => {
  const r = await vulnmatter.analyzeInventory({
    items: [
      { name: "pymongo", version: "4.6.1", ecosystem: "pypi" },
      { name: "@angular/core", version: "15.0.0", ecosystem: "npm" },
      { purl: "pkg:nuget/Newtonsoft.Json@12.0.1" }
    ]
  });
  const ids = [...new Set(r.results.flatMap((x) => x.cves.map((c) => c.cve_id)))];
  const s = ids.length
    ? await vulnmatter.request({ path: "/v1/prioritizer/cves", query: { ids: ids.slice(0, 50).join(","), include: "signals", sort: "priority_desc", per_page: 50 } })
    : { data: [] };
  return {
    summary: r.summary, errors: r.errors, unrankedCves: Math.max(0, ids.length - 50),
    packages: r.results.map((x) => ({ package: x.package, version: x.version, matchedAs: x.matched_as, cves: x.cves.map((c) => c.cve_id) })),
    ranked: s.data.map((c) => ({ id: c.id, kev: c.prioritizer?.cisa_kev, priority: c.prioritizer?.priority, score: c.prioritizer?.score, epss: c.prioritizer?.epss }))
  };
}
```

## Is this product version affected?

```js
async () => {
  const names = await vulnmatter.request({ path: "/v1/prioritizer/facets", query: { group_by: "product", vendor: "apache", q: "http", limit: 10 } });
  const r = await vulnmatter.request({ path: "/v1/prioritizer/search/apache/http_server", query: { per_page: 100 } });
  return {
    names: names.data, total: r.meta.totalResults, pages: r.meta.totalPages,
    cves: r.data.map((c) => ({
      id: c.id, priority: c.prioritizer?.priority, kev: c.prioritizer?.cisa_kev,
      ranges: (c.configurations || []).flatMap((x) => x.nodes).flatMap((n) => n.cpeMatch).filter((m) => m.vulnerable && m.criteria.includes(":apache:http_server:")).slice(0, 4)
        .map((m) => [m.criteria.split(":")[5], m.versionStartIncluding, m.versionStartExcluding, m.versionEndIncluding, m.versionEndExcluding])
    }))
  };
}
```

Each range is `[exact version or *, from (included), from (excluded), up to (included), up to (excluded)]`. Compare versions as numbers, part by part, not as text.

## Overview of a period

```js
async () => {
  const days = 7;
  const date_from = new Date(Date.now() - days * 864e5).toISOString().slice(0, 10);
  const get = (path, query) => vulnmatter.request({ path: `/v1/prioritizer/${path}`, query }).catch((e) => ({ error: e.message }));
  const [trend, vendors, exploited, urgent, p1] = await Promise.all([
    get("trends", { time_range: `${days}d`, group_by: "severity" }),
    get("facets", { group_by: "vendor", time_range: `${days}d`, limit: 5 }),
    get("cves", { date_from, kev: true, per_page: 10 }),
    get("cves", { date_from, sort: "priority_desc", include: "signals", per_page: 5 }),
    get("cves", { date_from, priority: "1", per_page: 1 })
  ]);
  const count = (r) => r.error || r.meta.totalResults;
  return {
    newCves: count(urgent), exploited: count(exploited), priority1: count(p1),
    exploitedIds: exploited.data?.map((c) => c.id), severity: trend.error || trend.series, vendors: vendors.error || vendors.data,
    fixFirst: urgent.data?.map((c) => ({ id: c.id, priority: c.prioritizer?.priority, score: c.prioritizer?.score, reasons: c.prioritizer?.reasons, summary: c.descriptions?.[0]?.value.slice(0, 160) }))
  };
}
```

## Trend over time

```js
async () => {
  const r = await vulnmatter.request({ path: "/v1/prioritizer/trends", query: { metric: "new_cves", time_range: "90d", group_by: "severity" } });
  if (r.error) return r;
  const totals = {};
  for (const { date, ...counts } of r.series) for (const [k, n] of Object.entries(counts)) totals[k] = (totals[k] || 0) + n;
  return { interval: r.interval, totals, series: r.series };
}
```

For vendors or ecosystems, take totals from `/facets`, as the guide explains.
