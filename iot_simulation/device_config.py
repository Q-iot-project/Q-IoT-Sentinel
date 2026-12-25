import os
from pathlib import Path
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=False)

BROKER = "127.0.0.1"
PORT = 1883
PUBLISH_INTERVAL = 1
QOS = 1

DEVICES = {
    "device01": {
        "sensor_id": "temp_sensor_01",
        "sensor_type": "temperature",
        "unit": "C",
        "topic": "qiot/telemetry/device01/temperature"
    },
    "device02": {
        "sensor_id": "pressure_sensor_01",
        "sensor_type": "pressure",
        "unit": "bar",
        "topic": "qiot/telemetry/device02/pressure"
    },
    "device03": {
        "sensor_id": "flow_sensor_01",
        "sensor_type": "water-flow",
        "unit": "L/min",
        "topic": "qiot/telemetry/device03/water-flow"
    }
}


def get_device_config(device_id):

    config = DEVICES[device_id].copy()

    prefix = device_id.upper()

    config["device_id"] = device_id
    config["username"] = device_id
    config["password"] = os.getenv(
        f"{prefix}_MQTT_PASSWORD"
    )
    config["key_hex"] = os.getenv(
        f"{prefix}_HMAC_KEY"
    )

    if not config["password"]:
        raise ValueError(
            f"Missing MQTT password for {device_id}"
        )

    if not config["key_hex"]:
        raise ValueError(
            f"Missing HMAC key for {device_id}"
        )

    return config