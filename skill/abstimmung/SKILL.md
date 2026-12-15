---
name: abstimmung
description: Stellt der nutzenden Person mehrere Fragen auf einer kurzen Abstimmungsseite im Browser statt im Chat. Sie klickt die Antworten an, drückt „Absenden“, und der Agent arbeitet ohne Kopieren direkt weiter. Nutze den Skill, wenn mehr als 4 Fragen anstehen, sich Rückfragen im Gespräch anstauen, ein Interview mehrere Entscheidungen auf einmal klären soll oder die Fragen so viel Kontext brauchen, dass das Fragen-Tool zu eng wird. Bis 4 Fragen gilt weiter das Fragen-Tool der Umgebung, falls es eins gibt. Auch bei „mach eine Abstimmung“, „Abstimmungsseite“, „frag mich das als Seite“. Nicht für Feedback auf Dokumente oder Decks und nicht für Umfragen unter mehreren Personen.
metadata:
  version: "1.5.1"
  repository: https://github.com/Tafka-GmbH/abstimmung
  requires: Python 3.7+, nur Standardbibliothek
---

# Abstimmung

Eine feste Seite und ein festes Skript. Die Seite wird **nie neu gebaut**. Du schreibst nur eine Fragen-Datei und startest das Skript.

## Wann

| Lage | Werkzeug |
|---|---|
| 1 bis 4 Fragen, wenig Kontext | Fragen-Tool der Umgebung (Claude Code: `AskUserQuestion`, Codex im Plan-Modus: `request_user_input`) |
| mehr als 4 Fragen, oder viel Hintergrund nötig | dieser Skill |
| Umgebung ohne Fragen-Tool | dieser Skill ab 2 Fragen; eine einzelne kurze Frage darf dort als Text im Chat stehen |
| Feedback auf Dokument, Deck, Entwurf | nicht dieser Skill, sondern ein Werkzeug zum Kommentieren |

Sonst stellst du Fragen nie als Text im Chat.

**Fragen sammeln, nicht tröpfeln.** Die Seite ist nur die Oberfläche, die Fragen kommen von dir oder einem anderen Skill. Merkst du, dass mehrere Rückfragen anstehen, stell sie nicht nacheinander einzeln. Kläre zuerst alles, was du selbst nachsehen kannst, sammle dann alle offenen Entscheidungen und lege sie als eine Runde vor. Die nutzende Person nimmt sich einmal Zeit, sieht den Zusammenhang und gibt in einem Schritt Rückmeldung.
- **Mit einem Interview-Skill** (einem, der einen Plan Frage für Frage durchgeht): Der Interview-Skill bestimmt, was gefragt wird, diese Seite ersetzt nur das Fragen im Chat. Stell alle Entscheidungen, die gerade offen sind und nicht voneinander abhängen, in eine Runde.
- **Folgefragen:** Was erst durch die Antworten entsteht, sammelst du wieder und stellst es als nächste Runde (`_fragen_v2.json`). Bei weniger als 5 Folgefragen gilt wieder die Tabelle oben.
- **Auf Zuruf:** „Sammle deine Fragen“, „mach eine Abstimmung“, „ich will das nicht alles im Chat beantworten“ heißt: offene Fragen bündeln und diesen Skill starten, auch bei weniger als 5 Fragen.

**Pfade:** `<skill-ordner>` ist der Ordner, in dem diese Anleitung liegt, z. B. `~/.claude/skills/abstimmung` (Claude Code) oder `~/.agents/skills/abstimmung` (Codex, Antigravity). Setze ihn in den Befehlen unten als vollen Pfad ein. Unter Windows heißt der Befehl oft `python` oder `py` statt `python3`.

**Ziel ist genau eine Seite.** Alles, was die nutzende Person zum Antworten braucht (Clips, Hörproben, Bilder, Tabellen), steht auf der Abstimmungsseite. Nie eine zweite Seite, ein zweites Tab oder Fenster daneben: Wer zwischen zwei Tabs hin und her springen muss, um Material und Antworten zusammenzubringen, verliert den Faden. Clips, Ton und Bilder kommen über das Feld `media` (siehe „Medien“), Tabellen und Schaubilder über `visual`.

## Ablauf

