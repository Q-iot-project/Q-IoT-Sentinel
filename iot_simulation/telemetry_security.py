import hashlib
import hmac


def generate_signature(
    device_id,
    sensor_id,
    sensor_type,
    value,
    unit,
    timestamp,
    key_hex
):
    key = bytes.fromhex(key_hex)

    if len(key_hex) != 64 or len(key) != 32:
        raise ValueError("HMAC key must be 32 bytes")

    message = (
        f"{device_id}|{sensor_id}|{sensor_type}|"
        f"{value:.6f}|{unit}|{timestamp}"
    )

    signature = hmac.new(
        key,
        message.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    return signature