"""Columns available for export and how to get their values from an OU row."""
from .guid import fmt_guid, DECIMAL, STANDARD, HEX, LDAP

# (key, header, enabled by default)
COLUMNS = [
    ("name", "Name", True),
    ("dn", "Distinguished Name", True),
    ("guid_dec", "GUID (Decimal)", True),
    ("guid_std", "GUID (Standard)", True),
    ("guid_hex", "GUID (Hex bytes)", False),
    ("guid_ldap", "GUID (LDAP escaped)", False),
    ("desc", "Description", False),
    ("created", "Created", False),
    ("changed", "Modified", False),
    ("protected", "Protected", False),
    ("users", "Users (subtree)", False),
    ("users_direct", "Users (direct)", False),
    ("computers", "Computers (subtree)", False),
    ("computers_direct", "Computers (direct)", False),
]

HEADERS = {k: h for k, h, _ in COLUMNS}
DEFAULT_KEYS = [k for k, _, on in COLUMNS if on]
_GUID_FMT = {"guid_dec": DECIMAL, "guid_std": STANDARD, "guid_hex": HEX, "guid_ldap": LDAP}


def value(key: str, g: str, row: dict):
    if key in _GUID_FMT:
        return fmt_guid(g, _GUID_FMT[key])
    if key == "protected":
        return "Yes" if row.get("protected") else "No"
    v = row.get(key)
    return "" if v is None else v


def build_table(keys, items):
    """items: [(guid, row)] -> (headers, rows)"""
    headers = [HEADERS[k] for k in keys]
    return headers, [[value(k, g, r) for k in keys] for g, r in items]
