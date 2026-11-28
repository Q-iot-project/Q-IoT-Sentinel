# Q-IoT Sentinel - Integration Data Contract

**Version:** 0.2
**Status:** Draft - Pending Team Approval
**Owner:** Project Lead & Cybersecurity
**Last Updated:** 2026-11-27

This document defines the shared data formats and integration rules for Q-IoT Sentinel.

It distinguishes between currently implemented and tested interfaces and proposed formats that still require team approval.

---

## 1. Device Identity

The following device IDs are used by the current IoT simulator and Backend integration:

| Device ID | Sensor ID | Sensor Type | Unit |
|---|---|---|---|
| device01 | temp_sensor_01 | temperature | C |
| device02 | pressure_sensor_01 | pressure | bar |
| device03 | flow_sensor_01 | water-flow | L/min |

These identifiers must remain consistent across MQTT, Backend, Security, ML/QML, and Frontend components.

---

## 2. Telemetry

### 2.1 Current Implemented Payload

The current simulator and secure Backend integration use the following unified telemetry structure:

```json
{
  "device_id": "device01",
  "sensor_id": "temp_sensor_01",
  "sensor_type": "temperature",
  "value": 25.123456,
  "unit": "C",
  "timestamp": 1794652200,
  "signature": "64-character-lowercase-hex-hmac"
}
```

### 2.2 Field Definitions

- `device_id`: Unique simulated device identifier.
- `sensor_id`: Sensor identifier associated with the device.
- `sensor_type`: Measurement type.
- `value`: Numeric sensor reading.
- `unit`: Measurement unit.
- `timestamp`: Unix timestamp in seconds.
- `signature`: HMAC-SHA256 signature represented as lowercase hexadecimal.

### 2.3 MQTT Topics

| Device | MQTT Topic |
|---|---|
| device01 | qiot/telemetry/device01/temperature |
| device02 | qiot/telemetry/device02/pressure |
| device03 | qiot/telemetry/device03/water-flow |

### 2.4 Message Integrity

The current HMAC canonical message format is:

`device_id|sensor_id|sensor_type|value|unit|timestamp`

The numeric value is formatted to six decimal places before signing.

The signature uses HMAC-SHA256 and is encoded as lowercase hexadecimal.

Private HMAC keys and device authentication tokens must never be included in telemetry responses or frontend data.

### 2.5 Current Integration Status

The simulator-to-MQTT-to-Backend integration has been tested locally.

One recorded end-to-end test run resulted in:

- Total accepted telemetry records: 51
- device01: 17 records
- device02: 17 records
- device03: 17 records
- HTTP response: 200

The current Backend telemetry storage is in-memory. Persistent database storage must be verified separately.

---

## 3. Security Events

### 3.1 Proposed Structure

Security Events represent observed or simulated security-related activities.

Example:

```json
{
  "event_id": "evt-0001",
  "device_id": "device01",
  "event_type": "attack",
  "attack_type": "Replay Attack",
  "ground_truth_label": "attack",
  "timestamp": "2026-11-27T09:30:00Z",
  "source": "simulation"
}
```

Normal event example:

```json
{
  "event_id": "evt-0002",
  "device_id": "device01",
  "event_type": "normal",
  "attack_type": null,
  "ground_truth_label": "normal",
  "timestamp": "2026-11-27T09:31:00Z",
  "source": "simulation"
}
```

### 3.2 Proposed Attack Categories

- Sensor Manipulation
- Replay Attack
- Abnormal Message Rate
- Unauthorized Publishing

### 3.3 Important Rules

- `event_id` must uniquely identify an event.
- `event_type` must be `normal` or `attack`.
- `attack_type` is null for normal events.
- `ground_truth_label` represents the known simulation scenario.
- `timestamp` uses ISO 8601 UTC.
- Ground-truth labels must not be treated as ML/QML predictions.

**Status:** Proposed - Security Event API and persistence require Backend confirmation.

---

## 4. Security Alerts

### 4.1 Proposed Structure

Security Alerts represent detections raised by an actual security detection mechanism.

```json
{
  "alert_id": "alert-0001",
  "device_id": "device01",
  "alert_type": "Replay Attack",
  "severity": "High",
  "status": "New",
  "timestamp": "2026-11-27T09:30:00Z",
  "source": "security_detection"
}
```

### 4.2 Proposed Values

Severity:

- High
- Medium
- Low

Status:

- New
- Resolved

### 4.3 Alert Rules

- A simulated attack does not automatically mean that an alert was generated.
- An alert must only be created when a detection mechanism actually raises it.
- Severity assignment rules must be documented and approved.
- Alert records must remain distinguishable from simulation events and model predictions.

