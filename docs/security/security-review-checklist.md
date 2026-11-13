# Q-IoT Sentinel — Security Review Checklist

**Prepared by:** Project Lead & Cybersecurity
**Version:** 1.0
**Environment:** Isolated IIoT Simulation

## Review Status

- DONE: Reviewed and verified.
- NOT DONE: Reviewed but not implemented.
- NOT APPLICABLE: Not relevant to the project.
- NOT REVIEWED: Not reviewed yet.

## 1. Architecture Security

- [ ] System components documented.
- [ ] Trust boundaries identified.
- [ ] Data flows documented.
- [ ] Communication paths identified.

## 2. Authentication and Authorization

- [ ] Unique device identities.
- [ ] Device authentication.
- [ ] User roles defined.
- [ ] Server-side authorization.
- [ ] Administrative access restricted.

## 3. MQTT Security

- [ ] MQTT authentication.
- [ ] MQTT ACL configuration.
- [ ] Unauthorized publishing prevention.
- [ ] Message validation.

## 4. API Security

- [ ] Authentication for protected endpoints.
- [ ] Authorization checks.
- [ ] Input validation.
- [ ] Secure error handling.
- [ ] Rate limiting.

## 5. Database Security

- [ ] Protected database credentials.
- [ ] Least privilege.
- [ ] Sensitive data protection.
- [ ] Restricted database access.

## 6. ML/QML Security

- [ ] Dataset validation.
- [ ] Model integrity protection.
- [ ] Model versioning.
- [ ] Evaluation documentation.

## 7. PQC Security

- [ ] PQC algorithm documentation.
- [ ] Private key protection.
- [ ] Secure secret storage.
- [ ] Cryptographic testing.

## 8. Logging and Monitoring

- [ ] Authentication events logged.
- [ ] Unauthorized access logged.
- [ ] Timestamps recorded.
- [ ] Secrets excluded from logs.
- [ ] Audit log integrity protected.

## 9. Review Notes

Reviewer:
Review Date:
Findings:
Required Improvements:
Evidence Location:
