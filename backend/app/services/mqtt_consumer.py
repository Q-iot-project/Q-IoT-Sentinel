import os
import time
import logging

import paho.mqtt.client as mqtt

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.database import SessionLocal
from app.models.telemetry import TelemetryInput
from app.core.security import verify_telemetry_signature
from app.services.telemetry_service import save_telemetry


logger = logging.getLogger(__name__)

MQTT_TOPIC = "qiot/telemetry/#"

MAX_MESSAGE_AGE = 300
MAX_FUTURE_SKEW = 30


def process_message(topic: str, payload: bytes):

    # 1. Validate JSON and telemetry schema
    data = TelemetryInput.model_validate_json(payload)

    # 2. Verify MQTT topic
    expected_topic = (
        f"qiot/telemetry/"
        f"{data.device_id}/{data.sensor_type}"
    )

    if topic != expected_topic:
        raise ValueError("MQTT topic does not match payload")

    # 3. Verify timestamp
    now = int(time.time())

    if (
        data.timestamp < now - MAX_MESSAGE_AGE
        or data.timestamp > now + MAX_FUTURE_SKEW
    ):
        raise ValueError("Invalid or expired timestamp")

    # 4. Verify HMAC signature
    verify_telemetry_signature(
        device_id=data.device_id,
        sensor_id=data.sensor_id,
        sensor_type=data.sensor_type,
        value=data.value,
        unit=data.unit,
        timestamp=data.timestamp,
        signature=data.signature
    )

    # 5. Store telemetry in PostgreSQL
    with SessionLocal() as db:

        record = save_telemetry(
            db=db,
            device_id=data.device_id,
            sensor_id=data.sensor_id,
            sensor_type=data.sensor_type,
            value=data.value,
            unit=data.unit,
            timestamp=data.timestamp
        )

        record_id = record.id

    logger.info(
        "Telemetry stored: device=%s id=%s",
        data.device_id,
        record_id
    )

    return record_id


def on_connect(
    client,
    userdata,
    flags,
    reason_code,
    properties
):

    if reason_code.is_failure:
        logger.error(
            "MQTT connection failed: %s",
            reason_code
        )
        return

    logger.info("Connected to MQTT Broker")

    result, _ = client.subscribe(MQTT_TOPIC, qos=1)

    if result != mqtt.MQTT_ERR_SUCCESS:
        logger.error("MQTT subscription request failed")


def on_subscribe(
    client,
    userdata,
    mid,
    reason_codes,
    properties
):

    if any(code.is_failure for code in reason_codes):
        logger.error("MQTT subscription rejected")
        return

    logger.info("Subscribed to %s", MQTT_TOPIC)


def on_message(client, userdata, message):

    try:

        process_message(
            message.topic,
            message.payload
        )

    except ValidationError:
        logger.warning("Invalid telemetry payload")

    except HTTPException:
        logger.warning("Telemetry authentication failed")

    except ValueError as exc:
        logger.warning("Telemetry rejected: %s", exc)

    except SQLAlchemyError:
        logger.error("Telemetry database operation failed")

    except Exception:
        logger.exception("Unexpected MQTT processing error")


def run_consumer():

    host = os.getenv("MQTT_HOST", "127.0.0.1")
    port = int(os.getenv("MQTT_PORT", "1883"))

    username = os.getenv("MQTT_BACKEND_USERNAME", "backend")
    password = os.getenv("MQTT_BACKEND_PASSWORD")

    if not password:
        raise RuntimeError("Missing MQTT_BACKEND_PASSWORD")

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="qiot-backend-consumer"
    )

    client.username_pw_set(username, password)

    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message

    client.reconnect_delay_set(
        min_delay=1,
        max_delay=30
    )

    try:

        logger.info(
            "Connecting to MQTT Broker at %s:%s",
            host,
            port
        )

        client.connect(host, port, keepalive=60)
        client.loop_forever()

    except KeyboardInterrupt:
        logger.info("MQTT Consumer stopped")

    finally:
        client.disconnect()


if __name__ == "__main__":

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    run_consumer()