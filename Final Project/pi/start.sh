#!/usr/bin/env bash
# Start (or restart) Flutter in the background on the Pi:
#   bash ~/flutter/start.sh                       log: ~/flutter/flutter.log
#   FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh   break reminder after 1 minute (for a demo)
#   FLUTTER_SPEAKER=mac bash ~/flutter/start.sh   sounds on the Mac's speaker instead of the Pi's USB speaker
#   FLUTTER_VOLUME=25 bash ~/flutter/start.sh     Pi speaker volume in percent (default 15, set before every sound)
cd "$(dirname "$0")"
if [[ -f flutter.pid ]] && kill -0 "$(cat flutter.pid)" 2>/dev/null; then
  kill "$(cat flutter.pid)"
  sleep 1
fi
setsid nohup ~/venv/bin/python -u flutter_pi.py "$@" > flutter.log 2>&1 < /dev/null &
echo $! > flutter.pid
sleep 3
cat flutter.log
