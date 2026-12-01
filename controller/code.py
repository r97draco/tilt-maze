"""Stream XIAO nRF52840 Sense acceleration (m/s²) over USB serial."""

import time

import board
import busio
import digitalio
import supervisor
from adafruit_lsm6ds.lsm6ds3 import LSM6DS3

imu_power = digitalio.DigitalInOut(board.IMU_PWR)
imu_power.switch_to_output(value=True)
time.sleep(0.05)

i2c = busio.I2C(board.IMU_SCL, board.IMU_SDA)
imu = LSM6DS3(i2c)

while True:
    if supervisor.runtime.serial_connected:
        x, y, z = imu.acceleration
        print("TILT,{:.2f},{:.2f},{:.2f}".format(x, y, z))
    time.sleep(0.04)
