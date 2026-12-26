
from pressure_sensor import generate_pressure

for i in range(100):
    pressure = generate_pressure()

    assert 2.0 <= pressure <= 6.0, (
        f"Invalid pressure: {pressure}"
    )

print("PASS: 100 pressure readings are within range.")
