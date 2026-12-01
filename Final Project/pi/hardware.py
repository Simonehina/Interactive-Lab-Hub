"""Flutter - hardware parts. Every part is optional: whatever isn't plugged in is skipped.

Qwiic / I2C addresses
    0x6F red button, 0x6E green button (SparkFun Qwiic Button)
    0x20 joystick (SparkFun Qwiic Joystick)
    0x36 rotary encoder = key lock (Adafruit seesaw)
    0x5A touch sensor = butterfly body (MPR121, pad 0)
    0x40 Servo pHAT = butterfly wings (servo on channel 0)
SPI: Mini PiTFT screen. GPIO 23 / 24: the screen's own buttons (approve / reject).
Optional LEDs on GPIO 6 / 13 / 19 (red / yellow / green, each through a resistor).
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

WING_CHANNEL = 0
WING_OPEN, WING_CLOSED = 40, 120     # servo angles; tune once the butterfly is printed
WING_PULSE = (500, 2500)             # MS18 / 9g servo pulse range in microseconds (Lab 4)
TOUCH_PAD = 0


def log(*args):
    print(time.strftime("%H:%M:%S"), *args, flush=True)


# ---------------------------------------------------------------- sounds
def make_sounds():
    """Write a soft wind chime and a short 'hello' note as WAV files (no extra libraries)."""
    os.makedirs(SOUNDS, exist_ok=True)
    rate = 22050

    def write(name, notes, length):
        path = os.path.join(SOUNDS, name)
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
        peak = max(abs(s) for s in samples) or 1
        with wave.open(path, "w") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate)
            f.writeframes(b"".join(struct.pack("<h", int(s / peak * 20000)) for s in samples))

    chime = [(0.00, 1568, 2.2, 1.0), (0.35, 1975, 2.0, 0.8), (0.62, 1318, 2.4, 0.9),
             (0.95, 2349, 1.8, 0.7), (1.30, 1760, 2.0, 0.8), (1.70, 2093, 1.6, 0.6)]
    write("chime.wav", chime, 4.0)
    write("hello.wav", [(0.0, 1318, 4.0, 1.0), (0.18, 1975, 3.5, 0.8)], 1.5)


def play(name):
    path = os.path.join(SOUNDS, name + ".wav")
    if not os.path.exists(path):
        return
    env = dict(os.environ, XDG_RUNTIME_DIR=f"/run/user/{os.getuid()}")
    for cmd in (["paplay", path], ["aplay", "-q", path], ["afplay", path]):
        if shutil.which(cmd[0]):
            subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return


# ---------------------------------------------------------------- wings
class Wings(threading.Thread):
    """Runs the wing patterns: 'rest', 'remind', 'folded', and one-shots 'welcome', 'sad', 'happy'."""

    def __init__(self, set_angle):
        super().__init__(daemon=True)
        self.set_angle = set_angle      # function(angle or None); None lets the servo go limp
        self.pattern = "rest"
        self.oneshot = None
        self.wake = threading.Event()
        self.start()

    def set(self, pattern):
        if pattern in ("welcome", "sad", "happy"):
            self.oneshot = pattern
        else:
            self.pattern = pattern
        self.wake.set()

    def _move(self, start, end, seconds, steps=30):
        for i in range(1, steps + 1):
            self.set_angle(start + (end - start) * i / steps)
            time.sleep(seconds / steps)

    def run(self):
        held = None
        while True:
            if self.oneshot:
                shot, self.oneshot = self.oneshot, None
                if shot in ("welcome", "happy"):
                    for _ in range(3 if shot == "welcome" else 2):
                        self._move(WING_OPEN, WING_OPEN + 55, 0.18, 6)
                        self._move(WING_OPEN + 55, WING_OPEN, 0.18, 6)
                elif shot == "sad":
                    self._move(WING_OPEN, WING_CLOSED, 3.0)
                    time.sleep(2)
                    self._move(WING_CLOSED, WING_OPEN, 2.0)
                held = None
            if self.pattern == "remind":
                self._move(WING_OPEN, WING_OPEN + 40, 1.4, 20)
                self._move(WING_OPEN + 40, WING_OPEN, 1.4, 20)
                held = None
                continue
            target = WING_CLOSED if self.pattern == "folded" else WING_OPEN
            if held != target:
                self.set_angle(target)
                time.sleep(0.6)
                self.set_angle(None)          # stop holding: no buzzing while it rests
                held = target
            self.wake.wait(0.5)
            self.wake.clear()


# ---------------------------------------------------------------- simulated hardware
class SimHardware:
    """For testing on a laptop: prints everything, reads commands from the keyboard.

    g / r            green / red button       up / down / press   joystick
    thumbs / down / middle   camera gestures   on / off            key lock
    touch            touch the butterfly
    """

    def __init__(self):
        self.inputs = []
        self.shown = None
        self.asleep = False
        make_sounds()
        self.wings = Wings(lambda a: None)
        self._wing_pattern = None
        threading.Thread(target=self._read_keys, daemon=True).start()
        log("SIM mode. Commands: g r | up down press | on off | touch  (gestures go over HTTP)")

    def _read_keys(self):
        keys = {"g": ("button", "approve"), "r": ("button", "reject"),
                "up": ("joy", "up"), "down": ("joy", "down"), "press": ("joy", "press"),
                "on": ("key", "on"), "off": ("key", "off"), "touch": ("touch", None)}
        for line in sys.stdin:
            key = line.strip().lower()
            if key in keys:
                self.inputs.append(keys[key])

    def poll(self):
        out, self.inputs = self.inputs, []
        return out

    def show(self, view):
        text = f"SCREEN [{view['title']}] " + " | ".join(
            ("> " if sel else "") + row for row, _, sel in view["rows"]) + (
            f" | {view['hint']}" if view.get("hint") else "")
        if text != self.shown and not self.asleep:
            self.shown = text
            log(text)

    def lights(self, state):
        pass

    def all_on(self, on):
        log("ALL LIGHTS", "ON" if on else "off")

    def sleep(self):
        self.asleep = True
        log("SCREEN off (power saving)")

    def wake(self):
        self.asleep = False
        self.shown = None
        log("SCREEN on")

    def play(self, name):
        log(f"SOUND {name}")

    def wings_pattern(self, pattern):
        if pattern != self._wing_pattern or pattern in ("welcome", "sad", "happy"):
            self._wing_pattern = pattern
            log(f"WINGS {pattern}")

    def off(self):
        pass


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


class QwiicJoystick:
    """SparkFun Qwiic joystick: 10-bit X / Y, centre about 512, plus a click."""

    def __init__(self, i2c, address=0x20):
        from adafruit_bus_device.i2c_device import I2CDevice
        self.dev = I2CDevice(i2c, address)
        self.centered = True

    def _read(self, register, n):
        buf = bytearray(n)
        with self.dev:
            self.dev.write_then_readinto(bytes([register]), buf)
        return buf

    def poll(self):
        x_msb, x_lsb, y_msb, y_lsb, _, clicked = self._read(0x03, 6)
        y = ((y_msb << 8) | y_lsb) >> 6
        events = []
        if clicked:
            with self.dev:
                self.dev.write(bytes([0x08, 0]))
            events.append("press")
        if self.centered and abs(y - 512) > 300:
            events.append("up" if y < 512 else "down")   # swap here if up/down feel reversed
            self.centered = False
        elif abs(y - 512) < 150:
            self.centered = True
        return events


class PiHardware:
    def __init__(self, use_leds):
        import board
        import busio
        import digitalio
        make_sounds()
        self.asleep = False
        self.shown = None

        self.i2c = busio.I2C(board.SCL, board.SDA)
        while not self.i2c.try_lock():
            pass
        found = set(self.i2c.scan())
        self.i2c.unlock()
        log("I2C devices:", " ".join(hex(a) for a in sorted(found)) or "none")

        # Mini PiTFT, set up like Lab 2's screen_clock.py
        self.disp = None
        try:
            import adafruit_rgb_display.st7789 as st7789
            from PIL import Image, ImageDraw, ImageFont
            self.disp = st7789.ST7789(
                board.SPI(), cs=digitalio.DigitalInOut(board.D5),
                dc=digitalio.DigitalInOut(board.D25), rst=None, baudrate=64000000,
                width=135, height=240, x_offset=53, y_offset=40)
            self.backlight = digitalio.DigitalInOut(board.D22)
            self.backlight.switch_to_output(value=True)
            self.Image, self.ImageDraw = Image, ImageDraw
            try:
                self.big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
                self.small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
            except OSError:
                self.big, self.small = ImageFont.load_default(size=30), ImageFont.load_default(size=16)
        except Exception as e:
            log("screen: not available:", e)

        self.screen_buttons = {}
        for action, pin in (("approve", board.D23), ("reject", board.D24)):
            b = digitalio.DigitalInOut(pin)
            b.switch_to_input(pull=digitalio.Pull.UP)   # without the pull-up the pin floats and "presses" itself
            self.screen_buttons[action] = [b, True, 0.0]   # pin, was released, last press

        self.buttons = {}
        for action, addr in (("reject", 0x6F), ("approve", 0x6E)):
            if addr in found:
                self.buttons[action] = QwiicButton(self.i2c, addr)
            else:
                log(f"{action} button ({hex(addr)}): not plugged in")

        self.joystick = QwiicJoystick(self.i2c) if 0x20 in found else None

        self.encoder, self.key_ref = None, 0
        if 0x36 in found:
            from adafruit_seesaw import rotaryio, seesaw
            self.encoder = rotaryio.IncrementalEncoder(seesaw.Seesaw(self.i2c, 0x36))
            self.key_ref = -self.encoder.position

        self.touch, self.touched = None, False
        if 0x5A in found:
            import adafruit_mpr121
            self.touch = adafruit_mpr121.MPR121(self.i2c)

        servo = None
        if 0x40 in found:
            from adafruit_servokit import ServoKit
            servo = ServoKit(channels=16, i2c=self.i2c).servo[WING_CHANNEL]
            servo.set_pulse_width_range(*WING_PULSE)

        def set_angle(angle):
            if servo is not None:
                servo.angle = None if angle is None else max(0, min(180, angle))
        self.wings = Wings(set_angle)
        self._wing_pattern = None

        self.leds = {}
        if use_leds:
            for name, pin in (("red", board.D6), ("yellow", board.D13), ("green", board.D19)):
                led = digitalio.DigitalInOut(pin)
                led.switch_to_output(value=False)
                self.leds[name] = led

        parts = {"screen": self.disp, "joystick": self.joystick, "key lock": self.encoder,
                 "touch": self.touch, "wings servo": servo}
        log("parts:", ", ".join(f"{k} {'ok' if v is not None else 'missing'}" for k, v in parts.items()))

    # ---- inputs
    def poll(self):
        events = []
        for action, button in self.buttons.items():
            if button.clicked():
                events.append(("button", action))
        now = time.time()
        for action, entry in self.screen_buttons.items():
            pressed = not entry[0].value
            if pressed and entry[1] and now - entry[2] > 0.5:   # 0.5 s debounce
                events.append(("screen", action))
                entry[2] = now
            entry[1] = not pressed
        if self.joystick:
            events += [("joy", e) for e in self.joystick.poll()]
        if self.encoder:
            turned = -self.encoder.position - self.key_ref   # clockwise = positive
            if turned >= 2:
                events.append(("key", "on"))
                self.key_ref = -self.encoder.position
            elif turned <= -2:
                events.append(("key", "off"))
                self.key_ref = -self.encoder.position
        if self.touch:
            now = self.touch[TOUCH_PAD].value
            if now and not self.touched:
                events.append(("touch", None))
            self.touched = now
        return events

    # ---- outputs
    def show(self, view):
        if self.asleep or not self.disp:
            return
        key = repr(view)
        if key == self.shown:
            return
        self.shown = key
        image = self.Image.new("RGB", (240, 135), view["bg"])
        draw = self.ImageDraw.Draw(image)
        draw.text((8, 2), view["title"], font=self.big, fill=view["fg"])
        y = 40
        for text, dot, selected in view["rows"][:4]:
            if selected:
                draw.rectangle((2, y, 237, y + 19), outline=view["fg"])
            if dot:
                draw.ellipse((8, y + 5, 18, y + 15), fill=dot, outline=view["fg"])
            draw.text((24 if dot else 8, y), text[:24], font=self.small, fill=view["fg"])
            y += 21
        if view.get("hint"):
            draw.text((8, 116), view["hint"][:28], font=self.small, fill=view["fg"])
        self.disp.image(image, 90)

    def lights(self, state):
        modes = {"waiting": ("pulse", "pulse"), "error": ("on", "off"),
                 "running": ("off", "on"), "idle": ("off", "off"), "focus": ("off", "off")}
        red, green = modes.get(state, ("off", "off"))
        if self.asleep:
            red = green = "off"
        if "reject" in self.buttons:
            self.buttons["reject"].light(red)
        if "approve" in self.buttons:
            self.buttons["approve"].light(green)
        for name, led in self.leds.items():
            led.value = not self.asleep and {"red": "error", "yellow": "waiting", "green": "running"}[name] == state

    def all_on(self, on):
        for button in self.buttons.values():
            button.light("on" if on else "off")
        for led in self.leds.values():
            led.value = on
        if on and self.disp:
            self.asleep = False
            self.backlight.value = True
            self.shown = None
            self.show({"title": "Bye!", "bg": (255, 255, 255), "fg": (0, 0, 0),
                       "rows": [("see you soon", None, False)], "hint": ""})

    def sleep(self):
        self.asleep = True
        if self.disp:
            self.disp.image(self.Image.new("RGB", (240, 135)), 90)
            self.backlight.value = False
        self.lights("idle")

    def wake(self):
        self.asleep = False
        self.shown = None
        if self.disp:
            self.backlight.value = True

    def play(self, name):
        play(name)

    def wings_pattern(self, pattern):
        if pattern != self._wing_pattern or pattern in ("welcome", "sad", "happy"):
            self._wing_pattern = pattern
            self.wings.set(pattern)

    def off(self):
        self.lights("idle")
        if self.disp:
            self.disp.image(self.Image.new("RGB", (240, 135)), 90)
