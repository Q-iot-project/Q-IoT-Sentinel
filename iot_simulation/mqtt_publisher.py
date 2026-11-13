
import json
import time

import paho.mqtt.client as mqtt

from temperature_sensor import DEVICE_ID, generate_temperature

BROKER = "127.0.0.1"
PORT = 1883
TOPIC = "q-iot/temperature"

client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2
)

try:
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_start()

    while True:
        sensor_data = {
            "device_id": DEVICE_ID,
            "temperature": generate_temperature(),
            "unit": "C"
        }

        message = json.dumps(sensor_data)

        result = client.publish(TOPIC, message, qos=1)
        result.wait_for_publish(timeout=5)

        if not result.is_published():
            raise RuntimeError("MQTT message was not published")

        print(f"Published: {message}")
        time.sleep(1)

except KeyboardInterrupt:
    print("\nMQTT publisher stopped.")

finally:
    client.disconnect()
    client.loop_stop()
