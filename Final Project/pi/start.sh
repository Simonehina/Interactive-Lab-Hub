#!/usr/bin/env bash
# Start (or restart) Flutter in the background on the Pi:
#   bash ~/flutter/start.sh                       log: ~/flutter/flutter.log
#   FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh   break reminder after 1 minute (for a demo)
#   FLUTTER_SPEAKER=pi bash ~/flutter/start.sh    sounds on a USB speaker on the Pi instead of the Mac
cd "$(dirname "$0")"
if [[ -f flutter.pid ]] && kill -0 "$(cat flutter.pid)" 2>/dev/null; then
  kill "$(cat flutter.pid)"
  sleep 1
fi
setsid nohup ~/venv/bin/python -u flutter_pi.py "$@" > flutter.log 2>&1 < /dev/null &
echo $! > flutter.pid
sleep 3
cat flutter.log
