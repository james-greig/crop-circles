"""Recover Paul Vigay's International Crop Circle Database from the Wayback Machine.

    python3 src/ingest/vigay.py inventory   # CDX queries -> inventory.json (a few requests)
    python3 src/ingest/vigay.py crawl       # fetch one record page per ID, then list pages
    python3 src/ingest/vigay.py status      # what is cached so far

Raw pages stay in the cache outside the repo (see wayback.CACHE_ROOT).
See docs/sources.md, "Vigay's database in the Internet Archive".
"""

import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wayback  # noqa: E402

SOURCE = "vigay_iccdb"
cache = wayback.Cache(SOURCE)
INVENTORY = cache.dir / "inventory.json"

ID_RE = re.compile(r"^[a-z]{2,3}(\d{2}|\d{4})[a-z]{1,3}$")

CDX_PREFIXES = [
    "www.cropcircleresearch.com/cgi-bin/CCdb",   # CCdb and CCdb2, 2001-02
    "ccdb.cropcircleresearch.com/",              # 2005-19
    "www.cropcircleresearch.com/ccdb_subdomain/",
    "cropcircleresearch.com/ccdb_subdomain/",
    "ccdb.co.uk/",
    "www.ccdb.co.uk/",
]

# Lower rank = preferred page for a formation's full record.
RANK = {"info": 1, "ccdb2": 2, "ccdb": 3, "summary": 4}


def classify(original):
    """Return (kind, formation_id or None). kind in RANK, 'list' or None."""
    u = urllib.parse.urlsplit(original)
    host = (u.hostname or "").lower()
    path = u.path
    q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
    one = {k: v[0].strip() for k, v in q.items()}
    d = one.get("d", "").lower()
    c = one.get("c", "")

    if path.endswith("/cgi-bin/CCdb") or path.endswith("/cgi-bin/CCdb2"):
        kind = "ccdb2" if path.endswith("2") else "ccdb"
        if ID_RE.match(d) and not c:
            return kind, d
        if "y" in one and not ID_RE.match(d):
            return "list", None
        return None, None

    if path.endswith("/info.cgi"):
        if ID_RE.match(d) and c in ("",):
            return "info", d
        return None, None

    if path in ("/", "") or path.endswith("/ccdb_subdomain/"):
        k = one.get("k", "").lower()
        if d == "x" and ID_RE.match(k):
            return "summary", k
        if d == "x" and "y" in one:
            return "list", None
        return None, None

    return None, None


def inventory():
    rows = []
    for prefix in CDX_PREFIXES:
        got = wayback.cdx(prefix)
        print(f"{prefix}: {len(got)} captures (200)")
        rows.extend(got)

    records = {}   # id -> list of candidates
    lists = {}     # normalised url -> latest capture
    for r in rows:
        if not r["mimetype"].startswith("text/html"):
            continue
        kind, fid = classify(r["original"])
        if kind is None:
            continue
        cand = {"kind": kind, "timestamp": r["timestamp"], "original": r["original"]}
        if kind == "list":
            norm = re.sub(r":80/", "/", r["original"]).lower()
            if norm not in lists or r["timestamp"] > lists[norm]["timestamp"]:
                lists[norm] = cand
        else:
            records.setdefault(fid, []).append(cand)

    for fid, cands in records.items():
        # best kind first, latest capture first within a kind
        cands.sort(key=lambda c: (RANK[c["kind"]], -int(c["timestamp"])))
        # keep at most 3 per kind to allow fallback without bloating
        seen, kept = {}, []
        for c in cands:
            if seen.get(c["kind"], 0) < 3:
                kept.append(c)
                seen[c["kind"]] = seen.get(c["kind"], 0) + 1
        records[fid] = kept

    inv = {"records": dict(sorted(records.items())),
           "lists": sorted(lists.values(), key=lambda c: c["original"])}
    INVENTORY.write_text(json.dumps(inv, indent=1))
    best = {}
    for cands in records.values():
        best[cands[0]["kind"]] = best.get(cands[0]["kind"], 0) + 1
    print(f"formation IDs: {len(records)}; best page by kind: {best}")
    print(f"list pages: {len(lists)}")


def looks_like_record(body, fid):
    text = body.decode("latin-1", "replace")
    return fid in text.lower() and re.search(r"crop\s*type", text, re.I) is not None


def crawl():
    inv = json.loads(INVENTORY.read_text())
    ids = list(inv["records"].items())
    done = 0
    for n, (fid, cands) in enumerate(ids, 1):
        ok = False
        for c in cands:
            rec, body = cache.get(c["timestamp"], c["original"])
            if rec["status"] == 200 and looks_like_record(body, fid):
                ok = True
                break
        done += ok
        if n % 25 == 0:
            print(f"records {n}/{len(ids)} ({done} usable)", flush=True)
    print(f"records done: {done}/{len(ids)} usable", flush=True)

    lists = inv["lists"]
    for n, c in enumerate(lists, 1):
        cache.get(c["timestamp"], c["original"])
        if n % 25 == 0:
            print(f"lists {n}/{len(lists)}", flush=True)
    print(f"lists done: {len(lists)}", flush=True)


def status():
    by = {}
    for rec in cache.manifest.values():
        by[rec["status"]] = by.get(rec["status"], 0) + 1
    print(f"cached fetches: {len(cache.manifest)} by status {by}")
    print(f"cache: {cache.dir}")


if __name__ == "__main__":
    {"inventory": inventory, "crawl": crawl, "status": status}[sys.argv[1]]()
