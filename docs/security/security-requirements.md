# Q-IoT Sentinel — Security Requirements

**Prepared by:** Cybersecurity Lead
**Version:** 1.1
**Environment:** Isolated IIoT Simulation

## 1. Identity and Access Management

- SR-01: Authenticate every simulated device.
- SR-02: Enforce MQTT publishing and subscribing permissions.
- SR-05: Require authentication for protected API endpoints.
- SR-06: Enforce Role-Based Access Control (RBAC).

## 2. Data Protection

- SR-03: Validate telemetry types, formats, and values.
- SR-04: Protect telemetry integrity.
- SR-07: Restrict PostgreSQL access.
- SR-08: Protect PQC private keys.

## 3. Logging and Monitoring

- SR-09: Record important security events.
- SR-12: Exclude sensitive secrets from logs.

## 4. Availability

- SR-10: Apply rate limiting.
- Reject invalid or oversized messages safely.
- Monitor resource consumption.

## 5. ML/QML Security

- SR-11: Protect models and datasets against unauthorized modification.
- Record model versions and relevant evaluation results.

## 6. Verification

All requirements must be validated through
controlled tests in the isolated project environment.
Evidence must be stored under:

docs/security/test-evidence/

Verification is scenario-specific. A PASS for one scenario does not establish full requirement coverage. See the traceability and remaining integration checks in security-test-report.md.
