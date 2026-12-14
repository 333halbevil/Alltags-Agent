"""Tests für die Werkzeuge. Sie brauchen keinen API-Schlüssel und kein Internet."""

from datetime import date
from types import SimpleNamespace

import pytest

from alltags_agent import __main__ as programm
from alltags_agent.agenten import AGENTEN
from alltags_agent.chat import Gespraech, KeinSchluessel, neuer_client
from alltags_agent.speicher import Speicher
from alltags_agent.werkzeuge import WERKZEUG_BESCHREIBUNGEN, Werkzeuge, werkzeug_definitionen

HEUTE = date(2026, 12, 14)


@pytest.fixture
def wz(tmp_path):
    return Werkzeuge(Speicher(tmp_path), heute=lambda: HEUTE)


def test_einkaufsliste(wz, tmp_path):
    assert "leer" in wz.einkaufsliste_anzeigen()
    wz.einkauf_hinzufuegen("Milch", "2 Liter")
    wz.einkauf_hinzufuegen("Brot")
    assert "schon" in wz.einkauf_hinzufuegen("milch")
    liste = wz.einkaufsliste_anzeigen()
    assert "Milch (2 Liter)" in liste and "Brot" in liste
    wz.einkauf_abhaken("Milch")
    assert "Milch" not in wz.einkaufsliste_anzeigen()
    # Daten bleiben nach einem Neustart erhalten
    neu = Werkzeuge(Speicher(tmp_path), heute=lambda: HEUTE)
    assert "Brot" in neu.einkaufsliste_anzeigen()


def test_abhaken_unbekannt_gibt_fehler(wz):
    text, fehler = wz.ausfuehren("einkauf_abhaken", {"artikel": "Käse"})
    assert fehler and "nicht" in text


def test_termine(wz):
    wz.termin_hinzufuegen("Zahnarzt", "2026-12-15", "09:30")
    wz.termin_hinzufuegen("Urlaub", "2027-02-01")
    wz.termin_hinzufuegen("Vergangen", "01.12.2026")
    text = wz.termine_anzeigen(7)
    assert "Zahnarzt" in text and "09:30" in text
    assert "Urlaub" not in text and "Vergangen" not in text
    wz.termin_loeschen(1)
    assert "Zahnarzt" not in wz.termine_anzeigen(7)
    _, fehler = wz.ausfuehren("termin_hinzufuegen", {"titel": "X", "datum": "morgen"})
    assert fehler


def test_budget(wz):
    assert "kein Monatsbudget" in wz.budget_stand()
    wz.budget_setzen(500)
    wz.ausgabe_eintragen(42.5, "Lebensmittel")
    wz.ausgabe_eintragen(10, "Freizeit", "Kino")
    stand = wz.budget_stand()
    assert "52,50 €" in stand and "447,50 €" in stand
    wz.ausgabe_eintragen(1000, "Technik")
    assert "überschritten" in wz.budget_stand()
    _, fehler = wz.ausfuehren("ausgabe_eintragen", {"betrag": -1, "kategorie": "x"})
    assert fehler


def test_haushalt_wiederkehrend(wz):
    wz.aufgabe_hinzufuegen("Blumen gießen", 3)
    wz.aufgabe_hinzufuegen("Keller aufräumen")
    assert "Blumen gießen" in wz.aufgaben_anzeigen()
    antwort = wz.aufgabe_erledigt(1)
    assert "17.12.2026" in antwort
    assert "Blumen" not in wz.aufgaben_anzeigen(nur_faellige=True)
    assert "Blumen" in wz.aufgaben_anzeigen(nur_faellige=False)
    wz.aufgabe_erledigt(2)
    assert "Keller" not in wz.aufgaben_anzeigen(nur_faellige=False)


