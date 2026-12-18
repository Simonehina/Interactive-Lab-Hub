"""Send one inert Flutter request from the Mac. No actual Claude command is run."""
import json
import sys
import time
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mac"))
from flutter_hook import pi_config, play, post


def trial():
    url, token = pi_config()
    if not url:
        raise SystemExit("Set the Pi address in ~/.flutter_pi or FLUTTER_PI_URL first.")
    request = urllib.request.Request(url + "/status", headers={"X-Flutter-Token": token})
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            state = json.load(response)
    except (OSError, ValueError):
        raise SystemExit("Flutter unavailable. Check the Pi address, token and Wi-Fi.")
    if not state.get("here"):
        raise SystemExit("Wait for the keys to register, then try again.")
    if state.get("tasks") or state.get("reminding"):
        raise SystemExit("Wait for a quiet session with no tasks or reminders.")
    base = {"session": "trial-" + uuid.uuid4().hex, "label": "Practice request"}
    start = time.monotonic()
    try:
        play("waiting")
        reply = post("/ask", dict(base, detail="Preview a sample card", wait=60), 65)
        elapsed = time.monotonic() - start
        decision = (reply or {}).get("decision")
        if decision not in ("allow", "deny", "timeout"):
            raise SystemExit("No valid reply. Discard this trial and check the connection.")
        print(f"Device response: {decision} ({elapsed:.1f} s round trip)")
    finally:
        if not post("/event", dict(base, event="SessionEnd"), 3):
            print("Could not confirm cleanup. Check Flutter before repeating.", file=sys.stderr)


if __name__ == "__main__":
    trial()
