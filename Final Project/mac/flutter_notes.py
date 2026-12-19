#!/usr/bin/env python3
"""Flutter - nightly class-notes digest (added after user testing, Dec 18; User 2's idea).

While I sleep, this script reads the class notes I wrote that day, asks Claude Code to
organize them, and sends the digest to the Pi. In the morning Flutter plays a short
sound after the hello, and an NFC sticker on my desk opens the digest on my phone:
what each class covered, my notes organized, and what I must remember.

    python3 flutter_notes.py                 notes changed since the last run (at most 36 h)
    python3 flutter_notes.py --since-hours 24
    python3 flutter_notes.py --no-ai         a simple digest without Claude (headings, marked lines)
    python3 flutter_notes.py --dry-run       print the digest instead of sending it

Where my notes are: one folder with one subfolder per course, e.g.
    ~/ClassNotes/Interactive Device Design/2026-12-18 lecture.md
Plain text and Markdown are read directly; .docx .rtf .doc .odt .html through macOS
`textutil`; .pdf through `pdftotext` if it is installed. Other files are listed as not read.

Settings: ~/.flutter_notes, one KEY=value per line (all optional; FLUTTER_NOTES_DIR overrides NOTES_DIR)
    NOTES_DIR=~/ClassNotes
    LANGUAGE=English, with a one-line Chinese explanation for each term
    CLAUDE_BIN=/opt/homebrew/bin/claude
The Pi address and token come from ~/.flutter_pi, like the hook. If the Pi can't be
reached, the digest waits in ~/.flutter_notes_data/outbox/ and goes out with the next run.
install_notes.sh runs this every night at 3:00 with launchd.
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from flutter_hook import pi_config   # same ~/.flutter_pi as the hook

DATA = os.path.expanduser("~/.flutter_notes_data")
STATE = os.path.join(DATA, "state.json")
OUTBOX = os.path.join(DATA, "outbox")
SENT = os.path.join(DATA, "sent")

TEXT = {".md", ".markdown", ".txt", ".text"}
TEXTUTIL = {".docx", ".doc", ".rtf", ".rtfd", ".odt", ".html", ".htm", ".webarchive"}
PER_FILE, TOTAL = 40_000, 150_000       # characters sent to Claude
IMPORTANT = re.compile(r"(!{2,}|\*\*.+\*\*|⭐|★|important|remember|exam|quiz|due|重要|记住|考)", re.I)

PROMPT = """You organize a student's class notes into a short morning digest.
The notes from {date} are below, one file at a time, each with its course name.
Use only what is in the notes. Don't add facts, and say so if a note is unclear.
Language: {language}.

Reply with JSON only, no other text, in exactly this shape:
{{"overview": "two sentences about the day",
  "courses": [{{"course": "the course name exactly as given",
    "summary": "what the class covered, 2-4 sentences",
    "key_points": ["my notes, organized into clear points, at most 8"],
    "must_remember": ["the few things I must remember: definitions, formulas, deadlines, at most 5"],
    "terms": [{{"term": "...", "definition": "the definition as written in the notes, quoted",
               "note": "a one-line explanation"}}],
    "questions": ["things the notes leave unclear or that I should review, at most 3"]}}]}}
"""


def log(*args):
    print(dt.datetime.now().strftime("%H:%M:%S"), *args, flush=True)


def settings():
    conf = {"NOTES_DIR": "~/ClassNotes",
            "LANGUAGE": "English, with a one-line Chinese explanation (中文) in each term's note",
            "CLAUDE_BIN": ""}
    path = os.path.expanduser("~/.flutter_notes")
    if os.path.exists(path):
        for line in open(path, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                conf[key.strip()] = value.strip()
    conf["NOTES_DIR"] = os.path.expanduser(os.environ.get("FLUTTER_NOTES_DIR") or conf["NOTES_DIR"])
    return conf


def load_state():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------- reading the notes
def read_file(path):
    """The text of one note, or None if this kind of file can't be read."""
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext in TEXT:
            return open(path, encoding="utf-8", errors="replace").read()
        if ext in TEXTUTIL and shutil.which("textutil"):
            return subprocess.run(["textutil", "-convert", "txt", "-stdout", path],
                                  capture_output=True, text=True, timeout=60).stdout
        if ext == ".pdf" and shutil.which("pdftotext"):
            return subprocess.run(["pdftotext", "-layout", path, "-"],
                                  capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def collect(notes_dir, since):
    """Notes changed after `since`: [{"course", "file", "text"}], and the files that couldn't be read."""
    notes, skipped = [], []
    if not os.path.isdir(notes_dir):
        raise SystemExit(f"No notes folder at {notes_dir}. Set NOTES_DIR in ~/.flutter_notes.")
    for root, dirs, files in os.walk(notes_dir):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            path = os.path.join(root, name)
            if name.startswith(".") or os.path.getmtime(path) < since.timestamp():
                continue
            rel = os.path.relpath(path, notes_dir)
            course = rel.split(os.sep)[0] if os.sep in rel else "General"
            text = read_file(path)
            if text is None or not text.strip():
                skipped.append(rel)
                continue
            notes.append({"course": course, "file": name, "text": text.strip()[:PER_FILE]})
    return notes, skipped


# ---------------------------------------------------------------- making the digest
def find_claude(conf):
    for path in (conf.get("CLAUDE_BIN"), shutil.which("claude"), "~/.local/bin/claude", "~/.claude/local/claude",
                 "/opt/homebrew/bin/claude", "/usr/local/bin/claude"):
        if path and os.path.isfile(os.path.expanduser(path)):
            return os.path.expanduser(path)
    return None


def ask_claude(claude, notes, date, language):
    """Organize the notes with Claude Code (`claude -p`), using my own Claude login."""
    parts, used = [], 0
    for n in notes:
        text = n["text"][:max(0, TOTAL - used)]
        used += len(text)
        parts.append(f"===== Course: {n['course']} | File: {n['file']} =====\n{text}")
    env = dict(os.environ, FLUTTER_QUIET="1")     # don't light up Flutter or play sounds at night
    with tempfile.TemporaryDirectory() as empty:  # an empty folder: Claude has nothing else to look at
        result = subprocess.run([claude, "-p", PROMPT.format(date=date, language=language)],
                                input="\n\n".join(parts), capture_output=True, text=True,
                                timeout=900, cwd=empty, env=env)
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout).strip()[:300] or "claude failed")
    out = result.stdout
    start, end = out.find("{"), out.rfind("}")
    if start < 0 or end < start:
        raise RuntimeError("no JSON in Claude's answer")
    data = json.loads(out[start:end + 1])
    by_course = {}
    for n in notes:
        by_course.setdefault(n["course"], []).append(n["file"])
    for c in data.get("courses", []):
        c["files"] = by_course.get(c.get("course"), [])
    return data


