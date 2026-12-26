from unittest.mock import patch
from device_config import get_device_config

TEST_PASSWORD = "test_password"
TEST_KEY = "01" * 32

devices = {
    "device01": "temperature",
    "device02": "pressure",
    "device03": "water-flow"
}

for device_id, sensor_type in devices.items():

    prefix = device_id.upper()

    test_env = {
        f"{prefix}_MQTT_PASSWORD": TEST_PASSWORD,
        f"{prefix}_HMAC_KEY": TEST_KEY
    }

    with patch.dict("os.environ", test_env, clear=True):

        config = get_device_config(device_id)

        assert config["device_id"] == device_id
        assert config["username"] == device_id
        assert config["password"] == TEST_PASSWORD
        assert config["key_hex"] == TEST_KEY
        assert config["sensor_type"] == sensor_type

        assert config["topic"] == (
            f"qiot/telemetry/{device_id}/{sensor_type}"
        )

        print(f"PASS: {device_id} configuration")

# Test missing credentials
with patch.dict("os.environ", {}, clear=True):

    try:
        get_device_config("device01")
    except ValueError:
        print("PASS: Missing credentials rejected")
    else:
        raise AssertionError("Missing credentials accepted")

# Test missing HMAC key
with patch.dict(
    "os.environ",
    {"DEVICE01_MQTT_PASSWORD": TEST_PASSWORD},
    clear=True
):
    try:
        get_device_config("device01")
    except ValueError:
        print("PASS: Missing HMAC key rejected")
    else:
        raise AssertionError("Missing HMAC key accepted")

print("\nAll device configuration tests passed.")