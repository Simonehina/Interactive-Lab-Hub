#!/usr/bin/env python3
"""Flutter - Mac side. A Claude Code hook that reports task events to the Pi.

Claude Code runs this script on each hook event and passes the event as JSON on
stdin.
  - Most events: tell the Pi what happened (running / waiting / done / error).
  - PermissionRequest: wait for the green / red button on the Pi and answer the
    request with it.
  - PreToolUse: nothing in the final version (the earlier version stopped a task
    with a camera gesture here), so no extra network call before every tool.
If the Pi can't be reached or nobody answers in time, the hook prints nothing and
Claude Code carries on as usual (the normal prompt appears in the terminal).
FLUTTER_QUIET=1 turns the hook off, e.g. for the nightly notes digest (flutter_notes.py).

Where the Pi is: set FLUTTER_PI_URL (e.g. http://192.168.1.123:8765), or put the
URL on the first line of ~/.flutter_pi. An optional second line is the token
(same as FLUTTER_TOKEN on the Pi).
"""
import json
import os
import subprocess
import sys
import urllib.request

ASK_WAIT = int(os.environ.get("FLUTTER_ASK_WAIT", 60))   # seconds to wait for an answer on the Pi

# Sounds on the Mac (play through whatever output is selected, e.g. the Bluetooth speaker).
# Put your own files in mac/sounds/ named done*.*, waiting*.*, error*.* to replace these.
# FLUTTER_SOUND=0 turns them off.
SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
SYSTEM = "/System/Library/Sounds/"
DEFAULT_SOUNDS = {
    "done": [SYSTEM + n + ".aiff" for n in ("Glass", "Hero", "Purr", "Submarine", "Bottle")],
    "waiting": [SYSTEM + "Ping.aiff"],
    "error": [SYSTEM + "Basso.aiff"],
}


def play(kind, key=""):
    """Play a sound without waiting. 'done' picks one per project, so tasks sound different."""
    if os.environ.get("FLUTTER_SOUND", "1") == "0":
        return
    files = []
    if os.path.isdir(SOUND_DIR):
        files = sorted(os.path.join(SOUND_DIR, f) for f in os.listdir(SOUND_DIR)
                       if f.lower().startswith(kind))
    files = files or DEFAULT_SOUNDS[kind]
    path = files[sum(map(ord, key)) % len(files)]
    try:
        subprocess.Popen(["afplay", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    except OSError:
        pass


def pi_config():
    url = os.environ.get("FLUTTER_PI_URL", "")
    token = os.environ.get("FLUTTER_TOKEN", "")
    path = os.path.expanduser("~/.flutter_pi")
    if not url and os.path.exists(path):
        lines = open(path).read().split()
        url = lines[0] if lines else ""
        token = lines[1] if len(lines) > 1 else token
    return url.rstrip("/"), token


def post(path, data, timeout):
    url, token = pi_config()
    if not url:
        return None
    request = urllib.request.Request(
        url + path, data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "X-Flutter-Token": token})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read() or b"{}")
    except (OSError, ValueError):
        return None   # Pi off, wrong address, or timeout: never break Claude Code


def terminal_tty():
    """The terminal this Claude Code runs in (the earlier version's joystick brought it to the front)."""
    try:
        tty = subprocess.run(["ps", "-o", "tty=", "-p", str(os.getpid())],
                             capture_output=True, text=True, timeout=2).stdout.strip()
    except OSError:
        return ""
    return "" if not tty or tty.startswith("?") else "/dev/" + tty


def describe(tool, tool_input):
    """A short line for the Pi's log and desk web page, e.g. 'Bash: npm test'."""
    if tool == "Bash":
        what = tool_input.get("command", "")
    elif "file_path" in tool_input:
        what = os.path.basename(tool_input["file_path"])
    else:
        what = ""
    what = " ".join(what.split())
    return f"{tool}: {what[:40]}" if what else tool


def main():
    if os.environ.get("FLUTTER_QUIET") == "1":
        return
    event = json.load(sys.stdin)
    name = event.get("hook_event_name", "")
    session = event.get("session_id", "unknown")
    label = f"{os.path.basename(event.get('cwd', '')) or 'task'} {session[:4]}"
    base = {"session": session, "label": label}

    if name == "PreToolUse":
        return   # the earlier version asked the Pi here whether a gesture stopped the task

    if name == "PermissionRequest":
        play("waiting")
        detail = describe(event.get("tool_name", ""), event.get("tool_input", {}))
        answer = post("/ask", dict(base, detail=detail, wait=ASK_WAIT), ASK_WAIT + 5)
        decision = (answer or {}).get("decision")
        if decision == "allow":
            result = {"behavior": "allow"}
        elif decision == "deny":
            result = {"behavior": "deny", "message": "Rejected with the red button on Flutter."}
        elif decision == "stop":
            result = {"behavior": "deny", "message": "Stopped with a gesture on Flutter.",
                      "interrupt": True}
        else:
            return   # no answer: Claude Code shows the normal prompt
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PermissionRequest", "decision": result}}))
        return

    data = dict(base)
    if name == "Notification":
        name = f"Notification:{event.get('notification_type', '')}"
    if name == "StopFailure":
        data["detail"] = event.get("error", "")
    if name == "UserPromptSubmit":
        data["tty"] = terminal_tty()
    data["event"] = name
    if name == "Stop":
        play("done", os.path.basename(event.get("cwd", "")))
    elif name == "StopFailure":
        play("error")
    post("/event", data, 2)


if __name__ == "__main__":
    main()
