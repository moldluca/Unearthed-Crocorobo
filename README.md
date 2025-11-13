# Pybricks Spike Prime quick test

This repository contains a small MicroPython test script designed to run on a LEGO Spike Prime hub using the Pybricks runtime.

Files
- `test_pybricks_spike_prime.py` — MicroPython script that runs a motor encoder movement test and an optional color sensor read.

What it does
- Runs a motor movement test on Port A (and tries Port B if present). The motor spins for ~1s and the script checks the encoder to confirm movement.
- Attempts to read a color sensor on Port C (if attached).
- Prints PASS/FAIL/SKIP messages to the hub console.

How to run

1) Using pybricksdev (recommended CLI):

   - Install the helper CLI on your computer (if you don't already have it):

   ```bash
   python3 -m pip install --user pybricksdev
   ```

   - Connect your Spike Prime hub to your computer via USB and put it into USB mode (follow Pybricks docs if needed).

   - Run the script on the hub:

   ```bash
   pybricksdev run test_pybricks_spike_prime.py
   ```

   You should see printed output in your terminal. If you prefer, you can also open the file with Pybricks Code and run it from there.

2) Using Pybricks Code web-based editor:

   - Open Pybricks Code in your browser.
   - Create a new file and paste the contents of `test_pybricks_spike_prime.py`.
   - Upload/run on your hub.

Notes and assumptions
- This script is written for the Spike Prime / Pybricks MicroPython runtime.
- It must be executed on the hub (or run via `pybricksdev` to run remotely). It cannot be executed on a normal PC Python interpreter.
- The script makes minimal assumptions: motor on Port A is present. If a device is missing, the script prints SKIP for that test.

Next steps / customization ideas
- Adjust motor ports, speeds, or durations to match your robot.
- Add tests for additional sensors (gyro, ultrasonic) or move sequential robot behaviors.
- If you want an automated host-side test runner (to check messages programmatically), I can provide a `pybricksdev` host script that runs the test and parses output.

If you want, tell me which ports and devices (which motors, sensors) your robot actually uses and I will customize the test script to match.
