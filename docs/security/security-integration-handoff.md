# Security integration handoff

**Contributor:** Khairaldeen Abusir — Cybersecurity Lead  
**Review date:** 2026-12-25

## What this branch changes

- Retains the existing PostgreSQL telemetry and dashboard API, legacy events,
  CORS configuration and health contract. It does not replace the team's backend
  with the earlier in-memory prototype.
- Adds device03's MQTT ACL; the existing portable Mosquitto config stays unchanged.
- Adds a local, opt-in MQTT-to-API bridge based on the previously tested
  prototype. It validates topic/device consistency, bounds payload and queue,
  uses loopback endpoint configuration, and avoids logging raw payloads/tokens.
  The bridge requires Paho and a real broker for full integration testing.
- Adds a process-local API rate limiter, registered in the application, for
  /api/* and /events. Default: 600 requests per ASGI peer per 60 seconds;
  maximum 4096 active peers. Excess requests receive 429 with Retry-After.
  Health and OPTIONS are exempt. The budget permits the supplied three-device
  1 Hz workload plus dashboard polling; recalibrate against the final stack.
- Adds isolated tests and evidence, and aligns the risk register, requirements,
  plan, checklist and test report. No credentials, raw runtime logs, model
  artifacts or local virtual environments are added.

## Reproduce automated security checks

From the repository root with backend dependencies installed:

```sh
python -m unittest discover -s tests/security -p "test_backend_security.py" -v
python -m unittest discover -s tests/security -p "test_rate_limit.py" -v
python -m unittest discover -s tests/security -p "test_mqtt_bridge.py" -v
```

The existing pytest suites can also be run with `python -m pytest tests/security -q`
when their dependencies are installed. The three new files run without
requiring a database, broker or actual secret credentials.

## Local MQTT integration (team-coordinated)

1. Create local root `.env` from `.env.example`. Generate independent random
   credentials and HMAC keys (64 hex characters representing 32 bytes).
   Do not commit actual credentials.
2. Coordinate the database connection settings with the database owner.
   The existing backend reads database settings from `backend/.env`;
   keep this file local. Start authorized local PostgreSQL, apply the
   team's migrations and seed registered devices.
3. Configure the local Mosquitto password file for device01, device02,
   device03 and the backend account. Keep the file ignored by Git.
   Run the broker using `mqtt/config/mosquitto.conf` from the repository root.
4. Start the backend with the team's documented configuration (from root,
   `python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-proxy-headers`).
   Do not expose this academic simulation to the internet.
5. Run the separate bridge from the root:
   `python -m backend.app.services.mqtt_consumer`.
   Configure the backend MQTT user and the local telemetry API URL in root .env.
6. Start the team's simulator with its device-specific credentials. Verify
   accepted signed telemetry and database persistence with authorized
   local API requests. Capture sanitized outcomes, not token values.

## Remaining acceptance checks (not simulated PASS)

| Requirement | Action | Coordination |
|---|---|---|
| SR-06 / TC-06 | Define student/admin identities, server-side permissions and an administrative action. Verify a student receives denial and an admin receives expected success. Shared backend token is not RBAC. | Khair + Qusai + Mahmoud |
| SR-07 / TC-07 | On isolated PostgreSQL, test permitted service account and restricted account; verify unauthorized table access/writes denied, least privilege and non-public binding. | Qusai + Khair |
| SR-08 / TC-08 follow-up | Inspect actual frontend build/network responses and server-only key storage. Static source scan is insufficient to certify key protection. | Mahmoud + Khair |
| SR-10 / TC-10 follow-up | Run the integrated local stack and verify normal telemetry, 429 above configured budget and recovery. | Khair + Laith + Qusai |
| SR-11 / TC-11 | Define trusted artifact digest/signature baseline and separate write/download privileges. Verify a modified test copy is rejected and authorized deployment works. Never modify the original model or load an untrusted pickle. | Zaid + Khair |
| TC-02 / TC-13 follow-up | Repeat broker publish/subscribe ACL denials and three-device telemetry with PostgreSQL persistence. | Laith + Qusai + Khair |

## Residual concerns

- The baseline legacy /events routes are unauthenticated and in-memory.
  Coordinate removal or server-side access control with the backend owner;
  rate limiting is not authentication.
- HMAC v0.2 signs the six-decimal canonical representation of the value. Changes
  below that precision may not change the signature; store/validate consistently
  with the agreed contract. Timestamp freshness is not complete replay
  prevention. Coordinate the proposed message ID and atomic duplicate prevention
  before changing the shared wire contract.
- MQTT is bound to loopback and has no TLS in this profile. Do not use it on
  untrusted networks. The separate bridge is optional, drops messages on full
  queue/HTTP failure and has no delivery durability or automatic 429 retry.
- The API limiter is process-local and shares a budget per peer. It is not
  distributed, does not limit MQTT broker traffic or protect against all DoS,
  and does not derive identity from raw forwarding headers. Keep trusted proxy
  configuration explicit; use infrastructure controls for any wider deployment.
- The static source scan and historical log scan do not cover hidden files,
  all responses, Git history or deployed key storage. Rotate credentials that
  may have been shared during development; never publish actual .env/password files.
- ML model artifacts use pickle/joblib. Only load trusted artifacts; filesystem
  permissions and a trusted verification scheme still require integration.

## References

- Shared contract: [data-contract.md](../integration/data-contract.md)
- [PQC integration guide](../../pqc/INTEGRATION.md)
- [Security requirements](security-requirements.md)
- [Test report](security-test-report.md)
- [Risk register](risk-register.csv)
