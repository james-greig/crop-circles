"""Append-only CSV files with a hash chain, so later edits are detectable.

Each row stores the hash of the row before it (prev_hash) and its own hash
(row_hash, over prev_hash and its fields). Changing, removing or reordering
any row breaks every hash after it; `verify` finds the first broken row.
The files are committed, so git history is a second record.
"""

import csv
import hashlib
from pathlib import Path

CHAIN = ["prev_hash", "row_hash"]
GENESIS = "0" * 64


def _hash(prev, row, fields):
    text = prev + "".join("\x1f" + str(row.get(f, "")) for f in fields)
    return hashlib.sha256(text.encode()).hexdigest()


def read(path):
    path = Path(path)
    if not path.exists():
        return []
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def append(path, fields, rows):
    """Append rows (dicts with `fields`) to the chain at path; returns them with hashes."""
    path = Path(path)
    existing = read(path)
    prev = existing[-1]["row_hash"] if existing else GENESIS
    out = []
    new_file = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields + CHAIN)
        if new_file:
            w.writeheader()
        for row in rows:
            row = {k: row.get(k, "") for k in fields}
            row["prev_hash"] = prev
            row["row_hash"] = prev = _hash(prev, row, fields)
            w.writerow(row)
            out.append(row)
    return out


def verify(path, fields):
    """None if the chain is intact, else a message naming the first bad row."""
    prev = GENESIS
    for i, row in enumerate(read(path), start=2):   # line 1 is the header
        if row["prev_hash"] != prev or row["row_hash"] != _hash(prev, row, fields):
            return f"{Path(path).name}: chain broken at line {i}"
        prev = row["row_hash"]
    return None
