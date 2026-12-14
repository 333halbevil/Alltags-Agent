"""Lokale Speicherung aller Listen in einer JSON-Datei.

Die Daten liegen standardmäßig im Ordner ``~/.alltags-agent/``. Mit der
Umgebungsvariable ``ALLTAGS_DATEN`` lässt sich ein anderer Ordner wählen.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any

DATEINAME = "daten.json"


def leere_daten() -> dict[str, Any]:
    return {
        "einkaufsliste": [],
        "termine": [],
        "ausgaben": [],
        "monatsbudget": None,
        "aufgaben": [],
        "todos": [],
        "tagesziele": {"datum": None, "ziele": []},
        "naechste_id": 1,
    }


def standard_ordner() -> Path:
    eigener = os.environ.get("ALLTAGS_DATEN")
    if eigener:
        return Path(eigener).expanduser()
    return Path.home() / ".alltags-agent"


class Speicher:
    """Liest und schreibt die JSON-Datei mit allen Listen."""

    def __init__(self, ordner: Path | str | None = None) -> None:
        self.ordner = Path(ordner) if ordner else standard_ordner()
        self.pfad = self.ordner / DATEINAME

    def laden(self) -> dict[str, Any]:
        if not self.pfad.exists():
            return leere_daten()
        try:
            inhalt = json.loads(self.pfad.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            # Kaputte Datei nicht überschreiben, sondern zur Seite legen.
            sicherung = self.pfad.with_suffix(".kaputt.json")
            self.pfad.replace(sicherung)
            return leere_daten()
        daten = leere_daten()
        daten.update(inhalt)
        return daten

    def speichern(self, daten: dict[str, Any]) -> None:
        self.ordner.mkdir(parents=True, exist_ok=True)
        # Erst in eine Hilfsdatei schreiben, dann umbenennen: so geht bei
        # einem Absturz nie die ganze Datei verloren.
        fd, tmp = tempfile.mkstemp(dir=self.ordner, prefix=".daten-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(daten, f, ensure_ascii=False, indent=2)
        os.replace(tmp, self.pfad)

    def neue_id(self, daten: dict[str, Any]) -> int:
        nummer = int(daten.get("naechste_id", 1))
        daten["naechste_id"] = nummer + 1
        return nummer
