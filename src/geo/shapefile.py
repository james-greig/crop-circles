"""Read ESRI shapefiles with the standard library, straight from a zip.

Enough for OS Open Roads and CORINE Land Cover: point, polyline and polygon
shapes (with or without Z and M values, which are skipped) and the
attribute table (.dbf). Coordinates are returned as stored, in the file's
own projection (both datasets here use British National Grid metres).

    for attrs, parts in shapefile.records(zip_path, "data/SU_RoadLink"):
        ...   # attrs: {field: value}; parts: [[(x, y), ...], ...]

`bbox_filter=(xmin, ymin, xmax, ymax)` skips shapes whose bounding box misses
it without decoding their points.
"""

import struct
import zipfile

POINT, POLYLINE, POLYGON = 1, 3, 5
_BASE = {1: POINT, 11: POINT, 21: POINT, 3: POLYLINE, 13: POLYLINE, 23: POLYLINE,
         5: POLYGON, 15: POLYGON, 25: POLYGON}


def members(zip_path, suffix=".shp"):
    """Base names (without extension) of the shapefiles in a zip."""
    with zipfile.ZipFile(zip_path) as z:
        return sorted(n[: -len(suffix)] for n in z.namelist() if n.lower().endswith(suffix))


def _dbf_fields(f):
    head = f.read(32)
    n_records, header_len, record_len = struct.unpack("<IHH", head[4:12])
    rest = f.read(header_len - 32)         # field descriptors, then 0x0D
    fields = []
    for o in range(0, len(rest) - 31, 32):
        d = rest[o:o + 32]
        if d[0] == 0x0D:
            break
        name = d[:11].split(b"\0")[0].decode("ascii", "replace")
        fields.append((name, chr(d[11]), d[16], d[17]))
    return n_records, record_len, fields


def _dbf_value(raw, kind, decimals, encoding):
    text = raw.decode(encoding, "replace").strip()
    if kind in "NF":
        if not text or text.startswith("*"):
            return None
        try:
            return float(text) if (decimals or "." in text or "e" in text.lower()) else int(text)
        except ValueError:
            return None
    if kind == "L":
        return {"T": True, "Y": True, "F": False, "N": False}.get(text[:1].upper())
    return text


def _dbf_rows(f, encoding):
    n, record_len, fields = _dbf_fields(f)
    for _ in range(n):
        rec = f.read(record_len)
        if len(rec) < record_len:
            return
        i, row = 1, {}
        for name, kind, length, decimals in fields:
            row[name] = _dbf_value(rec[i:i + length], kind, decimals, encoding)
            i += length
        yield row


def _shapes(f, bbox_filter):
    head = f.read(100)
    if struct.unpack(">i", head[:4])[0] != 9994:
        raise ValueError("not a shapefile")
    while True:
        rh = f.read(8)
        if len(rh) < 8:
            return
        _, words = struct.unpack(">ii", rh)
        content = f.read(2 * words)
        kind = _BASE.get(struct.unpack("<i", content[:4])[0])
        if kind is None:                       # null shape
            yield None
            continue
        if kind == POINT:
            x, y = struct.unpack("<2d", content[4:20])
            if bbox_filter and not (bbox_filter[0] <= x <= bbox_filter[2] and bbox_filter[1] <= y <= bbox_filter[3]):
                yield None
            else:
                yield [[(x, y)]]
            continue
        xmin, ymin, xmax, ymax = struct.unpack("<4d", content[4:36])
        if bbox_filter and (xmax < bbox_filter[0] or xmin > bbox_filter[2]
                            or ymax < bbox_filter[1] or ymin > bbox_filter[3]):
            yield None
            continue
        n_parts, n_points = struct.unpack("<2i", content[36:44])
        starts = struct.unpack(f"<{n_parts}i", content[44:44 + 4 * n_parts])
        o = 44 + 4 * n_parts
        coords = struct.unpack(f"<{2 * n_points}d", content[o:o + 16 * n_points])
        pts = list(zip(coords[0::2], coords[1::2]))
        ends = list(starts[1:]) + [n_points]
        yield [pts[a:b] for a, b in zip(starts, ends)]


def records(zip_path, base, bbox_filter=None, encoding=None):
    """(attrs, parts) for every shape of <base>.shp/.dbf in the zip; shapes outside bbox_filter are skipped."""
    with zipfile.ZipFile(zip_path) as z:
        names = set(z.namelist())
        if encoding is None:
            cpg = base + ".cpg"
            encoding = z.read(cpg).decode("ascii").strip() if cpg in names else "latin-1"
            encoding = {"UTF-8": "utf-8", "UTF8": "utf-8"}.get(encoding.upper(), encoding)
        with z.open(base + ".shp") as shp, z.open(base + ".dbf") as dbf:
            for parts, attrs in zip(_shapes(shp, bbox_filter), _dbf_rows(dbf, encoding)):
                if parts is not None:
                    yield attrs, parts
