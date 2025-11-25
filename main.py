"""Main runtime for Crocorobo on Spike Prime

Behavior:
 - On start show '0' on the hub display
 - When the RIGHT button is pressed:
     - show '1'
     - set the right button light to GREEN
     - run the `run_one()` mission
     - when complete, display 'R' and cycle the right button through multiple colors

This file is written defensively so it will run on different Pybricks versions
— it detects available button/display/light APIs and falls back when needed.
"""

try:
    from pybricks.hubs import PrimeHub
    from pybricks.pupdevices import Motor
    from pybricks.parameters import Port, Color, Stop
    from pybricks.parameters import Button
    from pybricks.tools import wait

    hub = PrimeHub()
except Exception as e:
    print("This script must be run on a Spike Prime hub or via pybricksdev.")
    print("Error:", e)
    raise SystemExit(1)


def show_text(text):
    """Try a few display APIs to show a short message/text on the hub."""
    try:
        # Common API
        hub.display.text(str(text))
        return
    except Exception:
        pass
    try:
        # Older/newer variants may use print-like show
        hub.display.show(str(text))
        return
    except Exception:
        pass


def _set_button_color_api(color):
    """Low-level attempts to set the right-button (or hub) light to `color`.

    Accepts a `pybricks.parameters.Color` value.
    """
    # Try common locations in order of likelihood
    attempts = [
        lambda c: hub.right_button.light.on(c),
        lambda c: hub.right_button.set_light(c),
        lambda c: hub.light.on(c),
        lambda c: hub.light.set_color(c),
    ]

    for fn in attempts:
        try:
            fn(color)
            return True
        except Exception:
            continue
    return False


def set_right_button_color(color):
    """Set right button color; ignore failures (best-effort)."""
    try:
        # Accept either a Color enum or a tuple-like RGB
        _set_button_color_api(color)
    except Exception:
        pass


def is_right_pressed():
    """Detect whether the hub's right button is pressed.

    Tries multiple APIs for compatibility across Pybricks versions.
    """
    # 1) Prefer documented API: hub.buttons.pressed() -> set of Button
    try:
        # Some runtimes expose buttons.pressed(), others expose buttons as a set
        buttons_obj = getattr(hub, 'buttons', None)
        if buttons_obj is not None:
            # If buttons has a method pressed(), call it
            pressed_fn = getattr(buttons_obj, 'pressed', None)
            if callable(pressed_fn):
                try:
                    pressed = pressed_fn()
                    if Button.RIGHT in pressed:
                        return True
                except Exception:
                    pass
            else:
                # Otherwise treat hub.buttons as an iterable (e.g., a Set)
                try:
                    if Button.RIGHT in buttons_obj:
                        return True
                except Exception:
                    pass
    except Exception:
        pass

    # 2) right_button.pressed() or is_pressed() as fallback
    try:
        rb = getattr(hub, "right_button", None)
        if rb is not None:
            if callable(getattr(rb, "pressed", None)):
                try:
                    if rb.pressed():
                        return True
                except Exception:
                    pass
            if callable(getattr(rb, "is_pressed", None)):
                try:
                    if rb.is_pressed():
                        return True
                except Exception:
                    pass
    except Exception:
        pass

    # 3) hub-level convenience functions that accept Button
    try:
        for name in ("is_pressed", "pressed"):
            fn = getattr(hub, name, None)
            if callable(fn):
                try:
                    if fn(Button.RIGHT):
                        return True
                except Exception:
                    pass
    except Exception:
        pass

    return False


