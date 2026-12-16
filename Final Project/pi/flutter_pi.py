"""Flutter - Pi side (main program).

Keeps track of the AI coding tasks on the Mac and connects them to the parts.

Final version (Dec 2026):
  screen + button lights  yellow = a task waits for approval, green = running, red = error
  green / red button      approve / reject the waiting task (screen buttons: top / bottom)
  key holder (APDS-9960)  keys in = I'm at my desk: hello sound, the work timer starts;
                          keys out = I'm away: wind chime, waiting requests go back to the terminal,
                          screen and lights sleep
  butterfly pad (MPR121)  a copper-foil butterfly: during a break reminder, touch = 10 more minutes;
                          otherwise touch shows how long I've been working
  focus pad (MPR121)      touch = 25 min focus (no break reminder), touch again = end focus
  speaker                 hello, wind chime, the "flutter" break reminder, taps (FLUTTER_SPEAKER below)
  NFC stickers            iPhone Shortcuts call /shortcut/focus, /shortcut/status, /shortcut/bedtime

Still works if plugged in (earlier versions): camera presence and gestures (gestures.py), joystick,
turning key lock (rotary encoder), servo butterfly wings.

Run on the Pi (Lab 2 environment):  bash ~/flutter/start.sh
Test on a laptop without hardware:   python flutter_pi.py --sim
"""
import argparse
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from butterfly import Butterfly

TOKEN = os.environ.get("FLUTTER_TOKEN", "")
REMINDER_ON = os.environ.get("FLUTTER_REMINDER", "1") == "1"   # break reminder; FLUTTER_REMINDER=0 turns it off
SPEAKER = os.environ.get("FLUTTER_SPEAKER", "mac")    # where Flutter's sounds play: "mac" = the speaker connected
                                                       # to the Mac (flutter_mac.py plays them), "pi" = a USB speaker
                                                       # on the Pi, "both" = both
FOCUS_MIN = float(os.environ.get("FLUTTER_FOCUS_MIN", 25))
REMIND_EVERY = 180                                     # seconds between reminder sounds
RUNNING, WAITING, ERROR, IDLE = "running", "waiting", "error", "idle"

# Hook event -> task state. Events not listed here are ignored.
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

COLORS = {WAITING: (255, 196, 0), ERROR: (220, 40, 40), RUNNING: (0, 160, 80)}
LOOK = {   # overall state -> background, text colour, title
    WAITING: ((255, 196, 0), (0, 0, 0), "APPROVE?"),
    ERROR: ((200, 30, 30), (255, 255, 255), "ERROR"),
    RUNNING: ((0, 130, 65), (255, 255, 255), "RUNNING"),
    IDLE: ((0, 0, 0), (150, 150, 150), "Flutter"),
    "focus": ((70, 40, 140), (255, 255, 255), "FOCUS"),
}
GESTURE_ACTION = {"thumbs_up": "approve", "thumbs_down": "stop", "middle_finger": "stop"}


def log(*args):
    print(time.strftime("%H:%M:%S"), *args, flush=True)


