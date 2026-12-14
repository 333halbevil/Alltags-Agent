# Alltags-Agent

Sechs kleine Helfer für deinen Alltag, die im Terminal laufen. Du schreibst ganz normal mit ihnen, und sie führen echte Listen für dich: Einkauf, Termine, Budget, Haushalt und ToDos. Die Listen werden auf deinem eigenen Rechner gespeichert. Für das Gespräch nutzen die Agenten Claude von Anthropic.

| Agent | Wofür |
|---|---|
| **butler** (Standard) | Dein Allrounder. Sag „Guten Morgen“ und du bekommst dein Tagesbriefing: heutige Termine, Einkaufsliste, Budgetstand, fällige Haushaltsaufgaben, offene ToDos und deine Top 3 des Tages. |
| **kueche** | Einkaufsliste, Kochideen, fehlende Zutaten direkt auf die Liste. |
| **termine** | Termine eintragen, anzeigen, löschen. Versteht auch „nächsten Dienstag“. |
| **budget** | Monatsbudget festlegen, Ausgaben eintragen, sehen was übrig ist. |
| **haushalt** | Einmalige und wiederkehrende Aufgaben, z. B. „Blumen gießen alle 3 Tage“. |
| **merker** | Merkt sich alle deine ToDos, bis du sie abgehakt hast. Du kannst ihm auch eine ganze Liste auf einmal schicken. |

Alle Agenten teilen sich dieselben Listen. Was du dem Küchen-Agenten sagst, sieht also auch der Butler.

---

## Schritt-für-Schritt-Anleitung

Du brauchst dafür keine Programmierkenntnisse. Plane etwa 15 Minuten ein.

### Schritt 1: Python installieren

Python ist die Programmiersprache, in der die Agenten geschrieben sind.

- **Windows:** Öffne <https://www.python.org/downloads/> und lade die neueste Version herunter. Setze beim Installieren unbedingt den Haken bei **„Add python.exe to PATH“**.
- **Mac:** Öffne <https://www.python.org/downloads/> und installiere die neueste Version.

Prüfen, ob es geklappt hat: Öffne ein Terminal (Windows: Startmenü → „Eingabeaufforderung“ oder „Terminal“; Mac: Programme → Dienstprogramme → „Terminal“) und tippe:

```
python --version
```

Auf dem Mac heißt der Befehl oft `python3` statt `python`. Es sollte etwas wie `Python 3.12.1` erscheinen (mindestens 3.10). Wenn du auf dem Mac `python3` brauchst, nimm in allen folgenden Schritten ebenfalls `python3`.

### Schritt 2: Die Agenten herunterladen

1. Öffne die Seite dieses Repositorys auf GitHub.
2. Klicke auf den grünen Knopf **„Code“** und dann auf **„Download ZIP“**.
3. Entpacke die ZIP-Datei, z. B. in deinen Ordner „Dokumente“. Es entsteht ein Ordner namens `alltags-agent-main`.

### Schritt 3: Im Terminal in den Ordner wechseln

Tippe `cd ` (mit Leerzeichen dahinter) ins Terminal, ziehe dann den Ordner `alltags-agent-main` mit der Maus ins Terminal-Fenster und drücke Enter.

### Schritt 4: Das Zusatzpaket installieren

```
python -m pip install -r requirements.txt
```

Das lädt die offizielle Verbindung zu Claude herunter. Das musst du nur einmal machen.

### Schritt 5: Einen API-Schlüssel besorgen

Damit die Agenten mit Claude sprechen können, brauchst du einen persönlichen Schlüssel.

1. Gehe zu <https://platform.claude.com> und melde dich an (oder lege ein Konto an).
2. Hinterlege unter **„Billing“** ein Guthaben. Die Nutzung kostet pro Gespräch nur wenige Cent.
3. Klicke auf **„API Keys“** → **„Create Key“** und kopiere den Schlüssel. Er beginnt mit `sk-ant-`.

**Wichtig:** Behandle den Schlüssel wie ein Passwort. Gib ihn niemandem und stelle ihn nirgends online.

### Schritt 6: Den Schlüssel bekannt machen

- **Windows** (einmalig, gilt dauerhaft):
  ```
  setx ANTHROPIC_API_KEY "sk-ant-dein-schluessel"
  ```
  Schließe danach das Terminal und öffne ein neues (und wechsle wieder wie in Schritt 3 in den Ordner).
- **Mac** (gilt nur für dieses Terminal-Fenster):
  ```
  export ANTHROPIC_API_KEY="sk-ant-dein-schluessel"
  ```
  Damit es dauerhaft gilt, kannst du dieselbe Zeile ans Ende der Datei `~/.zshrc` schreiben.

