"""Flutter - web pages served by the Pi (added after user testing, Dec 18).

  /        the desk page: what Flutter is doing, in words, and what each light means
           (User 1 found the lights alone hard to read)
  /notes   the class-notes digest that mac/flutter_notes.py sends every night
           (User 2's idea); an NFC sticker on my desk opens this page on my phone

Digests are stored as notes/YYYY-MM-DD.json next to this file. Nothing here needs
extra libraries.
"""
import html
import json
import os
import re
import time

HERE = os.path.dirname(os.path.abspath(__file__))
NOTES_DIR = os.path.join(HERE, "notes")
READ_MARK = os.path.join(NOTES_DIR, ".last_read")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LIST_FIELDS = ("key_points", "must_remember", "questions", "files")


# ---------------------------------------------------------------- storage
def clean_digest(data):
    """Check a digest from the Mac and keep only the fields the page shows. Raises ValueError."""
    if not isinstance(data, dict) or not DATE.match(str(data.get("date", ""))):
        raise ValueError("a digest needs a date like 2026-12-18")
    text = lambda v, n=4000: str(v or "").strip()[:n]
    courses = []
    for c in data.get("courses") or []:
        if not isinstance(c, dict):
            continue
        course = {"course": text(c.get("course"), 120) or "Notes", "summary": text(c.get("summary"))}
        for field in LIST_FIELDS:
            course[field] = [text(x, 600) for x in (c.get(field) or []) if text(x)][:20]
        course["terms"] = [{"term": text(t.get("term"), 120), "definition": text(t.get("definition"), 800),
                            "note": text(t.get("note"), 400)}
                           for t in (c.get("terms") or []) if isinstance(t, dict) and text(t.get("term"))][:15]
        courses.append(course)
    return {"date": data["date"], "generated_at": text(data.get("generated_at"), 40),
            "source": text(data.get("source"), 40), "overview": text(data.get("overview")),
            "courses": courses, "skipped": [text(x, 300) for x in (data.get("skipped") or [])][:30]}


def save_digest(data):
    digest = clean_digest(data)
    os.makedirs(NOTES_DIR, exist_ok=True)
    path = os.path.join(NOTES_DIR, digest["date"] + ".json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(digest, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)
    return digest


def note_dates():
    """Dates that have a digest, newest first."""
    if not os.path.isdir(NOTES_DIR):
        return []
    return sorted((f[:-5] for f in os.listdir(NOTES_DIR) if f.endswith(".json") and DATE.match(f[:-5])),
                  reverse=True)


def load_digest(date=None):
    dates = note_dates()
    date = date if date in dates else (dates[0] if dates else None)
    if not date:
        return None
    with open(os.path.join(NOTES_DIR, date + ".json"), encoding="utf-8") as f:
        return json.load(f)


def notes_state():
    dates = note_dates()
    try:
        last_read = open(READ_MARK).read().strip()
    except OSError:
        last_read = ""
    latest = dates[0] if dates else None
    return {"latest": latest, "unread": bool(latest and latest > last_read)}


def mark_read(date):
    """Opening the newest digest marks it read (an older day leaves it unread)."""
    if not date or date != notes_state()["latest"]:
        return
    os.makedirs(NOTES_DIR, exist_ok=True)
    with open(READ_MARK, "w") as f:
        f.write(date)


# ---------------------------------------------------------------- pages
STYLE = """
:root{--bg:#f6f4ef;--card:#fff;--ink:#1f2328;--soft:#6a6f76;--line:#e4e0d8;--green:#2e9e5b;--red:#d64545;
--mark:#fff4c2}
@media(prefers-color-scheme:dark){:root{--bg:#16181b;--card:#202328;--ink:#eceef0;--soft:#9aa1a9;
--line:#30343a;--mark:#4a4220}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);
font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC",sans-serif}
main{max-width:640px;margin:0 auto;padding:20px 16px 48px}
h1{font-size:26px;margin:4px 0 2px}h2{font-size:18px;margin:0 0 8px}h3{font-size:13px;letter-spacing:.06em;
text-transform:uppercase;color:var(--soft);margin:16px 0 6px}
.sub{color:var(--soft);font-size:14px;margin:0 0 16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:16px;margin:12px 0}
ul{margin:0;padding-left:20px}li{margin:4px 0}
.must li{background:var(--mark);border-radius:6px;padding:2px 6px;list-style:none;margin-left:-20px}
.term{margin:6px 0}.term b{display:block}.term small{color:var(--soft)}
a{color:inherit}nav a{margin-right:12px;font-size:14px;color:var(--soft)}
.lights{display:flex;gap:10px;align-items:center}
.dot{width:22px;height:22px;border-radius:50%;border:2px solid var(--line);background:transparent}
.dot.g.on,.dot.g.pulse{background:var(--green);border-color:var(--green)}
.dot.r.on,.dot.r.pulse{background:var(--red);border-color:var(--red)}
.pulse{animation:p 1.6s ease-in-out infinite}@keyframes p{50%{opacity:.25}}
.big{font-size:21px;font-weight:600;margin:10px 0 4px}
button{font:inherit;font-weight:600;padding:12px 16px;border-radius:12px;border:0;
background:var(--green);color:#fff;width:100%;margin-top:10px}
table{border-collapse:collapse;width:100%;font-size:14px}td{padding:6px 4px;border-top:1px solid var(--line)}
td:first-child{white-space:nowrap;width:1%;padding-right:10px}
.muted{color:var(--soft);font-size:14px}
"""


def _page(title, body):
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><style>{STYLE}</style></head>"
            f"<body><main>{body}</main></body></html>")


