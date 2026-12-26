"""Reviewed corrections to values an archive states wrongly.

data/index/source_corrections.csv (source, source_ref, field, was, value, note,
reviewer, reviewed_on) replaces one value of one source record while it is
loaded. It is needed where a wrong value would otherwise win: the first source
loaded keeps its values (merge.py), and Crop Decoder takes its dates and names
from page titles that the Crop Circle Connector often left over from another
page.

The archive's own value is never changed: it stays in data/sources and in
source_records.raw. Each row states the value it replaces (was). If the archive
no longer gives that value, or the record is gone, the build stops, so a
correction cannot outlive the mistake it was written for.
"""

import csv
from pathlib import Path

from db.normalise import iso_date

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "index" / "source_corrections.csv"
FIELDS = ("date_found", "name", "place", "region", "country")
SOURCES = ("vigay_iccdb", "crop_decoder")  # the loaders that apply corrections


class Corrections:
    """The corrections for one source."""

    def __init__(self, source, path=None):
        self.source, self.rows = source, {}
        path = Path(path or CSV_PATH)
        if not path.exists():
            return
        with path.open(newline="") as f:
            for r in csv.DictReader(f):
                if r["source"] not in SOURCES or r["field"] not in FIELDS:
                    raise ValueError(f"source_corrections.csv: cannot correct {r['source']} {r['field']}")
                if r["source"] == source:
                    fields = self.rows.setdefault(r["source_ref"], {})
                    if r["field"] in fields:
                        raise ValueError(f"source_corrections.csv: {r['source_ref']} {r['field']} given twice")
                    fields[r["field"]] = (r["was"], r["value"])

    def apply(self, ref, values):
        """Correct one record's values in place. Call once per record."""
        for field, (was, value) in self.rows.pop(ref, {}).items():
            now = values.get(field) or ""
            if now != was:
                raise ValueError(f"source_corrections.csv: {self.source} {ref} {field} is {now!r}, not {was!r}")
            values[field] = value
            if field == "date_found":
                values["date_found_precision"] = iso_date(value)[1]
        return values

    def check_all_used(self):
        if self.rows:
            raise ValueError(f"source_corrections.csv: no {self.source} record {', '.join(sorted(self.rows))}")
