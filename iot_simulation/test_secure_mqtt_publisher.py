import json
from unittest.mock import patch, MagicMock

from secure_mqtt_publisher import run_publisher
from telemetry_security import generate_signature

TEST_PASSWORD = "test_password"
TEST_KEY = "01" * 32

devices = [
    ("device01", "temperature", 25.60),
    ("device02", "pressure", 4.50),
    ("device03", "water-flow", 32.50)
]

for device_id, sensor_type, value in devices:

    prefix = device_id.upper()

    test_env = {
        f"{prefix}_MQTT_PASSWORD": TEST_PASSWORD,
        f"{prefix}_HMAC_KEY": TEST_KEY
    }

    with patch.dict("os.environ", test_env, clear=True):

        with patch(
            "secure_mqtt_publisher.mqtt.Client"
        ) as mock_client:

            client = mock_client.return_value

            def simulate_connection():
                reason = MagicMock()
                reason.is_failure = False

                client.on_connect(
                    client, None, None, reason, None
                )

            client.loop_start.side_effect = (
                simulate_connection
            )

            result = MagicMock()
            result.is_published.return_value = True
            client.publish.return_value = result

            with patch(
                "secure_mqtt_publisher.time.sleep",
                side_effect=KeyboardInterrupt
            ):
                run_publisher(device_id, lambda: value)

            client.username_pw_set.assert_called_once_with(
                device_id, TEST_PASSWORD
            )

            client.connect.assert_called_once_with(
                "127.0.0.1", 1883, keepalive=60
            )

            client.publish.assert_called_once()

            args, kwargs = client.publish.call_args

            expected_topic = (
                f"qiot/telemetry/{device_id}/{sensor_type}"
            )

            assert args[0] == expected_topic
            assert kwargs["qos"] == 1

            payload = json.loads(args[1])

            assert payload["device_id"] == device_id
            assert payload["sensor_type"] == sensor_type
            assert payload["value"] == value

            signature = payload.pop("signature")

            assert signature == generate_signature(
                **payload,
                key_hex=TEST_KEY
            )

            client.disconnect.assert_called_once()
            client.loop_stop.assert_called_once()

            print(f"PASS: {device_id} secure publishing")
            print()

print("All secure MQTT publisher tests passed.")