def _with_token(path, token):
    return path + (("&" if "?" in path else "?") + "token=" + html.escape(token) if token else "")


def _items(items, cls=""):
    if not items:
        return ""
    return f"<ul class='{cls}'>" + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ul>"


def nice_date(date):
    try:
        return time.strftime("%a, %b %-d", time.strptime(date, "%Y-%m-%d"))
    except ValueError:
        return date


def notes_page(digest, token=""):
    nav = (f"<nav><a href='{_with_token('/', token)}'>&larr; Flutter</a>"
           + "".join(f"<a href='{_with_token('/notes?date=' + d, token)}'>{nice_date(d)}</a>"
                     for d in note_dates()[:7]) + "</nav>")
    if not digest:
        return _page("Class notes", nav + "<h1>Class notes</h1><p class='sub'>No digest yet. "
                     "The Mac sends one every night (mac/flutter_notes.py).</p>")
    body = [nav, f"<h1>Class notes</h1><p class='sub'>{nice_date(digest['date'])}"
            + (f" · made {html.escape(digest['generated_at'][11:16])}" if digest.get("generated_at") else "")
            + "</p>"]
    if digest.get("overview"):
        body.append(f"<div class='card'><p style='margin:0'>{html.escape(digest['overview'])}</p></div>")
    for c in digest.get("courses", []):
        part = [f"<div class='card'><h2>{html.escape(c['course'])}</h2>"]
        if c.get("summary"):
            part.append(f"<p style='margin:0'>{html.escape(c['summary'])}</p>")
        if c.get("must_remember"):
            part.append("<h3>Must remember</h3>" + _items(c["must_remember"], "must"))
        if c.get("key_points"):
            part.append("<h3>My notes, organized</h3>" + _items(c["key_points"]))
        if c.get("terms"):
            part.append("<h3>Terms</h3>" + "".join(
                f"<div class='term'><b>{html.escape(t['term'])}</b>{html.escape(t['definition'])}"
                + (f"<br><small>{html.escape(t['note'])}</small>" if t.get("note") else "") + "</div>"
                for t in c["terms"]))
        if c.get("questions"):
            part.append("<h3>To review</h3>" + _items(c["questions"]))
        if c.get("files"):
            part.append(f"<p class='muted' style='margin-top:12px'>From: {html.escape(', '.join(c['files']))}</p>")
        body.append("".join(part) + "</div>")
    if digest.get("skipped"):
        body.append("<p class='muted'>Not read: " + html.escape(", ".join(digest["skipped"])) + "</p>")
    return _page("Class notes " + digest["date"], "".join(body))


