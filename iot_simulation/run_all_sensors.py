import subprocess
import sys
import time
from pathlib import Path

from device_config import get_device_config

BASE_DIR = Path(__file__).resolve().parent

SENSORS = {
    "device01": "mqtt_publisher.py",
    "device02": "pressure_mqtt_publisher.py",
    "device03": "water_flow_mqtt_publisher.py"
}


def main():

    processes = []

    try:
        # Validate credentials before starting
        for device_id in SENSORS:
            get_device_config(device_id)

        print("Starting Q-IoT Sentinel Simulator...")

        for device_id, script in SENSORS.items():

            process = subprocess.Popen([
                sys.executable,
                "-u",
                str(BASE_DIR / script)
            ])

            processes.append(process)

            print(f"Started process: {device_id}")

        while True:

            for process in processes:
                if process.poll() is not None:
                    raise RuntimeError(
                        "A sensor process stopped unexpectedly"
                    )

            time.sleep(1)

    except KeyboardInterrupt:
        print("\nStopping all sensors...")

    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()

        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

        print("All sensor processes stopped.")


if __name__ == "__main__":
    main()