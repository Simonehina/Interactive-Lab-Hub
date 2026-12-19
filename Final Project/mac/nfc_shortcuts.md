# NFC stickers with iPhone Shortcuts

Each sticker starts an iPhone Shortcuts automation. The phone must be on the same Wi-Fi as the Pi. Replace `<pi>` with the Pi's address, e.g. `192.168.1.123`. If the Pi uses a token (`FLUTTER_TOKEN`), add `?token=<word>` to each URL (or `&token=<word>` when the URL already has a `?`).

Set up each sticker once: **Shortcuts → Automation → + → NFC → Scan** (hold the phone on the sticker) → name it → **Run Immediately** → add the actions below.

## Class-notes sticker (added Dec 18)

1. **Open URLs**: `http://<pi>:8765/notes`

Tap it in the morning: Safari opens last night's digest (what each class covered, my notes organized, what I must remember). The Mac makes the digest at night with `flutter_notes.py` (see [pi/README.md](../pi/README.md#class-notes-digest)).

Without Shortcuts: an NFC writer app (e.g. NFC Tools) can write the same URL straight onto the sticker as a URL record. Newer iPhones open it when the screen is on, no automation needed.

## Desk sticker

1. **Open URLs**: `http://<pi>:8765/`

Opens the desk page: what Flutter is doing in words, which request is waiting and what each light means.

## Status sticker

1. **Get Contents of URL**: `http://<pi>:8765/shortcut/status`
2. **Show Notification**: Contents of URL

The phone shows something like "2 running, 1 waiting for you."

## Focus sticker

1. **Set Focus**: Do Not Disturb, On, Turn Off: after 25 minutes
2. **Get Contents of URL**: `http://<pi>:8765/shortcut/focus?minutes=25`

No break reminder for the next 25 minutes.

## Test from the Mac

```bash
curl http://<pi>:8765/shortcut/status
open http://<pi>:8765/notes
```
