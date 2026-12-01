# Tilt Maze

Tilt a Seeed Studio XIAO nRF52840 Sense to move a blinking dot through a maze on an Arduino UNO R4 WiFi. The destination blinks more slowly than the player. Reach it to see a check mark, then shake the controller to restart.

The XIAO sends acceleration samples over USB. A Python relay on your computer calibrates the controller and sends movement commands to the UNO, which runs the game and draws it on its built-in 12×8 LED matrix. Both boards connect to the computer over USB with data-capable cables.

## Setup

1. **Prepare the XIAO.** Use CircuitPython for the XIAO nRF52840 Sense. Back up the existing `CIRCUITPY/code.py` to your computer before copying `controller/code.py` to the board as `code.py`. The XIAO needs `adafruit_lsm6ds`, `adafruit_bus_device`, and `adafruit_register` in `CIRCUITPY/lib`. If you need to install them, use the [CircuitPython library bundle](https://circuitpython.org/libraries) matching your installed CircuitPython major version.
2. **Prepare the UNO.** In Arduino IDE, install **Arduino UNO R4 Boards** using Boards Manager. Open `uno/TiltMaze/TiltMaze.ino`, select **Arduino UNO R4 WiFi** and its port, then upload. Uploading replaces the currently running Arduino sketch. Close the serial monitor before starting the relay.
3. **Set up Python.** From the repository directory, run:

   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   python relay.py --list
   ```

4. **Play.** Substitute the port names from the list, then keep the XIAO flat and still until calibration finishes.

   ```sh
   python relay.py --xiao /dev/cu.usbmodemXIAO --uno /dev/cu.usbmodemUNO
   ```

Tilt farther to move. Shake the XIAO to reset the player to the start. Press **Ctrl+C** to quit. If a direction feels backwards, restart the relay with `--flip-x` or `--flip-y`. For the clearest control, hold the XIAO so its USB port points away from you or toward you, then choose the orientation and axis flips that feel natural.

On macOS, the relay plays sounds through your Mac’s selected audio output when you bump into a wall, shake to restart, or win. If you installed an earlier version of Tilt Maze, upload the current UNO sketch and restart the relay to hear all three sounds.

If calibration times out, check the port names and confirm in a serial monitor that the XIAO prints `TILT` lines. If the board reports an import error, check the three libraries above. Close the monitor before retrying. To return to the original XIAO program, copy your backup back to `CIRCUITPY/code.py`.

## Serial protocol

Both ports open at 115200 baud. The XIAO emits one `TILT,x,y,z` line every 40 ms with acceleration in m/s². The relay sends single bytes to the UNO. `U`, `D`, `L`, and `R` move one cell when the movement interval allows, and `X` restarts the game. With no movement bytes, the player stays in place.

The UNO sends `B` when a move hits a wall and `W` when the player reaches the goal.
