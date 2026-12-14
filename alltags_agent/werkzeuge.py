"""Die Werkzeuge der Agenten.

Jedes Werkzeug ist eine normale Python-Funktion, die einen kurzen deutschen
Text zurückgibt. Claude ruft sie über die Werkzeug-Schnittstelle auf; die
Funktionen funktionieren aber auch ganz ohne Claude (z. B. in den Tests).
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Callable

from .speicher import Speicher


class WerkzeugFehler(Exception):
    """Ein verständlicher Fehler, der an Claude zurückgegeben wird."""


def _datum(text: str) -> date:
    for muster in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(text.strip(), muster).date()
        except ValueError:
            continue
    raise WerkzeugFehler(f"Das Datum '{text}' verstehe ich nicht. Bitte als JJJJ-MM-TT angeben.")


def _euro(betrag: float) -> str:
    text = f"{betrag:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{text} €"


class Werkzeuge:
    """Alle Werkzeuge, die auf einem gemeinsamen Speicher arbeiten."""

    def __init__(self, speicher: Speicher | None = None, heute: Callable[[], date] = date.today) -> None:
        self.speicher = speicher or Speicher()
        self.heute = heute

    # ------------------------------------------------------------ Einkauf
    def einkauf_hinzufuegen(self, artikel: str, menge: str = "") -> str:
        artikel = artikel.strip()
        if not artikel:
            raise WerkzeugFehler("Bitte einen Artikel nennen.")
        daten = self.speicher.laden()
        for eintrag in daten["einkaufsliste"]:
            if eintrag["artikel"].lower() == artikel.lower():
                if menge:
                    eintrag["menge"] = menge
                    self.speicher.speichern(daten)
                    return f"'{artikel}' stand schon auf der Liste, Menge jetzt: {menge}."
                return f"'{artikel}' steht schon auf der Einkaufsliste."
        daten["einkaufsliste"].append({"artikel": artikel, "menge": menge.strip()})
        self.speicher.speichern(daten)
        return f"'{artikel}' auf die Einkaufsliste gesetzt."

    def einkauf_abhaken(self, artikel: str) -> str:
        daten = self.speicher.laden()
        vorher = len(daten["einkaufsliste"])
        daten["einkaufsliste"] = [
            e for e in daten["einkaufsliste"] if e["artikel"].lower() != artikel.strip().lower()
        ]
        if len(daten["einkaufsliste"]) == vorher:
            raise WerkzeugFehler(f"'{artikel}' steht nicht auf der Einkaufsliste.")
        self.speicher.speichern(daten)
        return f"'{artikel}' abgehakt."

    def einkaufsliste_anzeigen(self) -> str:
        liste = self.speicher.laden()["einkaufsliste"]
        if not liste:
            return "Die Einkaufsliste ist leer."
        zeilen = [f"- {e['artikel']}" + (f" ({e['menge']})" if e.get("menge") else "") for e in liste]
        return "Einkaufsliste:\n" + "\n".join(zeilen)

    # ------------------------------------------------------------ Termine
    def termin_hinzufuegen(self, titel: str, datum: str, uhrzeit: str = "") -> str:
        tag = _datum(datum)
        daten = self.speicher.laden()
        nummer = self.speicher.neue_id(daten)
        daten["termine"].append(
            {"id": nummer, "titel": titel.strip(), "datum": tag.isoformat(), "uhrzeit": uhrzeit.strip()}
        )
        self.speicher.speichern(daten)
        wann = tag.strftime("%d.%m.%Y") + (f" um {uhrzeit}" if uhrzeit else "")
        return f"Termin Nr. {nummer} gespeichert: {titel} am {wann}."

    def termin_loeschen(self, nummer: int) -> str:
        daten = self.speicher.laden()
        rest = [t for t in daten["termine"] if t["id"] != int(nummer)]
        if len(rest) == len(daten["termine"]):
            raise WerkzeugFehler(f"Einen Termin mit der Nummer {nummer} gibt es nicht.")
        daten["termine"] = rest
        self.speicher.speichern(daten)
        return f"Termin Nr. {nummer} gelöscht."

    def termine_anzeigen(self, tage: int = 7) -> str:
        heute = self.heute()
        bis = heute + timedelta(days=max(0, int(tage)))
        termine = sorted(
            (t for t in self.speicher.laden()["termine"] if heute <= date.fromisoformat(t["datum"]) <= bis),
            key=lambda t: (t["datum"], t.get("uhrzeit") or ""),
        )
        if not termine:
            return f"Keine Termine in den nächsten {tage} Tagen."
        zeilen = []
        for t in termine:
            tag = date.fromisoformat(t["datum"]).strftime("%d.%m.")
            uhr = f" {t['uhrzeit']}" if t.get("uhrzeit") else ""
            zeilen.append(f"- Nr. {t['id']}: {tag}{uhr} {t['titel']}")
        return f"Termine der nächsten {tage} Tage:\n" + "\n".join(zeilen)

    # ------------------------------------------------------------ Budget
    def budget_setzen(self, betrag: float) -> str:
        if float(betrag) <= 0:
            raise WerkzeugFehler("Das Monatsbudget muss größer als 0 sein.")
        daten = self.speicher.laden()
        daten["monatsbudget"] = float(betrag)
        self.speicher.speichern(daten)
        return f"Monatsbudget auf {_euro(float(betrag))} gesetzt."

    def ausgabe_eintragen(self, betrag: float, kategorie: str, notiz: str = "") -> str:
        if float(betrag) <= 0:
            raise WerkzeugFehler("Der Betrag muss größer als 0 sein.")
        daten = self.speicher.laden()
        daten["ausgaben"].append(
            {
                "datum": self.heute().isoformat(),
                "betrag": round(float(betrag), 2),
                "kategorie": kategorie.strip() or "Sonstiges",
                "notiz": notiz.strip(),
            }
        )
        self.speicher.speichern(daten)
        return f"Ausgabe von {_euro(float(betrag))} ({kategorie}) eingetragen. " + self.budget_stand()

    def budget_stand(self) -> str:
        daten = self.speicher.laden()
        monat = self.heute().strftime("%Y-%m")
        ausgaben = [a for a in daten["ausgaben"] if a["datum"].startswith(monat)]
        summe = sum(a["betrag"] for a in ausgaben)
        text = f"Diesen Monat ausgegeben: {_euro(summe)}."
        if daten["monatsbudget"]:
            rest = daten["monatsbudget"] - summe
            text += f" Budget: {_euro(daten['monatsbudget'])}, übrig: {_euro(rest)}."
            if rest < 0:
                text += " Achtung: Budget überschritten!"
        else:
            text += " Es ist noch kein Monatsbudget festgelegt."
        if ausgaben:
            je_kategorie: dict[str, float] = {}
            for a in ausgaben:
                je_kategorie[a["kategorie"]] = je_kategorie.get(a["kategorie"], 0) + a["betrag"]
            teile = ", ".join(f"{k}: {_euro(v)}" for k, v in sorted(je_kategorie.items()))
            text += f" Nach Kategorie: {teile}."
        return text

    # ------------------------------------------------------------ Haushalt
    def aufgabe_hinzufuegen(self, titel: str, alle_x_tage: int = 0) -> str:
        daten = self.speicher.laden()
        nummer = self.speicher.neue_id(daten)
        daten["aufgaben"].append(
            {
                "id": nummer,
                "titel": titel.strip(),
                "alle_x_tage": max(0, int(alle_x_tage)),
                "faellig": self.heute().isoformat(),
            }
        )
        self.speicher.speichern(daten)
        wiederholung = f", wiederholt sich alle {alle_x_tage} Tage" if alle_x_tage else ""
        return f"Aufgabe Nr. {nummer} angelegt: {titel}{wiederholung}."

    def aufgabe_erledigt(self, nummer: int) -> str:
        daten = self.speicher.laden()
        for aufgabe in daten["aufgaben"]:
            if aufgabe["id"] == int(nummer):
                break
        else:
            raise WerkzeugFehler(f"Eine Aufgabe mit der Nummer {nummer} gibt es nicht.")
        if aufgabe["alle_x_tage"]:
            naechste = self.heute() + timedelta(days=aufgabe["alle_x_tage"])
            aufgabe["faellig"] = naechste.isoformat()
            antwort = f"'{aufgabe['titel']}' erledigt. Wieder fällig am {naechste.strftime('%d.%m.%Y')}."
        else:
            daten["aufgaben"].remove(aufgabe)
            antwort = f"'{aufgabe['titel']}' erledigt und von der Liste genommen."
        self.speicher.speichern(daten)
        return antwort

    def aufgaben_anzeigen(self, nur_faellige: bool = True) -> str:
        heute = self.heute()
        aufgaben = self.speicher.laden()["aufgaben"]
        if nur_faellige:
            aufgaben = [a for a in aufgaben if date.fromisoformat(a["faellig"]) <= heute]
        if not aufgaben:
            return "Keine fälligen Haushaltsaufgaben." if nur_faellige else "Keine Haushaltsaufgaben angelegt."
        zeilen = []
        for a in sorted(aufgaben, key=lambda a: a["faellig"]):
            wann = date.fromisoformat(a["faellig"]).strftime("%d.%m.")
            zeilen.append(f"- Nr. {a['id']}: {a['titel']} (fällig {wann})")
        return "Haushaltsaufgaben:\n" + "\n".join(zeilen)

    # ------------------------------------------------------------ Merker (ToDos)
    def todos_hinzufuegen(self, eintraege: list[str]) -> str:
        neue = [e.strip() for e in eintraege if e and e.strip()]
        if not neue:
            raise WerkzeugFehler("Bitte mindestens ein ToDo nennen.")
        daten = self.speicher.laden()
        vorhandene = {t["text"].lower() for t in daten["todos"]}
        zeilen = []
        for text in neue:
            if text.lower() in vorhandene:
                zeilen.append(f"- '{text}' steht schon auf der Liste")
                continue
            nummer = self.speicher.neue_id(daten)
            daten["todos"].append({"id": nummer, "text": text, "seit": self.heute().isoformat()})
            vorhandene.add(text.lower())
            zeilen.append(f"- Nr. {nummer}: {text}")
        self.speicher.speichern(daten)
        return "Gemerkt:\n" + "\n".join(zeilen)

    def todo_erledigt(self, nummer: int) -> str:
        daten = self.speicher.laden()
        for todo in daten["todos"]:
            if todo["id"] == int(nummer):
                daten["todos"].remove(todo)
                self.speicher.speichern(daten)
                offen = len(daten["todos"])
                return f"'{todo['text']}' abgehakt. Noch offen: {offen}."
        raise WerkzeugFehler(f"Ein ToDo mit der Nummer {nummer} gibt es nicht.")

    def todos_anzeigen(self) -> str:
        todos = self.speicher.laden()["todos"]
        if not todos:
            return "Keine offenen ToDos."
        zeilen = []
        for t in todos:
            seit = date.fromisoformat(t["seit"])
            tage = (self.heute() - seit).days
            alter = f" (seit {tage} Tagen)" if tage >= 1 else ""
            zeilen.append(f"- Nr. {t['id']}: {t['text']}{alter}")
        return f"Offene ToDos ({len(todos)}):\n" + "\n".join(zeilen)

    # ------------------------------------------------------------ Tagesziele
    def tagesziele_setzen(self, ziele: list[str]) -> str:
        ziele = [z.strip() for z in ziele if z and z.strip()][:3]
        if not ziele:
            raise WerkzeugFehler("Bitte mindestens ein Ziel nennen.")
        daten = self.speicher.laden()
        daten["tagesziele"] = {"datum": self.heute().isoformat(), "ziele": ziele}
        self.speicher.speichern(daten)
        return "Top 3 für heute gespeichert:\n" + "\n".join(f"{i}. {z}" for i, z in enumerate(ziele, 1))

    def _tagesziele_heute(self) -> list[str]:
        ziele = self.speicher.laden()["tagesziele"]
        return ziele["ziele"] if ziele.get("datum") == self.heute().isoformat() else []

    # ------------------------------------------------------------ Briefing
    def tagesbriefing(self) -> str:
        heute = self.heute()
        teile = [f"Tagesbriefing für {heute.strftime('%d.%m.%Y')}"]
        teile.append(self.termine_anzeigen(tage=1))
        teile.append(self.einkaufsliste_anzeigen())
        teile.append("Budget: " + self.budget_stand())
        teile.append(self.aufgaben_anzeigen(nur_faellige=True))
        teile.append(self.todos_anzeigen())
        ziele = self._tagesziele_heute()
        if ziele:
            teile.append("Top 3 des Tages:\n" + "\n".join(f"{i}. {z}" for i, z in enumerate(ziele, 1)))
        else:
            teile.append("Top 3 des Tages: noch nicht festgelegt.")
        return "\n\n".join(teile)

    # ------------------------------------------------------------ Aufruf
    def ausfuehren(self, name: str, eingabe: dict[str, Any]) -> tuple[str, bool]:
        """Führt ein Werkzeug aus. Gibt (Text, ist_fehler) zurück."""
        if name not in WERKZEUG_BESCHREIBUNGEN:
            return f"Unbekanntes Werkzeug: {name}", True
        try:
            return getattr(self, name)(**eingabe), False
        except WerkzeugFehler as fehler:
            return str(fehler), True
        except (TypeError, ValueError) as fehler:
            return f"Ungültige Eingabe für {name}: {fehler}", True


def _schema(eigenschaften: dict[str, Any], pflicht: list[str]) -> dict[str, Any]:
    return {"type": "object", "properties": eigenschaften, "required": pflicht, "additionalProperties": False}


_TEXT = {"type": "string"}

WERKZEUG_BESCHREIBUNGEN: dict[str, dict[str, Any]] = {
    "einkauf_hinzufuegen": {
        "description": "Setzt einen Artikel auf die Einkaufsliste.",
        "input_schema": _schema(
            {"artikel": _TEXT, "menge": {"type": "string", "description": "z. B. '2 Liter', optional"}},
            ["artikel"],
        ),
    },
    "einkauf_abhaken": {
        "description": "Entfernt einen gekauften Artikel von der Einkaufsliste.",
        "input_schema": _schema({"artikel": _TEXT}, ["artikel"]),
    },
    "einkaufsliste_anzeigen": {
        "description": "Zeigt die aktuelle Einkaufsliste.",
        "input_schema": _schema({}, []),
    },
    "termin_hinzufuegen": {
        "description": "Speichert einen Termin. Datum als JJJJ-MM-TT.",
        "input_schema": _schema(
            {"titel": _TEXT, "datum": _TEXT, "uhrzeit": {"type": "string", "description": "HH:MM, optional"}},
            ["titel", "datum"],
        ),
    },
    "termin_loeschen": {
        "description": "Löscht einen Termin über seine Nummer.",
        "input_schema": _schema({"nummer": {"type": "integer"}}, ["nummer"]),
    },
    "termine_anzeigen": {
        "description": "Zeigt die Termine von heute bis in die angegebene Anzahl Tage.",
        "input_schema": _schema({"tage": {"type": "integer", "description": "Standard 7"}}, []),
    },
    "budget_setzen": {
        "description": "Legt das Monatsbudget in Euro fest.",
        "input_schema": _schema({"betrag": {"type": "number"}}, ["betrag"]),
    },
    "ausgabe_eintragen": {
        "description": "Trägt eine Ausgabe von heute in Euro ein.",
        "input_schema": _schema(
            {"betrag": {"type": "number"}, "kategorie": _TEXT, "notiz": _TEXT},
            ["betrag", "kategorie"],
        ),
    },
    "budget_stand": {
        "description": "Zeigt, wie viel diesen Monat ausgegeben wurde und was vom Budget übrig ist.",
        "input_schema": _schema({}, []),
    },
    "aufgabe_hinzufuegen": {
        "description": "Legt eine Haushaltsaufgabe an, optional wiederkehrend alle X Tage.",
        "input_schema": _schema(
            {"titel": _TEXT, "alle_x_tage": {"type": "integer", "description": "0 = einmalig"}},
            ["titel"],
        ),
    },
    "aufgabe_erledigt": {
        "description": "Markiert eine Haushaltsaufgabe über ihre Nummer als erledigt.",
        "input_schema": _schema({"nummer": {"type": "integer"}}, ["nummer"]),
    },
    "aufgaben_anzeigen": {
        "description": "Zeigt Haushaltsaufgaben (standardmäßig nur die fälligen).",
        "input_schema": _schema({"nur_faellige": {"type": "boolean"}}, []),
    },
    "todos_hinzufuegen": {
        "description": "Merkt sich ein oder mehrere ToDos, bis sie abgehakt werden. Eine Aufzählung als einzelne Einträge übergeben.",
        "input_schema": _schema({"eintraege": {"type": "array", "items": _TEXT}}, ["eintraege"]),
    },
    "todo_erledigt": {
        "description": "Hakt ein ToDo über seine Nummer ab und entfernt es von der Liste.",
        "input_schema": _schema({"nummer": {"type": "integer"}}, ["nummer"]),
    },
    "todos_anzeigen": {
        "description": "Zeigt alle offenen ToDos mit Nummer.",
        "input_schema": _schema({}, []),
    },
    "tagesziele_setzen": {
        "description": "Speichert bis zu drei wichtigste Ziele für heute (Top 3 des Tages).",
        "input_schema": _schema({"ziele": {"type": "array", "items": _TEXT, "maxItems": 3}}, ["ziele"]),
    },
    "tagesbriefing": {
        "description": "Erstellt das Tagesbriefing: heutige Termine, Einkaufsliste, Budgetstand, fällige Aufgaben, offene ToDos, Top 3.",
        "input_schema": _schema({}, []),
    },
}


def werkzeug_definitionen(namen: list[str]) -> list[dict[str, Any]]:
    """Baut die Werkzeug-Liste im Format der Claude-API."""
    return [{"name": n, **WERKZEUG_BESCHREIBUNGEN[n]} for n in namen]
