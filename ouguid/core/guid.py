"""GUID formatting and parsing.

AD stores objectGUID as 16 bytes in little-endian GUID layout
(same order as .NET Guid.ToByteArray()), which is uuid.UUID.bytes_le.
"""
import re
import uuid

DECIMAL, STANDARD, HEX, LDAP = range(4)

STD_RE = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
LDAP_RE = re.compile(r"(?:\\[0-9a-fA-F]{2}){16}")


def fmt_guid(g: str, f: int) -> str:
    """Format a standard GUID string in one of the display formats."""
    u = uuid.UUID(g)
    b = u.bytes_le
    if f == DECIMAL:
        return ";".join(str(x) for x in b) + ";"
    if f == STANDARD:
        return str(u)
    if f == HEX:
        return " ".join(f"{x:02X}" for x in b)
    return "".join(f"\\{x:02x}" for x in b)


def parse_guids(text: str) -> list:
    """Find GUIDs in free text, any supported format.

    Returns [(raw_input, [candidate standard GUID strings])].
    Candidates is empty for a non-empty line that contains no recognizable GUID.
    32 hex chars without dashes are ambiguous, so both byte orders are returned.
    """
    items = []
    for line in text.splitlines():
        raw = line.strip()
        if not raw:
            continue
        found = []

        for s in STD_RE.findall(raw):
            found.append((s, [str(uuid.UUID(s))]))
        rest = STD_RE.sub(" ", raw)

        for s in LDAP_RE.findall(rest):
            b = bytes.fromhex(s.replace("\\", ""))
            found.append((s, [str(uuid.UUID(bytes_le=b))]))
        rest = LDAP_RE.sub(" ", rest).strip()

        if rest:
            hex_only = re.fullmatch(r"[0-9a-fA-F\s:\-,{}]+", rest) and re.search(r"[a-fA-F]", rest)
            if ";" in rest or not hex_only:
                nums = re.findall(r"\d+", rest)
                if nums and len(nums) % 16 == 0 and all(int(n) <= 255 for n in nums):
                    for i in range(0, len(nums), 16):
                        chunk = nums[i:i + 16]
                        b = bytes(int(n) for n in chunk)
                        found.append((";".join(chunk) + ";", [str(uuid.UUID(bytes_le=b))]))
            else:
                h = re.sub(r"[^0-9a-fA-F]", "", rest)
                if h and len(h) % 32 == 0:
                    for i in range(0, len(h), 32):
                        c = h[i:i + 32]
                        cands = [str(uuid.UUID(bytes_le=bytes.fromhex(c))), str(uuid.UUID(hex=c))]
                        found.append((c, list(dict.fromkeys(cands))))

        if found:
            items.append((raw, found[0][1]) if len(found) == 1 else found[0])
            if len(found) > 1:
                items.extend(found[1:])
        else:
            items.append((raw, []))
    return items
