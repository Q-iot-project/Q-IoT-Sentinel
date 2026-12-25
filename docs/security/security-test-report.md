# Q-IoT Sentinel — Security Test Report

**Prepared by:** Khairaldeen Abusir — Cybersecurity Lead  
**Version:** 1.2  
**Review date:** 2026-12-25  
**Environment:** Isolated IIoT simulation  
**Reviewed baseline:** GitHub main commit `4421982b1d8e72fb0b9113179288fe75e91c5336`

## Summary

| Scope | PASS | NOT TESTED | Total |
|---|---:|---:|---:|
| Original security scenarios (TC-01–TC-12) | 11 | 1 | 12 |
| Additional integration scenario (TC-13) | 1 | 0 | 1 |
| Total scenario records | 12 | 1 | 13 |

The results include historical reported executions, a current static inspection,
and isolated automated checks. This is not a complete security certification.
No final running stack was available in the review workspace.

## Recorded scenarios

| Test | Requirement | Status | Date |
|---|---|---|---|
| TC-01 | SR-01 | PASS | 2026-11-07 |
| TC-02 | SR-02 | PASS | 2026-11-05 |
| TC-03 | SR-03 | PASS | 2026-11-05 |
| TC-04 | SR-04 | PASS | 2026-11-13 |
| TC-05 | SR-05 | PASS | 2026-11-07 |
| TC-06 | SR-06 | PASS | 2026-12-25 |
| TC-07 | SR-07 | NOT TESTED | — |
| TC-08 | SR-08 | PASS | 2026-12-25 |
| TC-09 | SR-09 | PASS | 2026-11-28 |
| TC-10 | SR-10 | PASS | 2026-12-25 |
| TC-11 | SR-11 | PASS | 2026-12-25 |
| TC-12 | SR-12 | PASS | 2026-12-02 |
| TC-13 | Additional Integration Test | PASS | 2026-11-27 |

Authoritative detailed results and evidence paths: [test-results.csv](test-results.csv).

## Current automated verification

27 unittest-compatible regression tests passed in the isolated Linux workspace:
18 backend security and schema checks, 5 rate-limiter checks, 4 MQTT bridge checks.
See [runner output](test-evidence/automated/backend-security-2026-12-25.txt).
Tests use synthetic credentials, a test application and mocked API calls.

A second isolated run re-executed these 27 checks plus 12 RBAC and 8 classical
ML artifact-integrity tests: **47 PASS**. See [second runner output](test-evidence/automated/rbac-model-security-2026-12-25.txt).
TC-08 is a separate [frontend source inspection](test-evidence/automated/tc-08-frontend-source-2026-12-25.txt).
A Python 3.14 Windows execution supplied earlier reported 48 security tests,
40 PQC tests and 5 AI tests passing in separate runs; these are historical
reported outputs, not a re-run of the current branch or evidence of SR-08/SR-11 compliance.

## Evidence preservation and limitations

- TC-01 and TC-05 share a historical authentication record; device03 was
  unregistered then, and is now an intended registered device.
- TC-02's historical PASS is retained as recorded. The original broker log
  is unavailable in the review package. See [reference summary](test-evidence/mqtt/tc-02-acl-historical-summary.txt).
  Runtime unauthorized publish AND subscribe denials require re-testing.
- TC-04: original November 13 evidence remains unchanged. A separate
  [November 7 summary](test-evidence/api/tc-04-integrity-2026-11-07.txt) is retained.
  HMAC does not verify database-at-rest integrity.
- TC-09: one historical invalid JSON event; current mocked bridge checks
  confirm selected rejection paths and suppression of raw payloads.
- TC-08: selected frontend source inspection passed; deployed bundle,
  responses and private-key storage are unverified.
- TC-10: isolated middleware returned HTTP 429 and Retry-After; source
  registration checked. Live API and shared network capacity remain unverified.
- TC-06: actual events router enforced student read-only and admin event creation; the full application/individual account lifecycle remain outside this test.
- TC-11: verified baseline and rejected tampered copies of both classical ML artifacts before deserialization; dataset/QML and deployed filesystem privileges remain unverified.
- TC-12: scoped historical pattern scan only, not a comprehensive secret audit.
- TC-13: [November 27](test-evidence/api/tc-13-e2e-iot-integration.txt)
  recorded 51 records (17/device); [December 2](test-evidence/api/tc-13-e2e-iot-integration-2026-12-02.txt)
  recorded 27 records (9/device). These are two distinct in-memory runs,
  not proof of persistence or final integration.

## Outstanding verification and risk

TC-07 (PostgreSQL authorization) remains NOT TESTED: eight real integration checks and a least-privilege policy are prepared. All eight were skipped locally without a disposable database; see [execution status](test-evidence/database/tc-07-execution-status-2026-12-25.txt). Full-stack RBAC, dataset/QML protection and runtime integration remain follow-up checks. See the
[handoff and acceptance checks](security-integration-handoff.md).
All six risks remain Pending; the [risk register](risk-register.csv)
retains original risk scores until residual-risk evidence is available.

## Conclusion

The proposed cybersecurity changes provide verifiable local defense checks
without replacing the team's database, ML/QML, PQC or dashboard implementation.
The branch is suitable for team review, not a claim of complete security.
