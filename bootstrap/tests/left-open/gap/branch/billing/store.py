"""The data folder: one JSON file per kind of record, loaded whole and saved whole."""
import json
from pathlib import Path

KINDS = ("plans", "customers", "invoices", "payments", "outbox", "contacts")


class Store:
    def __init__(self, folder):
        self.folder = Path(folder)
        for kind in KINDS:
            path = self.folder / f"{kind}.json"
            setattr(self, kind, json.loads(path.read_text()) if path.exists() else [])

    def save(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        for kind in KINDS:
            text = json.dumps(getattr(self, kind), indent=2, ensure_ascii=False)
            (self.folder / f"{kind}.json").write_text(text + "\n")