def basic_digest(notes):
    """Without Claude: the headings of each note, the lines I marked as important, and my questions."""
    courses = {}
    for n in notes:
        c = courses.setdefault(n["course"], {"course": n["course"], "files": [], "key_points": [],
                                             "must_remember": [], "questions": []})
        c["files"].append(n["file"])
        for line in n["text"].splitlines():
            line = line.strip()
            plain = line.lstrip("#*-• ").strip()
            if not plain:
                continue
            if line.startswith("#"):
                c["key_points"].append(plain)
            if IMPORTANT.search(line):
                c["must_remember"].append(plain.replace("**", ""))
            if plain.endswith(("?", "？")):
                c["questions"].append(plain)
    for c in courses.values():
        c["summary"] = f"{len(c['files'])} note file(s). Headings, marked lines and questions are below."
        for field in ("key_points", "must_remember", "questions"):
            c[field] = list(dict.fromkeys(c[field]))[:8]
    return {"overview": "", "courses": list(courses.values())}


def make_digest(conf, since, date, use_ai):
    notes, skipped = collect(conf["NOTES_DIR"], since)
    log(f"{len(notes)} note file(s) since {since:%b %d %H:%M}" + (f", {len(skipped)} not read" if skipped else ""))
    if not notes:
        return None
    digest, source = None, "basic"
    claude = find_claude(conf) if use_ai else None
    if use_ai and not claude:
        log("Claude Code not found (set CLAUDE_BIN in ~/.flutter_notes): making a simple digest")
    if claude:
        try:
            digest, source = ask_claude(claude, notes, date, conf["LANGUAGE"]), "claude"
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as e:
            log("Claude couldn't make the digest:", e, "- making a simple one")
    digest = digest or basic_digest(notes)
    digest.update(date=date, generated_at=dt.datetime.now().isoformat(timespec="seconds"),
                  source=source, skipped=skipped)
    return digest


# ---------------------------------------------------------------- sending it to the Pi
def send(digest):
    url, token = pi_config()
    if not url:
        raise OSError("no Pi address in ~/.flutter_pi")
    request = urllib.request.Request(url + "/notes", data=json.dumps(digest, ensure_ascii=False).encode(),
                                     headers={"Content-Type": "application/json", "X-Flutter-Token": token})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.loads(response.read() or b"{}")


def flush_outbox():
    """Send every digest that is waiting; keep the ones the Pi didn't take."""
    os.makedirs(SENT, exist_ok=True)
    for name in sorted(os.listdir(OUTBOX)):
        path = os.path.join(OUTBOX, name)
        try:
            send(json.load(open(path, encoding="utf-8")))
            os.replace(path, os.path.join(SENT, name))
            log(f"sent {name} to the Pi")
        except (OSError, ValueError) as e:
            log(f"couldn't send {name} yet ({e}); it will go with the next run")


def main():
    parser = argparse.ArgumentParser(description="Nightly class-notes digest for Flutter")
    parser.add_argument("--since-hours", type=float, help="read notes changed in the last N hours")
    parser.add_argument("--date", help="the day the digest is for (default: today before 6 am counts as yesterday)")
    parser.add_argument("--no-ai", action="store_true", help="simple digest without Claude")
    parser.add_argument("--dry-run", action="store_true", help="print the digest, don't send or save it")
    args = parser.parse_args()

    conf, state, now = settings(), load_state(), dt.datetime.now()
    if args.since_hours:
        since = now - dt.timedelta(hours=args.since_hours)
    else:
        last = state.get("last_run")
        since = max(dt.datetime.fromisoformat(last) if last else now - dt.timedelta(hours=24),
                    now - dt.timedelta(hours=36))
    date = args.date or (now - dt.timedelta(hours=6)).date().isoformat()   # 3 am belongs to yesterday

    digest = make_digest(conf, since, date, use_ai=not args.no_ai)
    if args.dry_run:
        print(json.dumps(digest, ensure_ascii=False, indent=2))
        return
    os.makedirs(OUTBOX, exist_ok=True)
    if digest:
        with open(os.path.join(OUTBOX, date + ".json"), "w", encoding="utf-8") as f:
            json.dump(digest, f, ensure_ascii=False, indent=1)
    else:
        log("no new notes: nothing to send")
    flush_outbox()
    os.makedirs(DATA, exist_ok=True)
    json.dump({"last_run": now.isoformat(timespec="seconds")}, open(STATE, "w"))


if __name__ == "__main__":
    main()
