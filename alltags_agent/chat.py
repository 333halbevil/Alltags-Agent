"""Das Gespräch mit Claude: schickt Nachrichten und führt Werkzeuge aus."""

from __future__ import annotations

import os
from typing import Any

from .agenten import GEMEINSAM, Agent
from .werkzeuge import Werkzeuge, werkzeug_definitionen

MODELL = os.environ.get("ALLTAGS_MODELL", "claude-opus-5-5")
# Wie gründlich Claude nachdenkt: low, medium, high (mehr = gründlicher, aber langsamer/teurer).
AUFWAND = os.environ.get("ALLTAGS_AUFWAND", "medium")
MAX_SCHRITTE = 10

FEHLENDER_SCHLUESSEL = """
Es fehlt der API-Schlüssel für Claude.

So geht's:
  1. Melde dich auf https://platform.claude.com an und erstelle unter
     "API Keys" einen neuen Schlüssel (er beginnt mit "sk-ant-").
  2. Gib ihn im Terminal bekannt:
       macOS/Linux:  export ANTHROPIC_API_KEY="sk-ant-..."
       Windows:      setx ANTHROPIC_API_KEY "sk-ant-..."
                     (danach ein neues Terminal-Fenster öffnen)
  3. Starte das Programm erneut.

Ohne Schlüssel funktionieren die Befehle /briefing und /listen trotzdem.
""".strip()


class KeinSchluessel(Exception):
    """Der API-Schlüssel fehlt."""


def schluessel_vorhanden() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


def neuer_client() -> Any:
    if not schluessel_vorhanden():
        raise KeinSchluessel(FEHLENDER_SCHLUESSEL)
    import anthropic

    return anthropic.Anthropic()


class Gespraech:
    """Ein laufendes Gespräch mit einem Agenten."""

    def __init__(self, agent: Agent, werkzeuge: Werkzeuge, client: Any) -> None:
        self.agent = agent
        self.werkzeuge = werkzeuge
        self.client = client
        self.nachrichten: list[dict[str, Any]] = []

    def _system(self) -> str:
        heute = self.werkzeuge.heute()
        wochentage = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
        return (
            f"{self.agent.anweisung}\n\n{GEMEINSAM}\n\n"
            f"Heute ist {wochentage[heute.weekday()]}, der {heute.strftime('%d.%m.%Y')} "
            f"({heute.isoformat()})."
        )

    def senden(self, text: str) -> str:
        """Schickt eine Nachricht und gibt Claudes Antwort als Text zurück."""
        self.nachrichten.append({"role": "user", "content": text})
        for _ in range(MAX_SCHRITTE):
            antwort = self.client.beta.messages.create(
                model=MODELL,
                max_tokens=16000,
                system=self._system(),
                tools=werkzeug_definitionen(self.agent.werkzeuge),
                messages=self.nachrichten,
                output_config={"effort": AUFWAND},
                # Falls eine Anfrage abgelehnt wird, springt automatisch ein anderes Modell ein.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
            # Die Antwort vollständig (inkl. Denk-Blöcken) in den Verlauf übernehmen.
            self.nachrichten.append({"role": "assistant", "content": antwort.content})

            if antwort.stop_reason == "refusal":
                return "Dabei kann ich leider nicht helfen."
            if antwort.stop_reason != "tool_use":
                break

            ergebnisse = []
            for block in antwort.content:
                if block.type != "tool_use":
                    continue
                if block.name not in self.agent.werkzeuge:
                    inhalt, fehler = f"Werkzeug {block.name} ist für diesen Agenten nicht freigegeben.", True
                else:
                    inhalt, fehler = self.werkzeuge.ausfuehren(block.name, dict(block.input or {}))
                ergebnisse.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": inhalt, "is_error": fehler}
                )
            self.nachrichten.append({"role": "user", "content": ergebnisse})
        else:
            return "Das war mir zu viel auf einmal. Versuch es bitte in kleineren Schritten."

        text = "".join(b.text for b in antwort.content if b.type == "text").strip()
        if antwort.stop_reason == "max_tokens":
            text += "\n(Antwort wurde abgeschnitten.)"
        return text or "(keine Antwort)"

