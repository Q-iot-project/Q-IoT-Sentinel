# Q-IoT Sentinel — Threat Model

**Project:** Q-IoT Sentinel
**Prepared by:** Khairaldeen Abusir
**Role:** Cybersecurity Lead
**Version:** 1.3
**Status:** Reviewed - Partial Security Verification
**Environment:** Isolated IIoT Simulation
**Review Date:** 2026-12-25

---

## 1. Introduction

Q-IoT Sentinel is a simulation-based cybersecurity platform
designed to investigate security threats affecting Industrial
Internet of Things (IIoT) environments.

The project combines classical Machine Learning (ML),
experimental Quantum Machine Learning (QML), and
Post-Quantum Cryptography (PQC) to explore anomaly detection
and secure communication.

This threat model identifies critical system assets,
potential attack surfaces, security threats, and proposed
mitigation strategies.

Its purpose is to establish security requirements and guide
the implementation and evaluation of the platform within
an isolated simulation environment.

---

## 2. Scope

### 2.1 In Scope

- Virtual IIoT devices generating synthetic telemetry.
- MQTT broker and message communication.
- FastAPI backend.
- PostgreSQL database.
- Classical ML anomaly detection.
- Experimental QML anomaly detection.
- Post-Quantum Cryptography demonstration.
- Web-based security dashboard.
- Application logs and security events.

### 2.2 Out of Scope

- Real industrial equipment.
- Production PLC and SCADA systems.
- External networks and third-party systems.
- Unauthorized security testing.
---

## 3. System Architecture

Q-IoT Sentinel consists of several interconnected components
that operate within an isolated simulation environment.

### 3.1 Main Components

1. Virtual IIoT Devices:
   Generate synthetic industrial sensor readings.

2. MQTT Broker:
   Handles communication between virtual devices
   and the backend.

3. Backend API:
   Uses FastAPI to receive, validate, and process telemetry.

4. Database:
   PostgreSQL stores telemetry records and security events.

5. Classical ML Engine:
   Analyzes telemetry to identify anomalous behavior.

6. Quantum ML Engine:
   Provides an experimental QML approach for anomaly detection.

7. PQC Module:
   Demonstrates post-quantum cryptographic mechanisms
   for secure communication and digital signatures.

8. Web Dashboard:
   Displays telemetry, alerts, and detection results.

### 3.2 Data Flow

The system follows this general data flow:

Virtual IIoT Devices
        |
        v
    MQTT Broker
        |
        v
    Backend API
        |
        v
   Input Validation
        |
        v
     PostgreSQL
        |
        v
   ML / QML Engines
        |
        v
   Security Dashboard

The PQC module operates as a separate cryptographic
component and is evaluated independently from
the ML/QML anomaly detection engines.

### 3.2.1 Implementation and Verification Note

The architecture and data flow described above represent
the intended system design.

The presence of a component in this architecture does not
by itself confirm that the component is fully implemented,
integrated, or security-verified.

Security controls are assessed separately based on
available implementation evidence and recorded test results.

The original security test cases (TC-01 to TC-12) include:
- 12 PASS test cases (scenario-specific).
- 0 NOT TESTED test cases.

An additional integration test (TC-13) was recorded as PASS.

Including TC-13, the total recorded results are:
- 13 PASS test cases (including TC-13).
- 0 NOT TESTED test cases.

All recorded scenarios have scoped PASS results. TC-07 passed eight permission checks on a disposable migrated PostgreSQL instance; the deployed team database remains to be independently verified.

TC-06 passed actual events-router role tests; TC-11 passed classical ML artifact tamper-rejection checks. Full-stack RBAC, dataset/QML and deployed filesystem protections require further verification.

TC-08 passed a limited frontend source inspection; deployed key exposure and storage remain unverified. TC-10 passed an isolated middleware request-limit test; live end-to-end behavior remains unverified.

Refer to:
- security-test-report.md
- security-review-checklist.md
- risk-register.csv

