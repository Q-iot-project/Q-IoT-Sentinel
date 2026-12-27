
import random
import time

DEVICE_ID = "pressure_sensor_01"

def generate_pressure():
    return round(random.uniform(2.0, 6.0), 2)

if __name__ == "__main__":
    try:
        while True:
            pressure = generate_pressure()
            print(f"Device: {DEVICE_ID} | Pressure: {pressure} bar")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nPressure sensor stopped.")
