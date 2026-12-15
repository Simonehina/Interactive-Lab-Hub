"""Move the butterfly servo by hand while assembling (Flutter itself must be stopped).

    ~/venv/bin/python ~/flutter/wing_test.py open     hold the OPEN angle (for gluing the horn)
    ~/venv/bin/python ~/flutter/wing_test.py sweep    open -> closed -> open, slowly, 3 times
    ~/venv/bin/python ~/flutter/wing_test.py 75       hold any angle (0-180)

Press Ctrl+C to stop; the servo then goes limp.
"""
import sys
import time

from adafruit_servokit import ServoKit

from hardware import WING_CHANNEL, WING_CLOSED, WING_OPEN, WING_PULSE

servo = ServoKit(channels=16).servo[WING_CHANNEL]
servo.set_pulse_width_range(*WING_PULSE)


def move(start, end, seconds=2.0, steps=40):
    for i in range(steps + 1):
        servo.angle = start + (end - start) * i / steps
        time.sleep(seconds / steps)


mode = sys.argv[1] if len(sys.argv) > 1 else "open"
try:
    if mode == "sweep":
        servo.angle = WING_OPEN
        time.sleep(1)
        for _ in range(3):
            print(f"open {WING_OPEN} -> closed {WING_CLOSED}")
            move(WING_OPEN, WING_CLOSED)
            time.sleep(0.5)
            print(f"closed {WING_CLOSED} -> open {WING_OPEN}")
            move(WING_CLOSED, WING_OPEN)
            time.sleep(0.5)
    else:
        angle = WING_OPEN if mode == "open" else float(mode)
        servo.angle = angle
        print(f"holding {angle:.0f} degrees, Ctrl+C to stop")
        while True:
            time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    servo.angle = None