---
### 3.3 Security Considerations

- Device identities must be validated.
- MQTT communication must use authentication
  and appropriate access controls.
- Incoming telemetry must be validated before processing.
- API endpoints must enforce authorization.
- Database access must be restricted.
- Cryptographic private keys must remain server-side.
- Security events must be logged without exposing secrets.
---

## 4. Asset Identification

Asset identification is the process of identifying
the critical resources that must be protected
within the Q-IoT Sentinel platform.

### 4.1 Critical Assets

| Asset ID | Asset | Description | Security Objective |
|---|---|---|---|
| A-01 | Device Identity | Virtual device identifiers | Authenticity |
| A-02 | Sensor Telemetry | Industrial sensor readings | Integrity |
| A-03 | MQTT Broker | Message communication service | Availability and Access Control |
| A-04 | Backend API | Data processing interface | Authentication and Authorization |
| A-05 | PostgreSQL Database | Telemetry and security records | Confidentiality and Integrity |
| A-06 | ML/QML Models | Anomaly detection models | Model Integrity |
| A-07 | Cryptographic Keys | PQC private keys and test secrets | Confidentiality |
| A-08 | Dashboard | Monitoring interface | Access Control |
| A-09 | Security Logs | Audit and security events | Integrity and Accountability |

### 4.2 Asset Protection Priorities

The following assets require particular attention:

1. Sensor Telemetry:
   Unauthorized modification may affect anomaly detection results.

2. Device Identity:
   Device impersonation may allow unauthorized telemetry
   to enter the simulated environment.

3. Cryptographic Keys:
   Exposure of private keys may compromise the
   cryptographic demonstration.

4. Backend API:
   Unauthorized access may expose or modify system data.

5. Security Logs:
   Missing or modified logs may reduce the ability
   to investigate security incidents.
---

## 5. Trust Boundaries

Trust boundaries define the points where data moves
between different components or security contexts
within the Q-IoT Sentinel platform.

Each boundary requires appropriate security controls
to prevent unauthorized access, data manipulation,
and information disclosure.

### 5.1 Identified Trust Boundaries

| Boundary ID | Source | Destination | Security Concern |
|---|---|---|---|
| TB-01 | Virtual IIoT Devices | MQTT Broker | Device Authentication |
| TB-02 | MQTT Broker | Backend API | Message Integrity and Validation |
| TB-03 | Backend API | PostgreSQL | Database Access Control |
| TB-04 | Backend API | ML/QML Engines | Input Validation and Model Integrity |
| TB-05 | Backend API | Dashboard | Authentication and Authorization |
| TB-06 | PQC Module | Backend Services | Cryptographic Key Protection |

### 5.2 Security Controls

The following controls should be considered
at each trust boundary:

1. Authentication:
   Verify the identity of communicating devices
   and services.

2. Authorization:
   Restrict access according to assigned permissions.

3. Input Validation:
   Validate incoming data before processing.

4. Data Integrity:
   Detect unauthorized modification of messages.

5. Secure Communication:
   Protect sensitive information during transmission.

6. Audit Logging:
   Record security-relevant events for investigation.

### 5.3 Trust Boundary Assumptions

- All components operate within an isolated simulation.
- Device identities are managed by the project.
- Backend services must not blindly trust incoming messages.
- Database access is restricted to authorized services.
- Private cryptographic keys are not exposed to the frontend.
---

## 6. STRIDE Threat Analysis

STRIDE is a threat modeling methodology used to
identify and classify potential security threats.

The six STRIDE categories are evaluated against
the Q-IoT Sentinel architecture.

### 6.1 Spoofing

Threat:
An unauthorized virtual device may attempt to
impersonate a registered device.

Affected Assets:
- Device Identity
- Sensor Telemetry
- MQTT Broker

Security Controls:
- Device Authentication
- Unique Device Identifiers
- MQTT Access Control Lists (ACLs)

### 6.2 Tampering