# The desk page asks /status every two seconds and says in words what the lights say.
DESK_SCRIPT = """
const q = location.search, $ = id => document.getElementById(id);
const say = {
 away: ["You're away", "Both lights are off. Put your keys back on the sensor to start a session."],
 goodbye: ["See you", "Both lights stay on for five seconds after the keys are taken."],
 waiting: ["A request is waiting for you", ""],
 error: ["A task stopped with an error", "The red light stays on. Check the terminal."],
 break: ["Time for a break", "Only green pulses. Tap any touch pad (or the button below) for 10 more minutes."],
 running: ["Tasks are running", "Green stays on while the AI works. Nothing needs you."],
 idle: ["All quiet", "No AI tasks right now."]};
function esc(s){return String(s).replace(/[&<>"']/g, c => "&#" + c.charCodeAt(0) + ";")}
async function refresh(){
 try {
  const s = await (await fetch("/status" + q)).json();
  $("g").className = "dot g " + s.lights.green; $("r").className = "dot r " + s.lights.red;
  const [title, text] = say[s.mode];
  $("title").textContent = title;
  if (s.mode == "waiting") {
   const r = s.pending[0];
   $("text").innerHTML = "Both lights pulse. <b>Green</b> approves <b>" + esc(r.detail || r.label) +
     "</b> (" + esc(r.label) + "). <b>Red</b> declines it." +
     (s.pending.length > 1 ? " " + (s.pending.length - 1) + " more after this one." : "");
  } else $("text").textContent = text;
  $("snooze").style.display = s.mode == "break" ? "block" : "none";
  $("tasks").innerHTML = s.tasks.length ? s.tasks.map(t => "<tr><td>" + esc(t.label) + "</td><td>" +
     esc(t.state) + "</td><td class='muted'>" + esc(t.detail || "") + "</td></tr>").join("")
     : "<tr><td class='muted'>No AI tasks right now.</td></tr>";
  $("timer").textContent = !s.here ? "The work timer starts when the keys are back."
   : s.snoozed_for_min > 0 ? "Snoozed: " + Math.ceil(s.snoozed_for_min) + " more minutes."
   : "Working " + Math.floor(s.worked_minutes) + " min · break " +
     (s.break_in_min > 0 ? "in " + Math.ceil(s.break_in_min) + " min." : "now.");
  $("notes").style.display = s.notes.latest ? "block" : "none";
  $("notesText").textContent = s.notes.unread ? "New: notes from " + s.notes.latest : "Last digest: " + s.notes.latest;
 } catch (e) { $("title").textContent = "Can't reach Flutter"; $("text").textContent = "Is the Pi on?"; }
}
$("snooze").onclick = () => fetch("/snooze" + q, {method: "POST"}).then(refresh);
refresh(); setInterval(refresh, 2000);
"""


def desk_page(token=""):
    body = f"""
<h1>Flutter</h1><p class='sub'>What my desk companion is doing right now</p>
<div class='card'><div class='lights'><span id='g' class='dot g'></span><span id='r' class='dot r'></span>
<span class='muted'>the two buttons</span></div>
<p class='big' id='title'>…</p><p id='text' style='margin:0'></p>
<button id='snooze' style='display:none'>10 more minutes</button></div>
<div class='card'><h2>Work timer</h2><p id='timer' style='margin:0'></p></div>
<div class='card' id='notes' style='display:none'><h2>Class notes</h2>
<p style='margin:0'><a href='{_with_token('/notes', token)}' id='notesText'></a></p></div>
<div class='card'><h2>AI tasks</h2><table id='tasks'></table></div>
<div class='card'><h2>What the lights mean</h2><table>
<tr><td><span class='dot g pulse' style='display:inline-block'></span> <span class='dot r pulse'
 style='display:inline-block'></span></td><td>both pulse: a request waits. Green = allow, red = deny.</td></tr>
<tr><td><span class='dot g pulse' style='display:inline-block'></span></td>
<td>green pulses alone: time for a break. Tap a touch pad for 10 more minutes.</td></tr>
<tr><td><span class='dot g on' style='display:inline-block'></span></td><td>green on: tasks are running.</td></tr>
<tr><td><span class='dot r on' style='display:inline-block'></span></td><td>red on: a task stopped with an error.</td></tr>
<tr><td><span class='dot g on' style='display:inline-block'></span> <span class='dot r on'
 style='display:inline-block'></span></td><td>both on for 5 s: keys taken, see you.</td></tr>
</table></div>
<script>{DESK_SCRIPT}</script>"""
    return _page("Flutter", body)
