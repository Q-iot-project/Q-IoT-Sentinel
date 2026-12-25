
import random
import time

DEVICE_ID = "temp_sensor_01"


def generate_temperature():
    return round(random.uniform(20.0, 35.0), 2)


if __name__ == "__main__":
    try:
        while True:
            temperature = generate_temperature()

            print(
                f"Device: {DEVICE_ID} | "
                f"Temperature: {temperature} C"
            )

            time.sleep(1)

    except KeyboardInterrupt:
        print("\nTemperature sensor stopped.")