Threat:
Telemetry messages or stored records may be
modified without authorization.

Affected Assets:
- Sensor Telemetry
- PostgreSQL Database
- ML/QML Datasets

Security Controls:
- Input Validation
- Message Integrity Verification
- Database Access Restrictions

### 6.3 Repudiation

Threat:
A device or user may deny performing an action
when sufficient audit evidence is unavailable.

Affected Assets:
- Security Logs
- Device Identity
- Backend API

Security Controls:
- Audit Logging
- Timestamped Security Events
- Log Integrity Protection

### 6.4 Information Disclosure

Threat:
Sensitive telemetry, system information, or
cryptographic keys may be exposed to unauthorized
users or components.

Affected Assets:
- PostgreSQL Database
- Sensor Telemetry
- Cryptographic Keys

Security Controls:
- Authentication and Authorization
- Secure Secret Management
- Restricted Database Access
- Protection of Private Keys

### 6.5 Denial of Service

Threat:
Excessive or invalid requests may consume system
resources and reduce service availability.

Affected Assets:
- MQTT Broker
- Backend API
- Database

Security Controls:
- Rate Limiting
- Message Size Limits
- Resource Monitoring
- Input Validation

### 6.6 Elevation of Privilege

Threat:
A user or service may gain permissions beyond
its assigned authorization level.

Affected Assets:
- Backend API
- Web Dashboard
- PostgreSQL Database

Security Controls:
- Role-Based Access Control (RBAC)
- Least Privilege Principle
- Server-Side Authorization Checks

### 6.7 STRIDE Summary

| Category | Main Threat | Primary Security Control |
|---|---|---|
| Spoofing | Device Impersonation | Device Authentication |
| Tampering | Data Modification | Integrity Verification |
| Repudiation | Denial of Actions | Audit Logging |
| Information Disclosure | Sensitive Data Exposure | Access Control |
| Denial of Service | Resource Exhaustion | Rate Limiting |
| Elevation of Privilege | Unauthorized Privilege Gain | RBAC |

### 6.8 Assessment Scope

STRIDE scenarios will be evaluated using synthetic
data and controlled test cases within the isolated
Q-IoT Sentinel simulation environment.

No real industrial equipment, production systems,
or unauthorized third-party targets are included.
---

## 7. Risk Assessment

### 7.1 Risk Assessment Methodology

Risk assessment is used to estimate the severity
of identified threats based on two factors:

- Likelihood: The probability of a threat occurring.
- Impact: The potential damage caused by the threat.

The project uses a 1–5 scoring scale for both factors.

Risk Score = Likelihood × Impact

### 7.2 Likelihood Scale

| Score | Level | Description |
|---|---|---|
| 1 | Rare | Very unlikely to occur |
| 2 | Unlikely | Not expected to occur frequently |
| 3 | Possible | May occur under certain conditions |
| 4 | Likely | Expected to occur |
| 5 | Almost Certain | Expected to occur frequently |

### 7.3 Impact Scale

| Score | Level | Description |
|---|---|---|
| 1 | Negligible | Minimal impact |
| 2 | Minor | Limited impact |
| 3 | Moderate | Noticeable impact |
| 4 | Major | Significant impact |
| 5 | Critical | Severe impact on the system |

### 7.4 Risk Classification

| Risk Score | Risk Level |
|---|---|
| 1–4 | Low |
| 5–9 | Medium |
| 10–16 | High |
| 17–25 | Critical |

### 7.5 Initial Risk Register

The following scores are preliminary estimates
for project planning. They must be reviewed after
security testing and evidence collection.

| Risk ID | Threat | Likelihood | Impact | Score | Level |
|---|---|---:|---:|---:|---|
| R-01 | Device Impersonation | 4 | 4 | 16 | High |
| R-02 | Telemetry Tampering | 3 | 5 | 15 | High |
| R-03 | Missing Audit Logs | 3 | 3 | 9 | Medium |
| R-04 | Sensitive Data Exposure | 3 | 5 | 15 | High |
| R-05 | Resource Exhaustion | 4 | 4 | 16 | High |
| R-06 | Privilege Escalation | 3 | 5 | 15 | High |

