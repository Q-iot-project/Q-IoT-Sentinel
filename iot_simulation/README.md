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

## Current Status

The simulator implementation and local testing phase are completed, as reported by the simulation engineer.

Pending integration tasks:

- Actual MQTT device authentication.
- MQTT ACL enforcement testing.
- End-to-end MQTT Consumer and FastAPI integration.
- Verification of accepted and rejected telemetry messages.

## Security Limitations

The current implementation targets a controlled local simulation environment. MQTT TLS is not enabled, so HMAC provides message integrity and authentication but does not provide confidentiality. Timestamp validation alone does not prevent all replay attacks.

## Project Role

IoT and Network Simulation Engineering — Laith Nassar

Project: Quantum-Enhanced Security and Post-Quantum Protection for Industrial Internet of Things (Q-IoT Sentinel).