class Board:
    def __init__(self, hw):
        self.hw = hw
        self.lock = threading.RLock()
        self.tasks = {}          # session -> {"label", "state", "detail", "since", "tty"}
        self.pending = []        # waiting /ask requests, oldest first
        self.selected = None     # session picked with the joystick
        self.stop_flags = set()  # sessions to stop at their next step
        self.commands = []       # commands for the Mac helper (open a window)
        self.command_ready = threading.Condition(self.lock)
        self.mode = "on"         # "on", "away" (key turned off) or "bedtime"
        self.focus_until = 0.0
        self.flash = None        # (text, until): a short message on the screen
        self.butterfly = Butterfly(hw, log)
        self.last_remind_sound = 0.0

    def sound(self, name):
        if SPEAKER in ("pi", "both"):
            self.hw.play(name)
        if SPEAKER in ("mac", "both"):
            with self.lock:
                self.commands.append({"do": "play", "sound": name, "t": time.time()})
                self.command_ready.notify_all()

    # ---------------------------------------------------------- tasks
    def update(self, session, label, state, detail="", tty=""):
        with self.lock:
            if state != WAITING:
                # answered in the terminal: drop it so a button press doesn't go to it later
                for request in [r for r in self.pending if r["session"] == session]:
                    self.pending.remove(request)
                    request["done"].set()          # answer stays None
            if state == IDLE:
                self.tasks.pop(session, None)
                self.stop_flags.discard(session)
            else:
                old = self.tasks.get(session, {})
                self.tasks[session] = {"label": label, "state": state, "detail": detail,
                                       "since": old.get("since", time.time()),
                                       "tty": tty or old.get("tty", "")}
            if self.selected not in self.tasks:
                self.selected = None
            self.refresh()
        log(f"{label}: {state} {detail}".rstrip())

    def ask(self, session, label, detail, wait):
        if self.mode != "on":
            return "timeout"            # nobody is here: let the terminal ask
        request = {"session": session, "label": label, "detail": detail,
                   "answer": None, "done": threading.Event()}
        with self.lock:
            self.pending.append(request)
            self.flash = None
        self.update(session, label, WAITING, detail)
        answered = request["done"].wait(wait)
        with self.lock:
            if request in self.pending:
                self.pending.remove(request)
        if not answered:
            log(f"{label}: no answer within {wait:.0f} s, the terminal asks instead")
            return "timeout"
        if request["answer"] is None:
            log(f"{label}: answered in the terminal")
            return "timeout"
        self.update(session, label, RUNNING)
        return request["answer"]

    def act(self, action, source):
        """approve / reject / stop, from a button or a gesture."""
        with self.lock:
            if self.mode != "on":
                return
            waiting = [r for r in self.pending if r["session"] == self.selected] or self.pending
            if waiting:
                request = waiting[0]
                self.pending.remove(request)
                request["answer"] = {"approve": "allow", "reject": "deny", "stop": "stop"}[action]
                request["done"].set()
                log(f"{source} {action}: {request['label']} -> {request['answer']}")
                self._flash({"allow": "approved", "deny": "rejected", "stop": "stopping"}[request["answer"]])
                return
            if action == "stop":
                running = [s for s, t in self.tasks.items() if t["state"] == RUNNING]
                target = self.selected if self.selected in running else (running[-1] if running else None)
                if target:
                    self.stop_flags.add(target)
                    log(f"{source} stop: {self.tasks[target]['label']} stops at its next step")
                    self._flash("stopping")
                    return
            log(f"{source} {action}: nothing to do")

    def check_stop(self, session):
        with self.lock:
            if session in self.stop_flags:
                self.stop_flags.discard(session)
                return True
            return False

    def move(self, step):
        with self.lock:
            order = list(self.tasks)
            if not order:
                return
            i = order.index(self.selected) if self.selected in order else -1
            self.selected = order[(i + step) % len(order)] if i >= 0 else order[0 if step > 0 else -1]
            self.refresh()

    def open_selected(self):
        with self.lock:
            session = self.selected or next(iter(self.tasks), None)
            if not session:
                return
            task = self.tasks[session]
            self.commands.append({"do": "focus", "tty": task["tty"], "label": task["label"]})
            self.command_ready.notify_all()
            self._flash("opening " + task["label"])

    def next_command(self, wait):
        with self.lock:
            # a sound nobody picked up within 10 s is out of date (the Mac helper wasn't running)
            self.commands = [c for c in self.commands if time.time() - c.get("t", time.time()) < 10]
            if not self.commands:
                self.command_ready.wait(wait)
            return self.commands.pop(0) if self.commands else {}

    # ---------------------------------------------------------- modes
    def key(self, turn):
        """Keys into the holder (or the key lock turned on) / keys out (or turned off)."""
        if turn == "start_off":                 # Flutter started with no keys in the holder
            self.mode = "away"
            self.butterfly.set_enabled(False)
            self.hw.sleep()
            log("no keys in the holder: waiting for them")
            return
        if turn == "on":
            was_away = self.mode != "on"
            self.mode = "on"
            self.hw.wake()
            self.sound("hello")
            self.butterfly.restart()            # a new stretch of work starts now
            self.hw.wings_pattern("welcome")
            log("keys in: welcome" + (" back" if was_away else ""))
            self._flash("welcome back" if was_away else "hello")
        elif turn == "off" and self.mode == "on":
            self.mode = "away"
            with self.lock:                     # hand waiting requests back to the terminal
                for request in self.pending:
                    request["done"].set()
                self.pending.clear()
            self.butterfly.set_enabled(False)
            log("keys out: see you")
            threading.Thread(target=self._goodbye, daemon=True).start()

    def _goodbye(self):
        self.hw.all_on(True)
        self.sound("chime")
        for _ in range(50):                     # 5 s, cut short if the keys come straight back
            time.sleep(0.1)
            if self.mode == "on":
                return
        self.hw.all_on(False)
        if self.mode == "away":
            self.hw.sleep()

    def bedtime(self):
        self.mode = "bedtime"
        self.butterfly.set_enabled(False)
        self.hw.sleep()
        log("bedtime: screen and lights off")

    def wake(self):
        self.key("on")

    def focus(self, minutes):
        self.focus_until = time.time() + minutes * 60
        self.sound("focus_on")
        log(f"focus for {minutes:g} min")
        self.refresh()

    def touch(self, pad):
        """A copper-foil pad was touched: 'butterfly' or 'focus'."""
        if self.mode != "on":
            return
        if pad == "focus":
            if self.focus_until > time.time():
                self.focus_until = 0.0
                self.sound("focus_off")
                log("focus ended")
                self._flash("focus ended")
            else:
                self.focus(FOCUS_MIN)
            return
        if self.butterfly.state == "remind":
            self.butterfly.touch()               # 10 more minutes
            self.sound("tap")
            self._flash("10 more minutes")
        else:
            self.butterfly.touch()
            self.sound("tap")
            self._flash(f"working {self.butterfly.worked_seconds() / 60:.0f} min")

    def remind_tick(self):
        """While the break reminder is on, play the flutter sound now and then."""
        if self.butterfly.state == "remind" and self.mode == "on":
            if time.time() - self.last_remind_sound >= REMIND_EVERY:
                self.last_remind_sound = time.time()
                self.sound("flutter")
        else:
            self.last_remind_sound = 0.0

    # ---------------------------------------------------------- screen
    def _flash(self, text):
        self.flash = (text, time.time() + 1.5)
        self.refresh()

    def overall(self):
        states = {t["state"] for t in self.tasks.values()}
        for state in (WAITING, ERROR, RUNNING):
            if state in states:
                return state
        return IDLE

    def refresh(self):
        with self.lock:
            if self.mode != "on":
                return
            state = self.overall()
            focusing = self.focus_until > time.time()
            look = LOOK["focus"] if focusing and state in (RUNNING, IDLE) else LOOK[state]
            bg, fg, title = look
            if focusing and state in (RUNNING, IDLE):
                left = int(self.focus_until - time.time())
                title = f"FOCUS {left // 60}:{left % 60:02d}"
            rows, hint = [], ""
            if state == WAITING:
                request = next((r for r in self.pending if r["session"] == self.selected),
                               self.pending[0] if self.pending else None)
                task = request or next(t for t in self.tasks.values() if t["state"] == WAITING)
                rows = [(task["label"], None, False), (task["detail"], None, False)]
                hint = "green = yes   red = no"
            else:
                for session, task in self.tasks.items():
                    rows.append((f"{task['label']} {task['detail']}".strip(),
                                 COLORS.get(task["state"]), session == self.selected))
                if not rows:
                    rows = [("no AI tasks", None, False)]
                if self.butterfly.state == "remind":
                    hint = "stand up! (touch = +10)"
            if self.flash and self.flash[1] > time.time():
                hint = self.flash[0]
            self.hw.show({"title": title, "bg": bg, "fg": fg, "rows": rows, "hint": hint})
            self.hw.lights("focus" if focusing and state in (RUNNING, IDLE) else state)

    # ---------------------------------------------------------- summaries
    def status(self):
        with self.lock:
            tasks = [dict(session=s, **t) for s, t in self.tasks.items()]
            counts = {s: sum(t["state"] == s for t in tasks) for s in (RUNNING, WAITING, ERROR)}
            return {"mode": self.mode, "tasks": tasks, "counts": counts,
                    "focus_left_min": max(0, round((self.focus_until - time.time()) / 60, 1)),
                    "butterfly": self.butterfly.status()}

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
        except OSError as e:               # a loose Qwiic cable shouldn't stop Flutter
            log("input read failed:", e)
            events = []
        for kind, value in events:
            if kind == "button":
                board.act(value, "green button" if value == "approve" else "red button")
            elif kind == "screen":
                board.act(value, "screen button")
            elif kind == "joy" and board.mode == "on":
                board.move(-1 if value == "up" else 1) if value != "press" else board.open_selected()
            elif kind == "key":
                board.key(value)
            elif kind == "touch":
                board.touch(value or "butterfly")
        time.sleep(0.05)


