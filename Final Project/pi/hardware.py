"""Flutter - hardware (final version). Every part is optional: whatever isn't plugged in is skipped.

Qwiic / I2C
    0x6F red button, 0x6E green button (SparkFun Qwiic Button): reject / approve; their lights show the state
    0x39 APDS-9960 proximity sensor, facing up: keys lying on it = at my desk, no keys = away
    0x5A MPR121 touch sensor: every pad does the same thing (the butterfly), each with its own piano note
Speaker: on the Mac (played by mac/flutter_mac.py) or a USB speaker on the Pi, see FLUTTER_SPEAKER.
No screen: the button lights and the sounds are the feedback.

The earlier version (screen, joystick, rotary encoder, servo wings, camera) is in earlier_version/.
"""
import math
import os
import shutil
import struct
import subprocess
import sys
import threading
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
SOUNDS = os.path.join(HERE, "sounds")

KEY_ON, KEY_OFF = 100, 60            # APDS-9960 proximity (0-255): at least KEY_ON = keys on the sensor,
                                     # at most KEY_OFF = no keys. Measured Dec 16: keys 150-255, none 28-38.
KEY_ON_SEC, KEY_OFF_SEC = 1.0, 3.0   # how long a reading must last before it counts
TOUCH_GAP = 0.15                     # seconds: a pad touched again sooner than this counts once
# One piano note per MPR121 pad, from a pentatonic scale so any pads played together sound good
PIANO = [262, 294, 330, 392, 440, 523, 587, 659, 784, 880, 1047, 1175]   # C4 D4 E4 G4 A4 C5 ... D6


def log(*args):
    print(time.strftime("%H:%M:%S"), *args, flush=True)


# ---------------------------------------------------------------- sounds
def make_sounds(folder=None):
    """Write the sounds as WAV files with plain Python (no extra libraries).

    hello    keys on the sensor            chime    keys taken away (a wind chime by the door)
    flutter  time for a break              tap      a touch when there is nothing to answer
    snooze   a touch during a break reminder: ten more minutes
    notes    after the hello: last night's class notes are ready (open /notes, or tap the NFC sticker)
    piano_0 ... piano_11   one piano note per touch pad
    """
    folder = folder or SOUNDS
    os.makedirs(folder, exist_ok=True)
    rate = 22050

    def write(name, notes, length):
        path = os.path.join(folder, name + ".wav")
        if os.path.exists(path):
            return
        samples = [0.0] * int(rate * length)
        for start, freq, decay, loud in notes:
            first = int(start * rate)
            for i in range(first, len(samples)):
                t = (i - first) / rate
                env = loud * math.exp(-t * decay)
                if env < 0.001:
                    break
                samples[i] += env * (math.sin(2 * math.pi * freq * t)
                                     + 0.3 * math.sin(2 * math.pi * freq * 2.76 * t))
        save(path, samples)

    def save(path, samples):
        peak = max(abs(s) for s in samples) or 1
        with wave.open(path, "w") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate)
            f.writeframes(b"".join(struct.pack("<h", int(s / peak * 30000)) for s in samples))

    def piano(name, freq, length=1.6):
        """A simple piano-like note: a quick hammer attack, then overtones that die away faster."""
        path = os.path.join(folder, name + ".wav")
        if os.path.exists(path):
            return
        samples = []
        for i in range(int(rate * length)):
            t = i / rate
            attack = min(1.0, t / 0.004)
            v = 0.0
            for k, amp in enumerate((1.0, 0.55, 0.3, 0.18, 0.1, 0.06), start=1):
                f = freq * k * (1 + 0.0004 * k * k)           # piano strings are slightly out of tune upward
                v += amp * math.exp(-t * (1.6 + 1.1 * k)) * math.sin(2 * math.pi * f * t)
            samples.append(attack * v)
        save(path, samples)

    write("chime", [(0.00, 1568, 2.2, 1.0), (0.35, 1975, 2.0, 0.8), (0.62, 1318, 2.4, 0.9),
                    (0.95, 2349, 1.8, 0.7), (1.30, 1760, 2.0, 0.8), (1.70, 2093, 1.6, 0.6)], 4.0)
    write("hello", [(0.0, 1318, 4.0, 1.0), (0.18, 1975, 3.5, 0.8)], 1.5)
    flutter = [(i * 0.07, (2093, 2349, 2637, 2349)[i % 4], 9.0, 0.6 + 0.4 * math.sin(i / 3)) for i in range(18)]
    write("flutter", flutter + [(1.4, 1568, 2.5, 0.9), (1.75, 2093, 2.2, 0.7)], 3.2)
    write("tap", [(0.0, 2637, 14.0, 1.0)], 0.4)
    write("snooze", [(0.0, 1760, 6.0, 1.0), (0.15, 1318, 5.0, 0.8)], 1.0)
    write("notes", [(0.0, 1047, 5.0, 0.8), (0.16, 1318, 5.0, 0.8), (0.32, 1568, 4.0, 0.9),
                    (0.55, 2093, 3.0, 0.7)], 1.8)
    for pad, freq in enumerate(PIANO):
        piano(f"piano_{pad}", freq)