def test_tagesbriefing(wz):
    wz.termin_hinzufuegen("Team-Meeting", "2026-12-14", "10:00")
    wz.einkauf_hinzufuegen("Kaffee")
    wz.budget_setzen(300)
    wz.aufgabe_hinzufuegen("Müll rausbringen", 7)
    assert "noch nicht festgelegt" in wz.tagesbriefing()
    wz.tagesziele_setzen(["Steuer", "Sport", "Mama anrufen", "zu viel"])
    briefing = wz.tagesbriefing()
    for teil in ["14.12.2026", "Team-Meeting", "Kaffee", "300,00 €", "Müll", "3. Mama anrufen"]:
        assert teil in briefing
    assert "zu viel" not in briefing


def test_merker_todos(wz, tmp_path):
    assert "Keine offenen ToDos" in wz.todos_anzeigen()
    antwort = wz.todos_hinzufuegen(["Steuererklärung", "Reifen wechseln", " ", "steuererklärung"])
    assert "Nr. 1: Steuererklärung" in antwort and "schon auf der Liste" in antwort
    # ToDos bleiben, auch über Tage und Neustarts hinweg
    spaeter = Werkzeuge(Speicher(tmp_path), heute=lambda: date(2026, 12, 20))
    liste = spaeter.todos_anzeigen()
    assert "Offene ToDos (2)" in liste and "seit 6 Tagen" in liste
    assert "Noch offen: 1" in spaeter.todo_erledigt(1)
    assert "Steuererklärung" not in spaeter.todos_anzeigen()
    _, fehler = spaeter.ausfuehren("todo_erledigt", {"nummer": 99})
    assert fehler
    assert "Reifen wechseln" in spaeter.tagesbriefing()


def test_kaputte_datei_wird_gesichert(tmp_path):
    (tmp_path / "daten.json").write_text("{kaputt", encoding="utf-8")
    wz = Werkzeuge(Speicher(tmp_path))
    assert "leer" in wz.einkaufsliste_anzeigen()
    assert (tmp_path / "daten.kaputt.json").exists()


def test_alle_agenten_haben_gueltige_werkzeuge(wz):
    assert set(AGENTEN) == {"butler", "kueche", "termine", "budget", "haushalt", "merker"}
    for agent in AGENTEN.values():
        for definition in werkzeug_definitionen(agent.werkzeuge):
            assert definition["name"] in WERKZEUG_BESCHREIBUNGEN
            assert hasattr(wz, definition["name"])
    assert "tagesbriefing" in AGENTEN["butler"].werkzeuge


def test_fehlender_schluessel(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(KeinSchluessel) as info:
        neuer_client()
    assert "ANTHROPIC_API_KEY" in str(info.value)


def test_programm_ohne_schluessel(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("ALLTAGS_DATEN", str(tmp_path))
    eingaben = iter(["/briefing", "Hallo", "/agent kueche", "/ende"])
    monkeypatch.setattr("builtins.input", lambda _: next(eingaben))
    assert programm.main([]) == 0
    ausgabe = capsys.readouterr().out
    assert "Es fehlt der API-Schlüssel" in ausgabe
    assert "Tagesbriefing" in ausgabe
    assert "Jetzt spricht Küche" in ausgabe


class FalscherClient:
    """Spielt Claude nach: erst ein Werkzeugaufruf, dann eine Textantwort."""

    def __init__(self):
        self.aufrufe = []
        antworten = [
            SimpleNamespace(
                stop_reason="tool_use",
                content=[
                    SimpleNamespace(
                        type="tool_use", id="t1", name="einkauf_hinzufuegen", input={"artikel": "Eier"}
                    )
                ],
            ),
            SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="Erledigt!")]),
        ]
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self._antworten = iter(antworten)

    def _create(self, **kwargs):
        self.aufrufe.append(kwargs)
        return next(self._antworten)


def test_gespraech_fuehrt_werkzeuge_aus(wz):
    client = FalscherClient()
    gespraech = Gespraech(AGENTEN["kueche"], wz, client)
    assert gespraech.senden("Setz Eier auf die Liste") == "Erledigt!"
    assert "Eier" in wz.einkaufsliste_anzeigen()
    zweiter = gespraech.nachrichten[2]["content"][0]
    assert zweiter["type"] == "tool_result" and not zweiter["is_error"]
    assert client.aufrufe[0]["model"] == "claude-opus-5-5"
