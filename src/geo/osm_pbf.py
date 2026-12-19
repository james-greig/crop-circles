"""Read OpenStreetMap .osm.pbf files with the standard library only.

Covers what the project needs: the file header, ways (id, tags, node refs)
and dense nodes (id, lat, lon). Relations, plain (non-dense) nodes' tags and
metadata are skipped. Format: https://wiki.openstreetmap.org/wiki/PBF_Format
"""

import struct
import zlib
from itertools import accumulate


def varint(buf, i):
    """Decode one varint at buf[i]; returns (value, next index)."""
    b = buf[i]
    i += 1
    if b < 128:
        return b, i
    v = b & 127
    shift = 7
    while True:
        b = buf[i]
        i += 1
        v |= (b & 127) << shift
        if b < 128:
            return v, i
        shift += 7


def fields(buf):
    """Yield (field number, wire type, value) for each field of a message.

    Length-delimited values are memoryview slices; varints are ints.
    """
    i, n = 0, len(buf)
    while i < n:
        key, i = varint(buf, i)
        num, wt = key >> 3, key & 7
        if wt == 0:
            v, i = varint(buf, i)
        elif wt == 2:
            ln, i = varint(buf, i)
            v = buf[i:i + ln]
            i += ln
        elif wt == 1:
            v = buf[i:i + 8]
            i += 8
        elif wt == 5:
            v = buf[i:i + 4]
            i += 4
        else:
            raise ValueError(f"unsupported wire type {wt}")
        yield num, wt, v


def packed_uvarints(buf):
    out = []
    append = out.append
    i, n = 0, len(buf)
    while i < n:
        b = buf[i]
        i += 1
        if b < 128:
            append(b)
            continue
        v = b & 127
        shift = 7
        while True:
            b = buf[i]
            i += 1
            v |= (b & 127) << shift
            if b < 128:
                break
            shift += 7
        append(v)
    return out


def packed_svarints(buf):
    """Packed zigzag-encoded sint64 values."""
    return [(v >> 1) ^ -(v & 1) for v in packed_uvarints(buf)]


def zigzag(v):
    return (v >> 1) ^ -(v & 1)


def int64(v):
    """A plain (not zigzag) int64 varint, which is two's complement when negative."""
    return v - (1 << 64) if v >= 1 << 63 else v


