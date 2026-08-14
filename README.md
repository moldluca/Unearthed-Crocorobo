# Unearthed — Crocorobo

MicroPython code for a **LEGO SPIKE Prime** hub running the [Pybricks](https://pybricks.com)
runtime, written for the Crocorobo team's *Unearthed* robot.

## Files

| File | Role |
|---|---|
| `main.py` | Main runtime — waits for a button press, then drives the mission |
| `test_pybricks_spike_prime.py` | Hardware smoke test — motors and colour sensor |
| `button_debug.py` | Prints which button API the hub actually exposes |
| `run_when_hub_appears.sh` | macOS helper — waits for the hub over Bluetooth, then uploads |
| `.vscode/tasks.json` | VS Code tasks for uploading over BLE or USB |

## `main.py` — behaviour

1. Shows `0` on the hub display at startup.
2. On **right button** press: shows `1`, turns the button light green, runs `run_one()`.
3. When the mission finishes: shows `R` and cycles the button light through several colours.

`run_one()` drives forward 85 cm (4 × 20 cm + 5 cm), then back 40 cm. It corrects heading with
the gyroscope when one is available, and falls back to encoder-differential correction when it
isn't.

The file is written defensively: it detects which button, display and light APIs the installed
Pybricks version exposes and falls back when a newer API is missing. This is what makes it work
across firmware versions — if you hit an API mismatch, run `button_debug.py` first and adapt
from its output.

## `test_pybricks_spike_prime.py` — hardware check

- Spins the motor on **port A** (and port B if present) for ~1 s, then verifies via the encoder
  that it actually moved.
- Reads a colour sensor on **port C**, if attached.
- Prints `PASS` / `FAIL` / `SKIP` to the hub console.

Run this first when something behaves oddly — it separates wiring and port problems from
logic problems.

## Setup

Install the Pybricks CLI on your computer:

```bash
python3 -m pip install --user pybricksdev
```

The hub must be running the **Pybricks firmware**, not the stock LEGO firmware. See the
[Pybricks installation guide](https://pybricks.com/install/) to flash it.

## Running a script

Over USB:

```bash
pybricksdev run usb main.py
```

Over Bluetooth:

```bash
pybricksdev run ble main.py
```

In VS Code, open the file and run the **"Upload to Spike (BLE)"** or **"Upload to Spike (USB)"**
task instead.

If the hub is hard to catch over Bluetooth on macOS, `./run_when_hub_appears.sh` polls for it
and launches `pybricksdev` as soon as it shows up.

> While a BLE session is active, don't interrupt with `Ctrl+C` — let the script finish or
> disconnect the hub normally, otherwise the connection can be left in a bad state.
