# Q-IoT Sentinel prediction lab

## Run a disposable demonstration

Start Docker Desktop with Linux containers. From a clean checkout of this branch with Python 3.10+ and Docker available, run the following command from the repository root.

```powershell
python scripts/demo_ai.py
```

Open http://127.0.0.1:5174 and choose **API** and **Auto Refresh**. Open **AI Intelligence** and select **Source**. Choose **network** for the offline examples, or **sensor** for live simulated readings. The default view shows the newest 50 predictions, so the early network examples eventually move outside it. The dashboard opens in demo mode until you select API. The API demo covers devices, readings and detections. Other panels may show missing endpoints.

The script builds the API and UI images, starts temporary PostgreSQL, runs migrations and seeds the devices, starts an authenticated Mosquitto broker and the main-branch MQTT bridge, then launches the three sensor simulators. It sends two offline network reference inputs and checks both prediction sources through Vite. Allow time for the first image builds and at least 20 uninterrupted samples. Use Ctrl+C for cleanup or run with `--check` to exit after verification. The lab removes its own temporary database on exit. Existing local PostgreSQL, MQTT and .env files are not used. Docker images remain cached. The lab uses generated credentials visible to local Docker administrators. It is for development only.

## Integration contract

- MQTT uses the existing seven-field HMAC payload. The bridge forwards it to the authenticated FastAPI telemetry endpoint. Run only one bridge. Both MQTT_USERNAME and MQTT_PASSWORD support the previous MQTT_BACKEND_USERNAME and MQTT_BACKEND_PASSWORD fallback.
- POST /api/v1/telemetry/ commits telemetry first. The response adds prediction_status with waiting_for_window, stored or unavailable. A model failure never becomes a normal result. Failed predictions are not automatically retried.
- Each accepted insert examines its latest 20 records by insertion ID for the same device and sensor. Time must increase by one second at each step. Gaps, duplicate timestamps and out-of-order samples pause inference until a fresh valid window exists. The current telemetry format has no run ID. Only timestamps separate simulation runs. This check does not deduplicate incoming telemetry.
- POST /api/predictions/network accepts an admin bearer token and a JSON object with device_id and features. Use the exact 42 numeric keys in network_simulation/contract.py. Do not send labels or metadata. The lab attributes reference samples to device01 for display. This is a fixture association, not inferred device attribution. No live network capture or attack generation is performed.
- GET /api/detections accepts X-Backend-Token, optional source (sensor or network) and limit (1–500). The Vite development proxy injects the read token on the server. Keep write credentials out of the frontend.
- Predictions are Random Forest classifications. Scores are uncalibrated class scores. Predictions are separate from security alerts and simulation labels. No quantum inference or classification accuracy claim is made.

## Existing persistent installation

Review and back up the database before migrating. From backend, use the existing project environment and run `python -m alembic upgrade head` with a migration account, followed by `python -m app.seed_devices`. Reapply backend/security/telemetry_privileges.sql with the database owner for installations using the dedicated role. The application needs SELECT and INSERT on predictions. The disposable demo uses its own temporary database owner. Run the API with the model dependencies installed, then the MQTT bridge. The bridge needs each device's API token. Configure separate ADMIN_API_TOKEN and STUDENT_API_TOKEN values according to the main RBAC policy. Use Docker for the demo on Windows systems where native scientific packages cannot load.

## Model checks

```powershell
docker build -f backend/Dockerfile.ai -t qiot-ai:lab backend
docker run --rm --network none qiot-ai:lab
```

The sensor model comes from Zaid's 494e34c. Its size and SHA-256 pin match the tracked artifact and sensor specification. The simulator uses Laith's a6f568f scripts, with network fixtures from 3e77908. The Docker MQTT configuration comes from 514e1b4. The main API bridge is the single ingestion path.