VOLUME = int(os.environ.get("FLUTTER_VOLUME", 15))   # Pi speaker volume in percent


def play(name):
    path = os.path.join(SOUNDS, name + ".wav")
    if not os.path.exists(path):
        return
    env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}")
    if shutil.which("pactl") and shutil.which("paplay"):
        # set the volume before every sound: a USB speaker that is plugged in again comes back at 100%
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{VOLUME}%"], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=2)
    for cmd in (["paplay", path], ["aplay", "-q", path], ["afplay", path]):
        if shutil.which(cmd[0]):
            subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return


# ---------------------------------------------------------------- keys
class KeyHolder:
    """Turns proximity readings into keys 'on' / 'off'. A reading has to last a moment, so a hand
    passing over the sensor doesn't count. The first steady reading after start-up: keys already
    there = nothing happens, no keys = 'start_off' (Flutter waits quietly for the keys)."""

    def __init__(self):
        self.state = None            # None (not known yet), "on" or "off"
        self.candidate, self.since = None, 0.0

    def update(self, proximity, now=None):
        now = time.time() if now is None else now
        if proximity >= KEY_ON:
            seen = "on"
        elif proximity <= KEY_OFF:
            seen = "off"
        else:
            seen = self.state        # in between: keep what we had
        if seen is None or seen == self.state:
            self.candidate = None
            return None
        if seen != self.candidate:
            self.candidate, self.since = seen, now
            return None
        if now - self.since < (KEY_ON_SEC if seen == "on" else KEY_OFF_SEC):
            return None
        first = self.state is None
        self.state, self.candidate = seen, None
        if first:
            log(f"keys {'on the sensor' if seen == 'on' else 'not there'} at start")
            return "start_off" if seen == "off" else None
        return seen


# ---------------------------------------------------------------- simulated hardware
class SimHardware:
    """For testing on a laptop. Type a command and press Enter:

    g / r      green / red button        on / off   put the keys on the sensor / take them away
    t0 ... t11 touch an MPR121 pad (t = pad 0)
    """

    def __init__(self):
        self.inputs = []
        self.light_state = None
        make_sounds()
        threading.Thread(target=self._read_keys, daemon=True).start()
        log("SIM mode. Commands: g r | on off | t t0..t11")

    def _read_keys(self):
        keys = {"g": ("button", "approve"), "r": ("button", "reject"),
                "on": ("keys", "on"), "off": ("keys", "off"), "t": ("touch", 0)}
        keys.update({f"t{pad}": ("touch", pad) for pad in range(12)})
        for line in sys.stdin:
            key = line.strip().lower()
            if key in keys:
                self.inputs.append(keys[key])

    def poll(self):
        out, self.inputs = self.inputs, []
        return out

    def lights(self, green, red):
        if (green, red) != self.light_state:
            self.light_state = (green, red)
            log(f"LIGHTS green={green} red={red}")

    def play(self, name):
        log(f"SOUND {name} (on the Pi)")


