# Flutter: setup and use (final version)

## What each part does

| Part | Connection | What it does |
|---|---|---|
| Green / red Qwiic buttons | Qwiic, 0x6E / 0x6F | approve / reject the task that waits for me |
| Button lights | (in the buttons) | both pulse = a task waits for me; red on = a task stopped with an error; green on = tasks are running; green pulses = time for a break; both on for 5 s = goodbye |
| APDS-9960 distance sensor, facing up | Qwiic, 0x39 | keys lying on it = I'm at my desk (hello sound, work timer restarts); keys gone for 3 s = I'm away (wind chime, a waiting request goes back to the terminal, buttons stop answering) |
| MPR121 touch sensor | Qwiic, 0x5A | touching **any** pad does the same thing: each pad plays its own note, and during a reminder any pad also adds ten minutes |
| Speaker | USB on the Pi (default), Mac or both | hello, wind chime, the flutter break reminder, touch sounds, and a short "notes" sound after the hello when last night's class notes are ready |
| Web pages (added Dec 18) | Wi-Fi, port 8765 | `/` the desk page: the same state in words, which request is waiting and what each light means; `/notes` last night's class-notes digest |

There is no screen in the final version: the button lights and the sounds are the feedback. Parts that aren't plugged in are skipped; the log lists what was found. The earlier version (screen, joystick, rotary encoder, servo butterfly, camera) is kept in `earlier_version/`.

Settings (environment variables for `start.sh`):

| Variable | Default | Meaning |
|---|---|---|
| `FLUTTER_BREAK_MIN` | 50 | minutes of work before the break reminder |
| `FLUTTER_SNOOZE_MIN` | 10 | minutes a touch adds |
| `FLUTTER_REMIND_EVERY_SEC` | 180 | how often the flutter sound repeats while the reminder is on |
| `FLUTTER_SPEAKER` | pi | `pi` = USB speaker on the Pi, `mac` = the speaker on the Mac (played by `mac/flutter_mac.py`), `both` |
| `FLUTTER_VOLUME` | 15 | Pi speaker volume in percent, set before every sound |
| `FLUTTER_TOKEN` | (none) | a word the Mac and the web pages must send; set it so other people on the Wi-Fi can't open the pages. Put the same word on the second line of `~/.flutter_pi` on the Mac |

## First-time setup on the Pi

```bash
scp -r pi/. pi@YOUR_PI_IP:~/flutter/  # Mac, from Final Project. Replace YOUR_PI_IP
```

On the Pi, using the course virtual environment with I2C enabled

```bash
~/venv/bin/pip install adafruit-circuitpython-mpr121 adafruit-circuitpython-apds9960
```

Both Qwiic buttons ship with address 0x6F. Once, with only the green button plugged in:

```bash
~/venv/bin/python ~/flutter/set_button_address.py
```

Check every part (lights, presses, touches, key sensor readings, sounds):

```bash
~/venv/bin/python ~/flutter/parts_test.py
```

Tune the key sensor: `~/venv/bin/python ~/flutter/key_test.py`, lay the keys on the sensor and take them off, then set `KEY_ON` a bit below the "keys on" number and `KEY_OFF` a bit above the "no keys" number in `hardware.py`.

## Every time

On the Pi:

```bash
bash ~/flutter/start.sh
```

For a demo of the break reminder: `FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh`.

On the Mac:

1. `~/.flutter_pi` holds the Pi's address, e.g. `http://192.168.1.123:8765` (update it when the IP changes).
2. From the Pi code directory on the Mac, open `../mac/settings_snippet.json`. Replace the author’s absolute script paths with yours and merge the hooks into `~/.claude/settings.json` without overwriting other settings.
3. Optional: `python3 ../mac/flutter_mac.py` in a terminal tells the Pi how long I've used the Mac, and plays Flutter's sounds on the Mac's speaker when `FLUTTER_SPEAKER=mac`.
4. Use Claude Code as usual.

If the Pi is off, the keys are away, or nobody presses a button within 60 s, Claude Code asks in the terminal as usual.

## Desk page

Open `http://<pi>:8765/` (add `?token=<word>` if you set a token) on the Mac or a phone on the same Wi-Fi. It refreshes every two seconds and says in words what the lights say: whether a request is waiting and what green will approve, whether tasks are running, how long until the break, and a legend of every light pattern. During a break reminder it also has a "10 more minutes" button. Approving and rejecting stay on the physical buttons.

## Class-notes digest

Every night the Mac reads the class notes I changed that day, Claude Code organizes them, and the digest goes to the Pi. In the morning Flutter plays a short "notes" sound after the hello, and an NFC sticker opens `http://<pi>:8765/notes` on my phone: per course what we covered, my notes organized, what I must remember, terms with their definitions, and what to review.

On the Mac, once:

1. Keep notes in one folder with a subfolder per course, e.g. `~/ClassNotes/Interactive Device Design/2026-12-18 lecture.md`. Markdown and text are read directly; Word, RTF and HTML through `textutil`; PDF if `pdftotext` is installed.
2. If the folder is somewhere else, write `NOTES_DIR=/path/to/notes` in `~/.flutter_notes`. Optional lines: `LANGUAGE=...` (default: English with a one-line Chinese note per term) and `CLAUDE_BIN=/path/to/claude`.
3. Try it: `python3 ../mac/flutter_notes.py --since-hours 24 --dry-run` prints the digest without sending it; without `--dry-run` it goes to the Pi.
4. Run it every night at 3:00: `bash ../mac/install_notes.sh` (`remove` stops it). If the Mac sleeps at 3:00, launchd runs it when the Mac wakes. If macOS blocks reading the folder at night, give `python3` Full Disk Access or keep the notes outside Documents and Desktop.
5. Set up the NFC sticker: [../mac/nfc_shortcuts.md](../mac/nfc_shortcuts.md#class-notes-sticker-added-dec-18).

The digest uses my own Claude Code login (`claude -p`) and only the text of the notes; Claude can't open other files. Flutter's hook stays quiet during this run, so nothing lights up or plays at night. If Claude Code isn't found or fails, the script makes a simple digest instead: the headings of each note, lines I marked (`**bold**`, `!!`, "important", "remember", "exam") and lines ending in a question mark. If the Pi is off, the digest waits on the Mac and goes out with the next run. Digests are stored on the Pi in `~/flutter/notes/` and are not part of this repository.

## Test without hardware

```bash
python3 flutter_pi.py --sim
```

Type `g` / `r` (buttons), `on` / `off` (keys on / off the sensor), `t` (touch). Add `FLUTTER_BREAK_MIN=0.2` to get the break reminder after 12 seconds. A permission request can be sent with curl:

```bash
curl -X POST -d '{"session":"s1","label":"demo","detail":"Bash: npm test","wait":30}' localhost:8765/ask
```

Open `http://localhost:8765/` to see the desk page follow along. To try the notes page, point the Mac script at the sample notes and the simulated Pi:

```bash
touch ../testing/sample_notes/*/*          # make them count as today's notes
FLUTTER_NOTES_DIR=../testing/sample_notes FLUTTER_PI_URL=http://localhost:8765 \
  python3 ../mac/flutter_notes.py --since-hours 1 --no-ai
open http://localhost:8765/notes
```