1. **Fragen-Datei schreiben** (JSON, im Arbeitsordner, Name nach Schema `YYMMDD_<thema>_fragen_vN.json`):

   ```json
   {
     "topic": "claude-md-open",
     "context": "Worum es geht: zwei, drei Sätze in Alltagssprache, was entschieden wird und warum jetzt.",
     "questions": [
       {
         "id": "code-language",
         "header": "Code-Sprache",
         "question": "In welcher Sprache sollen Code und Kommentare stehen?",
         "multi": false,
         "options": [
           {"label": "Englisch (Empfohlen)", "detail": "Konkret: was die nutzende Person bei dieser Wahl merkt, was sie kostet."},
           {"label": "Deutsch", "detail": "Konkret: …"}
         ]
       }
     ]
   }
   ```

   - `topic`: Kurzname, nur a-z, 0-9 und Bindestrich. Daraus entsteht der Name der Antwort-Datei.
   - `context` ist das „Worum es geht“, `detail` das „Konkret“ je Option: in Alltagssprache, was man bei dieser Wahl merkt und was sie kostet.
   - Die Empfehlung steht als erste Option und trägt „(Empfohlen)“ im Label. Die Seite zeigt das als Marke.
   - Mindestens 2 Optionen je Frage. Ein Feld „Andere“ und eine Notiz gibt es automatisch.
   - Nur echte Entscheidungen fragen. Fakten findest du selbst heraus.
   - Mehrere Optionen im Fragetext nummerieren, jede in eigener Zeile (`"…?\n1. Erste\n2. Zweite"`). Die Seite zeigt die Zeilenumbrüche.
   - Keine Mittelpunkte „ · “ als Trenner in Texten der Seite (Kopf, Frage, Optionen). Sie wirken unruhig. Stattdessen Komma, Gedankenstrich oder eigene Zeile.
   - `header` ist ein kurzes Stichwort ohne Nummer, die Seite nummeriert selbst.
   - „mehrere möglich“ nicht in die Frage schreiben. `"multi": true` reicht: Die Seite zeigt eckige Kästchen statt runder Punkte und einmal die Marke „Mehrere möglich“.
   - Wo der Fragetyp es verlangt, gehört eine Grafik dazu (Feld `visual`, siehe unten).
   - Geht es um echtes Material (Clip, Hörprobe, Foto), kommt es mit `media` auf die Seite (siehe „Medien“).

2. **Skript im Hintergrund starten**, die Ausgabe in eine Datei:

   - **Claude Code:** Bash mit `run_in_background: true`. Du wirst geweckt, sobald das Skript endet.

     ```bash
     python3 <skill-ordner>/scripts/vote.py <fragen-datei>.json
     ```

   - **Andere Agenten (Codex, Antigravity u. a.):** mit `--log` starten. Das Skript löst sich dann selbst ab, läuft im Hintergrund weiter und kehrt sofort zurück. Kein `nohup`, kein `&`, derselbe Befehl in jeder Shell und unter Windows.

     ```bash
     python3 <skill-ordner>/scripts/vote.py <fragen-datei>.json --log <topic>.log
     ```

     Dann auf die Adresse warten, sie steht nicht sofort in der Datei:

     ```bash
     python3 <skill-ordner>/scripts/wait.py <topic>.log --url --max 20
     ```

   Claude Code liest die Zeile `URL: http://127.0.0.1:<port>/` aus der Ausgabedatei des Hintergrundlaufs, andere Agenten bekommen sie von `wait.py --url`. Steht stattdessen `FEHLER` mit „Operation not permitted“ oder „Permission denied“, blockiert eine Sandbox den lokalen Server: Bitte die Person, diesen einen Befehl außerhalb der Sandbox bzw. mit Netzzugang freizugeben (Codex: `network_access`, Antigravity: Freigaberegel für den Befehl).

3. **Seite öffnen**, in dieser Reihenfolge:
   - **Eingebauter Browser der Desktop-App**, wenn deine Umgebung einen hat. So bleibt die Seite neben dem Chat, und kein fremdes Browserprofil ist beteiligt. Claude-Desktop: `mcp__Claude_Browser__preview_start` mit `url` (oder `mcp__Claude_Browser__navigate`, wenn das Fenster schon offen ist). Codex-App: der In-App-Browser (`@Browser`). Antigravity-App: der Browser-Agent. T3 Code: das Browser-Panel.
   - **Sonst der Standard-Browser:** `python3 -m webbrowser <url>`.
   - **Geht beides nicht** (z. B. per SSH): den Link nennen, die Person öffnet ihn selbst.

   Sag der Person in einem Satz, dass die Abstimmung offen ist, und beende den Zug.