### 7.5.1 Risk Register Status and Evidence Review

The initial risk scores remain unchanged following the review of available historical and limited current evidence.

The current risk register is maintained separately in:

docs/security/risk-register.csv

All six identified risks remain classified as Pending.

Available test results provide evidence for selected
security controls, but do not establish complete
risk mitigation or verified residual risk reduction.

Related test evidence is documented in the current
risk register.

No risk has been marked as fully mitigated or verified.

---
### 7.6 Risk Treatment Strategy

The project will use the following risk treatment
approaches:

- Mitigate: Implement security controls to reduce
  likelihood or impact.
- Avoid: Remove functionality or conditions that
  introduce unacceptable risk.
- Accept: Document and accept low residual risks
  when justified.
- Transfer: Not generally applicable to this
  isolated academic simulation.

### 7.7 Risk Assessment Scope

Risk assessments and validation activities will
be performed only within the isolated Q-IoT Sentinel
simulation environment.

All initial risk scores are estimates and will be
updated based on documented test evidence.
---

## 8. Security Requirements

### 8.1 Purpose

Security requirements define the controls needed
to protect Q-IoT Sentinel against identified threats.

Each requirement must be testable and traceable
to the project's threat model and risk register.

### 8.2 Security Requirements List

| ID | Requirement | Priority |
|---|---|---|
| SR-01 | Every device must be authenticated before its messages are accepted. | Critical |
| SR-02 | MQTT publishing and subscribing permissions must be enforced. | High |
| SR-03 | All telemetry inputs must be validated for type, format, and allowed values. | Critical |
| SR-04 | Telemetry integrity must be protected during transmission and storage. | High |
| SR-05 | Backend API endpoints must enforce authentication. | Critical |
| SR-06 | Role-Based Access Control must be enforced for protected functions. | Critical |
| SR-07 | PostgreSQL access must be restricted to authorized services and users. | Critical |
| SR-08 | PQC private keys must remain protected and must never be exposed to the frontend. | Critical |
| SR-09 | Important security events must be recorded in audit logs. | High |
| SR-10 | Rate limiting must be applied to relevant API endpoints. | High |
| SR-11 | ML/QML models and datasets must be protected against unauthorized modification. | High |
| SR-12 | Logs must not contain passwords, private keys, or other sensitive secrets. | High |

### 8.3 Authentication and Authorization

- Each simulated device must have a unique identity.
- Device permissions must follow the least privilege principle.
- User roles must be checked on the server side.
- Administrative operations must not be available to ordinary users.

### 8.4 Data Protection

- Telemetry must be validated before processing.
- Database credentials must be stored securely.
- Sensitive data must not be exposed through API responses.
- Cryptographic private keys must be protected.

### 8.5 Logging and Monitoring

- Authentication failures must be logged.
- Unauthorized access attempts must be recorded.
- Security events must include timestamps.
- Sensitive secrets must be excluded from logs.

### 8.6 Availability

- Input sizes and request rates must be controlled.
- Invalid messages must be rejected safely.
- Resource usage must be monitored during simulation.

### 8.7 Verification

Each security requirement must be linked to
at least one security test case.

Test results and supporting evidence must be
documented in the security test evidence directory.
---

## 9. Security Test Plan

### 9.1 Purpose

The Security Test Plan defines the security
validation activities required to verify that
Q-IoT Sentinel meets its security requirements.

Testing will be performed only within the
isolated project simulation environment.

### 9.2 Test Environment

- Operating System: Windows (historical local runs); Linux (isolated automated review)
- Application Backend: FastAPI
- Messaging Protocol: MQTT
- Database: PostgreSQL
- Device Environment: Virtual IIoT Devices
- Data: Synthetic Telemetry
- Testing Scope: Local and isolated project components

