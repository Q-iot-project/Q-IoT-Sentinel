import json
import time
import threading
import paho.mqtt.client as mqtt

from device_config import (
    get_device_config,
    BROKER,
    PORT,
    PUBLISH_INTERVAL,
    QOS
)

from telemetry_payload import create_payload


def run_publisher(device_id, generate_value):

    config = get_device_config(device_id)

    connected = threading.Event()
    connection_errors = []

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=device_id
    )

    def on_connect(client, userdata, flags,
                   reason_code, properties):

        if reason_code.is_failure:
            connection_errors.append(str(reason_code))

        connected.set()

    client.on_connect = on_connect

    client.username_pw_set(
        config["username"],
        config["password"]
    )

    try:
        client.connect(BROKER, PORT, keepalive=60)
        client.loop_start()

        if not connected.wait(timeout=10):
            raise TimeoutError("MQTT connection timeout")

        if connection_errors:
            raise ConnectionError(connection_errors[0])

        print(f"Connected: {device_id}")

        while True:

            payload = create_payload(
                device_id=config["device_id"],
                sensor_id=config["sensor_id"],
                sensor_type=config["sensor_type"],
                value=generate_value(),
                unit=config["unit"],
                key_hex=config["key_hex"]
            )

            message = json.dumps(
                payload,
                allow_nan=False
            )

            result = client.publish(
                config["topic"],
                message,
                qos=QOS
            )

            result.wait_for_publish(timeout=5)

            if not result.is_published():
                raise RuntimeError("MQTT publish failed")

            print(f"Published: {message}")

            time.sleep(PUBLISH_INTERVAL)

    except KeyboardInterrupt:
        print(f"\nStopped: {device_id}")

    finally:
        client.disconnect()
        client.loop_stop()