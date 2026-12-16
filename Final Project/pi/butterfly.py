"""Flutter - the break reminder ("the butterfly").

    working for BREAK_AFTER minutes -> "remind": the flutter sound plays every few minutes, the screen
                                       says to stand up (and the wings flap, if the servo is fitted)
    keys back into the holder         -> a new stretch of work starts
    touch the copper butterfly while it reminds you -> 10 more minutes

How long you have been working is the shortest of:
  - the time since the keys went into the holder (or since Flutter started)
  - the Mac helper (flutter_mac.py): minutes of keyboard / mouse use without a 5-minute pause
  - the camera (gestures.py), if it runs: minutes since you last came back to the seat
For a demo, set FLUTTER_BREAK_MIN=1 to get the reminder after one minute.
"""
import os
import time

BREAK_AFTER = float(os.environ.get("FLUTTER_BREAK_MIN", 50)) * 60
SNOOZE = float(os.environ.get("FLUTTER_SNOOZE_MIN", 10)) * 60
AWAY_SECONDS = float(os.environ.get("FLUTTER_AWAY_SEC", 20))


class Butterfly:
    def __init__(self, hw, log):
        self.hw, self.log = hw, log
        now = time.time()
        self.work_start = now          # when the current stretch of work began
        self.mac_minutes, self.mac_time = None, 0.0
        self.camera = False            # has the camera ever reported?
        self.present, self.gone_since = True, None
        self.snooze_until = 0.0
        self.enabled = True
        self.state = "rest"

    # ---- inputs
    def usage(self, active_minutes):
        self.mac_minutes, self.mac_time = float(active_minutes), time.time()

    def presence(self, present):
        now = time.time()
        self.camera = True
        if not present and self.present:
            self.gone_since = now
        if present and not self.present:
            away = now - (self.gone_since or now)
            if away >= AWAY_SECONDS:            # that was a real break
                self.work_start, self.snooze_until = now, 0.0
                self.log(f"butterfly: back after {away / 60:.1f} min away")
                if self.enabled:
                    self.hw.wings_pattern("welcome")
            self.gone_since = None
        self.present = present

    def restart(self):
        """Keys went back into the holder: a new stretch of work."""
        self.work_start, self.snooze_until = time.time(), 0.0
        self._set("rest")

    def touch(self):
        if self.state == "remind":
            self.snooze_until = time.time() + SNOOZE
            self.log(f"butterfly: snoozed for {SNOOZE / 60:.0f} min")
            self.hw.wings_pattern("sad")
            self._set("rest")
        else:
            self.hw.wings_pattern("happy")

    def set_enabled(self, enabled):
        if enabled != self.enabled:
            self.enabled = enabled
            if not enabled:
                self._set("rest")

    # ---- called about once a second
    def worked_seconds(self):
        now = time.time()
        options = [now - self.work_start]
        if self.mac_minutes is not None and now - self.mac_time < 120:
            options.append(self.mac_minutes * 60)
        return min(options)

    def tick(self):
        now = time.time()
        away = (not self.present and self.gone_since is not None
                and now - self.gone_since >= AWAY_SECONDS)
        if not self.enabled or away:
            self._set("rest")
        elif self.worked_seconds() >= BREAK_AFTER and now >= self.snooze_until:
            self._set("remind")
        elif self.state == "remind":
            self._set("rest")

    def _set(self, state):
        if state != self.state:
            self.state = state
            self.log(f"butterfly: {state}")
            self.hw.wings_pattern(state)

    def status(self):
        return {"state": self.state, "worked_minutes": round(self.worked_seconds() / 60, 1),
                "present": self.present, "camera": self.camera,
                "snoozed_for_min": max(0, round((self.snooze_until - time.time()) / 60, 1))}
