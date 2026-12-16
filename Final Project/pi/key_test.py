"""Flutter - check the key holder's distance sensor (APDS-9960) before tuning KEY_ON / KEY_OFF.

    ~/venv/bin/python ~/flutter/key_test.py

Prints the proximity reading (0-255) twice a second. Lay the keys on the sensor, take them off,
and wave a hand over it. Then set KEY_ON a bit below the "keys on" number and KEY_OFF a bit above
the "no keys" number in hardware.py. Stop with Ctrl+C.
"""
import time

import board
import busio
from adafruit_apds9960.apds9960 import APDS9960

from hardware import KEY_OFF, KEY_ON

sensor = APDS9960(busio.I2C(board.SCL, board.SDA))
sensor.enable_proximity = True
print(f"now: KEY_ON = {KEY_ON}, KEY_OFF = {KEY_OFF}")
while True:
    p = sensor.proximity
    label = "keys on" if p >= KEY_ON else "no keys" if p <= KEY_OFF else "in between"
    print(f"{p:3d}  {'#' * (p // 8):32s} {label}", flush=True)
    time.sleep(0.5)