4. **Auf die Antworten warten.** Sobald die Person absendet, endet das Skript.
   - **Claude Code:** Du wirst automatisch geweckt.
   - **Andere Agenten:** in Scheiben warten, jede kürzer als das Zeitlimit deiner Shell-Befehle (Vorgabe 50 Sekunden):

     ```bash
     python3 <skill-ordner>/scripts/wait.py <topic>.log --max 50
     ```

     - Exit 0: die Antworten stehen in der Ausgabe.
     - Exit 4 (`NOCH OFFEN`): den Befehl erneut starten. Bricht dein Werkzeug den Befehl wegen Zeitlimit ab, genauso, nur mit kleinerem `--max`.
     - Exit 5 (`SPEICHERN FEHLGESCHLAGEN`): siehe „Sonderfälle“.
     - Exit 3: abgebrochen (siehe „Sonderfälle“).
     - Exit 2: `vote.py` läuft nicht mehr oder hatte einen `FEHLER`. Ausgabe lesen, nicht weiter warten.
   - **Klappt beides nicht**, kann die Person mit „Kopieren“ die Antworten als Text in den Chat einfügen.

In der Ausgabe stehen die Antworten als Text und als JSON. Gespeichert sind sie neben der Fragen-Datei als `YYMMDD_<topic>_antworten_vN.json`. Dann direkt weiterarbeiten.

## Visualisierung

**Ob eine Grafik dazugehört, entscheidet der Fragetyp, nicht dein Gefühl:**

| Fragetyp | Grafik | Form |
|---|---|---|
| Ablauf, Prozess, Datenfluss, Architektur | immer | Schaubild (Kästen und Pfeile) |
| Vergleich über 3 oder mehr Eigenschaften | immer | Tabelle |
| Zahlen, Kosten, Mengen, Zeitplan | immer | Diagramm oder Zeitleiste |
| Layout, Design, Oberfläche | immer | Drahtgitter je Option (nur Kästen und Beschriftung) |
| Ja/Nein, Name, Geschmack, reine Freigabe | nie | — |

**Nur strukturelle Formen, nie Bilder:** Tabellen, Kästen mit Pfeilen, Zeitleisten mit Achse, Balken mit Zahlen, Drahtgitter. Keine Gegenstände, Figuren, Symbole oder Illustrationen (keine Flaschen, Kartons, Menschen, Icons). Das sieht gezeichnet schlecht aus, kostet Tokens und erklärt nichts. Wenn eine Option sich nur mit einem Bild erklären ließe: keine Grafik.

**Keine Grafik ohne Prüfung.** Vor dem Öffnen jeder Seite mit `visual` läuft:

```bash
node <skill-ordner>/scripts/check_visuals.mjs <fragen-datei>.json
```

Das Skript sucht Playwright selbst. Findet es keins, gib den Ordner eines Projekts mit `node_modules/playwright` an (`--playwright <ordner>` oder Umgebungsvariable `PW_DIR`). Die Chromium-Version im Cache (`~/Library/Caches/ms-playwright`, unter Linux `~/.cache/ms-playwright`) muss zur Playwright-Version passen.

- Das Skript zeigt jede Grafik so, wie die Seite sie zeigt, breit (1280 px) und schmal (375 px), hell und dunkel. Es meldet Text, der aus der Grafik ragt, Texte, die sich überlappen, Linien oder Formen durch Text, Text über Kastenrändern und Tabellen, die zu breit sind.
- Danach **jedes Bild** aus dem genannten Ordner mit Read ansehen. Die Messung fängt nicht alles: Ergibt die Grafik Sinn, ist die Empfehlung erkennbar, passt die Beschriftung zur Form?
- Exit 1 (Befunde): Grafik korrigieren, erneut prüfen. Gelingt das nach zwei Versuchen nicht, die Grafik streichen.
- Exit 3 (kein Playwright, auch nicht mit `--playwright`) oder Exit 2: alle `visual`-Felder streichen. Lieber keine Grafik als eine ungeprüfte.
- Erst bei Exit 0 und angesehenen Bildern die Seite öffnen.

