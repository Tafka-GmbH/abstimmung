# Abstimmung

Ein Skill für KI-Agenten, der viele Fragen auf einmal stellt, und zwar auf einer Seite im Browser statt im Chat. Du klickst deine Antworten an, drückst „Absenden“, und der Agent arbeitet weiter, ohne dass du etwas kopieren musst.

Läuft mit Claude Code, OpenAI Codex, Google Antigravity und anderen Agenten, die Skills im `SKILL.md`-Format lesen.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="bilder/abstimmung-dunkel.png">
  <img alt="Abstimmungsseite mit Seitenleiste, einer Frage mit angekreuzten Antworten und den Knöpfen Kopieren, Sichern, Laden und Absenden" src="bilder/abstimmung-hell.png">
</picture>

**Version 1.5.0**, Änderungen im [CHANGELOG](CHANGELOG.md)

## So funktioniert es

1. **Der Agent schreibt die Fragen** in eine kleine JSON-Datei, mit Empfehlung, Erklärung je Option und bei Bedarf einer Grafik.
2. **Ein Skript zeigt sie als Seite**, am liebsten im eingebauten Browser deiner App, sonst im Standard-Browser.
3. **Du antwortest und sendest ab.** Der Agent bekommt die Antworten als Text und JSON und macht weiter.

Bis 4 Fragen nimmt der Agent weiter sein normales Fragen-Tool, wenn er eins hat. Die Seite ist für alles darüber und für Fragen, die viel Hintergrund brauchen.

## Installation

Einmal herunterladen:

```bash
git clone https://github.com/Tafka-GmbH/abstimmung.git ~/Code/abstimmung
```

Dann in den Skill-Ordner deines Agenten verlinken:

| Agent | Befehl |
|---|---|
| Claude Code | `mkdir -p ~/.claude/skills && ln -s ~/Code/abstimmung/skill/abstimmung ~/.claude/skills/abstimmung` |
| Codex, Antigravity und andere | `mkdir -p ~/.agents/skills && ln -s ~/Code/abstimmung/skill/abstimmung ~/.agents/skills/abstimmung` |

Danach den Agenten neu starten. Für ein einzelnes Projekt gehen auch die Ordner `.claude/skills/` (Claude Code) bzw. `.agents/skills/` (andere) im Projekt.

**Update:** `git -C ~/Code/abstimmung pull`. Durch den Link wirkt es sofort.

## Hinweise je Agent

| Agent | Was du wissen musst |
|---|---|
| Claude Code | Läuft ohne Einstellungen. Der Agent wird nach dem Absenden automatisch geweckt. |
| Codex | Die Sandbox sperrt den lokalen Server. In `~/.codex/config.toml` unter `[sandbox_workspace_write]` die Zeile `network_access = true` setzen, oder den Befehl freigeben, wenn Codex fragt. Aufrufen mit `$abstimmung` oder „mach eine Abstimmung“. |
| Antigravity | Läuft auch mit eingeschalteter Sandbox. Sperrt sie den Server doch einmal, den Befehl beim Nachfragen erlauben. |

Agenten ohne automatisches Wecken warten mit `scripts/wait.py` in kurzen Abschnitten auf die Antworten. Klappt gar nichts davon, legt der Knopf „Kopieren“ die Antworten als Text in die Zwischenablage, zum Einfügen in jeden Chat.

## Was die Seite kann

- Eine Karte je Frage. Die Empfehlung steht zuerst und ist markiert, dazu ein Feld für eine eigene Antwort und eine Notiz.
- Clips, Hörproben und Fotos direkt in der Fragenkarte, ohne zweites Tab.
- Grafiken je Frage oder Option: Tabellen, Abläufe, Zeitleisten, Drahtgitter. Jede wird vorher auf Lesbarkeit geprüft.
- Seitenleiste zum Springen, auf dem Handy als Leiste oben.
- Hell, Dunkel oder wie das System.
- Jede Eingabe wird sofort gesichert, im Browser und als Datei. Dazu „Sichern“ und „Laden“ als Datei und „Kopieren“ als Text.

## Voraussetzungen

- **Python 3.7 oder neuer**, nur die Standardbibliothek. Unter Windows heißt der Befehl oft `python` oder `py`.
- **Optional Node mit Playwright und Chromium** für die Grafik-Prüfung. Ohne Playwright zeigt der Skill keine Grafiken, alles andere geht.

Die Anleitung für den Agenten steht in [`skill/abstimmung/SKILL.md`](skill/abstimmung/SKILL.md).

## Lizenz

MIT, siehe [LICENSE](LICENSE). Ein Projekt der Tafka GmbH.
