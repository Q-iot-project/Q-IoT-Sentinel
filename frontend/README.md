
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
    npm install
    npm run dev

Open the URL printed by Vite.

## Development Checks

    npm run lint
    npm run build

## Data Sources

### Demo Mode

Demo mode uses synthetic UI fixtures.

Demo readings, alerts and predictions must not be
interpreted as actual experimental results.

### API Mode

Copy .env.example to .env.local and configure approved
dashboard-facing API URLs.

The frontend currently accepts JSON arrays or a JSON
object containing a records array.

Final response schemas require team confirmation.

Do not expose device credentials, authentication tokens,
HMAC keys or private cryptographic keys to the frontend.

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

Planned experimental algorithms:

- ML-KEM: NIST FIPS 203
- ML-DSA: NIST FIPS 204
- AES-GCM: NIST SP 800-38D

Benchmark tables are prepared for measured latency,
input size, output size and data overhead.

Cryptographic implementation and experimental
validation remain separate integration tasks.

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
