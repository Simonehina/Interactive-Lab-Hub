"""Give the green Qwiic button its own I2C address (run once).

Both SparkFun Qwiic buttons (red and green) ship with address 0x6F, so the Pi
can't tell them apart. Plug in ONLY the green button, run this script, then
plug the red one back in. Check with:  i2cdetect -y 1   (expect 6e and 6f)

Uses Blinka like Lab 2's button_device.py, so no extra install is needed.
"""
import board
import busio
from adafruit_bus_device.i2c_device import I2CDevice

OLD, NEW = 0x6F, 0x6E
I2C_ADDRESS_REGISTER = 0x1F

i2c = busio.I2C(board.SCL, board.SDA)
try:
    device = I2CDevice(i2c, OLD)
except ValueError:
    raise SystemExit(f"No button at {hex(OLD)}. Is only the green button plugged in?")
with device:
    device.write(bytes([I2C_ADDRESS_REGISTER, NEW]))
print(f"Done: the button should now answer at {hex(NEW)}. Check with: i2cdetect -y 1")