### 9.3 Security Test Cases

| Test ID | Requirement | Test Scenario | Expected Result |
|---|---|---|---|
| TC-01 | SR-01 | Send a message from an unregistered device. | Message rejected. |
| TC-02 | SR-02 | Attempt MQTT publishing without permission. | Publishing denied. |
| TC-03 | SR-03 | Submit telemetry with an invalid data type. | Input rejected. |
| TC-04 | SR-04 | Modify telemetry in a controlled local test. | Integrity violation detected or data rejected. |
| TC-05 | SR-05 | Access a protected API endpoint without authentication. | Request rejected. |
| TC-06 | SR-06 | Attempt an administrative action using a Student role. | Action denied. |
| TC-07 | SR-07 | Attempt database access using an unauthorized account. | Access denied. |
| TC-08 | SR-08 | Check whether a PQC private key is exposed to the frontend. | Private key is not exposed. |
| TC-09 | SR-09 | Generate a controlled security event. | Event recorded in audit logs. |
| TC-10 | SR-10 | Exceed the configured API request limit. | Rate limiting is enforced. |
| TC-11 | SR-11 | Attempt unauthorized modification of an ML/QML model. | Modification rejected. |
| TC-12 | SR-12 | Inspect application logs for sensitive secrets. | No sensitive secrets are present. |

### 9.4 Test Execution Procedure

For each test case:

1. Identify the related security requirement.
2. Prepare the isolated test environment.
3. Execute the documented test scenario.
4. Record the actual result.
5. Compare the actual result with the expected result.
6. Assign a test status.
7. Save supporting evidence.

### 9.5 Test Status Definitions

- PASS: Actual result matches expected result.
- FAIL: Actual result does not match expected result.
- BLOCKED: Test cannot be executed because a dependency is unavailable.
- NOT TESTED: Test has not yet been executed.

### 9.6 Evidence Collection

Test evidence may include:

- Screenshots of test results.
- Relevant application logs.
- API responses.
- MQTT test output.
- Database access results.
- Test execution timestamps.

Evidence must not contain passwords, private keys,
real student data, or other sensitive information.

### 9.7 Test Limitations

All tests must use synthetic data and controlled
project accounts.

No testing against production industrial systems,
real university services, or unauthorized targets
is included in this plan.
---

### 9.8 Recorded Test Execution Status

The recorded test results are maintained in:

docs/security/test-results.csv

The current recorded status is:
- PASS: 13 test cases.
- FAIL: 0 test cases.
- BLOCKED: 0 test cases.
- NOT TESTED: 0 test cases.

These results reflect historical executions, a limited frontend source inspection, and isolated automated regression tests. They do not indicate that all
tests were re-executed against the final project version.

TC-13 is documented separately as an additional
end-to-end integration test.

The evidence limitations and execution dates are
documented in security-test-report.md.

### 9.9 Evidence Classification

Evidence records must clearly identify whether
they are:
- Raw execution logs.
- Independently captured screenshots.
- Summarized observations.

Evidence summaries must not be presented as
raw execution output.

---
## 10. Security Review Checklist

### 10.1 Architecture Security

- [ ] System components are documented.
- [ ] Trust boundaries are identified.
- [ ] Data flows are documented.
- [ ] Component communication paths are identified.

### 10.2 Authentication and Authorization

- [ ] Every virtual device has a unique identity.
- [ ] Device authentication is enforced.
- [ ] User roles are defined.
- [ ] Server-side authorization is implemented.
- [ ] Administrative functions are restricted.

### 10.3 MQTT Security

- [ ] MQTT authentication is enabled.
- [ ] MQTT access control lists are configured.
- [ ] Unauthorized publishing is rejected.
- [ ] Incoming messages are validated.

### 10.4 API Security

- [ ] Protected endpoints require authentication.
- [ ] Authorization is enforced.
- [ ] Input validation is implemented.
- [ ] Error handling does not expose sensitive information.
- [ ] Rate limiting is configured where required.

