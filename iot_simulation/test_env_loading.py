import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from dotenv import load_dotenv
from device_config import get_device_config

TEST_PASSWORD = "test_password"
TEST_KEY = "11" * 32

with TemporaryDirectory() as temp_dir:

    env_file = Path(temp_dir) / ".env"

    env_file.write_text(
        f"DEVICE01_MQTT_PASSWORD={TEST_PASSWORD}\n"
        f"DEVICE01_HMAC_KEY={TEST_KEY}\n",
        encoding="utf-8"
    )

    with patch.dict(os.environ, {}, clear=True):

        assert load_dotenv(env_file, override=False)

        print("PASS: Environment file loaded")

        config = get_device_config("device01")

        assert config["password"] == TEST_PASSWORD
        print("PASS: MQTT password loaded")

        assert config["key_hex"] == TEST_KEY
        print("PASS: HMAC key loaded")

        os.environ["DEVICE01_MQTT_PASSWORD"] = "existing_password"

        load_dotenv(env_file, override=False)

        assert (
            get_device_config("device01")["password"]
            == "existing_password"
        )

        print("PASS: Existing variables preserved")

print("\nAll environment loading tests passed.")