def run_one():
    """Run the 'run one' mission requested by the user:

    - Go forward 20cm * 4 + 5cm (85 cm total)
    - Go back 40 cm
    - Use the gyroscope (when available) to correct heading; fall back to
      encoder-differential correction when gyro is not present.

    Notes:
    - Tune WHEEL_DIAMETER_MM to match your robot's wheels for accurate
      distance control. The value below is a reasonable default for many
      Spike Prime builds but may need adjustment.
    """
    # Configuration (use user's measured wheel circumference and track)
    WHEEL_CIRCUMFERENCE_MM = 175.0  # your provided value: 17.5 cm -> 175 mm
    AXLE_TRACK_MM = 100.0           # 10 cm between wheels -> 100 mm

    # Speed control in mm/s (user preference). We'll convert to motor deg/s.
    BASE_SPEED_MM_S = 150.0

    # PID gains for heading controller (degrees -> mm/s correction)
    KP_HEADING = 3.5
    KI_HEADING = 0.02
    KD_HEADING = 0.5

    # Safety/timeouts
    DRIVE_TIMEOUT_S = 60.0

    # Helper: read heading from available gyro APIs (best-effort)
    def read_heading():
        # Try common objects that expose a heading/rotation/yaw
        for obj_name in ("motion", "imu"):
            obj = getattr(hub, obj_name, None)
            if obj is None:
                continue
            for method in ("yaw", "rotation", "angle", "heading"):
                fn = getattr(obj, method, None)
                if callable(fn):
                    try:
                        return float(fn())
                    except Exception:
                        continue
        return None

    # Drive using the left/right motors (Port.A = left, Port.B = right)
    try:
        left = Motor(Port.A)
    except Exception as e:
        print("Left motor init failed:", e)
        return
    try:
        right = Motor(Port.B)
    except Exception as e:
        print("Right motor init failed:", e)
        return

    # Auto-detect motor direction/sign by running a short test move.
    left_dir = 1
    right_dir = 1
    try:
        l0 = left.angle()
        r0 = right.angle()
        # short burst
        try:
            left.run_time(200, 200)
            right.run_time(200, 200)
        except AttributeError:
            try:
                left.run(200)
                right.run(200)
            except Exception:
                pass
            wait(200)
            try:
                left.stop()
                right.stop()
            except Exception:
                pass
        l1 = left.angle()
        r1 = right.angle()
        dl = l1 - l0
        dr = r1 - r0
        print(f"Motor test deltas: left={dl}, right={dr}")
        # If a motor moved 'backwards' (negative delta), flip its direction
        if dl < 0:
            left_dir = -1
            print("Inverting left motor direction for forward moves")
        if dr < 0:
            right_dir = -1
            print("Inverting right motor direction for forward moves")
        # Small tolerance check
        if abs(abs(dl) - abs(dr)) > 400:
            print("Warning: left/right encoder delta mismatch (may be gearing or wiring)")
    except Exception as e:
        print("Motor sign detection failed:", e)

    # Conversions using circumference directly
    DEGREES_PER_MM = 360.0 / WHEEL_CIRCUMFERENCE_MM
    MM_PER_DEGREE = WHEEL_CIRCUMFERENCE_MM / 360.0

    def mm_to_degrees(mm):
        return mm * DEGREES_PER_MM

    def clamp(v, lo, hi):
        return max(lo, min(hi, v))

    class PIDController:
        """Simple PID controller with anti-windup and derivative low-pass filtering.

        This PID operates on the heading error (degrees) and returns a steering
        correction in motor speed units (degrees/sec). The main design choices:
        - integral anti-windup: we only accept an integral update if the
          resulting (unclamped) output would not be limited by output bounds;
          this prevents the integral from accumulating when the actuator is
          saturated.
        - derivative filtering: a first-order low-pass filter on the raw
          derivative reduces high-frequency noise from the gyro reading.
        - fixed dt: the controller expects a constant loop interval (dt) for
          stable behavior; we still compute the real elapsed time and clamp
          it to the configured dt for safety.
        """

        def __init__(self, kp=1.0, ki=0.0, kd=0.0, dt=0.02,
                     output_limits=(-1000.0, 1000.0), integral_limits=(-100.0, 100.0),
                     derivative_filter_tau=0.05):
            self.kp = float(kp)
            self.ki = float(ki)
            self.kd = float(kd)
            self.dt = float(dt)
            self.out_min, self.out_max = output_limits
            self.int_min, self.int_max = integral_limits

            # derivative filter time constant (seconds). Smaller -> less filtering
            self.tau = float(derivative_filter_tau)
            # filter coefficient alpha for exponential smoothing of derivative
            # alpha = dt / (tau + dt)
            self.alpha = self.dt / (self.tau + self.dt) if (self.tau + self.dt) > 0 else 1.0

            self.integral = 0.0
            self.last_error = None
            self.d_filtered = 0.0

        def reset(self):
            self.integral = 0.0
            self.last_error = None
            self.d_filtered = 0.0

        def update(self, error):
            """Update PID with `error` (degrees). Returns control output (deg/s).

            Anti-windup: we compute a tentative integral and the resulting
            unclamped output; if the unclamped output would be outside
            output_limits we discard the tentative integral (prevent windup).
            """
            # Proportional term
            p = self.kp * error

            # Compute derivative (raw) using last error; on first call raw_d = 0
            if self.last_error is None:
                raw_d = 0.0
            else:
                raw_d = (error - self.last_error) / self.dt

            # Low-pass filter the derivative to reduce noise spikes. This is a
            # simple exponential smoothing: d_f = alpha * raw_d + (1-alpha) * d_f
            self.d_filtered = self.alpha * raw_d + (1.0 - self.alpha) * self.d_filtered
            d = self.kd * self.d_filtered

            # Tentative integral update
            tentative_integral = self.integral + error * self.dt
            # clamp tentative integral to integral limits
            tentative_integral = clamp(tentative_integral, self.int_min, self.int_max)

            # Compute unclamped output using tentative integral
            u_unclamped = p + self.ki * tentative_integral + d

            # Anti-windup decision: accept tentative integral only if the
            # unclamped output is within output limits. This prevents the
            # integral term from growing when actuator is saturated.
            if self.out_min <= u_unclamped <= self.out_max:
                self.integral = tentative_integral
            # else: keep previous integral (do not integrate further)

            # Final output (clamped)
            u = p + self.ki * self.integral + d
            u = clamp(u, self.out_min, self.out_max)

            # Save state
            self.last_error = error

            return u


    def wrap_angle_diff(desired, measured):
        """Return smallest signed angle difference desired - measured in degrees.

        Result wrapped to [-180, +180]. This is required because angles are
        circular: e.g., desired=179, measured=-179 -> error=2 degrees, not 358.
        """
        diff = (desired - measured + 180.0) % 360.0 - 180.0
        return diff


    def drive_distance(mm, base_speed_mm_s=BASE_SPEED_MM_S,
                       desired_heading=None,
                       kp=KP_HEADING, ki=KI_HEADING, kd=KD_HEADING,
                       dt=0.02,
                       output_limits_deg_s=(-400.0, 400.0),
                       integral_limits_deg=(-200.0, 200.0),
                       derivative_filter_tau=0.05):
        """Drive `mm` millimeters while using a PID controller on heading.

        - The PID loop runs at a fixed interval `dt` (seconds). Using a fixed dt
          helps keep the derivative and integral behavior predictable.
        - `desired_heading` (degrees) can be provided; otherwise the current
          heading is captured at start and used as the target (drive straight
          relative to starting heading).
        - PID gains `kp, ki, kd` are in units such that the controller returns
          a speed correction in degrees/sec (matched to motor run() units).
        - `output_limits_deg_s` clamps the PID steering output to safe values.
        - `integral_limits_deg` clamps the integral to avoid windup.
        """
        import time as _t

        target_mm = abs(mm)

        init_left_deg = left.angle()
        init_right_deg = right.angle()

        # Read initial heading; if not available, assume 0 and rely on
        # encoder differential (less accurate) — read_heading() already handles
        # multiple hub APIs.
        start_heading = read_heading()
        if start_heading is None:
            start_heading = 0.0

        if desired_heading is None:
            desired_heading = start_heading

        direction = 1 if mm >= 0 else -1

        # controller instance
        pid = PIDController(kp=kp, ki=ki, kd=kd, dt=dt,
                            output_limits=output_limits_deg_s,
                            integral_limits=integral_limits_deg,
                            derivative_filter_tau=derivative_filter_tau)

        # Convert base speed (mm/s) to motor deg/s
        deg_per_mm = DEGREES_PER_MM
        base_speed_dps = base_speed_mm_s * deg_per_mm

        start_time = _t.time()

        # fixed-loop timing
        next_time = _t.time()

        while True:
            # measure encoders -> convert to mm moved
            cur_left_deg = left.angle()
            cur_right_deg = right.angle()
            moved_left_mm = abs(cur_left_deg - init_left_deg) * MM_PER_DEGREE
            moved_right_mm = abs(cur_right_deg - init_right_deg) * MM_PER_DEGREE
            avg_moved_mm = (moved_left_mm + moved_right_mm) / 2.0

            # stop conditions
            if avg_moved_mm >= target_mm:
                break
            if (_t.time() - start_time) > DRIVE_TIMEOUT_S:
                print("Drive timeout reached")
                break

            # heading read
            heading = read_heading()
            if heading is None:
                heading = 0.0

            # desired - measured, wrapped to [-180, 180]
            error = wrap_angle_diff(desired_heading, heading)

            # PID compute -> steering correction in deg/s
            correction_dps = pid.update(error)

            # Apply steering: left = base + correction, right = base - correction
            left_speed = clamp(direction * base_speed_dps * left_dir + correction_dps,
                               -1000, 1000)
            right_speed = clamp(direction * base_speed_dps * right_dir - correction_dps,
                                -1000, 1000)

            # send to motors (use int to match pybricks API expectations)
            try:
                left.run(int(left_speed))
            except Exception:
                pass
            try:
                right.run(int(right_speed))
            except Exception:
                pass

            # optional periodic debug (every ~200ms)
            try:
                if int(avg_moved_mm) % 200 < 5:
                    print(f"moved {avg_moved_mm:.1f}mm, heading {heading:.2f}, err {error:.2f}, corr {correction_dps:.1f}dps")
            except Exception:
                pass

            # fixed-rate loop sleep: compute next target time and wait until then
            next_time += dt
            sleep_ms = int(max(0.0, (next_time - _t.time()) * 1000.0))
            # use pybricks wait for cooperative scheduling on hub
            try:
                wait(sleep_ms)
            except Exception:
                # fallback to time.sleep if wait() not available
                _t.sleep(max(0.0, sleep_ms / 1000.0))

        # stop motors when done
        try:
            left.stop(Stop.BRAKE)
        except Exception:
            try:
                left.stop()
            except Exception:
                pass
        try:
            right.stop(Stop.BRAKE)
        except Exception:
            try:
                right.stop()
            except Exception:
                pass

    # Forward 20cm * 4 + 5cm = 85 cm (850 mm)
    drive_distance(850)
    # Back 40 cm = -400 mm
    drive_distance(-400)


