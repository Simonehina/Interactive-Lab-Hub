#!/usr/bin/env bash
# Start (or restart) Flutter in the background on the Pi:
#   bash ~/flutter/start.sh            logs: ~/flutter/flutter.log, ~/flutter/gestures.log
#   bash ~/flutter/start.sh --leds     also drive the optional LEDs
# For a quick demo of the break reminder:  FLUTTER_BREAK_MIN=1 bash ~/flutter/start.sh
cd "$(dirname "$0")"
sudo -n systemctl stop piscreen.service 2>/dev/null   # the boot IP screen would fight over the display

for name in flutter gestures; do
  if [[ -f $name.pid ]] && kill -0 "$(cat $name.pid)" 2>/dev/null; then
    kill "$(cat $name.pid)"
  fi
done
sleep 1

setsid nohup ~/venv/bin/python -u flutter_pi.py "$@" > flutter.log 2>&1 < /dev/null &
echo $! > flutter.pid

CAMERA_PY="$HOME/Interactive-Lab-Hub/Lab 5/.venv/bin/python"   # has OpenCV + MediaPipe
if [[ -x "$CAMERA_PY" ]]; then
  CAMERA_ARGS=""; [[ -n "$FLUTTER_GESTURES" ]] && CAMERA_ARGS="--gestures"   # FLUTTER_GESTURES=1 turns hand gestures back on
  setsid nohup "$CAMERA_PY" -u gestures.py $CAMERA_ARGS > gestures.log 2>&1 < /dev/null &
  echo $! > gestures.pid
else
  echo "Lab 5 environment not found: camera gestures are off"
fi

sleep 4
cat flutter.log
echo "--- camera"
tail -3 gestures.log 2>/dev/null
