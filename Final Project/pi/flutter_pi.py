"""Flutter - Pi side (final version, no screen).

Flutter keeps an eye on my Claude Code tasks and on whether I'm at my desk:

  keys on the sensor     I'm here: hello sound, the work timer starts, the buttons answer my AI tasks
  keys taken away        I'm away: both lights on for 5 s + wind chime, then everything goes quiet;
                         a waiting request goes back to the terminal
  green / red button     approve / reject the task that waits for me
  button lights          both pulse = a task waits for me   red on = a task stopped with an error
                         green on = tasks are running        green pulses = time for a break
  break reminder         after BREAK_MIN minutes of work: the flutter sound, then again every few minutes
  touch (any pad)        each pad plays its own piano note; all pads do the same thing:
                         during a break reminder, ten more minutes
  speaker                all sounds; FLUTTER_SPEAKER says whether they play on the Mac or the Pi

Run on the Pi (Lab 2 environment):  bash ~/flutter/start.sh
Test on a laptop without hardware:   python3 flutter_pi.py --sim
"""
import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

TOKEN = os.environ.get("FLUTTER_TOKEN", "")
BREAK_MIN = float(os.environ.get("FLUTTER_BREAK_MIN", 50))     # minutes of work before the reminder
SNOOZE_MIN = float(os.environ.get("FLUTTER_SNOOZE_MIN", 10))   # a touch gives this many more minutes
REMIND_EVERY = float(os.environ.get("FLUTTER_REMIND_EVERY_SEC", 180))   # flutter sound repeats this often
SPEAKER = os.environ.get("FLUTTER_SPEAKER", "pi")    # "pi" = the USB speaker on the Pi, "mac" = the Mac's
                                                     # speaker (mac/flutter_mac.py plays it), "both"
RUNNING, WAITING, ERROR, IDLE = "running", "waiting", "error", "idle"

# Claude Code hook event -> task state. Events not listed here are ignored.
EVENT_STATE = {
    "UserPromptSubmit": RUNNING,
    "PostToolUse": RUNNING,
    "PermissionDenied": RUNNING,
    "Notification:permission_prompt": WAITING,
    "Notification:idle_prompt": IDLE,
    "Stop": IDLE,
    "StopFailure": ERROR,
    "SessionEnd": IDLE,
}


def log(*args):
    print(time.strftime("%H:%M:%S"), *args, flush=True)


