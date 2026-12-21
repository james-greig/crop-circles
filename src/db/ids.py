"""Stable formation IDs: CC-<year>-<ISO country>-<nnnn>.

The registry (data/index/id_map.csv, committed) maps every (source,
source_ref) to a formation ID. Rebuilding the database reuses it, so an ID
never changes once assigned. When two sources' records are judged to be the
same formation, both map to one ID.
"""

import csv
import re
from datetime import date
from pathlib import Path

FIELDS = ["source", "source_ref", "formation_id", "assigned_on"]
RETIRED = "_retired"   # rows (RETIRED, old_id, new_id) redirect a merged-away ID


class IdRegistry:
    def __init__(self, path):
        self.path = Path(path)
        self.map = {}
        self.rows = []
        self.max_seq = {}
        if self.path.exists():
            with self.path.open(newline="") as f:
                for row in csv.DictReader(f):
                    self._add(row)

    def _add(self, row):
        self.rows.append(row)
        self.map[(row["source"], row["source_ref"])] = row["formation_id"]
        # a retired ID's number stays used, so it is never handed out again
        for fid in (row["formation_id"], row["source_ref"] if row["source"] == RETIRED else ""):
            m = re.fullmatch(r"CC-(\w{4})-(\w{2})-(\d{4})", fid)
            if m:
                key = (m.group(1), m.group(2))
                self.max_seq[key] = max(self.max_seq.get(key, 0), int(m.group(3)))

    def get(self, source, source_ref):
        return self.map.get((source, source_ref))

    def assign(self, source, source_ref, year, country, same_as=None):
        """Return the formation ID for this source record, creating one if new.

        same_as: an existing formation ID this record has been matched to.
        """
        existing = self.get(source, source_ref)
        if existing:
            return self.resolve(existing)
        if same_as:
            fid = same_as
        else:
            y = str(year) if re.fullmatch(r"\d{4}", str(year or "")) else "0000"
            c = (country or "XX").upper()
            seq = self.max_seq.get((y, c), 0) + 1
            fid = f"CC-{y}-{c}-{seq:04d}"
        self._add({"source": source, "source_ref": source_ref,
                   "formation_id": fid, "assigned_on": date.today().isoformat()})
        return fid

    def merge(self, old_id, new_id):
        """Point every record of old_id at new_id and retire old_id."""
        for row in self.rows:
            if row["formation_id"] == old_id:
                row["formation_id"] = new_id
                self.map[(row["source"], row["source_ref"])] = new_id
        self._add({"source": RETIRED, "source_ref": old_id, "formation_id": new_id,
                   "assigned_on": date.today().isoformat()})

    def reassign(self, source, source_ref, fid):
        """Point one record at another formation ID (used to split a wrong join)."""
        for row in self.rows:
            if (row["source"], row["source_ref"]) == (source, source_ref):
                row["formation_id"] = fid
                row["assigned_on"] = date.today().isoformat()
        self.map[(source, source_ref)] = fid

    def forget(self, source, source_ref):
        """Drop one record's mapping, so the next assign gives it a new ID."""
        self.rows = [r for r in self.rows if (r["source"], r["source_ref"]) != (source, source_ref)]
        self.map.pop((source, source_ref), None)

    def unretire(self, fid):
        """Bring back a merged-away ID: it no longer redirects."""
        self.rows = [r for r in self.rows if (r["source"], r["source_ref"]) != (RETIRED, fid)]
        self.map.pop((RETIRED, fid), None)

    def resolve(self, fid):
        """Follow retired IDs to the current one."""
        seen = set()
        while (RETIRED, fid) in self.map and fid not in seen:
            seen.add(fid)
            fid = self.map[(RETIRED, fid)]
        return fid

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        rows = sorted(self.rows, key=lambda r: (r["formation_id"], r["source"], r["source_ref"]))
        with self.path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
