import asyncio
import json
import logging
import os

from contextlib import suppress

import httpx
from urllib.parse import urlsplit

from dotenv import load_dotenv
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

logger = logging.getLogger("qiot.mqtt")


DEVICE_TOPICS = {
    "device01": "qiot/telemetry/device01/temperature",
    "device02": "qiot/telemetry/device02/pressure",
    "device03": "qiot/telemetry/device03/water-flow",
}

API_TOKEN_VARIABLES = {
    "device01": "DEVICE01_API_TOKEN",
    "device02": "DEVICE02_API_TOKEN",
    "device03": "DEVICE03_API_TOKEN",
}


MAX_PAYLOAD_BYTES = 16384


class MQTTConsumer:

    def __init__(self):
        import paho.mqtt.client as mqtt
        self.mqtt = mqtt
        self.host = os.getenv("MQTT_HOST", "127.0.0.1")
        self.port = int(os.getenv("MQTT_PORT", "1883"))
        self.username = os.getenv("MQTT_USERNAME") or os.getenv("MQTT_BACKEND_USERNAME", "backend")
        self.password = os.getenv("MQTT_PASSWORD") or os.getenv("MQTT_BACKEND_PASSWORD")

        self.api_url = os.getenv(
            "TELEMETRY_API_URL",
            "http://127.0.0.1:8000/api/v1/telemetry/"
        )

        # Never send device tokens to an external URL from this lab bridge.
        parsed = urlsplit(self.api_url)
        if (parsed.scheme != "http" or parsed.hostname not in
            {"127.0.0.1", "localhost", "::1"} or parsed.username or
            parsed.password or parsed.query or parsed.fragment):
            raise ValueError("Telemetry API must be a local HTTP endpoint")
        if parsed.path in ("", "/"):
            self.api_url = self.api_url.rstrip("/") + "/api/v1/telemetry/"
        elif parsed.path != "/api/v1/telemetry/":
            raise ValueError("Unexpected telemetry API path")
        if self.host not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("MQTT broker must be local in this simulation")

        if not self.username or not self.password:
            raise RuntimeError("MQTT backend credentials are missing")

        self.loop = None
        self.queue = None
        self.worker_task = None
        self.http_client = None

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="qiot-backend-consumer",
            protocol=mqtt.MQTTv311
        )

        self.client.username_pw_set(
            self.username,
            self.password
        )

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

    def on_connect(
        self,
        client,
        userdata,
        flags,
        reason_code,
        properties
    ):
        if reason_code.is_failure:
            logger.error("MQTT connection rejected: %s", reason_code)
            return

        logger.info("Connected to MQTT broker")

        client.subscribe("qiot/telemetry/#", qos=1)

    def on_disconnect(
        self,
        client,
        userdata,
        disconnect_flags,
        reason_code,
        properties
    ):
        logger.warning("MQTT disconnected: %s", reason_code)

    def on_message(self, client, userdata, message):

        if self.loop is None or self.queue is None:
            return

        if len(message.payload) > MAX_PAYLOAD_BYTES:
            logger.warning("Oversized MQTT payload rejected")
            return
        try:
            self.loop.call_soon_threadsafe(
                self.enqueue_message,
                message.topic,
                message.payload
            )
        except RuntimeError:
            logger.warning("Message received while consumer is stopping")

    def enqueue_message(self, topic, payload):

        try:
            self.queue.put_nowait((topic, payload))
        except asyncio.QueueFull:
            logger.error("MQTT processing queue is full; message dropped")

    async def process_messages(self):

        while True:
            topic, payload = await self.queue.get()

            try:
                await self.forward_to_api(topic, payload)

            except Exception:
                logger.error("Failed to process MQTT message")

            finally:
                self.queue.task_done()

    async def forward_to_api(self, topic, payload):
        if len(payload) > MAX_PAYLOAD_BYTES:
            logger.warning("Oversized MQTT payload rejected")
            return

        try:
            data = json.loads(payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("Invalid JSON received on MQTT telemetry topic")
            return

        if not isinstance(data, dict):
            logger.warning("MQTT payload must be a JSON object")
            return

        device_id = data.get("device_id")

        expected_topic = DEVICE_TOPICS.get(device_id) if isinstance(device_id, str) else None

        if not expected_topic or topic != expected_topic:
            logger.warning("Device/topic mismatch")
            return

        token_variable = API_TOKEN_VARIABLES[device_id]
        device_token = os.getenv(token_variable)

        if not device_token:
            logger.error("API token is not configured for %s", device_id)
            return

        response = await self.http_client.post(
            self.api_url,
            json=data,
            headers={
                "X-Device-Token": device_token
            }
        )

        if response.is_success:
            logger.info("Telemetry accepted from %s", device_id)
        else:
            logger.warning(
                "Telemetry rejected for %s: HTTP %s",
                device_id,
                response.status_code
            )

    async def start(self):

        self.loop = asyncio.get_running_loop()
        self.queue = asyncio.Queue(maxsize=1000)

        self.http_client = httpx.AsyncClient(
            timeout=httpx.Timeout(10.0), trust_env=False
        )

        self.worker_task = asyncio.create_task(
            self.process_messages()
        )

        try:
            result = self.client.connect(
                self.host,
                self.port,
                keepalive=60
            )

            if result != self.mqtt.MQTT_ERR_SUCCESS:
                raise RuntimeError(
                    f"MQTT connection failed: {result}"
                )

            self.client.loop_start()

            logger.info(
                "MQTT consumer started at %s:%s",
                self.host,
                self.port
            )

        except Exception:
            self.worker_task.cancel()
            with suppress(asyncio.CancelledError):
                await self.worker_task

            await self.http_client.aclose()
            self.http_client = None
            raise

    async def stop(self):

        if self.client.is_connected():
            self.client.disconnect()

        self.client.loop_stop()

        if self.worker_task:
            self.worker_task.cancel()

            with suppress(asyncio.CancelledError):
                await self.worker_task

        if self.http_client:
            await self.http_client.aclose()
            self.http_client = None

        logger.info("MQTT consumer stopped")


async def main():
    """Run as a separate local bridge after starting MQTT and the backend."""
    logging.basicConfig(level=logging.INFO)
    consumer = MQTTConsumer()
    await consumer.start()
    try:
        await asyncio.Event().wait()
    finally:
        await consumer.stop()


if __name__ == "__main__":
    asyncio.run(main())
