
import random
import time

DEVICE_ID = "flow_sensor_01"

def generate_flow():
    return round(random.uniform(10.0, 50.0), 2)

if __name__ == "__main__":
    try:
        while True:
            flow = generate_flow()
            print(f"Device: {DEVICE_ID} | Water Flow: {flow} L/min")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nWater flow sensor stopped.")
