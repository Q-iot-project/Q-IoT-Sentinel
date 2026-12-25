
from temperature_sensor import generate_temperature
from secure_mqtt_publisher import run_publisher


if __name__ == "__main__":
    run_publisher(
        device_id="device01",
        generate_value=generate_temperature
    )
