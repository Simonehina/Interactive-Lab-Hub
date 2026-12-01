# Flutter: setup and use

## What each part does

| Part | Connection | What it does |
|---|---|---|
| Mini PiTFT screen | on the Pi | yellow = a task waits for approval, green = running, red = error, purple = focus |
| Green / red Qwiic buttons | Qwiic, 0x6E / 0x6F | approve / reject the waiting task; their lights follow the state |
| Screen's own buttons | GPIO 23 / 24 | backup approve / reject |
| Webcam (`gestures.py`) | USB | thumbs up = approve; thumbs down or middle finger = stop the task; sees whether you are in the seat |
| Joystick | Qwiic, 0x20 | up / down picks a task; press brings its terminal window to the front on the Mac |
| Rotary encoder = key lock | Qwiic, 0x36 | turn right = wake up; turn left = all lights 5 s, wind chime, power saving |
| MPR121 pad 0 = butterfly body | Qwiic, 0x5A | touch = 10 more minutes before the break reminder |
| Servo pHAT, servo on channel 0 | 0x40 | butterfly wings |
| USB speaker | USB | wind chime and hello sounds |
| LEDs (optional) | GPIO 6 / 13 / 19 through resistors | red / yellow / green, run with `--leds` |

Parts that aren't plugged in are skipped; the log lists what was found.

## First-time setup on the Pi

```bash
scp -r "Final Project/pi" pi@<pi-ip>:~/flutter                      # from the Mac
~/venv/bin/pip install adafruit-circuitpython-seesaw adafruit-circuitpython-servokit adafruit-circuitpython-mpr121
```

Both Qwiic buttons ship with address 0x6F. Once, with only the green button plugged in:

```bash
~/venv/bin/python ~/flutter/set_button_address.py
```

The camera program uses the Lab 5 environment (OpenCV + MediaPipe); `start.sh` finds it.

## Every time

On the Pi:

```bash
bash ~/flutter/start.sh
```

It stops the boot IP screen, starts `flutter_pi.py` and `gestures.py` in the background, and prints the log. For a quick demo of the break reminder: `FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh`.

On the Mac:

1. `~/.flutter_pi` holds the Pi's address, e.g. `http://192.168.1.123:8765` (update it when the IP changes).
2. The hooks from `../mac/settings_snippet.json` are in `~/.claude/settings.json` (replace `/path/to` with where this folder is).
3. Optional, for the butterfly and the joystick: `python3 ../mac/flutter_mac.py` in a terminal.
4. Use Claude Code as usual.

If the Pi is off, or nobody answers within 60 s, Claude Code asks in the terminal as usual.

NFC stickers: see `../mac/nfc_shortcuts.md`.

## Test without hardware

```bash
python flutter_pi.py --sim
```

Type `g` / `r` (buttons), `up` / `down` / `press` (joystick), `on` / `off` (key lock), `touch` (butterfly). Gestures and presence can be sent with curl:

```bash
curl -X POST -d '{"gesture":"thumbs_up"}' localhost:8765/gesture
```
