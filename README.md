# Abstimmung

Ein Skill für KI-Agenten, der viele Fragen auf einmal stellt, und zwar auf einer Seite im Browser statt im Chat. Statt dich zehnmal einzeln zu fragen, sammelt der Agent seine offenen Fragen und legt sie dir gemeinsam vor. Du nimmst dir einmal Zeit, klickst deine Antworten an, drückst „Absenden“, und der Agent arbeitet weiter, ohne dass du etwas kopieren musst.

Läuft mit Claude Code, OpenAI Codex, Google Antigravity und anderen Agenten, die Skills im `SKILL.md`-Format lesen.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="bilder/abstimmung-dunkel.png">
  <img alt="Abstimmungsseite mit Seitenleiste, einer Frage mit angekreuzten Antworten und den Knöpfen Kopieren, Sichern, Laden und Absenden" src="bilder/abstimmung-hell.png">
</picture>

**Version 1.5.1**, Änderungen im [CHANGELOG](CHANGELOG.md)

## Wann sich die Abstimmung lohnt

Die Abstimmung ist nur eine Oberfläche: Sie zeigt Fragen und sammelt Antworten. Was gefragt wird, entscheidet der Agent oder ein anderer Skill. Sie lohnt sich immer dann, wenn sich Fragen anstauen:

- **Viele offene Punkte auf einmal.** Du merkst, dass im Chat immer mehr Rückfragen im Raum stehen und du nicht alles nebenbei beantworten willst. Dann soll der Agent die Fragen sammeln und eine Abstimmung machen. Du siehst alles im Zusammenhang und antwortest in einem Rutsch, wenn du Zeit dafür hast.
- **Zusammen mit einem Interview-Skill.** Skills wie [grill-me](https://github.com/mattpocock/skills/tree/main/skills/productivity/grill-me) nehmen einen Plan auseinander, bis jede Entscheidung geklärt ist. Normalerweise fragen sie im Chat, eine Frage nach der anderen. Mit der Abstimmung bekommst du die offenen Entscheidungen gebündelt auf eine Seite. Fragen, die erst aus deinen Antworten entstehen, kommen in die nächste Runde.
- **Feedback in einem Schritt.** Zu jeder Frage gibt es ein Feld für eine eigene Antwort und eine Notiz, am Ende einen Kommentar für den Agenten. So gibst du einmal ausführlich Rückmeldung, statt sie auf viele kleine Nachrichten zu verteilen.
- **Fragen, die Hintergrund brauchen.** Wenn eine Entscheidung erst mit einer Erklärung, einer Tabelle, einem Schaubild oder einem Clip gut zu treffen ist.

**So stößt du sie an:** „Sammle deine offenen Fragen und mach eine Abstimmung.“ Oder direkt mit `/abstimmung <Thema>` in Claude Code bzw. `$abstimmung` in Codex. Bei vielen Fragen greift der Agent auch von selbst dazu.

**Falls der Agent nicht von selbst darauf kommt:** Probier es zuerst ohne Änderung, meist reicht die Beschreibung des Skills. Stellt dein Agent trotzdem immer wieder viele Fragen einzeln im Chat, schreib ihm eine Regel in seine Regeldatei (Claude Code: `CLAUDE.md`, Codex: `AGENTS.md`, bei anderen Agenten die entsprechende Datei), zum Beispiel:

```text
Wenn mehr als 4 Fragen an mich offen sind oder ich sage, dass ich nicht alles im Chat beantworten will: Fragen sammeln und mit dem Skill abstimmung als Abstimmungsseite stellen.
```

## Was sie nicht ist

- **Keine Umfrage für mehrere Personen.** Die Seite läuft nur auf deinem Rechner, für dich und deinen Agenten. Niemand sonst erreicht sie.
- **Kein Formular-Baukasten.** Sie ist nicht für Kundinnen, Kunden oder eine Webseite gedacht und lebt nur so lange wie eine Fragerunde.
- **Kein Ersatz für kurze Rückfragen.** Bis 4 einfache Fragen bleibt der Agent beim normalen Fragen-Tool im Chat, wenn er eins hat.
- **Kein Kommentarwerkzeug für Dokumente.** Für Anmerkungen an Texten, Folien oder Entwürfen gibt es eigene Werkzeuge.
- **Sie entscheidet nichts.** Die Empfehlung kommt vom Agenten, die Entscheidung triffst du.

## So funktioniert es

1. **Der Agent schreibt die Fragen** in eine kleine JSON-Datei, mit Empfehlung, Erklärung je Option und bei Bedarf einer Grafik.
2. **Ein Skript zeigt sie als Seite**, am liebsten im eingebauten Browser deiner App, sonst im Standard-Browser.
3. **Du antwortest und sendest ab.** Der Agent bekommt die Antworten als Text und JSON und macht weiter.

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
