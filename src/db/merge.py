"""Insert a formation, or fill the gaps in one that already exists.

When several sources describe one formation, the first source loaded keeps
its values; later sources only fill fields that are empty (NULL, blank, 'unknown'
or 'XX'), and a blank value never fills anything. Every source's own values stay in source_records.raw, so
disagreements can always be seen.
"""

FIELDS = ["name", "date_found", "date_found_precision", "date_appeared",
          "date_appeared_precision", "country", "region", "place", "lat", "lon",
          "location_precision_m", "location_method", "crop", "crop_raw", "diameter_m"]

EMPTY = ("unknown", "XX")


def upsert_formation(conn, fid, values):
    """Returns 'new' or 'filled'."""
    values = {k: v for k, v in values.items() if k in FIELDS}
    if conn.execute("SELECT 1 FROM formations WHERE id = ?", (fid,)).fetchone():
        fill(conn, fid, values)
        return "filled"
    cols = ["id"] + list(values)
    conn.execute(f"INSERT INTO formations ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                 [fid] + list(values.values()))
    return "new"


def fill(conn, fid, values):
    # lat and lon (and their method/precision) move together, never mixed
    have_ll = conn.execute("SELECT lat IS NOT NULL FROM formations WHERE id = ?", (fid,)).fetchone()[0]
    loc = ("lat", "lon", "location_precision_m", "location_method")
    if not have_ll and values.get("lat") is not None:
        # the first coordinates replace any method recorded without them ("place_name")
        conn.execute("UPDATE formations SET lat = ?, lon = ?, location_precision_m = ?, "
                     "location_method = ? WHERE id = ?", [values.get(k) for k in loc] + [fid])
    if have_ll or values.get("lat") is not None:
        values = {k: v for k, v in values.items() if k not in loc}
    if not values:
        return
    # A date and its precision move together. A later source may sharpen a
    # date ("1990-07" -> "1990-07-11") only if it agrees with what is there.
    current = formation_values(conn, fid)
    for d, p in (("date_found", "date_found_precision"), ("date_appeared", "date_appeared_precision")):
        new_d, new_p = values.pop(d, None), values.pop(p, None)
        old_d, old_p = current[d], current[p]
        if new_d and (not old_d or (RANK.get(new_p, 0) > RANK.get(old_p, 0)
                                    and new_d.startswith(old_d))):
            conn.execute(f"UPDATE formations SET {d} = ?, {p} = ? WHERE id = ?", (new_d, new_p, fid))
    # a blank value fills nothing; a blank already there is a gap
    values = {k: v for k, v in values.items() if v is not None and v != ""}
    if not values:
        return
    sets = ", ".join(
        f"{k} = CASE WHEN {k} IS NULL OR {k} IN ('', 'unknown', 'XX') THEN ? ELSE {k} END"
        for k in values)
    conn.execute(f"UPDATE formations SET {sets} WHERE id = ?", list(values.values()) + [fid])


RANK = {"unknown": 0, "year": 1, "season": 2, "month": 3, "day": 4}


def formation_values(conn, fid):
    cur = conn.execute(f"SELECT {', '.join(FIELDS)} FROM formations WHERE id = ?", (fid,))
    row = cur.fetchone()
    return dict(zip(FIELDS, row)) if row else None