**Wohin:**
- `visual` an der **Frage**: steht unter der Frage, über den Optionen. Für Tabellen, Abläufe, Zeitleisten.
- `visual` an einer **Option**: kleines Drahtgitter in der Optionskarte. Haben Optionen Skizzen, stehen sie nebeneinander. Nur für Layout- und Oberflächen-Varianten.
- `visual` ganz oben in der Datei: Übersichtsgrafik unter „Worum es geht“, wenn mehrere Fragen zusammenhängen.

**Bausteine zuerst.** Die Seite bringt fertige HTML-Bausteine mit. Sie nutzen die volle Breite, stehen auf dem Handy untereinander und haben immer Seitenschriftgröße. Ein SVG ist ein festes Bild und schrumpft auf dem Handy, darum nur, wenn kein Baustein passt.

| Baustein | HTML | Breit | Schmal (Rahmen unter 520 px) |
|---|---|---|---|
| Ablauf (wie n8n) | `<div class="flow"><div class="node">Beleg kommt</div><div class="node hi">Prüfung</div><div class="node">Buchung</div></div>` | Knoten nebeneinander mit Pfeilen | untereinander, Pfeil nach unten |
| Ablauf-Varianten | mehrere `.flow` mit `data-label="A"`, `data-label="B"` | Zeilen A, B übereinander | je Zeile untereinander |
| Balken | `<div class="bars"><div class="bar hi" style="--v:.62"><span>Instagram</span><b>18,40 €</b></div>…</div>` | Beschriftung, Balken, Wert in einer Zeile | Beschriftung über dem Balken |
| Zeitleiste | `<div class="gantt"><div class="row" style="--s:0;--e:.4"><span>Planung</span></div>…<div class="axis"><span>Jan</span><span>Jun</span></div></div>` | Zeilen über einer Achse | Beschriftung über dem Balken |
| Drahtgitter | `<div class="wires"><div class="wire hi" data-label="A"><div class="box">Kopf</div><div class="cols"><div class="box tall">Bild</div><div class="box tall">Text</div></div></div>…</div>` | Varianten nebeneinander | untereinander |
| Tabelle | schlichtes `<table>` | volle Breite | höchstens 3 Spalten |
| Unterzeile | `<p class="cap">Quelle, Einheit</p>` | | |

- `--v` ist der Anteil am längsten Balken (0 bis 1), `--s` und `--e` Start und Ende auf der Achse (0 bis 1).
- `.hi` hebt die Empfehlung hervor (Akzentfarbe), `.dash` an `.node` zeigt einen Schritt, der optional ist oder bleibt wie bisher. An `.row` zeigt es einen Rahmen-Zeitraum, an dem sich die Optionen messen (Saison, Ferien, nötige Bauzeit).
- Abläufe immer mit `.flow`, also waagerecht von links nach rechts.
- Keine Grafik, die nur wiederholt, was in den Optionen steht, das wirkt übertrieben. Eine Grafik zeigt, was der Text nicht kann: Reihenfolge, Größenverhältnis, Zeit, Anordnung.

**Wie:**
- Der Wert ist HTML- oder SVG-Text, höchstens 200 KB. Er läuft in einem abgeschotteten Rahmen: Skripte darin werden nie ausgeführt, externe Dateien nicht geladen. Videos, Ton und Fotos gehören deshalb nie in `visual`, sondern in `media`.
- Farben nur über die Variablen der Seite, dann passt die Grafik zu Hell und Dunkel: `currentColor` bzw. `var(--ink)` für Text, `var(--muted)` für Nebensächliches, `var(--line)` für Linien und Flächen, `var(--accent)` und `var(--accent-soft)` für die Empfehlung. Keine festen Farbwerte. Die Bausteine halten das schon ein.
- Ausnahme SVG: mit `viewBox`, ohne feste Breite. Eine viewBox-Einheit ist ein Pixel: Die Grafik wird höchstens so breit gezeigt wie ihre viewBox und auf dem Handy verkleinert. Also viewBox 360 bis 420 breit und Schrift 13 bis 14. `role="img"` und ein `aria-label`, das sagt, was die Grafik zeigt.
- Die Empfehlung in der Grafik hervorheben (Akzentfarbe), alles andere ruhig halten.
- Eine Grafik ersetzt keinen Text: das „Konkret“ bleibt, die Grafik zeigt, was Text schlecht kann.
- Lesbar bauen: Beschriftung in den Kasten oder klar daneben, nie auf einer Linie. Achsen unter die Balken, nicht durch sie. Tabellen höchstens 3 Spalten, damit sie bei 375 px passen.
- Balken und andere Flächen, die Daten tragen, mit `var(--muted)` oder `var(--accent)` füllen, nie mit `var(--line)`: Die Linienfarbe ist auf dem Hintergrund fast unsichtbar.
- In Tabellen Zahl und Einheit mit geschütztem Leerzeichen verbinden (`170 km`), sonst bricht „170 / km“ auf dem Handy um. Wird die Zelle dadurch zu breit, die Einheit in die Zeilenbeschriftung ziehen („Preis (€)“).
- Bei einer Wahl zwischen Abläufen alle Varianten zeigen (nebeneinander oder als Zeilen A, B), nicht nur eine.

