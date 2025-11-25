"""Button debug helper for Spike Prime

Run this on the hub (via pybricksdev) and press the RIGHT button.
Copy the terminal output here so I can adapt `main.py` to the exact API your hub exposes.

Important: do NOT press Ctrl+C while the BLE session is active; instead, let the
script run for a few seconds and then stop it from the hub or disconnect normally.
"""
try:
    from pybricks.hubs import PrimeHub
    from pybricks.parameters import Button
    from pybricks.tools import wait
    hub = PrimeHub()
except Exception as e:
    print('This must run on the hub via pybricksdev. Error:', e)
    raise SystemExit(1)

def safe_call(name, fn):
    try:
        return fn()
    except Exception as e:
        return f'<error: {e}>'

print('--- Button debug starting ---')
try:
    # Print some basic hub attributes
    attrs = [a for a in ('right_button', 'left_button', 'buttons', 'is_pressed', 'pressed') if hasattr(hub, a)]
    print('hub attributes:', attrs)
    rb = getattr(hub, 'right_button', None)
    if rb is not None:
        print('right_button dir (first 40):', [n for n in dir(rb) if not n.startswith('__')][:40])

    # Loop and print button states a few times
    for i in range(60):
        out = {}
        # hub.buttons() if available
        if callable(getattr(hub, 'buttons', None)):
            out['hub.buttons()'] = safe_call('buttons', lambda: hub.buttons())
        else:
            out['hub.buttons'] = getattr(hub, 'buttons', None)

        # right_button methods
        if rb is not None:
            out['right_button.pressed'] = safe_call('rb.pressed', lambda: rb.pressed() if callable(getattr(rb, 'pressed', None)) else '<no pressed>')
            out['right_button.is_pressed'] = safe_call('rb.is_pressed', lambda: rb.is_pressed() if callable(getattr(rb, 'is_pressed', None)) else '<no is_pressed>')
            out['right_button.wait_for_pressed'] = callable(getattr(rb, 'wait_for_pressed', None))

        print(i, out)
        wait(200)
except KeyboardInterrupt:
    print('Interrupted')

print('--- Button debug finished ---')
