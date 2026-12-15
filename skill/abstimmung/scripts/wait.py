#!/usr/bin/env python3
"""Wait for a vote.py started with --log, for agents that are not woken up when it ends.

Blocks until the log holds a result or --max seconds have passed, so an agent whose
shell commands have a time limit can wait in slices. With --url it waits for the
page address instead.

Exit codes: 0 answers arrived (or URL found) - 2 vote.py ended without answers or
no longer runs - 3 vote.py gave up (ABGEBROCHEN) - 4 still open, run again -
5 the answers could not be saved, vote.py keeps waiting.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path


def alive(pid):
    if os.name == "nt":
        # os.kill on Windows terminates the process; ask for its exit code instead.
        import ctypes
        k = ctypes.windll.kernel32
        handle = k.OpenProcess(0x1000, False, pid)
        if not handle:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(handle, ctypes.byref(code))
        k.CloseHandle(handle)
        return bool(ok) and code.value == 259
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def answered(text):
    m = re.search(r"^JSON:\r?\n(.+)$", text, re.M)
    if not m:
        return False
    try:
        json.loads(m.group(1))
        return True
    except ValueError:
        return False


def verdict(text, errors_seen):
    """(exit code, note) once waiting is over, else None."""
    pid = re.search(r"^PID: (\d+)$", text, re.M)
    ended = re.search(r"^ENDE: -?\d+$", text, re.M)
    # Without --log there is no ENDE line; a complete JSON line is then the end.
    if answered(text) and (ended or not pid):
        return 0, ""
    if re.search(r"^ABGEBROCHEN: ", text, re.M):
        return 3, ""
    if ended:
        return 2, "vote.py hat ohne Antworten geendet."
    if pid and not alive(int(pid.group(1))):
        return 2, "vote.py läuft nicht mehr (beendet oder abgestürzt)."
    if re.match(r"(PID: \d+\r?\n)?FEHLER: ", text):
        return 2, ""
    if len(re.findall(r"^FEHLER: ", text, re.M)) > errors_seen:
        return 5, ("SPEICHERN FEHLGESCHLAGEN: vote.py wartet weiter. Ursache beheben, die Person erneut "
                   "„Absenden“ drücken lassen und wait.py mit --weiter neu starten, oder den Text nehmen, "
                   "den sie mit „Kopieren“ in den Chat einfügt.")
    return None


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Auf die Antworten einer laufenden Abstimmung warten.")
    ap.add_argument("log", type=Path, help="Log-Datei, die vote.py mit --log schreibt")
    ap.add_argument("--max", type=float, default=50, help="höchstens so viele Sekunden warten")
    ap.add_argument("--url", action="store_true", help="nur auf die Adresse der Seite warten")
    ap.add_argument("--weiter", action="store_true", help="schon gemeldete Speicherfehler übergehen")
    a = ap.parse_args()

    def read():
        return a.log.read_text(encoding="utf-8", errors="replace") if a.log.exists() else None

    first = read() or ""
    errors_seen = len(re.findall(r"^FEHLER: ", first, re.M)) if a.weiter else 0
    end = time.monotonic() + a.max
    while True:
        text = read()
        if text is not None:
            url = re.search(r"^URL: (\S+)", text, re.M)
            if a.url and url:
                print(url.group(1))
                return 0
            result = verdict(text, errors_seen)
            if result:
                code, note = result
                print(text, end="" if text.endswith("\n") else "\n")
                if note:
                    print(note)
                # In --url mode any end before the address means the page never came up.
                return 2 if a.url else code
        if time.monotonic() >= end:
            if text is None:
                print(f"FEHLER: {a.log} gibt es nicht. Wurde vote.py mit --log {a.log} gestartet?")
                return 2
            print("NOCH OFFEN: keine Antworten bisher. Den Befehl einfach erneut starten.")
            return 4
        time.sleep(1)


if __name__ == "__main__":
    sys.exit(main())
