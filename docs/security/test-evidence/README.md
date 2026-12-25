# Q-IoT Sentinel — Security Test Evidence

## Purpose

This directory stores evidence collected during authorized
security testing of the Q-IoT Sentinel project.

All testing must be performed in the isolated project environment
using synthetic data and authorized test accounts.

## Directory Structure

- screenshots/: Screenshots of test results.
- api/: API requests and responses.
- mqtt/: MQTT test outputs.
- database/: Database security evidence.
- logs/: Application and security logs.
- configurations/: Relevant security configurations.

## Evidence Naming Convention

TC-ID_EvidenceType_Description_Date.ext

Example:

TC-05_API_Unauthenticated_Request_2026-11-04.txt

## Evidence Requirements

Each evidence item should:

- Reference a Test Case ID.
- Include the test execution date and time.
- Describe the expected and actual results.
- Avoid passwords, tokens, private keys, and personal data.
- Use synthetic data only.
- Be stored in the appropriate directory.

## Evidence Integrity

Evidence files should be preserved after collection.
Any modifications must be documented.

## Test Status Definitions

- PASS: Actual result matches expected result.
- FAIL: Actual result does not match expected result.
- BLOCKED: Test could not be completed.
- NOT TESTED: Test has not started.

## Evidence Index

Evidence references must be recorded in:

docs/security/test-results.csv

## Review updates (2026-12-25)
- Existing dated evidence is preserved; separate historic runs receive dated files.
- `automated/` contains isolated test output and source inspection results.
- TC-02's raw broker log was unavailable; its new summary explicitly points to
  the historical result, not a replacement raw log.
