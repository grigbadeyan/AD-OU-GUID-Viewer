"""OU data model: build rows from AD results and compute user/computer counts.

A row is a dict keyed by lowercase standard GUID:
    {name, dn, desc, created, changed, protected,
     users, computers, users_direct, computers_direct}
Counts are None until loaded.
"""
from .dn import parent_dn

COUNT_KEYS = ("users", "computers", "users_direct", "computers_direct")


def build_rows(data, previous=None) -> dict:
    """Convert AD service output into rows. Keeps counts from `previous` if present."""
    previous = previous or {}
    rows = {}
    for d in data or []:
        g = d["G"].lower()
        prev = previous.get(g, {})
        row = {
            "name": d.get("N") or "",
            "dn": d.get("D") or "",
            "desc": d.get("Ds") or "",
            "created": d.get("C") or "",
            "changed": d.get("M") or "",
            "protected": bool(d.get("P")),
        }
        for k in COUNT_KEYS:
            row[k] = prev.get(k)
        rows[g] = row
    return rows


def dn_index(rows: dict) -> dict:
    """lower DN -> guid"""
    return {r["dn"].lower(): g for g, r in rows.items()}


def direct_children(rows: dict, base: str) -> dict:
    """name -> guid for OUs directly under `base`."""
    b = base.lower()
    return {r["name"]: g for g, r in rows.items() if parent_dn(r["dn"]).lower() == b}


def apply_counts(rows: dict, index: dict, base: str, objects) -> None:
    """Fill counts in place.

    `objects` is a list of "u|<dn>" / "c|<dn>" strings.
    users/computers = whole subtree, *_direct = objects directly in the OU.
    """
    for r in rows.values():
        for k in COUNT_KEYS:
            r[k] = 0
    base_l = base.lower()
    for item in objects or []:
        kind, _, dn = item.partition("|")
        key = "users" if kind == "u" else "computers"
        p = parent_dn(dn)
        g = index.get(p.lower())
        if g:
            rows[g][key + "_direct"] += 1
        while p:
            g = index.get(p.lower())
            if g:
                rows[g][key] += 1
            if p.lower() == base_l:
                break
            p = parent_dn(p)


def matches(g: str, row: dict, text: str, decimal: str) -> bool:
    """Filter match on name, DN, description, standard or decimal GUID."""
    return (text in row["name"].lower() or text in row["dn"].lower()
            or text in row["desc"].lower() or text in g or text in decimal)