def tick_loop(board):
    while True:
        board.butterfly.set_enabled(REMINDER_ON and board.mode == "on"
                                    and board.focus_until < time.time())
        board.butterfly.tick()
        board.remind_tick()
        board.refresh()
        time.sleep(1)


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
            path = url.path
            if path == "/status":
                self._reply(200, board.status())
            elif path == "/command":
                self._reply(200, board.next_command(float(query.get("wait", ["20"])[0])))
            elif path == "/shortcut/status":
                self._reply(200, board.summary(), text=True)
            elif path == "/shortcut/focus":
                board.focus(float(query.get("minutes", ["25"])[0]))
                self._reply(200, "Focus started.", text=True)
            elif path == "/shortcut/bedtime":
                board.bedtime()
                self._reply(200, "Good night.", text=True)
            elif path == "/shortcut/wake":
                board.wake()
                self._reply(200, "Good morning.", text=True)
            else:
                self._reply(404, {"error": "not found"})

        def do_POST(self):
            url = urlparse(self.path)
            if not self._authorized(parse_qs(url.query)):
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                self._reply(400, {"error": "bad json"})
                return
            path = url.path
            session = data.get("session", "unknown")
            label = data.get("label", session[:8])
            detail = data.get("detail", "")
            if path == "/event":
                state = EVENT_STATE.get(data.get("event", ""))
                if state:
                    board.update(session, label, state, detail, data.get("tty", ""))
                self._reply(200, {"ok": True})
            elif path == "/ask":
                wait = min(float(data.get("wait", 60)), 590)
                self._reply(200, {"decision": board.ask(session, label, detail, wait)})
            elif path == "/check":
                self._reply(200, {"stop": board.check_stop(session)})
            elif path == "/gesture":
                action = GESTURE_ACTION.get(data.get("gesture", ""))
                if action:
                    board.act(action, "gesture")
                self._reply(200, {"ok": True})
            elif path == "/presence":
                board.butterfly.presence(bool(data.get("present", True)))
                self._reply(200, {"ok": True})
            elif path == "/usage":
                board.butterfly.usage(data.get("active_minutes", 0))
                self._reply(200, {"ok": True})
            else:
                self._reply(404, {"error": "not found"})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sim", action="store_true", help="no hardware: print everything, type commands")
    parser.add_argument("--leds", action="store_true", help="also drive LEDs on GPIO 6/13/19")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    if args.sim:
        from hardware import SimHardware
        hw = SimHardware()
    else:
        from hardware import PiHardware
        hw = PiHardware(args.leds)
    board = Board(hw)
    board.refresh()
    threading.Thread(target=input_loop, args=(board,), daemon=True).start()
    threading.Thread(target=tick_loop, args=(board,), daemon=True).start()
    server = ThreadingHTTPServer(("0.0.0.0", args.port), make_handler(board))
    log(f"Flutter listening on port {args.port}" + (" (token required)" if TOKEN else ""))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        hw.off()


if __name__ == "__main__":
    main()
