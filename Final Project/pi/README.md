# Flutter: setup and use

## What each part does (final version)

| Part | Connection | What it does |
|---|---|---|
| Mini PiTFT screen | on the Pi | yellow = a task waits for approval, green = running, red = error, purple = focus; shows "stand up!" during a break reminder |
| Green / red Qwiic buttons | Qwiic, 0x6E / 0x6F | approve / reject the waiting task; their lights follow the state |
| Screen's own buttons | GPIO 23 / 24 | backup approve / reject |
| APDS-9960 at the bottom of the key holder, facing up | Qwiic, 0x39 | keys in = at my desk (hello sound, work timer restarts); keys out for 3 s = away (wind chime, waiting requests go back to the terminal, screen sleeps). `KEY_ON` / `KEY_OFF` in `hardware.py` set the thresholds; tune them with `key_test.py` |
| MPR121 with copper-foil pads | Qwiic, 0x5A | pad 0 = the copper butterfly: during a break reminder, touch = 10 more minutes; otherwise it shows how long you've worked. Pad 1 = focus: touch = 25 min without reminders, touch again = end |
| Speaker | on the Mac (default) or USB on the Pi | hello, wind chime, the flutter break reminder, taps, focus on / off. `FLUTTER_SPEAKER=mac` (default, played by `mac/flutter_mac.py`), `pi` or `both` |

Still supported if plugged in (earlier versions): joystick 0x20 (pick a task), rotary encoder 0x36 (turning key lock), Servo pHAT 0x40 (butterfly wings), webcam (`gestures.py`), LEDs on GPIO 6 / 13 / 19 with `--leds`.

Parts that aren't plugged in are skipped; the log lists what was found.

Settings (environment variables for `start.sh`): `FLUTTER_BREAK_MIN` (minutes before the break reminder, default 50), `FLUTTER_FOCUS_MIN` (default 25), `FLUTTER_SPEAKER`, `FLUTTER_REMINDER=0` (no break reminder).

## First-time setup on the Pi

```bash
scp -r FinalProject/pi pi@<pi-ip>:~/flutter                       # from the Mac
~/venv/bin/pip install adafruit-circuitpython-mpr121 adafruit-circuitpython-apds9960
# only for the older parts: adafruit-circuitpython-seesaw adafruit-circuitpython-servokit
```

Both Qwiic buttons ship with address 0x6F. Once, with only the green button plugged in:

```bash
~/venv/bin/python ~/flutter/set_button_address.py
```

Tune the key holder once: run `~/venv/bin/python ~/flutter/key_test.py`, put the keys in and take them out, and set `KEY_ON` a bit below the "keys in" number and `KEY_OFF` a bit above the "keys out" number in `hardware.py`.

The camera program (older version) uses the Lab 5 environment (OpenCV + MediaPipe); `start.sh` finds it if it is there.

## Every time

On the Pi:

```bash
bash ~/flutter/start.sh
```

It stops the boot IP screen, starts `flutter_pi.py` and `gestures.py` in the background, and prints the log. For a quick demo of the break reminder: `FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh`.

On the Mac:

1. `~/.flutter_pi` holds the Pi's address, e.g. `http://192.168.1.123:8765` (update it when the IP changes).
2. The hooks from `../mac/settings_snippet.json` are in `~/.claude/settings.json`.
3. `python3 ../mac/flutter_mac.py` in a terminal: plays Flutter's sounds on the Mac's speaker and reports computer use for the break reminder.
4. Use Claude Code as usual.

If the Pi is off, or nobody answers within 60 s, Claude Code asks in the terminal as usual.

NFC stickers: see `../mac/nfc_shortcuts.md`.

## Test without hardware

```bash
python flutter_pi.py --sim
```

Type `g` / `r` (buttons), `in` / `out` (keys into / out of the holder), `touch` (copper butterfly), `focus` (focus pad), `up` / `down` / `press` (joystick). Add `FLUTTER_BREAK_MIN=0.2` to see the break reminder after 12 seconds. Gestures and presence can be sent with curl:

```bash
curl -X POST -d '{"gesture":"thumbs_up"}' localhost:8765/gesture
```