## Medien

Clips, Hörproben und Fotos, über die entschieden werden soll, stehen direkt in der Fragenkarte unter der Frage (oder ganz oben unter „Worum es geht“). Feld `media` an der **Runde** oder an einer **Frage**, als ein Objekt oder als Liste:

```json
{
  "id": "bewegung",
  "header": "Bewegung",
  "question": "Welche Kamerafahrt passt besser zum Intro?",
  "media": [
    {"type": "video", "src": "medien/fahrt-a.mp4", "caption": "A: langsame Fahrt von links", "start": 2, "end": 6.5},
    {"type": "video", "src": "medien/fahrt-b.mp4", "caption": "B: Schwenk von oben"}
  ],
  "options": [
    {"label": "A (Empfohlen)", "detail": "Konkret: …"},
    {"label": "B", "detail": "Konkret: …"}
  ]
}
```

- `type`: `video` (mp4, m4v, webm, mov), `audio` (m4a, mp3, wav, ogg) oder `image` (png, jpg, jpeg, webp, gif). Die Endung muss zum Typ passen.
- `src`: Pfad relativ zur Fragen-Datei, ohne `..`. Die Datei muss im Ordner der Fragen-Datei liegen (auch über Symlinks nicht außerhalb). Nur die hier genannten Dateien liefert das Skript aus, sonst nichts.
- `caption`: steht unter dem Medium und ist bei Bildern der Alternativtext (fehlt sie, heißt das Medium „Frage 1, Medium 2“). Immer setzen, mit dem, was verglichen werden soll.
- `start`, `end` (Sekunden, nur Video und Ton, optional): spielt nur diesen Teil. Videos laufen stumm in Schleife, der Ton lässt sich über die Bedienleiste einschalten.
- Mehrere Medien stehen nebeneinander, auf dem Handy untereinander. An Optionen gibt es kein `media`: Varianten zeigst du als Liste an der Frage und nennst die Option in der `caption` („A: …“).
- Fehlt eine Datei, liegt sie außerhalb oder passt die Endung nicht, bricht das Skript beim Start mit `FEHLER` ab (Exit 2).

**So bereitest du Medien vor:**
- **Vorher kopieren:** in einen Unterordner neben der Fragen-Datei (z. B. `medien/`). Das eingebaute Browser-Fenster kommt nicht an `/Volumes` oder andere Laufwerke, und das Skript liefert nur aus dem Ordner der Fragen-Datei.
- **Nur den nötigen Ausschnitt:** lange Aufnahmen vorher schneiden, z. B. `ffmpeg -ss 00:01:20 -to 00:01:28 -i quelle.mp4 -c copy medien/fahrt-a.mp4` (schnell, ohne Neukodieren; schneidet an Keyframes, also ein, zwei Sekunden Puffer lassen). `start`/`end` nur für die Feinjustierung.
- **Größe im Blick:** einige MB je Clip sind gut, 100 MB sind zu viel. Notfalls kleiner rechnen (`ffmpeg -i quelle.mp4 -vf scale=1280:-2 -crf 26 medien/klein.mp4`). Formate, die der Browser kann: mp4 (H.264) und webm sicher, mov nur mit H.264.
- **Keine Grafik-Prüfung nötig:** Medien sind echtes Material, keine gezeichnete Grafik. `check_visuals.mjs` lässt sie aus. Sie ersetzen aber auch keine Grafik: ein Ablauf oder Vergleich braucht weiter sein `visual`.

