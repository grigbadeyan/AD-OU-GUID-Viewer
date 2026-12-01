"""Distinguished Name helpers (escaped commas \\, are respected)."""
import re

_SPLIT = re.compile(r"(?<!\\),")


def split_dn(dn: str) -> list:
    return _SPLIT.split(dn)


def parent_dn(dn: str) -> str:
    parts = _SPLIT.split(dn, maxsplit=1)
    return parts[1] if len(parts) == 2 else ""


def depth(dn: str) -> int:
    return len(split_dn(dn))
