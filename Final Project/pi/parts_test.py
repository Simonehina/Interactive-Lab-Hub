"""Flutter - check every part on the Pi, one at a time (stop Flutter first: kill $(cat ~/flutter/flutter.pid)).

    ~/venv/bin/python ~/flutter/parts_test.py

1. lists what is on the Qwiic chain
2. lights the green button, then the red one, then makes both pulse
3. for 30 seconds prints every button press, every touch (with the pad number) and the key
   sensor reading, so you can try each part
4. plays every sound on the Pi's speaker (only matters if the speaker is plugged into the Pi)
"""
import time

import board
import busio

import hardware as hw

NAMES = {0x6E: "green button", 0x6F: "red button", 0x39: "key sensor APDS-9960", 0x5A: "touch MPR121"}

i2c = busio.I2C(board.SCL, board.SDA)
while not i2c.try_lock():
    pass
found = set(i2c.scan())
i2c.unlock()
print("1. On the Qwiic chain:")
for addr, name in NAMES.items():
    print(f"   {hex(addr)} {name:22s} {'found' if addr in found else 'MISSING'}")
others = sorted(found - set(NAMES))
if others:
    print("   also found:", " ".join(hex(a) for a in others))

buttons = {name: hw.QwiicButton(i2c, addr) for addr, name in NAMES.items() if "button" in name and addr in found}
print("2. Button lights: green on, red on, both pulse")
for name in ("green button", "red button"):
    if name in buttons:
        buttons[name].light("on")
        time.sleep(1.5)
        buttons[name].light("off")
for b in buttons.values():
    b.light("pulse")
time.sleep(3)
for b in buttons.values():
    b.light("off")

touch = sensor = None
if 0x5A in found:
    import adafruit_mpr121
    touch = adafruit_mpr121.MPR121(i2c)
if 0x39 in found:
    from adafruit_apds9960.apds9960 import APDS9960
    sensor = APDS9960(i2c)
    sensor.enable_proximity = True

print("3. For 30 s: press the buttons, touch the pads, put the keys on the sensor and take them off")
end, last_pads, last_print = time.time() + 30, [], 0
while time.time() < end:
    for name, b in buttons.items():
        if b.clicked():
            print(f"   {name} pressed")
    if touch:
        pads = [i for i in range(12) if touch[i].value]
        if pads and pads != last_pads:
            print(f"   touch on pad {pads}")
        last_pads = pads
    if sensor and time.time() - last_print > 1:
        p = sensor.proximity
        label = "keys on" if p >= hw.KEY_ON else "no keys" if p <= hw.KEY_OFF else "in between"
        print(f"   key sensor {p:3d}  ({label})")
        last_print = time.time()
    time.sleep(0.05)

print("4. Sounds on the Pi's speaker:")
hw.make_sounds()
for name in ("hello", "chime", "flutter", "snooze") + tuple(f"piano_{i}" for i in range(12)):
    print("  ", name)
    hw.play(name)
    time.sleep(3.5 if name in ("chime", "flutter") else 0.6 if name.startswith("piano") else 1.5)
print("Done.")
