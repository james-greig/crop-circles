"""Read a data bundle: the exploration split, or the holdout during a confirmation run.

A registered test is a Python file with one function:

    def run(bundle):            # bundle: pathlib.Path
        ...
        return {"p": 0.003, "effect": 1.8, "n": 412}

It reads data only through these helpers (or the files they name), so the
same code runs unchanged on the exploration bundle and the holdout.
Every bundle holds:
  index.sqlite      the index tables, cut to the bundle's formations
  <table>.csv       the same tables as CSV
  <name>.csv        derived tables from data/analysis (sky, geometry_features, ...)
  geometry/<id>.json
  MANIFEST.json     which split it is, how many formations, when built
"""

import csv
import json
import sqlite3
from pathlib import Path


def connect(bundle):
    return sqlite3.connect(Path(bundle) / "index.sqlite")


def rows(bundle, name):
    """Rows of <name>.csv as dicts; [] if the bundle has no such table."""
    p = Path(bundle) / f"{name}.csv"
    if not p.exists():
        return []
    with p.open(newline="") as f:
        return list(csv.DictReader(f))


def designs(bundle):
    """(formation_id, design dict) for every geometry file in the bundle."""
    for p in sorted((Path(bundle) / "geometry").glob("*.json")):
        yield p.stem, json.loads(p.read_text())


def manifest(bundle):
    return json.loads((Path(bundle) / "MANIFEST.json").read_text())
