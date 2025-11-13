"""Simple Pybricks test for LEGO Spike Prime

This script is intended to be copied to the Spike Prime hub and executed
with the Pybricks MicroPython runtime. It performs a basic motor movement
test using the motor's encoder and optionally reads a color sensor.

Usage on hub (via pybricksdev or Pybricks Code): run this file and watch
the printed PASS/FAIL messages on the hub console.
"""

try:
    from pybricks.hubs import PrimeHub
    from pybricks.pupdevices import Motor, ColorSensor
    from pybricks.parameters import Port, Stop
    from pybricks.tools import wait

    hub = PrimeHub()
except Exception as e:
    # Running this script on a regular PC will fail because pybricks is only
    # available on the hub or when running through pybricksdev. Give a friendly
    # message and exit.
    print("This script must be run on a Pybricks hub or with pybricksdev.\nError: {}".format(e))
    raise SystemExit(1)


def motor_test(port=Port.A, speed=200, duration_ms=1000):
    """Run a simple motor encoder test.

    Returns True if the encoder registered movement, False otherwise.
    """
    try:
        m = Motor(port)
    except Exception as e:
        print("SKIP: Motor on port {} could not be initialized: {}".format(port, e))
        return False

    print("Motor test on port {}: speed={}, duration={}ms".format(port, speed, duration_ms))
    start = m.angle()
    print("  start angle:", start)

    # Start motor. Prefer run_time if available, else run + wait.
    try:
        # run_time may be available on some Pybricks versions: run for a fixed time
        m.run_time(speed, duration_ms)
    except AttributeError:
        # Fallback to run + wait
        m.run(speed)
        wait(duration_ms)

    # Stop and read angle
    try:
        m.stop(Stop.BRAKE)
    except TypeError:
        # Some runtimes accept stop() without args
        try:
            m.stop()
        except Exception:
            # Give up on stopping gracefully
            pass
    end = m.angle()
    print("  end angle:", end)

    moved = abs(end - start)
    if moved > 5:  # tolerance of a few degrees to ignore noise
        print("PASS: motor moved {} degrees".format(moved))
        return True
    else:
        print("FAIL: motor did not move enough ({} degrees)".format(moved))
        return False


def color_sensor_test(port=Port.C):
    """Try to read color sensor value if a sensor is attached.

    Returns True if a reading was obtained, False otherwise.
    """
    try:
        cs = ColorSensor(port)
    except Exception as e:
        print("SKIP: ColorSensor on port {} not present or init failed: {}".format(port, e))
        return False

    try:
        color = cs.color()
        ambient = cs.ambient()
        reflected = cs.reflection()
        print("Color sensor on {} -> color={}, ambient={}, reflection={}".format(port, color, ambient, reflected))
        print("PASS: color sensor read succeeded")
        return True
    except Exception as e:
        print("FAIL: color sensor read failed: {}".format(e))
        return False


def run_all_tests():
    """Run configured tests for motors and color sensors.

    The port mapping below matches the user's robot layout:
      - Drive motors: Port.A and Port.B
      - Front attachment motor: Port.C
      - Back attachment motor: Port.D
      - Color sensors: Port.E and Port.F
    """
    print("--- Pybricks Spike Prime quick tests ---")

    # Battery info (some runtimes return millivolts)
    try:
        v = hub.battery.voltage()
        if isinstance(v, (int, float)) and v > 1000:
            # assume millivolts -> convert to volts
            print("Battery (V): {:.3f}".format(v / 1000.0))
        else:
            print("Battery:", v)
    except Exception:
        pass

    results = []

    # Motor ports per the user's wiring
    motor_ports = [Port.A, Port.B, Port.C, Port.D]
    motor_labels = ["Drive A", "Drive B", "Front attachment (C)", "Back attachment (D)"]

    for label, port in zip(motor_labels, motor_ports):
        print(f"Running motor test for {label} on port {port}...")
        try:
            results.append(motor_test(port, speed=200, duration_ms=1000))
        except Exception as e:
            print(f"SKIP: motor test for {label} failed to start: {e}")
            results.append(False)

    # Color sensors per wiring
    color_ports = [Port.E, Port.F]
    color_labels = ["Color sensor E", "Color sensor F"]

    for label, port in zip(color_labels, color_ports):
        print(f"Running color sensor test for {label} on port {port}...")
        try:
            results.append(color_sensor_test(port))
        except Exception as e:
            print(f"SKIP: color sensor test for {label} failed to start: {e}")
            results.append(False)

    passed = sum(1 for r in results if r)
    total = len(results)
    print("--- Summary: {} / {} tests passed ---".format(passed, total))


if __name__ == "__main__":
    run_all_tests()
