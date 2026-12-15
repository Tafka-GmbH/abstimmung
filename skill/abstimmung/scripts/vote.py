#!/usr/bin/env python3
"""Serve a fixed voting page for a questions file and block until answers arrive.

Usage: vote.py QUESTIONS.json [--port N] [--timeout SECONDS] [--log FILE]

Prints the URL first, then waits. When the page posts its answers, they are
saved next to the questions file and printed (readable text plus JSON), and the
process exits 0. Run it in the background: its exit is what wakes the agent.
With --log it detaches itself and writes to FILE; wait.py then waits for it.
"""
import argparse
import errno
import json
import math
import os
import re
import stat
import subprocess
import sys
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "template.html"
MAX_BODY = 1_000_000
MAX_VISUAL = 200_000
CHUNK = 64 * 1024
MEDIA_TYPES = {
    "video": {".mp4": "video/mp4", ".m4v": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime"},
    "audio": {".m4a": "audio/mp4", ".mp3": "audio/mpeg", ".wav": "audio/wav", ".ogg": "audio/ogg"},
    "image": {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"},
}


def fail(message):
    print(f"FEHLER: {message}", file=sys.stderr)
    sys.exit(2)


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v >= 0


def check_media(obj, where, base, allowed):
    """Validate obj['media'], normalise it to a list and register its files in `allowed`.

    `allowed` maps the URL path (posix, relative) to its path, content type and (dev, inode).
    Only these files are ever served, so the page can never read anything else.
    """
    media = obj.get("media")
    if media is None:
        return
    items = media if isinstance(media, list) else [media]
    if not items:
        fail(f"{where}: 'media' ist leer")
    for i, m in enumerate(items, 1):
        at = f"{where}, Medium {i}"
        if not isinstance(m, dict):
            fail(f"{at}: muss ein Objekt mit 'type' und 'src' sein")
        kind = m.get("type")
        if kind not in MEDIA_TYPES:
            fail(f"{at}: 'type' muss video, audio oder image sein")
        src = m.get("src")
        if not isinstance(src, str) or not src.strip():
            fail(f"{at}: 'src' fehlt")
        rel = PurePosixPath(src)
        if rel.is_absolute() or "\\" in src or ".." in rel.parts or re.match(r"^[A-Za-z]:", src):
            fail(f"{at}: 'src' muss ein relativer Pfad ohne '..' sein ({src})")
        try:
            # resolve() follows symlinks, so a link pointing out of the folder is caught here.
            target = (base / rel).resolve()
            inside = base in target.parents
            is_file = inside and target.is_file()
            ident = (target.stat().st_dev, target.stat().st_ino) if is_file else None
        except (OSError, ValueError, RuntimeError) as exc:  # NUL byte, name too long, symlink loop
            fail(f"{at}: 'src' ist kein gültiger Pfad ({src!r}: {exc})")
        if not inside:
            fail(f"{at}: 'src' liegt außerhalb des Ordners der Fragen-Datei ({src})")
        if not is_file:
            fail(f"{at}: Datei nicht gefunden ({src})")
        ctype = MEDIA_TYPES[kind].get(target.suffix.lower())
        if ctype is None:
            fail(f"{at}: Endung passt nicht zu '{kind}' (erlaubt: {', '.join(sorted(MEDIA_TYPES[kind]))})")
        if m.get("caption") is not None and not isinstance(m["caption"], str):
            fail(f"{at}: 'caption' muss Text sein")
        for key in ("start", "end"):
            if m.get(key) is None:
                continue
            if kind == "image":
                fail(f"{at}: '{key}' gibt es nur bei video und audio")
            if not is_number(m[key]):
                fail(f"{at}: '{key}' muss eine Zahl ab 0 sein (Sekunden)")
        if m.get("end") is not None and m["end"] <= (m.get("start") or 0):
            fail(f"{at}: 'end' muss größer als 'start' sein")
        m["src"] = rel.as_posix()  # "./a/b.mp4" -> "a/b.mp4", the key the page asks for
        allowed[m["src"]] = {"path": base / rel, "ctype": ctype, "ident": ident}
    obj["media"] = items


DISCONNECT_ERRNOS = {errno.EPIPE, errno.ECONNRESET, errno.ECONNABORTED, errno.ENOTCONN, errno.ESHUTDOWN,
                     getattr(errno, "EPROTOTYPE", None)}  # macOS reports some torn sockets as EPROTOTYPE


def is_disconnect(exc):
    return isinstance(exc, (ConnectionError, TimeoutError)) or exc.errno in DISCONNECT_ERRNOS


def parse_range(header, size):
    """Return (start, end) inclusive, None for 'send everything', or 'bad' for 416."""
    if not header:
        return None
    m = re.fullmatch(r"\s*bytes=(\d{0,18})-(\d{0,18})\s*", header)
    if not m:
        return None  # multi-range, unknown unit or absurd number: RFC 9110 lets us ignore it
    first, last = m.groups()
    if first == "" and last == "":
        return "bad"
    if first == "":
        n = int(last)
        if n == 0 or size == 0:
            return "bad"
        return max(0, size - n), size - 1
    start = int(first)
    end = size - 1 if last == "" else min(int(last), size - 1)
    if start >= size or start > end:
        return "bad"
    return start, end


def check_visual(obj, where):
    visual = obj.get("visual")
    if visual is None:
        return
    if not isinstance(visual, str) or not visual.strip():
        fail(f"{where}: 'visual' muss SVG- oder HTML-Text sein")
    if len(visual) > MAX_VISUAL:
        fail(f"{where}: 'visual' ist größer als {MAX_VISUAL // 1000} KB")


def load_questions(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"Fragen-Datei nicht gefunden: {path}")
    except json.JSONDecodeError as exc:
        fail(f"Fragen-Datei ist kein gültiges JSON ({exc.msg}, Zeile {exc.lineno})")

    if not isinstance(data, dict):
        fail("Fragen-Datei muss ein Objekt mit 'topic' und 'questions' sein")
    # topic becomes part of a file name, so keep it to a safe slug.
    if not isinstance(data.get("topic"), str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", data["topic"]):
        fail("'topic' fehlt oder ist kein Kurzname (nur a-z, 0-9, Bindestrich)")
    questions = data.get("questions")
    if not isinstance(questions, list) or not questions:
        fail("'questions' fehlt oder ist leer")

    base = path.parent
    allowed = {}
    check_visual(data, "Übersicht")
    check_media(data, "Übersicht", base, allowed)
    seen = set()
    for i, q in enumerate(questions, 1):
        if not isinstance(q, dict):
            fail(f"Frage {i} ist kein Objekt")
        qid = q.get("id")
        if not isinstance(qid, str) or not qid:
            fail(f"Frage {i}: 'id' fehlt")
        if qid in seen:
            fail(f"Frage {i}: 'id' {qid!r} kommt doppelt vor")
        seen.add(qid)
        if not isinstance(q.get("question"), str) or not q["question"].strip():
            fail(f"Frage {qid!r}: 'question' fehlt")
        options = q.get("options")
        if not isinstance(options, list) or len(options) < 2:
            fail(f"Frage {qid!r}: mindestens 2 'options' nötig")
        check_visual(q, f"Frage {qid!r}")
        check_media(q, f"Frage {qid!r}", base, allowed)
        for j, opt in enumerate(options, 1):
            if not isinstance(opt, dict) or not isinstance(opt.get("label"), str) or not opt["label"].strip():
                fail(f"Frage {qid!r}, Option {j}: 'label' fehlt")
            check_visual(opt, f"Frage {qid!r}, Option {j}")
            if "media" in opt:
                fail(f"Frage {qid!r}, Option {j}: 'media' gibt es nur an der Runde und an der Frage")
    return data, allowed


def next_answer_path(questions_path, topic):
    # Naming rule: YYMMDD_<name>_vN, never overwrite an earlier round.
    stem = f"{date.today():%y%m%d}_{topic}_antworten"
    n = 1
    while (questions_path.parent / f"{stem}_v{n}.json").exists():
        n += 1
    return questions_path.parent / f"{stem}_v{n}.json"


def as_text(data, answers):
    by_id = {a.get("id"): a for a in answers.get("answers", []) if isinstance(a, dict)}
    lines = [f"Antworten zu „{data['topic']}“:"]
    for q in data["questions"]:
        a = by_id.get(q["id"], {})
        picked = [s for s in a.get("selected", []) if isinstance(s, str)]
        other = (a.get("other") or "").strip()
        note = (a.get("note") or "").strip()
        choice = ", ".join(picked + ([f"Andere: {other}"] if other else [])) or "(offen gelassen)"
        lines.append(f"- {q.get('header') or q['id']}: {choice}")
        if note:
            lines.append(f"  Notiz: {note}")
    comment = (answers.get("comment") or "").strip()
    if comment:
        lines.append(f"Kommentar: {comment}")
    return "\n".join(lines)


def draft_paths(questions_path, topic):
    # Deliberately unversioned "latest" alias: a restart (even next day) must find it.
    base = questions_path.parent / f"{topic}_entwurf"
    return base.with_suffix(".json"), Path(f"{base}.prev.json")


def write_draft(draft, prev, body):
    # Keep the previous draft, and write atomically so a crash never leaves half a file.
    if draft.exists():
        prev.write_bytes(draft.read_bytes())
    tmp = draft.with_name(draft.name + ".tmp")
    tmp.write_bytes(body)
    os.replace(tmp, draft)


def make_handler(data, received, result, draft, prev, questions_path, allowed):
    base = questions_path.parent
    try:
        # The page parses this with JSON.parse, which rejects NaN and Infinity (1e999 in a file).
        questions_json = json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")
    except ValueError:
        fail("Fragen-Datei enthält eine unendliche oder ungültige Zahl (z. B. 1e999)")
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # keep stdout clean: the agent reads it as the result

        def send(self, code, body, ctype):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def foreign(self):
            """True for a request another website in the same browser could have sent.

            Answers go straight into the agent's context, so a forged POST would be a prompt
            injection and a foreign Host (DNS rebinding) would leak the draft. The page itself
            always talks to its own address.
            """
            port = self.server.server_address[1]
            own = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if self.headers.get("Host", "") not in own:
                return True
            origin = self.headers.get("Origin")
            return origin is not None and origin not in {f"http://{h}" for h in own}

        def read_json(self):
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                self.send(400, b'{"error":"bad size"}', "application/json")
                return None
            try:
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict) or not isinstance(body.get("answers"), list):
                    raise ValueError
            except ValueError:
                self.send(400, b'{"error":"bad json"}', "application/json")
                return None
            return body

        def still_allowed(self, entry, st):
            """Is the opened file (fstat `st`) still the listed one, inside the folder?

            Saving a file again by rename gives it a new inode, so a changed inode is checked
            once more: resolve the path again, it must lie in the folder, be a regular file and
            be exactly the file that was opened. Only then is the new inode accepted.
            """
            if (st.st_dev, st.st_ino) == entry["ident"]:
                return True
            try:
                target = entry["path"].resolve()
                now = target.stat()
            except (OSError, RuntimeError):
                return False
            if base not in target.parents or not stat.S_ISREG(st.st_mode):
                return False
            if (now.st_dev, now.st_ino) != (st.st_dev, st.st_ino):
                return False  # swapped again between open and this check
            entry["ident"] = (st.st_dev, st.st_ino)
            return True

        def send_media(self, entry):
            try:
                f = entry["path"].open("rb")
            except OSError:
                return self.send(404, b"not found", "text/plain")
            with f:
                st = os.fstat(f.fileno())
                # A listed file swapped for a link to the outside after the start must not be served.
                if not self.still_allowed(entry, st):
                    return self.send(404, b"not found", "text/plain")
                ctype = entry["ctype"]
                size = st.st_size
                rng = parse_range(self.headers.get("Range"), size)
                if rng == "bad":
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                start, end = rng if rng else (0, size - 1)
                length = end - start + 1 if size else 0
                self.send_response(206 if rng else 200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(length))
                self.send_header("Accept-Ranges", "bytes")
                if rng:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                f.seek(start)
                while length > 0:
                    chunk = f.read(min(CHUNK, length))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    length -= len(chunk)

        def handle(self):
            try:
                super().handle()
            except OSError as exc:
                # The browser drops media requests all the time when seeking. A traceback here
                # would land in the output the agent reads for the URL and the answers.
                # Anything else (disk full, no permission) is a real error and stays visible.
                if not is_disconnect(exc):
                    raise
                self.close_connection = True

        def do_GET(self):
            if self.foreign():
                return self.send(403, b"forbidden", "text/plain")
            route = self.path.split("?", 1)[0]
            if route.startswith("/media/"):
                # Only files named in the questions file; the key is compared after decoding,
                # so "%2e%2e" or an absolute path simply is not in the list.
                hit = allowed.get(unquote(route[len("/media/"):]))
                return self.send_media(hit) if hit else self.send(404, b"not found", "text/plain")
            if self.path in ("/", "/index.html"):
                # Read on every request so template fixes show up without a restart.
                self.send(200, TEMPLATE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/questions":
                self.send(200, questions_json, "application/json; charset=utf-8")
            elif self.path == "/draft":
                with lock:
                    body = draft.read_bytes() if draft.exists() else None
                if body is None:
                    self.send(404, b'{"error":"no draft"}', "application/json")
                else:
                    self.send(200, body, "application/json; charset=utf-8")
            else:
                self.send(404, b"not found", "text/plain")

        def do_POST(self):
            if self.foreign():
                return self.send(403, b"forbidden", "text/plain")
            # JSON is not a "simple" content type: a foreign page would need a CORS preflight,
            # which this server never answers.
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                return self.send(415, b'{"error":"json only"}', "application/json")
            if self.path == "/draft":
                body = self.read_json()
                if body is None:
                    return
                if body.get("topic") != data["topic"]:
                    return self.send(409, b'{"error":"wrong topic"}', "application/json")
                with lock:
                    write_draft(draft, prev, json.dumps(body, ensure_ascii=False, indent=2).encode("utf-8"))
                return self.send(200, b'{"ok":true}', "application/json")
            if self.path != "/answers":
                return self.send(404, b"not found", "text/plain")
            answers = self.read_json()
            if answers is None:
                return
            if answers.get("topic") != data["topic"]:
                return self.send(409, b'{"error":"wrong topic"}', "application/json")
            with lock:
                if received.is_set():
                    return self.send(409, b'{"error":"already answered"}', "application/json")
                # Saved to disk BEFORE the page hears "ok", so a confirmed answer is never lost.
                try:
                    out = next_answer_path(questions_path, data["topic"])
                    out.write_text(json.dumps(answers, ensure_ascii=False, indent=2), encoding="utf-8")
                except OSError as exc:
                    # The page falls back to the clipboard; the agent must learn why nothing arrived.
                    print(f"FEHLER: Antworten konnten nicht gespeichert werden ({exc})", file=sys.stderr, flush=True)
                    return self.send(500, b'{"error":"answers not saved"}', "application/json")
                result["answers"], result["file"] = answers, out
                received.set()
            self.send(200, b'{"ok":true}', "application/json")

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("questions", type=Path)
    parser.add_argument("--port", type=int, default=0, help="0 = freien Port wählen")
    parser.add_argument("--timeout", type=int, default=7200, help="Sekunden bis zum Abbruch")
    parser.add_argument("--log", type=Path, help="im Hintergrund laufen, alle Ausgaben in diese Datei; für Agenten ohne Wecken (siehe wait.py)")
    args = parser.parse_args()

    path = args.questions.resolve()
    data, allowed = load_questions(path)
    if not TEMPLATE.exists():
        fail(f"Vorlage fehlt: {TEMPLATE}")

    received = threading.Event()
    result = {}
    draft, prev = draft_paths(path, data["topic"])
    # Without this, macOS lets a second server bind a busy port and it then waits forever unseen.
    ThreadingHTTPServer.allow_reuse_address = False
    try:
        server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(data, received, result, draft, prev, path, allowed))
    except OSError as exc:
        fail(f"Port {args.port} nicht verfügbar ({exc.strerror}). Ohne --port wird ein freier gewählt.")
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"URL: {url}", flush=True)
    if draft.exists():
        print(f"Entwurf vorhanden, die Seite stellt ihn wieder her: {draft}", flush=True)
    print("Im eingebauten Browser der App öffnen, sonst im Standard-Browser. Warte auf Antworten …", flush=True)

    if not received.wait(args.timeout):
        server.shutdown()
        print(f"ABGEBROCHEN: nach {args.timeout} s keine Antwort.", flush=True)
        sys.exit(3)

    # Give the page's 200 response time to leave before the socket closes.
    threading.Event().wait(0.3)
    server.shutdown()

    answers, out = result["answers"], result["file"]
    print(as_text(data, answers))
    print(f"Gespeichert: {out}")
    print("JSON:")
    print(json.dumps(answers, ensure_ascii=False), flush=True)


CHILD = "ABSTIMMUNG_LAUF"


def log_arg(argv):
    i = argv.index("--log") if "--log" in argv else -1
    return argv[i + 1] if 0 <= i < len(argv) - 1 else None


def detach(argv, log):
    """--log starts a detached copy and returns at once, so the same command works in every shell.

    Agents without a wake-up run commands in shells and sandboxes where nohup and & fail (zsh lowers
    the priority of background jobs, which a sandbox forbids); a new session is created by Python itself.
    """
    try:
        Path(log).write_text("", encoding="utf-8")
    except OSError as exc:
        fail(f"Log-Datei {log} lässt sich nicht anlegen ({exc.strerror})")
    flags = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    subprocess.Popen([sys.executable, os.path.abspath(__file__), *argv[1:]], env=dict(os.environ, **{CHILD: "1"}),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **flags)
    print(f"Läuft im Hintergrund, Ausgabe in {log}. Adresse holen: wait.py {log} --url")


def open_log(argv):
    """With --log FILE every line goes to FILE, framed by PID and ENDE so wait.py can tell a crash from waiting.

    Opened before argparse runs, so even a usage error of a detached start lands in the file.
    """
    if not log_arg(argv):
        return False
    log = open(log_arg(argv), "w", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log
    print(f"PID: {os.getpid()}", flush=True)
    return True


if __name__ == "__main__":
    # Windows pipes default to the ANSI code page; answers with umlauts or arrows must survive.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    if log_arg(sys.argv) and os.environ.get(CHILD) != "1":
        detach(sys.argv, log_arg(sys.argv))
        sys.exit(0)
    logged = open_log(sys.argv)
    code = 1
    try:
        main()
        code = 0
    except SystemExit as exc:
        code = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
        raise
    finally:
        if logged:
            print(f"ENDE: {code}", flush=True)