## Was die Seite kann

- Clips, Hörproben und Fotos (`media`) direkt in der Fragenkarte, mit Bedienleiste, Beschriftung und Vorspulen (der Server liefert Teilbereiche). Alles auf einer Seite, kein zweites Tab.
- Seitenleiste mit allen Fragen zum Springen; auf dem Handy wird sie zur Leiste oben. Jede Frage ist nummeriert, beantwortete sind markiert.
- Schalter System / Hell / Dunkel (mit Symbol), die Wahl bleibt gespeichert.
- „Kopieren“ legt die Antworten jederzeit als Text in die Zwischenablage. Die Person kann sie so in jeden Chat einfügen, auch in einen anderen Agenten.
- „Sichern“ lädt den aktuellen Stand als `YYMMDD_<topic>_entwurf.json` herunter, „Laden“ spielt so eine Datei wieder ein.

## Damit keine Antwort verloren geht

- **Jede Eingabe wird sofort zweimal gespeichert:** im Browser und als Datei `<topic>_entwurf.json` neben der Fragen-Datei. Beim Öffnen gewinnt der neuere Stand. Fehlt eine der beiden Kopien, wird sie wieder angelegt.
- **Der vorherige Stand bleibt immer liegen:** als `<topic>_entwurf.prev.json` und im Browser unter `:prev`. Vor dem Laden einer Datei wird der aktuelle Stand zuerst gesichert.
- **Fremde oder kaputte Dateien** (anderes Thema, kein gültiges JSON) werden abgewiesen, ohne dass sich etwas ändert.
- **Abgesendete Antworten** werden auf die Platte geschrieben, BEVOR die Seite „Gesendet“ zeigt. Eine zweite Runde schreibt `_v2`, `_v1` wird nie überschrieben.
- Der Entwurf bleibt auch nach dem Absenden liegen. Startest du das Skript erneut mit derselben Fragen-Datei, meldet es „Entwurf vorhanden“, und die Seite stellt ihn wieder her.

## Sonderfälle

- **Nach 2 Stunden ohne Antwort** beendet sich das Skript mit `ABGEBROCHEN` (Exit 3). Ändern mit `--timeout`. Dann nicht neu starten, sondern im nächsten Zug fragen, ob die Abstimmung noch gebraucht wird. Der Entwurf bleibt erhalten.
- **Skript läuft nicht mehr** (Session neu gestartet): „Absenden“ kopiert die Antworten dann in die Zwischenablage und zeigt sie als Text. Die Person fügt sie in den Chat ein. Oder: Skript neu starten, die Seite stellt den Entwurf wieder her.
- **Antworten lassen sich nicht speichern** (Ordner schreibgeschützt, Platte voll): Das Skript schreibt `FEHLER: Antworten konnten nicht gespeichert werden (…)` in seine Ausgabe und wartet weiter (in Claude Code weckt es dich dabei nicht, `wait.py` meldet Exit 5). Die Seite kopiert die Antworten in die Zwischenablage, und die Person fügt sie in den Chat ein. Dann die Ausgabe lesen und die Ursache beheben. Soll die Person danach erneut absenden: `wait.py` mit `--weiter` neu starten.
- **Kaputte Fragen-Datei:** Das Skript bricht sofort mit `FEHLER: …` ab (Exit 2), noch bevor eine Seite startet. Datei korrigieren, neu starten.
- **Belegter Port** (nur mit `--port`): sofort `FEHLER` (Exit 2) statt stillem Warten. Ohne `--port` wird ein freier Port gewählt.
- Die Seite liest die Vorlage bei jedem Laden neu. Eine Änderung an `template.html` braucht also keinen Neustart, nur Neuladen.

## Dateien

- `scripts/vote.py`: Server, Entwurfs-Speicher, Auslieferung der Medien und Warten, nur Python-Standardbibliothek.
- `scripts/wait.py`: Warten in Scheiben auf die Antworten, für Agenten, die nicht automatisch geweckt werden.
- `assets/template.html`: die feste Seite, hell und dunkel, fürs Handy geeignet.
- `scripts/check_visuals.mjs`: Lesbarkeits-Prüfung der Grafiken mit Bildern, braucht Playwright (Node).
