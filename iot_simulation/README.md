# Q-IoT Sentinel – Secure IoT Simulator

## Overview

The Secure IoT Simulator generates synthetic industrial sensor readings and publishes authenticated telemetry through MQTT. It is designed to integrate with the Q-IoT Sentinel security verification module, MQTT Consumer, and FastAPI backend.

## Simulated Devices

| Device ID | Sensor | Range | Unit |
|---|---|---|---|
| device01 | Temperature | 20–35 | C |
| device02 | Pressure | 2–6 | bar |
| device03 | Water Flow | 10–50 | L/min |

The readings are synthetic and do not represent actual industrial measurements.

## Security Features

- HMAC-SHA256 message authentication.
- Independent credentials and HMAC keys for each device.
- Unified JSON telemetry format.
- Unix timestamps in UTC.
- MQTT username and password authentication.
- Environment-based credential management.
- MQTT QoS Level 1.

## MQTT Configuration

- Host: 127.0.0.1
- Port: 1883
- Publishing interval: 1 second per device
- QoS: 1

### MQTT Topics

- qiot/telemetry/device01/temperature
- qiot/telemetry/device02/pressure
- qiot/telemetry/device03/water-flow

## Telemetry Format

Each telemetry message contains seven fields:

- device_id
- sensor_id
- sensor_type
- value
- unit
- timestamp
- signature

The HMAC signature uses UTF-8 encoding, six decimal places for sensor values, and lowercase hexadecimal output.

## Environment Configuration

Create a local `.env` file inside the `iot_simulation` directory using `.env.example` as a template.

Required environment variables:

- DEVICE01_MQTT_PASSWORD
- DEVICE01_HMAC_KEY
- DEVICE02_MQTT_PASSWORD
- DEVICE02_HMAC_KEY
- DEVICE03_MQTT_PASSWORD
- DEVICE03_HMAC_KEY

Each HMAC key must contain 64 hexadecimal characters representing 32 bytes.

Never commit actual credentials or HMAC keys to GitHub.

## Running the Simulator

Activate the project virtual environment and install the dependencies listed in requirements.txt.

Ensure that the authenticated MQTT Broker is running and that all three device accounts and ACL permissions are configured.

From the project root, run:

`python iot_simulation/run_all_sensors.py`

Press Ctrl+C to stop the simulator.

## Testing

The simulator includes tests for:

- Temperature sensor generation.
- Pressure sensor generation.
- Water flow sensor generation.
- HMAC signature generation.
- HMAC compatibility.
- Unified telemetry payload.
- Device configuration.
- MQTT publisher behavior using mocks.
- Simulator launcher behavior using mocks.
- Environment variable loading.

The dataset regression tests can also be run with `python iot_simulation/dataset/test_dataset_validation.py -v`. The dedicated `.github/workflows/iot-simulation-validation.yml` workflow runs the ten simulator scripts and the dataset tests, then the guarded `ci_e2e_disposable.py` integration smoke test on an isolated GitHub runner. Do not run the CI-only harness against an existing database or broker.

## Current Status

The simulator was implemented on `feature/iot-simulation` and is included in [PR #10](https://github.com/Q-iot-project/Q-IoT-Sentinel/pull/10).

- The historical [end-to-end integration evidence](https://github.com/Q-iot-project/Q-IoT-Sentinel/blob/main/docs/security/test-evidence/api/tc-13-e2e-iot-integration.txt) reports 51 accepted records (17 per device) via MQTT and FastAPI. ACL checks were reported separately by the security owner. This is not a fresh full-stack test.
- Current backend [dashboard implementation](https://github.com/Q-iot-project/Q-IoT-Sentinel/blob/2890e91b7912a41a3e3b329332ed60ca47af9f53/backend/app/api/dashboard.py) infers online status from database `last_seen` with a 60-second timeout; the simulator does not publish a separate online/offline flag or Last Will. The v0.2 fields and HMAC format remain unchanged.
- On December 26, 2026, nine existing simulator test scripts passed again without changing simulator source; `test_secure_mqtt_publisher.py` was not re-run because the local Paho dependency was unavailable. Dataset generation and validation also passed. See `dataset/review_validation_2026-12-26.txt`.
- [Disposable GitHub Actions integration run 51960391068](https://github.com/Q-iot-project/Q-IoT-Sentinel/actions/runs/51960391068) succeeded on December 26, 2026. All ten original simulator test scripts and two dataset regression tests passed. The actual existing broker ACL, authenticated MQTT bridge, FastAPI, PostgreSQL migration and seeding, three-device launcher, and dashboard read endpoints were exercised together. Nine readings were verified, persisted, and retrieved (three per device); API and database counts matched, device mapping and online status checks passed, and the launcher stopped cleanly. See `dataset/ci_e2e_results_2026-12-26.txt`.
- The CI smoke test is intentionally disposable and uses only generated credentials, a loopback broker, and a fresh PostgreSQL service. Its result does not certify the team's separate deployed stack, browser frontend, live PQC, or replay prevention. `message_id`/receiver-side replay protection remain pending approved integration decisions.

## Security Limitations

The current implementation targets a controlled local simulation environment. MQTT TLS is not enabled, so HMAC provides message integrity and authentication but does not provide confidentiality. Timestamp validation alone does not prevent all replay attacks.

## Project Role

IoT and Network Simulation Engineering — Laith Nassar

Project: Quantum-Enhanced Security and Post-Quantum Protection for Industrial Internet of Things (Q-IoT Sentinel).