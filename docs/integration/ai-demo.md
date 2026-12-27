# Q-IoT Sentinel prediction lab

## Run a disposable demonstration

Start Docker Desktop with Linux containers. On Windows, extract the project archive and double-click Start-Demo.cmd to open the lab in your browser after its checks pass. From a clean checkout of this branch with Python 3.10+ and Docker available, run the following command from the repository root.

```powershell
python scripts/demo_ai.py
```

Open http://127.0.0.1:5174 in the lab. API mode and automatic refresh are enabled by default in this container. Open **AI Intelligence** and select **Source**. Choose **network** for the offline examples, or **sensor** for live simulated readings. The default view shows the newest 50 predictions, so the early network examples eventually move outside it. Outside this lab choose API manually. The lab checks seven authenticated feeds through Vite before reporting success.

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

## Security Center and evaluation data

Run Alembic through f73ab31018dd and reapply the supplied role grants after upgrading a persistent installation. The new tables are simulation_events and security_alerts. Existing /events stays separate for compatibility.

- POST /api/security-events requires an admin bearer token and an existing device. Use the security event fields from the integration contract. Duplicate IDs return 409. An event alone never creates an alert.
- The lab submits one synthetic bad-signature fixture. Only a current, well-formed reading with valid device credentials and mismatched HMAC raises a telemetry integrity alert. The rejected sample never enters telemetry. Medium is a proposed lab severity pending team review. It signals an integrity mismatch and does not identify an attacker. PATCH /api/alerts/{alert_id}/resolve is admin only.
- GET /api/security-events and GET /api/alerts use the same dashboard read credential as /api/detections. They return the newest 50 records by default.
- GET /api/ml-metrics and GET /api/pqc-benchmarks return offline snapshots from frontend/src/evaluation.json and frontend/src/benchmark_results.json at 1d20690. Batch times describe the original experiments. Quantum experiments and cryptographic benchmarks do not run on incoming MQTT messages.
- The demo does not ingest incomplete network observations. Refer to ../ai/network_simulator_compatibility_report.md for the limitations.
