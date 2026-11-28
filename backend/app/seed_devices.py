from sqlalchemy.dialects.postgresql import insert

from app.database import SessionLocal
from app.models.db_models import Device


DEVICES = [
    {
        "device_id": "device01",
        "sensor_id": "temp_sensor_01",
        "sensor_type": "temperature",
        "unit": "C"
    },
    {
        "device_id": "device02",
        "sensor_id": "pressure_sensor_01",
        "sensor_type": "pressure",
        "unit": "bar"
    },
    {
        "device_id": "device03",
        "sensor_id": "flow_sensor_01",
        "sensor_type": "water-flow",
        "unit": "L/min"
    }
]


def seed_devices():
    with SessionLocal.begin() as db:

        statement = insert(Device).values(DEVICES)

        statement = statement.on_conflict_do_nothing(
            index_elements=["device_id"]
        )

        db.execute(statement)

    print("Devices seeded successfully!")


if __name__ == "__main__":
    seed_devices()