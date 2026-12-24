# MQTT Backend Integration Report

## 1. Project Information

- **Project:** Q-IoT Sentinel
- **Integration Date:** December 24, 2026
- **Responsible Engineer:** Qusai Hamed — Backend & Database
- **Collaborating Members:** Laith — IoT Simulator, Mahmoud — Frontend
- **Branch:** `feature/backend-mock-endpoints`
- **Verified Commit:** `31741ae`
- **Data Contract:** v0.2
- **Status:** Local End-to-End Telemetry Integration Successful

## 2. Integration Objective

The objective of this integration is to establish a secure and automated telemetry pipeline connecting the IoT Simulator, MQTT Broker, Backend, PostgreSQL database, and React Dashboard.

Sensor readings are generated, transmitted, validated, stored, and displayed without manual data insertion.

## 3. System Architecture

```text
IoT Simulator
      |
      v
MQTT Broker (Docker + Mosquitto)
      |
      v
MQTT Consumer
      |
      v
Telemetry and HMAC Validation
      |
      v
PostgreSQL Database
      |
      v
FastAPI Backend
      |
      v
React Dashboard
```

## 4. Supported IoT Devices

| Device ID | Sensor ID | Sensor Type | Unit |
|---|---|---|---|
| device01 | temp_sensor_01 | Temperature | C |
| device02 | pressure_sensor_01 | Pressure | bar |
| device03 | flow_sensor_01 | Water Flow | L/min |

All three simulated devices successfully connected to the MQTT Broker and transmitted telemetry.

## 5. Technologies Used

- Python
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Psycopg
- Paho MQTT
- Eclipse Mosquitto
- Docker Desktop
- React
- HMAC-SHA256

## 6. Backend Implementation

The MQTT Consumer is implemented in:

`backend/app/services/mqtt_consumer.py`

Its responsibilities include:

- Connecting to the authenticated MQTT Broker.
- Subscribing to `qiot/telemetry/#`.
- Validating incoming JSON payloads.
- Validating telemetry fields.
- Verifying MQTT topic consistency.
- Validating message timestamps.
- Verifying HMAC-SHA256 signatures.
- Storing valid telemetry in PostgreSQL.
- Updating device last-seen timestamps.
- Logging accepted and rejected messages.

## 7. Database Integration

Database name: `qiot_sentinel`

### Devices Table

The devices table stores registered device identities, sensor information, measurement units, creation timestamps, and last-seen timestamps.

### Telemetry Table

The telemetry table stores validated sensor readings and associates each reading with its registered device.

The relationship between devices and telemetry is one-to-many.

### Database Verification Results

The following results were observed during local integration verification on December 24, 2026:

| Device | Sensor Type | Stored Readings |
|---|---|---:|
| device01 | Temperature | 1376 |
| device02 | Pressure | 1372 |
| device03 | Water Flow | 1372 |
| **Total** | | **4120** |

These counts include previously stored telemetry and integration test records.

All three devices were also confirmed as ONLINE using a temporary 30-second last-seen threshold.

The final device timeout threshold remains subject to team agreement.

## 8. Security Validation Results

| Test | Result |
|---|---|
| Temperature telemetry storage | PASS |
| Pressure telemetry storage | PASS |
| Water flow telemetry storage | PASS |
| Invalid HMAC rejection | PASS |
| Incorrect MQTT topic rejection | PASS |
| Expired timestamp rejection | PASS |
| Invalid JSON rejection | PASS |
| MQTT device authentication | PASS |

MQTT authentication and access control are enabled.

Real passwords, API tokens, and HMAC keys must not be committed to GitHub.

Timestamp validation is implemented, but atomic duplicate detection and complete replay protection remain pending.

## 9. Docker MQTT Integration

The Docker-specific Mosquitto configuration is located at:

`mqtt/config/mosquitto.docker.conf`

The local MQTT environment uses:

- Docker image: `eclipse-mosquitto:2`
- Container name: `qiot-mqtt`
- Host: `127.0.0.1`
- Port: `1883`
- Anonymous access: Disabled
- Password authentication: Enabled
- Access control: Enabled
- Persistence: Enabled

The Docker configuration was committed and pushed successfully.

## 10. Frontend Integration

The React Dashboard was tested using API mode.

The following functionality was verified:

- Retrieval of telemetry through the Backend API.
- Display of temperature readings.
- Display of pressure readings.
- Display of water flow readings.
- Display of telemetry history.
- Automatic refresh of sensor readings.

The displayed readings changed automatically while the IoT Simulator and MQTT Consumer were running.

## 11. Local Startup Procedure

### Prerequisites

- Docker Desktop running.
- PostgreSQL running.
- Backend Python virtual environment configured.
- Frontend dependencies installed.
- IoT Simulator files available locally.
- MQTT user accounts and password file configured.
- Matching HMAC keys configured for the Backend and IoT Simulator.
- Frontend API configuration and authentication configured.

### Start MQTT Broker

For an existing configured container:

```powershell
docker start qiot-mqtt
docker logs --tail 15 qiot-mqtt
```

### Terminal 1 — MQTT Consumer

