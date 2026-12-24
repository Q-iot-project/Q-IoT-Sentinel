
import json
from temperature_sensor import generate_temperature

sensor_data = {
    "device_id": "temp_sensor_01",
    "temperature": generate_temperature(),
    "unit": "C"
}

json_message = json.dumps(sensor_data)

print(json_message)
