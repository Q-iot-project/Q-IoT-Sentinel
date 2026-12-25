# Q-IoT Sentinel - Security Review Checklist

**Prepared by:** Cybersecurity Lead
**Version:** 1.4
**Environment:** Isolated IIoT Simulation
**Review Basis:** Available project documentation and recorded test evidence

## Review Status

- DONE: Reviewed and supported by available evidence.
- NOT DONE: Reviewed and confirmed not implemented.
- NOT APPLICABLE: Not relevant to the project.
- NOT REVIEWED: Not reviewed or insufficient evidence available.

## 1. Architecture Security

| Review Item | Status | Evidence / Notes |
|---|---|---|
| System components documented | DONE | threat-model.md |
| Trust boundaries identified | DONE | threat-model.md |
| Data flows documented | DONE | threat-model.md |
| Communication paths identified | DONE | threat-model.md |

## 2. Authentication and Authorization

| Review Item | Status | Evidence / Notes |
|---|---|---|
| Unique device identities | DONE | Three distinct device IDs and token tests; deployed credential uniqueness not verified |
| Device authentication | DONE | TC-01 |
| User roles defined | DONE | TC-06; separate server-configured Student/Admin credentials |
| Server-side authorization | DONE | TC-06 actual events router; other service routes retain existing credentials |
| Administrative access restricted | DONE | TC-06: student 403; admin 201 on POST /events |

## 3. MQTT Security

| Review Item | Status | Evidence / Notes |
|---|---|---|
| MQTT authentication | DONE | Broker config disallows anonymous access; runtime authentication not re-tested |
| MQTT ACL configuration | DONE | TC-02 |
| Unauthorized publishing prevention | NOT REVIEWED | Historical TC-02 recorded PASS; original raw log unavailable |
| Message validation | DONE | TC-03 |

## 4. API Security

| Review Item | Status | Evidence / Notes |
|---|---|---|
| Authentication for protected endpoints | DONE | TC-05 |
| Authorization checks | DONE | TC-06 events router; full live backend still requires integration review |
| Input validation | DONE | TC-03 |
| Secure error handling | NOT REVIEWED | Requires further review |
| Rate limiting | DONE | TC-10 in-process HTTP 429; live-stack check pending |

## 5. Database Security

| Review Item | Status | Evidence / Notes |
|---|---|---|
| Protected database credentials | NOT REVIEWED | Requires further review |
| Least privilege | DONE | TC-07: service permitted required operations and denied unauthorized modifications in disposable migrated PostgreSQL |
| Sensitive data protection | NOT REVIEWED | Requires further review |
| Restricted database access | DONE | TC-07: 8/8 isolated PostgreSQL tests; confirm deployed roles/binding separately |

## 6. ML/QML Security

| Review Item | Status | Evidence / Notes |
|---|---|---|
| Dataset validation | NOT REVIEWED | Requires further review |
| Model integrity protection | DONE | TC-11 classical model/preprocessor SHA-256 verification before load; QML/dataset unverified |
| Model versioning | NOT REVIEWED | Requires further review |
| Evaluation documentation | NOT REVIEWED | Requires further review |

## 7. PQC Security

| Review Item | Status | Evidence / Notes |
|---|---|---|
| PQC algorithm documentation | DONE | pqc/INTEGRATION.md documents experimental algorithms |
| Private key protection | NOT REVIEWED | TC-08 source scan PASS; runtime/key storage not verified |
| Secure secret storage | NOT REVIEWED | Requires further review |
| Cryptographic testing | NOT REVIEWED | Requires further review |

## 8. Logging and Monitoring

| Review Item | Status | Evidence / Notes |
|---|---|---|
| Authentication events logged | NOT REVIEWED | Requires broader evidence |
| Unauthorized access logged | NOT REVIEWED | Requires broader evidence |
| Timestamps recorded | NOT REVIEWED | Requires further review |
| Secrets excluded from logs | DONE | TC-12, limited scan scope |
| Audit log integrity protected | NOT REVIEWED | Requires further review |

## 9. Review Notes

Reviewer: Cybersecurity Lead
Review Date: 2026-12-25

Findings:
- Documentation exists for the system architecture and threat model.
- Recorded evidence supports selected device authentication, MQTT ACL,
  API authentication, telemetry validation, integrity, and log inspection checks.
- TC-06 and TC-11 passed scoped regression checks. TC-07 passed 8 real isolated PostgreSQL permission tests. TC-08 and TC-10 retain source and in-process limits. 47 local security checks passed; subsequent CI passed 94 pytest cases and 8 PostgreSQL cases. Full team-wide integration remains pending.
- TC-09 provides evidence of one security event being logged.
- TC-12 covers only the files and patterns described in its evidence.
- TC-13 is an additional end-to-end integration test.

Required Improvements:
- Verify the role credential setup and events consumer integration in the full running application.
- Apply the DBA-reviewed least-privilege policy to the intended dedicated database and verify deployed access and binding.
- Review PQC private key protection.
- Validate the rate limiter against the running, shared broker/API/DB stack.
- Coordinate reviewed model baseline updates, dataset/QML integrity, and deployed filesystem permissions.
- Expand audit logging and monitoring evidence.

Evidence Location: docs/security/test-evidence/

This checklist reflects the available documentation and historical evidence.
It does not certify that all project components are secure or fully implemented.