From the backend directory:

```powershell
.\.venv\Scripts\Activate.ps1
$env:PATH = "C:\Program Files\PostgreSQL\18\bin;" + $env:PATH
$env:PSYCOPG_IMPL = "python"
python -m app.services.mqtt_consumer
```

The PostgreSQL library path may differ between development environments.

### Terminal 2 — IoT Simulator

From the project root:

```powershell
.\backend\.venv\Scripts\Activate.ps1
python .\iot_simulation\run_all_sensors.py
```

### Terminal 3 — FastAPI Backend

From the backend directory:

```powershell
.\.venv\Scripts\Activate.ps1
$env:PATH = "C:\Program Files\PostgreSQL\18\bin;" + $env:PATH
$env:PSYCOPG_IMPL = "python"
python -m uvicorn app.main:app --reload --port 8000
```

### Terminal 4 — React Dashboard

From the frontend directory:

```powershell
npm.cmd run dev
```

Open:

`http://localhost:5173`

Select API mode to display Backend telemetry.

## 12. GitHub Progress

| Commit | Description |
|---|---|
| `84149e4` | Add MQTT consumer, telemetry validation and integration checks |
| `31741ae` | Add Docker Mosquitto configuration for local MQTT integration |

The Backend branch was successfully synchronized with its remote branch.

The IoT Simulator was tested using locally available files from Laith's branch. Formal branch integration remains pending.

## 13. Remaining Tasks

- Coordinate formal IoT Simulator branch integration.
- Document reproducible MQTT container provisioning.
- Rotate development credentials exposed during troubleshooting.
- Integrate the AI prediction pipeline with Zaid.
- Implement message ID uniqueness and atomic duplicate detection.
- Complete replay protection.
- Implement Security Events and Alerts persistence.
- Integrate Detection Results and ML Metrics.
- Review PQC integration compatibility.
- Perform final system-wide integration and security testing.

## 14. Conclusion

The core telemetry pipeline has been successfully integrated and verified in the local development environment.

The three simulated IoT devices transmit telemetry through an authenticated MQTT Broker. The Backend validates and stores the readings in PostgreSQL, and the React Dashboard retrieves and automatically displays updated readings.

This milestone establishes the foundation for subsequent AI, security monitoring, and post-quantum cryptography integration.

Full project completion and production readiness remain subject to the remaining integration and security tasks.

## 15. Docker Container Provisioning

The following configuration was verified during local integration testing.

| Configuration | Value |
|---|---|
| Docker Image | eclipse-mosquitto:2 |
| Tested Mosquitto Version | 2.1.4 |
| Container Name | qiot-mqtt |
| Host Binding | 127.0.0.1:1883 |
| Container Port | 1883 |
| Configuration Mount | /mosquitto/config |
| Data Mount | /mosquitto/data |
| Restart Policy | no |

### Create the MQTT Data Directory

Run from the project root:

```powershell
New-Item -ItemType Directory -Path mqtt/data -Force
```

### MQTT Authentication Prerequisites

The MQTT password file must contain the following users:

- device01
- device02
- device03
- backend

The password file must be readable by the Mosquitto process inside the container.

Device MQTT passwords must match the simulator environment configuration. Backend MQTT credentials must match the Backend environment configuration.

### Create and Start the Container

Run from the project root:

```powershell
docker run -d `
    --name qiot-mqtt `
    -p 127.0.0.1:1883:1883 `
    --mount "type=bind,source=$($PWD.Path)\mqtt\config,target=/mosquitto/config" `
    --mount "type=bind,source=$($PWD.Path)\mqtt\data,target=/mosquitto/data" `
    eclipse-mosquitto:2 `
    mosquitto -c /mosquitto/config/mosquitto.docker.conf
```

This command is intended for initial container creation after configuring the required password file and permissions.

Do not recreate an existing working container unnecessarily.

### Verify Container Status

```powershell
docker ps --filter "name=qiot-mqtt"
docker logs --tail 15 qiot-mqtt
```

Expected broker startup messages:

```text
Opening ipv4 listen socket on port 1883.
mosquitto version 2.1.4 running
```

### Security Requirements

- Anonymous MQTT access must remain disabled.
- MQTT access control must remain enabled.
- Credentials must not be committed to GitHub.
- MQTT password file permissions must be restricted.
- Development credentials must be rotated before shared deployment.
- The current configuration is intended for local development.

MQTT account provisioning and password-file permission handling still require a reproducible setup procedure for new environments.

## 16. Integration Acceptance Results

| Acceptance Criterion | Result |
|---|---|
| MQTT Broker operational | PASS |
| Authentication of all three devices | PASS |
| MQTT Consumer subscription | PASS |
| HMAC signature validation | PASS |
| Automatic PostgreSQL persistence | PASS |
| Continuous telemetry ingestion | PASS |
| Device last-seen updates | PASS |
| Dashboard API integration | PASS |
| Automatic Dashboard refresh | PASS |

**Final milestone status:** Local end-to-end telemetry integration successful.

Formal branch integration, reproducible credential provisioning, and remaining security features are pending.