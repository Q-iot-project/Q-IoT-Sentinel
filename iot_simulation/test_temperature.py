

from temperature_sensor import generate_temperature

for i in range(100):
    temperature = generate_temperature()

    assert 20.0 <= temperature <= 35.0, (
        f"Invalid temperature: {temperature}"
    )

print("PASS: 100 sensor readings are within range.")
