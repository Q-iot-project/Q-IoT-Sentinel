"""Test the bridge's validation, forwarding and log boundary without a broker."""
import json
import os
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.services.mqtt_consumer import MQTTConsumer, MAX_PAYLOAD_BYTES


class TestMQTTBridge(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        # Do not initialize Paho or open network sockets.
        self.bridge = MQTTConsumer.__new__(MQTTConsumer)
        self.bridge.api_url = "http://127.0.0.1:8000/api/v1/telemetry/"
        self.bridge.http_client = MagicMock()
        self.bridge.http_client.post = AsyncMock()
        self.bridge.http_client.post.return_value.is_success = True
        self.topic = "qiot/telemetry/device01/temperature"

    async def test_invalid_json_logged_without_payload(self):
        sentinel = "synthetic-sensitive-marker"
        with self.assertLogs("qiot.mqtt", level="WARNING") as captured:
            await self.bridge.forward_to_api(self.topic, sentinel.encode())
        self.assertIn("Invalid JSON", " ".join(captured.output))
        self.assertNotIn(sentinel, " ".join(captured.output))
        self.bridge.http_client.post.assert_not_awaited()

    async def test_oversized_payload_rejected(self):
        with self.assertLogs("qiot.mqtt", level="WARNING") as captured:
            await self.bridge.forward_to_api(self.topic, b"x" * (MAX_PAYLOAD_BYTES + 1))
        self.assertIn("Oversized", " ".join(captured.output))
        self.bridge.http_client.post.assert_not_awaited()

    async def test_invalid_device_and_mismatched_topic(self):
        for device in ("device02", "unknown", [], None):
            with self.subTest(device_type=type(device).__name__):
                with self.assertLogs("qiot.mqtt", level="WARNING"):
                    await self.bridge.forward_to_api(
                        self.topic, json.dumps({"device_id": device}).encode())
        self.bridge.http_client.post.assert_not_awaited()

    async def test_correct_topic_passes_expected_token(self):
        with patch.dict(os.environ, {"DEVICE01_API_TOKEN": "synthetic-bridge-token"}):
            await self.bridge.forward_to_api(self.topic, b'{"device_id":"device01"}')
        self.bridge.http_client.post.assert_awaited_once_with(
            self.bridge.api_url, json={"device_id": "device01"},
            headers={"X-Device-Token": "synthetic-bridge-token"})
