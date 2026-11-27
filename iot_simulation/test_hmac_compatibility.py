from telemetry_security import generate_signature

# Shared test vector - not a real device key
TEST_KEY = "11" * 32

EXPECTED_SIGNATURE = (
    "3d28b5b34d1b5528b306395af81ae09fe"
    "5f75f8d55ec7d325fedc66002078754"
)

signature = generate_signature(
    device_id="device01",
    sensor_id="temp_sensor_01",
    sensor_type="temperature",
    value=25.60,
    unit="C",
    timestamp=1795800000,
    key_hex=TEST_KEY
)

print("Expected:", EXPECTED_SIGNATURE)
print("Actual:  ", signature)

assert signature == EXPECTED_SIGNATURE, (
    "HMAC compatibility test failed"
)

print("\nPASS: HMAC compatibility test")
print("Simulator matches the shared test vector.")