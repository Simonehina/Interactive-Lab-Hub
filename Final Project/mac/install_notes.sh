#!/usr/bin/env bash
# Run the class-notes digest every night with launchd (macOS):
#   bash mac/install_notes.sh          every night at 3:00
#   bash mac/install_notes.sh 2 30     every night at 2:30
#   bash mac/install_notes.sh remove   stop it
# If the Mac is asleep at that time, launchd runs it as soon as the Mac wakes up.
# Log: ~/.flutter_notes_data/notes.log
set -euo pipefail
LABEL=com.flutter.notes
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
if [[ "${1:-}" == "remove" ]]; then
  rm -f "$PLIST"
  echo "Removed the nightly notes digest."
  exit 0
fi
HOUR="${1:-3}"
MINUTE="${2:-0}"
SCRIPT="$(cd "$(dirname "$0")" && pwd)/flutter_notes.py"
PYTHON="$(command -v python3)"
CLAUDE="$(command -v claude || true)"   # launchd has a short PATH, so pass where claude lives
mkdir -p "$HOME/Library/LaunchAgents" "$HOME/.flutter_notes_data"
cat > "$PLIST" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>$PYTHON</string><string>$SCRIPT</string></array>
  <key>StartCalendarInterval</key><dict>
    <key>Hour</key><integer>$HOUR</integer><key>Minute</key><integer>$MINUTE</integer></dict>
  <key>EnvironmentVariables</key><dict>
    <key>PATH</key><string>$(dirname "${CLAUDE:-/usr/bin/true}"):/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string></dict>
  <key>StandardOutPath</key><string>$HOME/.flutter_notes_data/notes.log</string>
  <key>StandardErrorPath</key><string>$HOME/.flutter_notes_data/notes.log</string>
</dict></plist>
EOF
launchctl bootstrap "gui/$(id -u)" "$PLIST"
printf 'The notes digest runs every night at %d:%02d.\n' "$HOUR" "$MINUTE"
[[ -n "$CLAUDE" ]] || echo "Note: 'claude' isn't on your PATH; set CLAUDE_BIN in ~/.flutter_notes."
echo "Try it now: launchctl kickstart gui/$(id -u)/$LABEL ; cat ~/.flutter_notes_data/notes.log"