### Schritt 7: Starten

```
python -m alltags_agent
```

Das startet den Butler. Einen anderen Agenten startest du so:

```
python -m alltags_agent kueche
```

Schreib einfach los, zum Beispiel:

- „Guten Morgen“
- „Setz Milch, Eier und Brot auf die Einkaufsliste“
- „Ich habe am Freitag um 15 Uhr einen Zahnarzttermin“
- „Mein Monatsbudget sind 600 Euro. Ich habe heute 23,80 für Lebensmittel ausgegeben“
- „Erinnere mich, alle 7 Tage den Müll rauszubringen“

Mit dem Merker (`python -m alltags_agent merker`) kannst du einfach eine Liste einfügen:

```
Merk dir:
- Steuererklärung abgeben
- Reifen wechseln lassen
- Geburtstagsgeschenk für Anna
```

Er gibt jedem ToDo eine Nummer. Wenn etwas erledigt ist, schreib z. B. „Reifen sind erledigt“ oder „Nr. 2 ist erledigt“.

---

## Befehle

Diese Befehle funktionieren auch **ohne** API-Schlüssel:

| Befehl | Was passiert |
|---|---|
| `/agenten` | zeigt alle Agenten |
| `/agent kueche` | wechselt zum Küchen-Agenten (oder `butler`, `termine`, `budget`, `haushalt`, `merker`) |
| `/briefing` | zeigt sofort das Tagesbriefing |
| `/listen` | zeigt alle Listen auf einmal |
| `/todos` | zeigt deine offenen ToDos |
| `/hilfe` | zeigt die Hilfe |
| `/ende` | beendet das Programm |

## Wo sind meine Daten?

Alle Listen liegen in einer einzigen Datei auf deinem Rechner:

- **Windows:** `C:\Users\DEIN-NAME\.alltags-agent\daten.json`
- **Mac:** `/Users/DEIN-NAME/.alltags-agent/daten.json`

Der Ordner beginnt mit einem Punkt und ist deshalb manchmal versteckt. Wenn du die Datei sicherst, sicherst du alle deine Listen. Willst du einen anderen Ordner, setze die Variable `ALLTAGS_DATEN` auf diesen Ordner (genauso wie den Schlüssel in Schritt 6).

Hinweis: Was du im Chat schreibst, wird zur Beantwortung an Claude geschickt. Die Listen selbst werden nur dann übertragen, wenn ein Agent sie für eine Antwort nachschlägt.

## Wenn etwas nicht klappt

| Meldung | Lösung |
|---|---|
| „Es fehlt der API-Schlüssel für Claude.“ | Schritt 6 wiederholen. Unter Windows danach ein **neues** Terminal öffnen. |
| „Der API-Schlüssel wurde nicht akzeptiert.“ | Schlüssel neu kopieren, auf Tippfehler und Anführungszeichen achten. |
| „Keine Verbindung zu Claude.“ | Internetverbindung prüfen. |
| `python` wird nicht gefunden | Mac: `python3` verwenden. Windows: Python neu installieren und den PATH-Haken setzen. |
| `No module named anthropic` | Schritt 4 wiederholen. |

## Einstellungen für Fortgeschrittene

| Variable | Standard | Bedeutung |
|---|---|---|
| `ALLTAGS_MODELL` | `claude-opus-5-5` | Welches Claude-Modell benutzt wird. |
| `ALLTAGS_AUFWAND` | `medium` | Wie gründlich Claude nachdenkt: `low` (schneller, günstiger), `medium`, `high`. |
| `ALLTAGS_DATEN` | `~/.alltags-agent` | Ordner für die Daten. |

Lehnt Claude eine Anfrage einmal aus Sicherheitsgründen ab, springt automatisch ein Ersatzmodell ein („server-side fallback“).

## Für Entwickler

```
python -m pip install -e ".[test]"
python -m pytest
```

Die Tests prüfen alle Werkzeuge und brauchen weder Internet noch API-Schlüssel.

Aufbau:

- `alltags_agent/speicher.py`: liest und schreibt die JSON-Datei
- `alltags_agent/werkzeuge.py`: die Werkzeuge (Einkauf, Termine, Budget, Haushalt, ToDos, Tagesbriefing)
- `alltags_agent/agenten.py`: die sechs Agenten und welche Werkzeuge sie dürfen
- `alltags_agent/chat.py`: das Gespräch mit Claude über die Messages-API mit Werkzeugen
- `alltags_agent/__main__.py`: das Terminal-Programm