def _e7(values, gran, off):
    """Delta-coded raw coordinates -> 1e-7 degrees (nanodegrees = off + gran * value)."""
    raw = accumulate(packed_svarints(values))
    if gran == 100 and off == 0:
        return list(raw)
    return [(off + gran * a) // 100 for a in raw]


def blobs(path):
    """Yield (type, decompressed bytes) for each block of the file."""
    with open(path, "rb") as f:
        while True:
            head = f.read(4)
            if not head:
                return
            (hlen,) = struct.unpack(">I", head)
            btype, size = None, 0
            for num, _, v in fields(memoryview(f.read(hlen))):
                if num == 1:
                    btype = bytes(v).decode()
                elif num == 3:
                    size = v
            raw = zlib_data = None
            for num, _, v in fields(memoryview(f.read(size))):
                if num == 1:
                    raw = bytes(v)
                elif num == 3:
                    zlib_data = v
                elif num in (4, 5, 6, 7):
                    raise ValueError("only raw and zlib blobs are supported")
            yield btype, raw if raw is not None else zlib.decompress(zlib_data)


def header(path):
    """The OSMHeader block as a dict: required/optional features, program, replication time."""
    for btype, data in blobs(path):
        if btype != "OSMHeader":
            raise ValueError("file does not start with an OSMHeader block")
        out = {"required": [], "optional": []}
        for num, _, v in fields(memoryview(data)):
            if num == 4:
                out["required"].append(bytes(v).decode())
            elif num == 5:
                out["optional"].append(bytes(v).decode())
            elif num == 16:
                out["program"] = bytes(v).decode()
            elif num == 32:
                out["replication_timestamp"] = v
            elif num == 34:
                out["replication_base_url"] = bytes(v).decode()
        return out


def _block(data):
    """Split a PrimitiveBlock into (strings, groups, granularity, lat_offset, lon_offset)."""
    strings, groups = [], []
    gran, lat_off, lon_off = 100, 0, 0
    for num, _, v in fields(memoryview(data)):
        if num == 1:
            strings = [bytes(s).decode("utf-8", "replace") for n, _, s in fields(v) if n == 1]
        elif num == 2:
            groups.append(v)
        elif num == 17:
            gran = v
        elif num == 19:
            lat_off = int64(v)
        elif num == 20:
            lon_off = int64(v)
    return strings, groups, gran, lat_off, lon_off


def ways(path, keep=None, also=frozenset()):
    """Yield (way id, tags dict, node refs list) for every way.

    keep(tags) -> bool, if given, is checked before refs are decoded, so
    unwanted ways cost only their tags; ways whose id is in also are kept
    whatever their tags.
    """
    for btype, data in blobs(path):
        if btype != "OSMData":
            continue
        strings, groups, *_ = _block(data)
        for g in groups:
            for gnum, _, wbuf in fields(g):
                if gnum != 3:
                    continue
                wid, keys, vals, refs = 0, (), (), None
                for num, _, v in fields(wbuf):
                    if num == 1:
                        wid = v
                    elif num == 2:
                        keys = packed_uvarints(v)
                    elif num == 3:
                        vals = packed_uvarints(v)
                    elif num == 8:
                        refs = v
                tags = {strings[k]: strings[x] for k, x in zip(keys, vals)}
                if keep is not None and not keep(tags) and wid not in also:
                    continue
                yield wid, tags, list(accumulate(packed_svarints(refs))) if refs is not None else []


def dense_nodes(path):
    """Yield (ids, lats, lons) lists per dense-node group; lat/lon in 1e-7 degrees.

    Plain (non-dense) nodes are yielded the same way, one per group entry.
    """
    for btype, data in blobs(path):
        if btype != "OSMData":
            continue
        _, groups, gran, lat_off, lon_off = _block(data)
        for g in groups:
            plain = ([], [], [])
            for gnum, _, v in fields(g):
                if gnum == 2:
                    ids = lats = lons = ()
                    for num, _, x in fields(v):
                        if num == 1:
                            ids = list(accumulate(packed_svarints(x)))
                        elif num == 8:
                            lats = _e7(x, gran, lat_off)
                        elif num == 9:
                            lons = _e7(x, gran, lon_off)
                    yield ids, lats, lons
                elif gnum == 1:
                    nid = lat = lon = 0
                    for num, _, x in fields(v):
                        if num == 1:
                            nid = zigzag(x)
                        elif num == 8:
                            lat = zigzag(x)
                        elif num == 9:
                            lon = zigzag(x)
                    plain[0].append(nid)
                    plain[1].append((lat_off + gran * lat) // 100)
                    plain[2].append((lon_off + gran * lon) // 100)
            if plain[0]:
                yield plain


MEMBER_TYPES = ("node", "way", "relation")


def relations(path, keep=None):
    """Yield (relation id, tags dict, members [(type, id, role)]) for every relation.

    keep(tags) -> bool, if given, is checked before members are decoded.
    """
    for btype, data in blobs(path):
        if btype != "OSMData":
            continue
        strings, groups, *_ = _block(data)
        for g in groups:
            for gnum, _, rbuf in fields(g):
                if gnum != 4:
                    continue
                rid, keys, vals, roles, memids, types = 0, (), (), (), (), ()
                for num, _, v in fields(rbuf):
                    if num == 1:
                        rid = v
                    elif num == 2:
                        keys = packed_uvarints(v)
                    elif num == 3:
                        vals = packed_uvarints(v)
                    elif num == 8:
                        roles = packed_uvarints(v)
                    elif num == 9:
                        memids = list(accumulate(packed_svarints(v)))
                    elif num == 10:
                        types = packed_uvarints(v)
                tags = {strings[k]: strings[x] for k, x in zip(keys, vals)}
                if keep is not None and not keep(tags):
                    continue
                yield rid, tags, [(MEMBER_TYPES[t], m, strings[r]) for t, m, r in zip(types, memids, roles)]


def tagged_nodes(path, keep):
    """Yield (node id, tags dict, lat, lon) for nodes whose tags pass keep(tags); lat/lon in 1e-7 degrees."""
    for btype, data in blobs(path):
        if btype != "OSMData":
            continue
        strings, groups, gran, lat_off, lon_off = _block(data)
        for g in groups:
            for gnum, _, v in fields(g):
                if gnum == 2:
                    ids = lats = lons = kv = None
                    for num, _, x in fields(v):
                        if num == 1:
                            ids = x
                        elif num == 8:
                            lats = x
                        elif num == 9:
                            lons = x
                        elif num == 10:
                            kv = packed_uvarints(x)
                    if not kv or not any(kv):
                        continue
                    hits, tags, k = [], {}, 0
                    pairs = iter(kv)
                    for key in pairs:
                        if key == 0:
                            if tags and keep(tags):
                                hits.append((k, tags))
                            tags, k = {}, k + 1
                        else:
                            tags[strings[key]] = strings[next(pairs)]
                    if not hits:
                        continue
                    ids = list(accumulate(packed_svarints(ids)))
                    lats, lons = _e7(lats, gran, lat_off), _e7(lons, gran, lon_off)
                    for k, tags in hits:
                        yield ids[k], tags, lats[k], lons[k]
                elif gnum == 1:
                    nid = lat = lon = 0
                    keys = vals = ()
                    for num, _, x in fields(v):
                        if num == 1:
                            nid = zigzag(x)
                        elif num == 2:
                            keys = packed_uvarints(x)
                        elif num == 3:
                            vals = packed_uvarints(x)
                        elif num == 8:
                            lat = zigzag(x)
                        elif num == 9:
                            lon = zigzag(x)
                    tags = {strings[a]: strings[b] for a, b in zip(keys, vals)}
                    if tags and keep(tags):
                        yield nid, tags, (lat_off + gran * lat) // 100, (lon_off + gran * lon) // 100
