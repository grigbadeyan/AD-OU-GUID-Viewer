"""Settings persistence in %APPDATA%\\OUGuidViewer\\settings.json."""
import json
import os
import time

from ..config import DEFAULTS, SETTINGS_FILE, HISTORY_LIMIT


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except Exception:
        pass


class SettingsStore:
    """Dict-like settings with favorites and history helpers."""

    def __init__(self, path=SETTINGS_FILE):
        self.path = path
        saved = load_json(path, {})
        self.data = {**DEFAULTS, **(saved if isinstance(saved, dict) else {})}

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value

    def get(self, key, default=None):
        return self.data.get(key, default)

    def save(self):
        save_json(self.path, self.data)

    # ---- favorites ----
    def favorite_guids(self) -> set:
        return {f["g"] for f in self.data["favorites"]}

    def add_favorite(self, guid, name):
        if guid not in self.favorite_guids():
            self.data["favorites"].append({"g": guid, "n": name})

    def remove_favorite(self, guid):
        self.data["favorites"] = [f for f in self.data["favorites"] if f["g"] != guid]

    # ---- history ----
    def add_history(self, label, context, value):
        h = [x for x in self.data["history"] if x.get("v") != value]
        h.insert(0, {"t": time.strftime("%d.%m %H:%M"), "l": label, "c": context, "v": value})
        self.data["history"] = h[:HISTORY_LIMIT]

    def clear_history(self):
        self.data["history"] = []