class Board:
    def __init__(self, hw):
        self.hw = hw
        self.lock = threading.RLock()
        self.tasks = {}              # session -> {"label", "state", "detail"}
        self.pending = []            # waiting /ask requests, oldest first
        self.sounds = []             # sounds for the Mac helper to play
        self.sound_ready = threading.Condition(self.lock)
        self.here = True             # keys on the sensor (or no sensor plugged in)
        self.goodbye_until = 0.0     # both lights on until then, after the keys were taken
        # break reminder
        self.work_start = time.time()
        self.mac_minutes, self.mac_time = None, 0.0
        self.snooze_until = 0.0
        self.focus_until = 0.0       # no reminder until then (NFC sticker / iPhone Shortcut)
        self.reminding = False
        self.last_flutter = 0.0

    # ---------------------------------------------------------- sound
    def sound(self, name):
        if SPEAKER in ("pi", "both"):
            self.hw.play(name)
        if SPEAKER in ("mac", "both"):
            with self.lock:
                self.sounds.append({"do": "play", "sound": name, "t": time.time()})
                self.sound_ready.notify_all()

    def next_sound(self, wait):
        """The Mac helper asks for the next sound (long poll). Sounds older than 10 s are dropped."""
        with self.lock:
            self.sounds = [s for s in self.sounds if time.time() - s["t"] < 10]
            if not self.sounds:
                self.sound_ready.wait(wait)
            return self.sounds.pop(0) if self.sounds else {}

    # ---------------------------------------------------------- AI tasks
    def update(self, session, label, state, detail=""):
        with self.lock:
            if state != WAITING:
                # answered in the terminal: drop it so a button press doesn't go to it later
                for request in [r for r in self.pending if r["session"] == session]:
                    self.pending.remove(request)
                    request["done"].set()          # answer stays None
            if state == IDLE:
                self.tasks.pop(session, None)
            else:
                self.tasks[session] = {"label": label, "state": state, "detail": detail}
        log(f"task {label}: {state} {detail}".rstrip())

    def ask(self, session, label, detail, wait):
        """A task asks for permission. Waits for a button; 'timeout' = the terminal asks instead."""
        if not self.here:
            log(f"task {label} asks, but I'm away: the terminal asks instead")
            return "timeout"
        request = {"session": session, "label": label, "detail": detail,
                   "answer": None, "done": threading.Event()}
        with self.lock:
            self.pending.append(request)
        self.update(session, label, WAITING, detail)
        answered = request["done"].wait(wait)
        with self.lock:
            if request in self.pending:
                self.pending.remove(request)
        if not answered or request["answer"] is None:
            log(f"task {label}: no button pressed, the terminal asks instead")
            return "timeout"
        self.update(session, label, RUNNING)
        return request["answer"]

    def button(self, action):
        with self.lock:
            if not self.here:
                log(f"{action} button: ignored, keys are away")
                return
            if not self.pending:
                log(f"{action} button: nothing is waiting")
                return
            request = self.pending.pop(0)
            request["answer"] = "allow" if action == "approve" else "deny"
            request["done"].set()
        log(f"{action} button: {request['label']} -> {request['answer']}")

    # ---------------------------------------------------------- keys and touch
    def keys(self, change):
        if change == "start_off":                     # started without keys: wait quietly
            self.here = False
            log("no keys on the sensor: waiting for them")
        elif change == "on" and not self.here:
            self.here = True
            self.goodbye_until = 0.0
            self.restart_work()
            self.sound("hello")
            log("keys on: welcome back, work timer restarted")
        elif change == "off" and self.here:
            self.here = False
            with self.lock:                           # hand waiting requests back to the terminal
                for request in self.pending:
                    request["done"].set()
                self.pending.clear()
            self.goodbye_until = time.time() + 5
            self.reminding = False
            self.sound("chime")
            log("keys off: see you")

    def touch(self, pad):
        if not self.here:
            return
        self.sound(f"piano_{pad}")
        if self.reminding:
            self.snooze_until = time.time() + SNOOZE_MIN * 60
            self.reminding = False
            threading.Timer(0.6, self.sound, args=("snooze",)).start()   # after the piano note
            log(f"touch pad {pad}: {SNOOZE_MIN:g} more minutes")
        else:
            log(f"touch pad {pad}: working for {self.worked_seconds() / 60:.0f} min, no reminder yet")

    # ---------------------------------------------------------- break reminder
    def restart_work(self):
        self.work_start, self.snooze_until, self.reminding = time.time(), 0.0, False

    def usage(self, active_minutes):
        self.mac_minutes, self.mac_time = float(active_minutes), time.time()

    def worked_seconds(self):
        options = [time.time() - self.work_start]
        if self.mac_minutes is not None and time.time() - self.mac_time < 120:
            options.append(self.mac_minutes * 60)     # the Mac saw a 5-minute pause more recently
        return min(options)

    def tick(self):
        now = time.time()
        due = (self.here and now >= self.snooze_until and now >= self.focus_until
               and self.worked_seconds() >= BREAK_MIN * 60)
        if due and not self.reminding:
            self.reminding = True
            self.last_flutter = 0.0
            log("break reminder: time to stand up")
        elif not due and self.reminding:
            self.reminding = False
            log("break reminder: off")
        if self.reminding and now - self.last_flutter >= REMIND_EVERY:
            self.last_flutter = now
            self.sound("flutter")
        self.show_lights()

    def show_lights(self):
        with self.lock:
            states = {t["state"] for t in self.tasks.values()}
            if time.time() < self.goodbye_until:
                green, red = "on", "on"
            elif not self.here:
                green, red = "off", "off"
            elif self.pending:
                green, red = "pulse", "pulse"
            elif ERROR in states:
                green, red = "off", "on"
            elif self.reminding:
                green, red = "pulse", "off"
            elif RUNNING in states:
                green, red = "on", "off"
            else:
                green, red = "off", "off"
        self.hw.lights(green, red)

    # ---------------------------------------------------------- summaries
    def status(self):
        with self.lock:
            tasks = [dict(session=s, **t) for s, t in self.tasks.items()]
        counts = {s: sum(t["state"] == s for t in tasks) for s in (RUNNING, WAITING, ERROR)}
        return {"here": self.here, "tasks": tasks, "counts": counts,
                "worked_minutes": round(self.worked_seconds() / 60, 1), "reminding": self.reminding,
                "snoozed_for_min": max(0, round((self.snooze_until - time.time()) / 60, 1)),
                "focus_left_min": max(0, round((self.focus_until - time.time()) / 60, 1))}

    def summary(self):
        c = self.status()["counts"]
        if not any(c.values()):
            return "No AI tasks right now."
        parts = [f"{c[RUNNING]} running"] if c[RUNNING] else []
        if c[WAITING]:
            parts.append(f"{c[WAITING]} waiting for you")
        if c[ERROR]:
            parts.append(f"{c[ERROR]} stopped with an error")
        return ", ".join(parts) + "."