# ---------------------------------------------------------------- Raspberry Pi hardware
class QwiicButton:
    """SparkFun Qwiic button through raw registers, like Lab 2's button_device.py."""
    STATUS, BRIGHTNESS, GRANULARITY, CYCLE, OFF_TIME = 0x03, 0x19, 0x1A, 0x1B, 0x1D

    def __init__(self, i2c, address):
        from adafruit_bus_device.i2c_device import I2CDevice
        self.dev = I2CDevice(i2c, address)
        self.mode = None
        self.write(self.STATUS, 0)
        self.light("off")

    def write(self, register, value, n_bytes=1):
        with self.dev:
            self.dev.write(bytes([register]) + value.to_bytes(n_bytes, "little"))

    def read(self, register):
        buf = bytearray(1)
        with self.dev:
            self.dev.write_then_readinto(bytes([register]), buf)
        return buf[0]

    def light(self, mode):
        """'off', 'on' or 'pulse'."""
        if mode == self.mode:
            return
        self.mode = mode
        self.write(self.GRANULARITY, 1)
        self.write(self.CYCLE, 1000 if mode == "pulse" else 0, 2)
        self.write(self.OFF_TIME, 300 if mode == "pulse" else 0, 2)
        self.write(self.BRIGHTNESS, 0 if mode == "off" else 255)

    def clicked(self):
        if self.read(self.STATUS) & 0x02:
            self.write(self.STATUS, 0)
            return True
        return False


class PiHardware:
    def __init__(self):
        import board
        import busio
        make_sounds()
        self.i2c = busio.I2C(board.SCL, board.SDA)
        while not self.i2c.try_lock():
            pass
        found = set(self.i2c.scan())
        self.i2c.unlock()
        log("I2C devices:", " ".join(hex(a) for a in sorted(found)) or "none")

        self.buttons = {}
        for action, addr in (("reject", 0x6F), ("approve", 0x6E)):
            if addr in found:
                self.buttons[action] = QwiicButton(self.i2c, addr)

        self.touch, self.was_touched, self.last_touch = None, 0, [0.0] * 12
        if 0x5A in found:
            import adafruit_mpr121
            self.touch = adafruit_mpr121.MPR121(self.i2c)

        self.key_sensor, self.keys = None, KeyHolder()
        if 0x39 in found:
            from adafruit_apds9960.apds9960 import APDS9960
            self.key_sensor = APDS9960(self.i2c)
            self.key_sensor.enable_proximity = True

        parts = {"green button": "approve" in self.buttons, "red button": "reject" in self.buttons,
                 "key sensor (APDS-9960)": self.key_sensor is not None,
                 "touch (MPR121)": self.touch is not None}
        log("parts:", ", ".join(f"{k} {'ok' if v else 'MISSING'}" for k, v in parts.items()))

    def poll(self):
        events = []
        for action, button in self.buttons.items():
            if button.clicked():
                events.append(("button", action))
        if self.touch:
            touched = self.touch.touched()               # one bit per pad
            now = time.time()
            for pad in range(12):
                bit = 1 << pad
                if touched & bit and not self.was_touched & bit and now - self.last_touch[pad] > TOUCH_GAP:
                    events.append(("touch", pad))
                    self.last_touch[pad] = now
            self.was_touched = touched
        if self.key_sensor:
            change = self.keys.update(self.key_sensor.proximity)
            if change:
                events.append(("keys", change))
        return events

    def lights(self, green, red):
        if "approve" in self.buttons:
            self.buttons["approve"].light(green)
        if "reject" in self.buttons:
            self.buttons["reject"].light(red)

    def play(self, name):
        play(name)
