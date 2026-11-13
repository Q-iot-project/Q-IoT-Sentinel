# Q-IoT Sentinel — Security Test Plan

**Prepared by:** Project Lead & Cybersecurity
**Version:** 1.0
**Environment:** Isolated IIoT Simulation

## 1. Objective

Validate the implementation of Q-IoT Sentinel
security requirements through controlled testing.

## 2. Test Cases

| Test ID | Requirement | Test Scenario | Expected Result |
|---|---|---|---|
| TC-01 | SR-01 | Unregistered device sends telemetry | Rejected |
| TC-02 | SR-02 | Unauthorized MQTT publishing | Denied |
| TC-03 | SR-03 | Invalid telemetry data type | Rejected |
| TC-04 | SR-04 | Controlled telemetry modification | Integrity violation detected |
| TC-05 | SR-05 | Unauthenticated API request | Rejected |
| TC-06 | SR-06 | Student performs Admin action | Denied |
| TC-07 | SR-07 | Unauthorized database access | Denied |
| TC-08 | SR-08 | Inspect frontend for PQC private keys | No exposure |
| TC-09 | SR-09 | Generate security event | Event logged |
| TC-10 | SR-10 | Exceed API rate limit | Request limited |
| TC-11 | SR-11 | Unauthorized model modification | Rejected |
| TC-12 | SR-12 | Inspect logs for secrets | No secrets found |

## 3. Test Status

- PASS
- FAIL
- BLOCKED
- NOT TESTED

## 4. Test Evidence

Evidence location:

docs/security/test-evidence/

Each test should have its own evidence record
and execution result.

## 5. Testing Restrictions

- Use isolated project components only.
- Use synthetic telemetry.
- Do not use real student or production data.
- Do not expose credentials or private keys.
- Do not test unauthorized external systems.
