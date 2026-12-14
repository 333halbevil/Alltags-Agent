"""Startpunkt: ``python -m alltags_agent`` oder ``python -m alltags_agent kueche``."""

from __future__ import annotations

import sys

from .agenten import AGENTEN, STANDARD_AGENT
from .chat import Gespraech, KeinSchluessel, neuer_client
from .werkzeuge import Werkzeuge

HILFE = """
Befehle (funktionieren auch ohne API-Schlüssel):
  /agenten          alle Agenten anzeigen
  /agent NAME       zu einem anderen Agenten wechseln, z. B. /agent kueche
  /briefing         Tagesbriefing anzeigen
  /listen           alle Listen anzeigen
  /todos            offene ToDos anzeigen
  /hilfe            diese Hilfe
  /ende             Programm beenden
Alles andere schreibst du einfach ganz normal an den Agenten.
""".strip()


def agenten_text() -> str:
    return "\n".join(f"  {a.name:<9} {a.beschreibung}" for a in AGENTEN.values())


def listen_text(werkzeuge: Werkzeuge) -> str:
    return "\n\n".join(
        [
            werkzeuge.einkaufsliste_anzeigen(),
            werkzeuge.termine_anzeigen(tage=30),
            werkzeuge.budget_stand(),
            werkzeuge.aufgaben_anzeigen(nur_faellige=False),
            werkzeuge.todos_anzeigen(),
        ]
    )


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    name = (argv[0] if argv else STANDARD_AGENT).lower()
    if name in ("-h", "--hilfe", "--help"):
        print("Aufruf: python -m alltags_agent [AGENT]\n\nAgenten:\n" + agenten_text() + "\n\n" + HILFE)
        return 0
    if name not in AGENTEN:
        print(f"Den Agenten '{name}' gibt es nicht. Verfügbar:\n{agenten_text()}")
        return 1

    werkzeuge = Werkzeuge()
    try:
        client = neuer_client()
    except KeinSchluessel as fehler:
        print(fehler, end="\n\n")
        client = None

    gespraech = Gespraech(AGENTEN[name], werkzeuge, client) if client else None
    agent = AGENTEN[name]
    print(f"Hallo! Hier ist {agent.titel}. {agent.beschreibung}")
    print("Tippe /hilfe für alle Befehle.\n")

    while True:
        try:
            eingabe = input(f"[{agent.name}] Du: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBis bald!")
            return 0
        if not eingabe:
            continue

        befehl, _, rest = eingabe.partition(" ")
        befehl = befehl.lower()
        if befehl in ("/ende", "/exit", "/quit"):
            print("Bis bald!")
            return 0
        if befehl == "/hilfe":
            print(HILFE)
        elif befehl == "/agenten":
            print(agenten_text())
        elif befehl == "/briefing":
            print(werkzeuge.tagesbriefing())
        elif befehl == "/todos":
            print(werkzeuge.todos_anzeigen())
        elif befehl == "/listen":
            print(listen_text(werkzeuge))
        elif befehl == "/agent":
            neu = rest.strip().lower()
            if neu not in AGENTEN:
                print(f"Den Agenten '{neu}' gibt es nicht. Verfügbar:\n{agenten_text()}")
                continue
            agent = AGENTEN[neu]
            gespraech = Gespraech(agent, werkzeuge, client) if client else None
            print(f"Jetzt spricht {agent.titel}. {agent.beschreibung}")
        elif befehl.startswith("/"):
            print("Diesen Befehl kenne ich nicht. Tippe /hilfe.")
        elif gespraech is None:
            print("Zum Chatten brauche ich einen API-Schlüssel (siehe oben). /briefing und /listen gehen aber.")
        else:
            try:
                print(f"{agent.titel}: {gespraech.senden(eingabe)}\n")
            except Exception as fehler:  # verständliche Meldung statt Absturz
                print(f"Da ist etwas schiefgegangen: {erklaere_fehler(fehler)}\n")


def erklaere_fehler(fehler: Exception) -> str:
    try:
        import anthropic
    except ImportError:
        return str(fehler)
    if isinstance(fehler, anthropic.AuthenticationError):
        return "Der API-Schlüssel wurde nicht akzeptiert. Bitte prüfe ANTHROPIC_API_KEY."
    if isinstance(fehler, anthropic.RateLimitError):
        return "Gerade zu viele Anfragen. Bitte kurz warten und nochmal versuchen."
    if isinstance(fehler, anthropic.APIConnectionError):
        return "Keine Verbindung zu Claude. Bist du online?"
    if isinstance(fehler, anthropic.APIStatusError):
        return f"Claude hat mit Fehler {fehler.status_code} geantwortet."
    return str(fehler)


if __name__ == "__main__":
    sys.exit(main())
