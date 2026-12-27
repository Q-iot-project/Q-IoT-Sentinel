
from water_flow_sensor import generate_flow

for i in range(100):
    flow = generate_flow()

    assert 10.0 <= flow <= 50.0, (
        f"Invalid water flow: {flow}"
    )

print("PASS: 100 water flow readings are within range.")
