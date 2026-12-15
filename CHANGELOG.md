# Änderungen

Neueste zuerst. Die installierte Version steht im Frontmatter von `skill/abstimmung/SKILL.md` unter `metadata.version`.

## 1.5.1 – 15.12.2026

- README: neue Abschnitte „Wann sich die Abstimmung lohnt“ (viele offene Fragen, zusammen mit einem Interview-Skill wie grill-me, Feedback in einem Schritt) und „Was sie nicht ist“.
- README: Beispiel-Regel für die Regeldatei des Agenten, falls er die Abstimmung nicht von selbst nutzt.
- Anleitung für den Agenten: Fragen sammeln statt einzeln nachfragen, mit einem Interview-Skill als Oberfläche arbeiten, Folgefragen als nächste Runde.

## 1.5.0 – 15.12.2026

Erste öffentliche Version.

- Abstimmungsseite für Fragerunden mit mehr als vier Fragen: eine Karte je Frage, Empfehlung zuerst, eigene Antwort und Notiz je Frage.
- Grafik-Bausteine (Ablauf, Balken, Zeitleiste, Drahtgitter, Tabelle) und Medien (Video, Ton, Bild) direkt in der Fragenkarte.
- Jede Eingabe wird sofort im Browser und als Datei gesichert, mit Vorgängerstand. Sichern und Laden als Datei.
- Knopf „Kopieren“ legt die Antworten jederzeit als Text in die Zwischenablage, für jeden Chat und jeden Agenten.
- Seite öffnet im eingebauten Browser der Desktop-App, sonst im Standard-Browser.
- Läuft mit Claude Code, Codex und Antigravity. Dazu gehört `scripts/wait.py`: Agenten, die nach dem Absenden nicht automatisch geweckt werden, starten `vote.py` mit `--log` und warten damit in kurzen Abschnitten auf die Antworten. Ein abgestürzter Lauf oder ein Speicherfehler wird dabei erkannt statt endlos abgewartet.
- Der lokale Server nimmt nur Anfragen seiner eigenen Seite an. Andere Webseiten im selben Browser können keine Antworten einschleusen und keinen Entwurf lesen.
