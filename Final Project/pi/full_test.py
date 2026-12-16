"""Flutter - full test of every feature, run from the Mac while Flutter runs on the Pi.

    FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh          (on the Pi: reminder after 1 minute)
    python3 full_test.py http://192.168.1.123:8765       (on the Mac)

It tells you what to do at each step, waits until the Pi reacts, and prints PASS or FAIL.
Sounds can only be checked by ear: each step says what you should hear.
"""
import json
import sys
import threading
import time
import urllib.request

PI = (sys.argv[1] if len(sys.argv) > 1 else "http://192.168.1.123:8765").rstrip("/")
results = []


def call(path, data=None, timeout=10):
    request = urllib.request.Request(PI + path, data=None if data is None else json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read() or b"{}")


def status():
    return call("/status")


def wait_for(check, seconds):
    end = time.time() + seconds
    while time.time() < end:
        try:
            if check(status()):
                return True
        except OSError:
            pass
        time.sleep(0.3)
    return False


def step(n, title, todo, hear=""):
    print(f"\n=== {n}. {title}")
    print(f"    DO:   {todo}")
    if hear:
        print(f"    HEAR: {hear}")


def result(name, ok, note=""):
    results.append((name, ok))
    print(f"    {'PASS' if ok else 'FAIL'}  {name}{'  (' + note + ')' if note else ''}")


def ask(detail, wait):
    """Send a permission request in the background, like Claude Code does."""
    box = {}

    def run():
        try:
            box["answer"] = call("/ask", {"session": "fulltest", "label": "full test", "detail": detail,
                                          "wait": wait}, timeout=wait + 5).get("decision")
        except OSError as e:
            box["answer"] = f"error {e}"
    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    return thread, box


print("Flutter full test, talking to", PI)
s = status()
print("Pi status: keys", "on the sensor" if s["here"] else "AWAY", "| tasks", len(s["tasks"]))
if not s["here"]:
    print("Put the keys on the sensor first.")
    wait_for(lambda s: s["here"], 120)

call("/event", {"session": "fulltest", "label": "full test", "event": "UserPromptSubmit"})

step(1, "Approve with the green button", "both button lights pulse: press GREEN")
thread, box = ask("Bash: npm test", 90)
thread.join()
result("green approves", box.get("answer") == "allow", box.get("answer"))

step(2, "Reject with the red button", "both lights pulse again: press RED")
thread, box = ask("Bash: rm -rf build", 90)
thread.join()
result("red rejects", box.get("answer") == "deny", box.get("answer"))

step(3, "Error light", "just look: the RED light should be on for 5 seconds")
call("/event", {"session": "fulltest", "label": "full test", "event": "StopFailure", "detail": "test error"})
ok = wait_for(lambda s: s["counts"]["error"] == 1, 3)
time.sleep(5)
call("/event", {"session": "fulltest", "label": "full test", "event": "UserPromptSubmit"})
result("error state on the Pi", ok)

step(4, "Running light", "just look: the GREEN light should be on (steady) for 5 seconds")
ok = wait_for(lambda s: s["counts"]["running"] >= 1, 3)
time.sleep(5)
result("running state on the Pi", ok)

step(5, "Keys away", "take the keys OFF the sensor and keep them away",
     "wind chime; both lights on for 5 s, then off")
ok = wait_for(lambda s: not s["here"], 60)
result("keys off detected", ok)

step(6, "While away", "keep the keys away; press GREEN once (it should do nothing)")
started = time.time()
answer = call("/ask", {"session": "fulltest", "label": "full test", "detail": "x", "wait": 30}, timeout=35)
quick = time.time() - started < 3
result("request goes straight back to the terminal", answer.get("decision") == "timeout" and quick,
       f"{answer.get('decision')} after {time.time() - started:.1f} s")
time.sleep(6)

step(7, "Keys back", "put the keys back ON the sensor", "hello")
ok = wait_for(lambda s: s["here"], 60)
result("keys on detected, work timer restarted", ok and status()["worked_minutes"] < 1)

step(8, "Piano pads", "touch 3 DIFFERENT pads, one after another", "three different piano notes")
input("    press Enter here when you have touched them and heard the notes ")
heard = input("    did you hear three different notes? (y/n) ").strip().lower().startswith("y")
result("piano notes (by ear)", heard)

step(9, "Break reminder", "wait (up to about a minute) without touching anything",
     "the flutter sound; the green light pulses")
ok = wait_for(lambda s: s["reminding"], 100)
result("break reminder starts", ok, "is the Pi running with FLUTTER_BREAK_MIN=1?" if not ok else "")

step(10, "Snooze", "touch ANY pad once", "a piano note, then the snooze sound")
ok = wait_for(lambda s: not s["reminding"] and s["snoozed_for_min"] > 0, 60)
result("touch snoozes the reminder", ok)

call("/event", {"session": "fulltest", "label": "full test", "event": "Stop"})
print("\n=== Summary")
for name, ok in results:
    print(f"    {'PASS' if ok else 'FAIL'}  {name}")
print(f"\n{sum(ok for _, ok in results)} of {len(results)} passed.")
