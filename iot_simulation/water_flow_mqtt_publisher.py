
from water_flow_sensor import generate_flow
from secure_mqtt_publisher import run_publisher


if __name__ == "__main__":
    run_publisher(
        device_id="device03",
        generate_value=generate_flow
    )