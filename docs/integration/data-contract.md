
# Q-IoT Sentinel - Integration Data Contract

**Version:** 0.1
**Status:** Draft - Pending Team Approval
**Owner:** Project Lead & Cybersecurity

This document defines the proposed shared data formats for integrating the Q-IoT Sentinel components.

These formats are proposals and do not imply that all endpoints or features have already been implemented.

---

## 1. Telemetry

The current secure Backend telemetry endpoint expects the following structure:

```json
{
  "device_id": "device01",
  "temperature": 25.0,
  "humidity": 60.0,
  "timestamp": 1794652200,
  "signature": "64-character-hex-hmac"
}
```

### Fields

- `device_id`: Unique identifier of the simulated IoT device.
- `temperature`: Temperature reading in Celsius.
- `humidity`: Humidity reading as a percentage.
- `timestamp`: Unix timestamp.
- `signature`: HMAC-SHA256 signature used to verify message integrity.

**Important:**
- The current endpoint uses temperature and humidity fields.
- Pressure and additional sensor types require coordination with the Backend developer.
- Device tokens and HMAC keys must never be included in dashboard responses.

---

## 2. Security Events

Proposed structure for recording normal and simulated attack events:

### Attack Event Example

```json
{
  "event_id": "evt-0001",
  "device_id": "device01",
  "event_type": "attack",
  "attack_type": "Replay Attack",
  "ground_truth_label": "attack",
  "timestamp": "2026-11-14T09:30:00Z",
  "source": "simulation"
}
```

### Normal Event Example

```json
{
  "event_id": "evt-0002",
  "device_id": "device01",
  "event_type": "normal",
  "attack_type": null,
  "ground_truth_label": "normal",
  "timestamp": "2026-11-14T09:31:00Z",
  "source": "simulation"
}
```

### Proposed Attack Categories

- `Sensor Manipulation`
- `Replay Attack`
- `Abnormal Message Rate`
- `Unauthorized Publishing`

### Field Definitions

- `event_id`: Unique event identifier.
- `device_id`: Device associated with the event.
- `event_type`: `normal` or `attack`.
- `attack_type`: Attack category, or `null` for normal events.
- `ground_truth_label`: Known simulation label (`normal` or `attack`).
- `timestamp`: Event time in ISO 8601 UTC format.
- `source`: Origin of the event, such as `simulation`.

Ground-truth labels represent the known scenario used for testing. They are not ML/QML predictions.

---

## 3. Security Alerts

Proposed structure for security alerts displayed on the dashboard:

```json
{
  "alert_id": "alert-0001",
  "device_id": "device01",
  "alert_type": "Replay Attack",
  "severity": "High",
  "status": "New",
  "timestamp": "2026-11-14T09:30:00Z",
  "source": "security_detection"
}
```

### Proposed Values

**Severity:**
- `High`
- `Medium`
- `Low`

**Status:**
- `New`
- `Resolved`

**Source:**
- `security_detection`

### Important Distinction

A simulated attack event does not automatically mean that a security control detected it.

An alert should only be generated when the relevant detection mechanism actually raises an alert.

Severity levels must be assigned according to documented rules.

---

## 4. ML/QML Predictions

Proposed structure for model prediction results:

```json
{
  "prediction_id": "pred-0001",
  "device_id": "device01",
  "input_event_id": "evt-0001",
  "model_type": "Classical ML",
  "prediction": "Suspicious",
  "score": 0.92,
  "score_type": "confidence",
  "timestamp": "2026-11-14T09:30:01Z"
}
```

### Proposed Values

**Model Type:**
- `Classical ML`
- `Quantum ML`

**Prediction:**
- `Normal`
- `Suspicious`

### Field Definitions

- `prediction_id`: Unique prediction identifier.
- `device_id`: Device associated with the prediction.
- `input_event_id`: Event analyzed by the model, if applicable.
- `model_type`: Model that generated the prediction.
- `prediction`: Model output.
- `score`: Optional numeric score.
- `score_type`: Meaning of the score, to be confirmed by the ML/QML developer.
- `timestamp`: Prediction time in ISO 8601 UTC format.

The score must not be described as a confidence probability unless the model actually produces a calibrated probability.

ML/QML predictions must remain separate from simulation ground-truth labels.

---

## 5. Shared Integration Rules

1. Use consistent `device_id` values across MQTT, Backend, ML/QML, and Frontend.
2. Use ISO 8601 UTC timestamps for new events, alerts, and predictions.
3. The existing secure telemetry endpoint currently uses Unix timestamps. Changing this requires Backend coordination.
4. Keep simulation ground-truth labels separate from actual ML/QML predictions.
5. Do not expose device tokens, HMAC keys, or private cryptographic keys in frontend data.
6. Use consistent field names across all components.
7. Final formats require approval from the relevant team members.

---

## 6. Pending Team Confirmation

### Laith - IoT & MQTT
- Confirm device IDs and names.
- Confirm sensor types and measurement units.
- Provide actual MQTT message payload examples.
- Explain how device online/offline status is determined.

### Qusai - Backend & Database
- Confirm available API endpoints.
- Confirm request and response structures.
- Confirm timestamp handling and timezone.
- Confirm database persistence and error responses.
- Coordinate changes to the existing secure telemetry endpoint.

### Zaid - AI & Quantum ML
- Confirm model input features.
- Confirm output labels.
- Confirm score type and meaning.
- Provide sample prediction output.

### Mahmoud - Frontend & PQC Integration
- Confirm frontend field mapping.
- Confirm API integration requirements.
- Keep mock data separate from real backend responses.
- Keep security alerts separate from ML/QML predictions.

### Project Lead & Cybersecurity
- Define attack simulation categories.
- Maintain ground-truth labels.
- Define security severity rules.
- Develop security tests and review integration.

---

## 7. Document Status

**Current Status:** Draft - Pending Team Approval

This document will be updated after all team members confirm their respective data structures and integration requirements.