# ---------------------------------------------------------------- loops
def input_loop(board):
    while True:
        try:
            events = board.hw.poll()
        except OSError as e:                  # a loose Qwiic cable shouldn't stop Flutter
            log("input read failed:", e)
            events = []
        for kind, value in events:
            if kind == "button":
                board.button(value)
            elif kind == "keys":
                board.keys(value)
            elif kind == "touch":
                board.touch(value or 0)
        time.sleep(0.05)


def tick_loop(board):
    while True:
        try:
            board.tick()
        except OSError as e:
            log("lights failed:", e)
        time.sleep(0.5)


# ---------------------------------------------------------------- HTTP server
def make_handler(board):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _reply(self, code, data, text=False):
            body = (data if text else json.dumps(data)).encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/plain; charset=utf-8" if text else "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self, query):
            if TOKEN and TOKEN not in (self.headers.get("X-Flutter-Token"), query.get("token", [""])[0]):
                self._reply(403, {"error": "bad token"})
                return False
            return True

        def do_GET(self):
            url = urlparse(self.path)
            query = parse_qs(url.query)
            if not self._authorized(query):
                return
            if url.path == "/status":
                self._reply(200, board.status())
            elif url.path == "/command":                      # the Mac helper picks up sounds here
                self._reply(200, board.next_sound(float(query.get("wait", ["20"])[0])))
            elif url.path == "/shortcut/status":
                self._reply(200, board.summary(), text=True)
            elif url.path == "/shortcut/focus":
                minutes = float(query.get("minutes", ["25"])[0])
                board.focus_until = time.time() + minutes * 60
                log(f"focus for {minutes:g} min: no break reminder")
                self._reply(200, "Focus started.", text=True)
            else:
                self._reply(404, {"error": "not found"})

        def do_POST(self):
            url = urlparse(self.path)
            if not self._authorized(parse_qs(url.query)):
                return
            try:
                data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            except ValueError:
                self._reply(400, {"error": "bad json"})
                return
            session = data.get("session", "unknown")
            label = data.get("label", session[:8])
            if url.path == "/event":
                state = EVENT_STATE.get(data.get("event", ""))
                if state:
                    board.update(session, label, state, data.get("detail", ""))
                self._reply(200, {"ok": True})
            elif url.path == "/ask":
                wait = min(float(data.get("wait", 60)), 590)
                self._reply(200, {"decision": board.ask(session, label, data.get("detail", ""), wait)})
            elif url.path == "/check":                         # the hook asks whether to stop: never now
                self._reply(200, {"stop": False})
            elif url.path == "/usage":
                board.usage(data.get("active_minutes", 0))
                self._reply(200, {"ok": True})
            else:
                self._reply(404, {"error": "not found"})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sim", action="store_true", help="no hardware: type commands instead")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.sim:
        from hardware import SimHardware
        hw = SimHardware()
    else:
        from hardware import PiHardware
        hw = PiHardware()
    board = Board(hw)
    threading.Thread(target=input_loop, args=(board,), daemon=True).start()
    threading.Thread(target=tick_loop, args=(board,), daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", args.port), make_handler(board))
    log(f"Flutter listening on port {args.port}, sounds on: {SPEAKER}, break after {BREAK_MIN:g} min"
        + (" (token required)" if TOKEN else ""))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        hw.lights("off", "off")


if __name__ == "__main__":
    main()
