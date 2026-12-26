
from pressure_sensor import generate_pressure
from secure_mqtt_publisher import run_publisher


if __name__ == "__main__":
    run_publisher(
        device_id="device02",
        generate_value=generate_pressure
    )