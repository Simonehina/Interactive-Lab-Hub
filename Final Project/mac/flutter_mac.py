#!/usr/bin/env python3
"""Flutter - Mac helper. Keep it running in a terminal while you work:

    python3 flutter_mac.py

It does two things:
  1. Every 30 s it tells the Pi how long you have been using the Mac without a
     5-minute pause (keyboard / mouse idle time), so the butterfly knows when to
     remind you to move.
  2. When you press the joystick on the Pi, it brings that Claude Code terminal
     window to the front (Terminal or iTerm2). The first time, macOS asks whether
     Python may control Terminal: click OK.

Uses the same ~/.flutter_pi file as the hook.
"""
import json
import os
import re
import subprocess
import threading
import time
import urllib.request

BREAK_IDLE = 5 * 60     # this long without keyboard / mouse counts as a break
REPORT_EVERY = 30


def pi_config():
    url = os.environ.get("FLUTTER_PI_URL", "")
    token = os.environ.get("FLUTTER_TOKEN", "")
    path = os.path.expanduser("~/.flutter_pi")
    if not url and os.path.exists(path):
        lines = open(path).read().split()
        url = lines[0] if lines else ""
        token = lines[1] if len(lines) > 1 else token
    return url.rstrip("/"), token


def call(path, data=None, timeout=5):
    url, token = pi_config()
    request = urllib.request.Request(
        url + path, data=None if data is None else json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "X-Flutter-Token": token})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read() or b"{}")


def idle_seconds():
    out = subprocess.run(["ioreg", "-c", "IOHIDSystem"], capture_output=True, text=True).stdout
    match = re.search(r'"HIDIdleTime" = (\d+)', out)
    return int(match.group(1)) / 1e9 if match else 0.0


FOCUS_SCRIPT = '''
on run argv
  set wanted to item 1 of argv
  if application "Terminal" is running then
    tell application "Terminal"
      repeat with w in windows
        repeat with t in tabs of w
          if tty of t is wanted then
            set selected of t to true
            set index of w to 1
            activate
            return "Terminal"
          end if
        end repeat
      end repeat
    end tell
  end if
  if application "iTerm2" is running then
    tell application "iTerm2"
      repeat with w in windows
        repeat with t in tabs of w
          repeat with s in sessions of t
            if tty of s is wanted then
              select w
              select t
              activate
              return "iTerm2"
            end if
          end repeat
        end repeat
      end repeat
    end tell
  end if
  return "not found"
end run
'''


def focus(tty, label):
    if tty:
        result = subprocess.run(["osascript", "-", tty], input=FOCUS_SCRIPT,
                                capture_output=True, text=True).stdout.strip()
        if result and result != "not found":
            print(f"brought {label} to the front ({result})", flush=True)
            return
    print(f"couldn't find the window for {label}", flush=True)
    subprocess.run(["osascript", "-e",
                    f'display notification "Couldn\'t find the window for {label}" with title "Flutter"'])


def command_loop():
    while True:
        try:
            command = call("/command?wait=20", timeout=25)
        except OSError:
            time.sleep(5)
            continue
        if command.get("do") == "focus":
            focus(command.get("tty", ""), command.get("label", "the task"))


def main():
    url, _ = pi_config()
    if not url:
        raise SystemExit("Put the Pi address in ~/.flutter_pi first, e.g. http://192.168.1.123:8765")
    print("Flutter Mac helper talking to", url, flush=True)
    threading.Thread(target=command_loop, daemon=True).start()
    active_since = time.time()
    while True:
        idle = idle_seconds()
        now = time.time()
        if idle >= BREAK_IDLE:
            active_since = now                     # still away: the stretch starts when you return
        minutes = max(0.0, (now - active_since) / 60)
        try:
            call("/usage", {"active_minutes": round(minutes, 1), "idle_seconds": round(idle)})
        except OSError:
            print("Pi not reachable, retrying", flush=True)
        time.sleep(REPORT_EVERY)


if __name__ == "__main__":
    main()
