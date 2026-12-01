# NFC stickers with iPhone Shortcuts

Each sticker starts an iPhone Shortcuts automation. The phone must be on the same Wi-Fi as the Pi. Replace `<pi>` with the Pi's address, e.g. `192.168.1.123`. If the Pi uses a token, add `?token=<word>` to each URL (or `&token=<word>` when the URL already has a `?`).

Set up each sticker once: **Shortcuts → Automation → + → NFC → Scan** (hold the phone on the sticker) → name it → **Run Immediately** → add the actions below.

## Focus sticker

1. **Set Focus**: Do Not Disturb, On, Turn Off: after 25 minutes
2. **Get Contents of URL**: `http://<pi>:8765/shortcut/focus?minutes=25`

The Pi screen turns purple and counts down; the butterfly doesn't remind you during focus.

## Status sticker

1. **Get Contents of URL**: `http://<pi>:8765/shortcut/status`
2. **Show Notification**: Contents of URL

The phone shows something like "2 running, 1 waiting for you."

## Bedtime sticker

1. **Set Focus**: Sleep, On
2. **Get Contents of URL**: `http://<pi>:8765/shortcut/bedtime`

The Pi screen and lights turn off. Turning the key to ON, or opening `http://<pi>:8765/shortcut/wake`, wakes it up again.

## Test from the Mac

```bash
curl http://<pi>:8765/shortcut/status
```
