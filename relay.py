"""Translate USB acceleration samples into UNO commands and play game sounds."""

import argparse
import math
import subprocess
import sys
import time

import serial
from serial.tools import list_ports

SAMPLE_COUNT = 25
DEAD_ZONE = 2.0
SHAKE_THRESHOLD = 18.0
SHAKE_RELEASE = 13.0
RESET_COOLDOWN = 0.8


class GameSounds:
    names = {ord("B"): "Tink", ord("W"): "Hero", ord("X"): "Glass"}

    def __init__(self):
        self.enabled = sys.platform == "darwin"
        self.player = None

    def play(self, event):
        name = self.names.get(event)
        if not self.enabled or name is None:
            return
        if self.player is not None and self.player.poll() is None:
            if event == ord("B"):
                return
            self.close()
        try:
            self.player = subprocess.Popen(
                ["/usr/bin/afplay", f"/System/Library/Sounds/{name}.aiff"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as error:
            self.enabled = False
            print(f"Sound unavailable: {error}", file=sys.stderr)

    def close(self):
        if self.player is not None and self.player.poll() is None:
            self.player.terminate()
            self.player.wait()


def parse_sample(line):
    try:
        tag, x, y, z = line.decode("ascii").strip().split(",")
        sample = (float(x), float(y), float(z))
    except (UnicodeError, ValueError):
        return None
    if tag == "TILT" and all(math.isfinite(axis) for axis in sample):
        return sample
    return None


class Controller:
    def __init__(self, center, flip_x, flip_y):
        self.center = center
        self.x_sign = -1 if flip_x else 1
        self.y_sign = -1 if flip_y else 1
        self.last_reset = -math.inf
        self.shaking = False
        self.filtered_x = 0.0
        self.filtered_y = 0.0

    def command(self, sample, now):
        x, y, z = sample
        magnitude_squared = x * x + y * y + z * z
        if magnitude_squared > SHAKE_THRESHOLD ** 2:
            if not self.shaking and now - self.last_reset >= RESET_COOLDOWN:
                self.last_reset = now
                self.shaking = True
                self.filtered_x = self.filtered_y = 0.0
                return b"X"
            return None
        if magnitude_squared < SHAKE_RELEASE ** 2:
            self.shaking = False
        if self.shaking or now - self.last_reset < RESET_COOLDOWN:
            return None

        self.filtered_x += 0.3 * ((x - self.center[0]) - self.filtered_x)
        self.filtered_y += 0.3 * ((y - self.center[1]) - self.filtered_y)
        x = self.filtered_x * self.x_sign
        y = self.filtered_y * self.y_sign
        if max(abs(x), abs(y)) < DEAD_ZONE:
            return None
        if abs(x) >= abs(y):
            return b"R" if x > 0 else b"L"
        return b"U" if y > 0 else b"D"


def calibrate(controller_port):
    print("Keep the XIAO still and flat while it calibrates.", flush=True)
    deadline = time.monotonic() + 8
    samples = []
    while len(samples) < SAMPLE_COUNT and time.monotonic() < deadline:
        sample = parse_sample(controller_port.read_until(size=96))
        if sample is not None:
            samples.append(sample)
    if len(samples) != SAMPLE_COUNT:
        raise RuntimeError("No complete calibration. Check the XIAO port and controller firmware.")

    if any(max(axis) - min(axis) > 1.5 for axis in zip(*samples)):
        raise RuntimeError("The XIAO moved during calibration. Restart the relay with it held still.")
    return tuple(sum(axis) / SAMPLE_COUNT for axis in zip(*samples))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="list connected serial ports")
    parser.add_argument("--xiao", help="XIAO CircuitPython serial port")
    parser.add_argument("--uno", help="UNO R4 WiFi serial port")
    parser.add_argument("--flip-x", action="store_true", help="reverse left and right")
    parser.add_argument("--flip-y", action="store_true", help="reverse up and down")
    args = parser.parse_args()

    if args.list:
        for port in sorted(list_ports.comports()):
            print(f"{port.device}\t{port.description}")
        return
    if not args.xiao or not args.uno or args.xiao == args.uno:
        parser.error("provide two distinct ports with --xiao and --uno, or use --list")

    sounds = GameSounds()
    try:
        with serial.Serial(args.xiao, 115200, timeout=0.15) as xiao, serial.Serial(
            args.uno, 115200, timeout=0, write_timeout=0.5
        ) as uno:
            controller = Controller(calibrate(xiao), args.flip_x, args.flip_y)
            uno.write(b"X")
            print("Tilt to move, shake to restart, or press Ctrl+C to exit.", flush=True)
            while True:
                sample = parse_sample(xiao.read_until(size=96))
                if sounds.enabled:
                    for event in uno.read(64):
                        sounds.play(event)
                if sample is not None:
                    command = controller.command(sample, time.monotonic())
                    if command:
                        uno.write(command)
                        if command == b"X":
                            sounds.play(ord("X"))
    except KeyboardInterrupt:
        print("\nRelay stopped.")
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
    finally:
        sounds.close()


if __name__ == "__main__":
    main()