**Status:** Proposed - Requires Security and Backend approval.

---

## 5. ML/QML Predictions

### 5.1 Proposed Structure

```json
{
  "prediction_id": "pred-0001",
  "device_id": "device01",
  "input_event_id": "evt-0001",
  "model_type": "Classical ML",
  "prediction": "Suspicious",
  "score": 0.92,
  "score_type": "confidence",
  "timestamp": "2026-11-27T09:30:01Z"
}
```

### 5.2 Proposed Fields

- `prediction_id`: Unique prediction identifier.
- `device_id`: Associated device.
- `input_event_id`: Event analyzed, if applicable.
- `model_type`: Classical ML or Quantum ML.
- `prediction`: Model output.
- `score`: Optional numeric model score.
- `score_type`: Meaning of the score, to be confirmed by the ML/QML developer.
- `timestamp`: Prediction time in ISO 8601 UTC.

### 5.3 Important Rules

- Proposed model types: `Classical ML` and `Quantum ML`.
- Proposed prediction labels: `Normal` and `Suspicious`.
- A score must not be described as a calibrated probability unless the model actually produces one.
- Predictions must remain separate from simulation ground-truth labels.
- ML/QML model inputs and output formats require confirmation from Zaid.

**Status:** Proposed - Pending ML/QML implementation and approval.

---

## 6. Device Status

The Frontend may need to display device availability.

Proposed status values:

- Online
- Offline
- Unknown

The method for determining device status must be confirmed.

Possible mechanisms include MQTT connection state, Last Will and Testament (LWT), or a telemetry timeout.

No device status should be presented as verified until the Backend and IoT developers agree on its implementation.

**Status:** Proposed.

---

## 7. PQC Integration

The project includes an experimental Post-Quantum Cryptography module.

The following are proposed integration areas:

- ML-KEM: Post-quantum key encapsulation.
- ML-DSA: Post-quantum digital signatures.
- AES-GCM: Authenticated symmetric encryption.

The team must document:

- Algorithm and implementation library.
- Key and ciphertext formats.
- Nonce and authentication-tag handling for AES-GCM.
- Public and private key storage requirements.
- Key exchange and verification workflow.
- Successful and unsuccessful test cases.

Private cryptographic keys must never be exposed through the API or dashboard.

**Status:** Proposed - Requires implementation and security testing.

---

## 8. Shared Integration Rules

1. Use the same device IDs across all components.
2. Preserve the currently implemented telemetry field names.
3. Telemetry currently uses Unix timestamps in seconds.
4. Proposed Security Events, Alerts, and Predictions use ISO 8601 UTC timestamps.
5. Keep ground-truth labels separate from actual security alerts and model predictions.
6. Never expose device tokens, HMAC keys, or private cryptographic keys.
7. Keep mock frontend data distinguishable from real Backend responses.
8. Document API errors and validation responses.
9. Do not claim database persistence until it has been implemented and tested.
10. Changes to shared interfaces require coordination between the relevant developers.

---

## 9. Pending Team Confirmation

### Laith - IoT & MQTT

- Confirm device IDs and sensor identifiers.
- Confirm sensor types and measurement units.
- Confirm final MQTT payload examples.
- Confirm device online/offline mechanism.
- Confirm whether message IDs or nonces will be added for stronger replay protection.

### Qusai - Backend & Database

- Confirm API endpoints and schemas.
- Confirm telemetry validation and authentication behavior.
- Confirm timestamp handling.
- Confirm database persistence.
- Confirm Security Event and Security Alert endpoints.
- Confirm error response formats.

### Zaid - Classical ML & QML

- Confirm model input features.
- Confirm output labels.
- Confirm score meaning and range.
- Provide sample prediction responses.
- Confirm how predictions reference input events.

### Mahmoud - Frontend & PQC Integration

- Confirm dashboard field mapping.
- Confirm API integration requirements.
- Keep mock data separate from real responses.
- Keep alerts separate from predictions.
- Confirm PQC integration requirements and test evidence.

### Project Lead & Cybersecurity

- Define attack simulation scenarios.
- Maintain ground-truth labels.
- Define severity rules.
- Review authentication, integrity, and replay protection.
- Maintain security test evidence.

---

## 10. Document Status

**Current Version:** 0.2

**Current Status:** Draft - Pending Team Approval

The telemetry section reflects the currently tested simulator and Backend integration.

Security Events, Security Alerts, ML/QML Predictions, Device Status, and PQC integration remain proposed interfaces until the responsible team members confirm their implementation details.

Final approval is required before treating this document as the project's authoritative integration contract.
