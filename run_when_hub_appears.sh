#!/usr/bin/env zsh
# save as run_when_hub_appears.sh and make executable: chmod +x run_when_hub_appears.sh
echo "Waiting for a BLE device that looks like a Spike/Pybricks hub..."
while true; do
  out=$(system_profiler SPBluetoothDataType 2>/dev/null | egrep -i "Name:|Address:|SPIKE|pybricks|LEGO" -A2 -B1)
  if [[ -n "$out" ]]; then
    echo "Found BLE info:"
    echo "$out"
    # Try to extract a likely device name (first line with Name:)
    devname=$(echo "$out" | egrep -i "Name:" | sed -E 's/^[[:space:]]*Name:[[:space:]]*//' | head -n1)
    if [[ -n "$devname" ]]; then
      echo "Attempting pybricksdev with name: $devname"
      pybricksdev run --wait -n "$devname" ble test_pybricks_spike_prime.py
    else
      echo "No Name found; attempting generic pybricksdev scan..."
      pybricksdev run --wait ble test_pybricks_spike_prime.py
    fi
    exit_code=$?
    echo "pybricksdev exited with code $exit_code"
    exit $exit_code
  fi
  sleep 1
done