### 10.5 Database Security

- [ ] Database credentials are protected.
- [ ] Database privileges follow least privilege.
- [ ] Sensitive information is not exposed through APIs.
- [ ] Database operations are appropriately restricted.

### 10.6 ML/QML Security

- [ ] Input datasets are validated.
- [ ] Model modification is restricted.
- [ ] Model versions are documented.
- [ ] ML/QML evaluation results are recorded.

### 10.7 PQC Security

- [ ] PQC algorithms are documented.
- [ ] Private keys are not exposed to the frontend.
- [ ] Cryptographic secrets are securely stored.
- [ ] Cryptographic operations are tested.

### 10.8 Logging and Monitoring

- [ ] Failed authentication attempts are logged.
- [ ] Unauthorized access attempts are logged.
- [ ] Security events include timestamps.
- [ ] Sensitive secrets are excluded from logs.
- [ ] Audit logs are protected against unauthorized modification.

### 10.9 Review Status

Each checklist item must be assigned one of:

- DONE
- NOT DONE
- NOT APPLICABLE
- NOT REVIEWED

Review results must be supported by implementation
evidence or documented technical verification.
---

### 10.10 Current Review Summary

The current security review is based on available
project documentation and historical test evidence.

Selected controls have supporting evidence, including:
- Device authentication.
- MQTT access control.
- Telemetry validation.
- Telemetry integrity.
- API authentication.
- Limited security event logging.
- Scoped log inspection.

All recorded scenarios have scoped PASS results. TC-07 passed eight permission checks on a disposable migrated PostgreSQL instance; the deployed team database remains to be independently verified.

TC-06 passed actual events-router role tests; TC-11 passed classical ML artifact tamper-rejection checks. Full-stack RBAC, dataset/QML and deployed filesystem protections require further verification.

TC-08 passed a limited frontend source inspection; deployed key exposure and storage remain unverified. TC-10 passed an isolated middleware request-limit test; live end-to-end behavior remains unverified.

The detailed review status is maintained in:

docs/security/security-review-checklist.md

Checklist items must not be marked DONE without
supporting implementation or verification evidence.

---
## 11. Security Documentation and Evidence Management

### 11.1 Purpose

This section defines how security testing activities,
results, and supporting evidence are documented and preserved.

### 11.2 Evidence Types

The project may collect the following evidence:

- Screenshots
- API requests and responses
- MQTT test outputs
- Database access results
- Application and security logs
- Security configuration files
- Test execution records

### 11.3 Evidence Naming Convention

Evidence files must follow this format:

TC-ID_EvidenceType_Description_Date.ext

### 11.4 Evidence Requirements

Each evidence item must:

- Reference its corresponding test case.
- Include the execution date and time.
- Document expected and actual results.
- Be stored in the appropriate directory.
- Avoid exposing sensitive information.
- Use synthetic data only.

### 11.5 Evidence Integrity

Collected evidence must be preserved.
Any changes to evidence must be documented.

### 11.6 Test Results Tracking

Test execution results must be maintained in:

docs/security/test-results.csv

Each test record must include its status and
the corresponding evidence reference when available.

### 11.7 Security and Privacy

Passwords, authentication tokens, private keys,
and real personal information must not be included
in security evidence.

### 11.8 Evidence Classification and Preservation

Evidence must be identified according to its type:

- Raw Evidence: Original logs or directly captured outputs.
- Screenshot Evidence: Independently captured screenshots.
- Evidence Summary: A documented summary of previously
  observed results.

Evidence summaries must not be presented as raw logs
or independent screenshots.

Original evidence should be preserved.
Any correction, annotation, or modification must be
documented without misrepresenting the original result.

### 11.9 Evidence Review Limitations

The presence of an evidence file does not automatically
confirm that a security requirement has been fully verified.

Evidence must be reviewed for relevance, completeness,
execution date, and consistency with the recorded test result.
