# Q-IoT Sentinel – Security Documentation

## 1. Overview

This directory contains the cybersecurity documentation for the Q-IoT Sentinel project, a simulation-based Industrial Internet of Things (IIoT) security platform.

It documents the security architecture, requirements, threat analysis, risk assessment, testing approach, recorded results, and supporting evidence.

## 2. Security Documentation Structure

| File / Directory | Description |
|---|---|
| `security-requirements.md` | Security requirements SR-01 to SR-12 |
| `threat-model.md` | System assets, trust boundaries, threats, and risk analysis |
| `risk-register.csv` | Identified security risks and their treatment status |
| `security-test-plan.md` | Security test scenarios and expected results |
| `security-test-report.md` | Summary of recorded testing, results, evidence, and limitations |
| `test-results.csv` | Recorded security test execution results |
| `security-review-checklist.md` | Security review checklist |
| `test-evidence/` | Supporting test evidence and execution records |
| `security-integration-handoff.md` | Setup, limitations, open checks and team handoff |

## 3. Security Scope

The security documentation covers the following components within the isolated IIoT simulation:

- Virtual IIoT devices.
- MQTT broker and communication.
- Backend API.
- PostgreSQL database.
- Classical ML and experimental QML components.
- Post-Quantum Cryptography (PQC) module.
- Security dashboard.
- Security event logging.

## 4. Security Requirements

The project defines security requirements covering:

- Device authentication.
- MQTT access control.
- API authentication.
- Telemetry validation and integrity.
- Role-Based Access Control (RBAC).
- Database access restrictions.
- Cryptographic key protection.
- Security event logging.
- Rate limiting.
- ML/QML model and dataset protection.
- Sensitive information protection in logs.

Refer to `security-requirements.md` for the complete requirements.

## 5. Threat Modeling and Risk Assessment

The threat model identifies system assets, trust boundaries, potential threats, and security risks.

The risk register records identified risks, their priorities, and treatment status.

A risk must not be considered mitigated without supporting evidence or documented verification.

## 6. Security Testing and Evidence

Security testing documentation is maintained through:

- `security-test-plan.md`
- `test-results.csv`
- `security-test-report.md`
- `test-evidence/`

Test evidence is organized by category. Each evidence record should reference its test ID and execution date where available.

Tests that have not been executed must remain marked as `NOT TESTED`.

Recorded results must reflect available evidence and must not imply that unverified requirements have passed.

## 7. Current Recorded Test Status

The original security scenarios TC-01 through TC-12 have **12 recorded PASS** (including limited TC-06 events-router RBAC, TC-07 disposable PostgreSQL authorization, TC-08 source inspection, TC-10 middleware testing and TC-11 classical ML artifact integrity) and **0 NOT TESTED**. TC-13 is one additional historical integration PASS: 51 records on November 27 and 27 on December 2, separate in-memory runs. Total: 13 PASS, 0 NOT TESTED. All 13 recorded scenarios passed within their documented scopes, not every aspect of the underlying security requirements.

The 47 isolated security regression tests (27 re-run + 20 new) are separate from the 13 scenario records. A subsequent GitHub Actions run recorded 94 pytest tests and 8 real PostgreSQL permission tests passing (102 test cases total, plus 23 reported pytest subtests). These counts overlap the local tests and are not added to 47. See [CI evidence](test-evidence/database/tc-07-postgres-ci-2026-12-25.txt). TC-02 has historical recorded PASS but no original broker log in this review package.

These results describe the available project evidence and do not establish that all security requirements have been fully verified.

## 8. Environment

**Environment:** Isolated IIoT Simulation.

The documentation describes the project's simulated environment and its components. Results should be interpreted within this scope.

## 9. Documentation Maintenance

When security requirements, system components, or test results change:

1. Update the relevant documentation.
2. Keep test IDs consistent across plans, results, and evidence.
3. Record execution dates where available.
4. Preserve the distinction between `PASS`, `FAIL`, and `NOT TESTED`.
5. Update risk treatment status only when supported by documented evidence.
6. Never include real passwords, API tokens, private keys, or other secrets in documentation.

---

**Q-IoT Sentinel – Cybersecurity Documentation**
