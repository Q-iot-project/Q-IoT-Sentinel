from telemetry_security import generate_signature

# Test key only - not a real device key
TEST_KEY = "01" * 32

data = {
    "device_id": "device01",
    "sensor_id": "temp_sensor_01",
    "sensor_type": "temperature",
    "value": 25.60,
    "unit": "C",
    "timestamp": 1795790400
}

signature = generate_signature(**data, key_hex=TEST_KEY)

expected = (
    "ef5ff5ef3ed3aadaf72c72ab505d30ef"
    "51d391c97d1a93971ac45f007b4f3af0"
)

# Test 1: Correct signature
assert signature == expected
print("PASS: Correct HMAC signature")

# Test 2: Same data, same signature
assert signature == generate_signature(
    **data, key_hex=TEST_KEY
)
print("PASS: Signature consistency")

# Test 3: Modified sensor reading
modified_data = data.copy()
modified_data["value"] = 30.50

modified_signature = generate_signature(
    **modified_data, key_hex=TEST_KEY
)

assert signature != modified_signature
print("PASS: Data tampering changes signature")

# Test 4: Invalid key
try:
    generate_signature(**data, key_hex="1234")
except ValueError:
    print("PASS: Invalid key rejected")
else:
    raise AssertionError("Invalid key accepted")

print("\nAll security tests passed.")