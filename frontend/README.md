
# Q-IoT Sentinel — Frontend

Quantum-Enhanced Security and Post-Quantum Protection
for Industrial Internet of Things.

## Overview

React and Vite dashboard for the Q-IoT Sentinel
graduation research project.

The frontend provides a unified interface for industrial
telemetry, security monitoring, ML/QML evaluation,
post-quantum cryptographic experiments, and integration
readiness.

## Features

- Responsive security operations dashboard
- Sidebar navigation
- Demo and API data modes
- Configurable read-only API endpoints
- Manual and automatic refresh
- Loading, error and retry handling
- Industrial sensor visualization
- Device registry and filtering
- Telemetry history and CSV export
- Security simulation ground truth
- Security alert monitoring and filtering
- Classical ML and QML prediction tables
- Model performance comparison
- PQC experiment benchmark tables
- Message ID compatibility preview
- Integration test evidence

## Installation

From the repository root:

    cd frontend
    npm ci
    npm run dev

Open the URL printed by Vite.

## Development Checks

    node --test tests/dashboard.test.mjs
    npm run lint
    npm run build

## Data Sources

### Demo Mode

Demo mode uses synthetic UI fixtures.

Demo readings, alerts and predictions must not be
interpreted as actual experimental results.

### API Mode

For the isolated demo, start Docker Desktop with Linux containers.
From the project root run `python scripts/demo_ai.py`. Open
http://127.0.0.1:5174, select API and enable Auto refresh. Check
Devices and Readings first, then AI Intelligence. A sensor prediction
requires 20 consecutive samples. Network examples use offline inputs.
Stop with Ctrl+C. Use `python scripts/demo_ai.py --check` for a smoke test.

For standalone Vite development use http://127.0.0.1:5173 and a separately
running FastAPI on 127.0.0.1:8000. Set BACKEND_API_TOKEN in the repository
root .env to match FastAPI and restart Vite. The development proxy adds
X-Backend-Token server-side on these GET routes:

- /api/devices
- /api/readings
- /api/detections (optional source=sensor or source=network)

Keep the three URLs blank for Vite defaults. For a built deployment,
configure approved URLs at build time and arrange server-side authentication.
Never place a secret in a VITE_ variable or browser code.
Responses can be arrays, records wrappers or section arrays.
Security event and alert feeds and online metrics require separately
approved endpoints. An unconfigured feed says nothing about attack counts.
Never treat prediction scores as calibrated probabilities or confirmed alerts.

### Research results

src/evaluation.json is a snapshot from
[the detection experiments](https://github.com/Q-iot-project/Q-IoT-Sentinel/tree/4af31eedbffe917ed048d2ec596461ac52f47c62/detection).
Each group records its source file. Compare rows within a group only.
The repeated SVM comparison uses summary means. Other groups use the
reported model results. Times are batch seconds converted to milliseconds.
Missing metrics remain unavailable. These results do not establish general
quantum advantage. The dashboard does not retrain models during refresh.

## Integration Contract

The current integration baseline is Data Contract v0.2.

Device identifiers:

| Device | Sensor | Type | Unit |
|---|---|---|---|
| device01 | temp_sensor_01 | temperature | C |
| device02 | pressure_sensor_01 | pressure | bar |
| device03 | flow_sensor_01 | water-flow | L/min |

Telemetry timestamps use Unix seconds.

Security events, security alerts and model predictions
remain separate data categories.

## Message ID and v0.3

The dashboard supports optional message_id display.

A separate synthetic preview demonstrates compatibility
with the proposed v0.3 message identity field.

The frontend does not generate message IDs for received
telemetry and does not enforce replay protection.

Backend duplicate detection and simulator changes require
shared contract approval.

## Post-Quantum Cryptography

The lab uses ML-KEM-768, HKDF-SHA256, ML-DSA-65 and AES-256-GCM.
The original operation snapshot and the JSON envelope snapshot measure
different workloads. See [method and reproduction](../pqc/INTEGRATION.md).
The local snapshots do not indicate that MQTT traffic uses PQC.
An explicitly configured benchmark API failure is shown as an error.

## Project Status

Research prototype.

Not intended for production industrial deployment.

No measured ML/QML or PQC results are fabricated.

## References

- https://react.dev/
- https://vite.dev/
- https://csrc.nist.gov/pubs/fips/203/final
- https://csrc.nist.gov/pubs/fips/204/final
- https://csrc.nist.gov/pubs/sp/800/38/d/final