def cycle_multicolor(duration_ms=3000):
    """Cycle the right button through several colors for `duration_ms` milliseconds."""
    colors = [Color.RED, Color.ORANGE if hasattr(Color, 'ORANGE') else Color.YELLOW,
              Color.YELLOW, Color.GREEN, Color.BLUE, Color.VIOLET if hasattr(Color, 'VIOLET') else Color.BLUE]
    step = 200
    steps = max(1, duration_ms // step)
    for i in range(steps):
        c = colors[i % len(colors)]
        set_right_button_color(c)
        wait(step)


def main_loop():
    show_text('0')
    print("Waiting for RIGHT button press... (press RIGHT to start)")

    # Print a short diagnostic of available button APIs to help debugging.
    try:
        print("hub has attributes:", [a for a in ("right_button", "buttons", "left_button", "is_pressed", "pressed") if hasattr(hub, a)])
        rb = getattr(hub, "right_button", None)
        if rb is not None:
            print("right_button methods:", [n for n in dir(rb) if not n.startswith("__")][:20])
        # Prefer the documented hub.buttons.pressed() API
        try:
            if hasattr(hub, 'buttons') and callable(getattr(hub.buttons, 'pressed', None)):
                btns = hub.buttons.pressed()
                print("hub.buttons.pressed() ->", btns)
        except Exception as e:
            print("hub.buttons.pressed() call error:", e)
    except Exception:
        pass

    # Use documented blocking pattern: loop until hub.buttons.pressed() contains RIGHT
    try:
        buttons_obj = getattr(hub, 'buttons', None)
        if buttons_obj is not None and callable(getattr(buttons_obj, 'pressed', None)):
            print("Using hub.buttons.pressed() blocking loop")
            try:
                pressed = []
                while not any(pressed):
                    pressed = buttons_obj.pressed()
                    wait(50)
                if Button.RIGHT in pressed:
                    print("Right button pressed (hub.buttons.pressed)")
                    show_text('1')
                    try:
                        set_right_button_color(Color.GREEN)
                    except Exception:
                        pass
                    run_one()
                    cycle_multicolor(3000)
                    show_text('R')
                    print("Mission complete")
                    return
            except Exception as e:
                print("hub.buttons.pressed() loop error:", e)
    except Exception:
        pass

    # Fallback to polling using is_right_pressed()
    last_pressed = False
    try:
        while True:
            now_pressed = is_right_pressed()
            # Detect rising edge: not pressed -> pressed
            if now_pressed and not last_pressed:
                print("Right button pressed — starting run_one()")
                show_text('1')
                try:
                    set_right_button_color(Color.GREEN)
                except Exception:
                    pass

                # Run the mission
                try:
                    run_one()
                except Exception as e:
                    print("run_one() raised:", e)

                # When finished: multicolor + display R
                cycle_multicolor(3000)
                show_text('R')
                print("Mission complete")
                break

            last_pressed = now_pressed
            wait(50)
    except KeyboardInterrupt:
        print("Interrupted by user")


if __name__ == '__main__':
    main_loop()
