"""Application-wide constants and default settings."""
import os
import sys

APP_NAME = "OU GUID Viewer"
APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "OUGuidViewer")
SETTINGS_FILE = os.path.join(APP_DIR, "settings.json")

AUTO_SERVER = "(auto)"


def resource_path(*parts) -> str:
    """Path to a bundled file (assets/...), works from source and from a PyInstaller build."""
    base = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


ICON_ICO = resource_path("assets", "app.ico")
ICON_PNG = resource_path("assets", "app.png")

# GUID display formats (index is used everywhere)
FORMATS = ["Decimal", "Standard GUID", "Hex bytes", "LDAP escaped"]
FORMAT_SHORT = ["Decimal", "Standard", "Hex", "LDAP"]

# How several selected values are joined when copied together
JOINS = {"One per line": "\n", "Single line": "", "Space": " ", "Comma": ", "}

HISTORY_LIMIT = 50
PS_TIMEOUT = 600  # seconds

DEFAULTS = {
    "base": "",            # empty = detect current domain root
    "server": AUTO_SERVER,
    "format": 0,
    "join": "One per line",
    "geometry": "1380x840",
    "columns": {},
    "favorites": [],       # [{"g": guid, "n": name}]
    "history": [],         # [{"t", "l", "c", "v"}]
    "auto_counts": True,
    "export_columns": None,  # None = defaults from core.export_columns
    "export_type": ".xlsx",
    "export_dir": "",
}
