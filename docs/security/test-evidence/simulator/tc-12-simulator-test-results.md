Q-IoT Sentinel --- Simulator Test Evidence
Test Record
  Field                               Value
  Evidence ID                         SIM-TEST-2026-11-28

  Review area                         Device Simulator and telemetry
security

  Execution date                      28 November 2026

  Execution environment               Windows PowerShell, Python 3.14.0,
pytest 9.2.0 installed in the
project virtual environment

  Project directory                   Q-IoT-Sentinel

  Execution method                    Each test_*.py file was invoked
directly with Python
Result                              10 files completed with exit code
0; 0 files returned a non-zero exit
code
Scope
The following ten simulator test files were executed from
device-simulator/iot_simulation:
  Test file                         Result                  Observed output /
evidence
  test_device_config.py           PASS                    Device01, device02 and
device03 configurations
passed; missing
credentials and missing
HMAC key were rejected

  test_env_loading.py             PASS                    Environment file, MQTT
password and HMAC key
loading passed;
existing variables were
preserved

  test_hmac_compatibility.py      PASS                    Simulator matched the
shared HMAC test
vector; expected and
actual digests matched

  test_pressure.py                PASS                    100 pressure readings
were within range

  test_run_all_sensors.py         PASS                    Device configurations
checked; three sensor
processes started;
expected sensor scripts
launched; processes
stopped

  test_secure_mqtt_publisher.py   PASS                    Secure publishing tests
passed for device01,
device02 and device03

  test_telemetry_payload.py       PASS                    Temperature, pressure
and water-flow payload
tests passed

  test_telemetry_security.py      PASS                    Correct HMAC accepted;
signature consistency
verified; data
tampering changed
signature; invalid key
rejected

  test_temperature.py             PASS                    100 temperature
readings were within
range
test_water_flow.py              PASS                    100 water-flow readings
were within range
Execution Summary
- Test files executed: 10
- Files with exit code 0: 10
- Files with non-zero exit code: 0
- File-level execution success rate: 100%
The 100% figure is the proportion of test files that completed with exit
code 0. It is not a coverage percentage and does not represent the
percentage of all possible test cases or security requirements that have
been verified.
Security-Relevant Observations
The observed test output supports the following limited conclusions:
1. The simulator's device configuration checks rejected missing
   credentials and a missing HMAC key.
2. Environment-loading checks passed for the environment file, MQTT
   password, HMAC key, and preservation of existing variables.
3. The simulator matched the shared HMAC test vector.
4. The telemetry security checks reported that data tampering changed
   the signature and that an invalid key was rejected.
5. Secure MQTT publisher test scripts reported successful publishing
   checks for the three configured devices.
These are results from the executed simulator test scripts. They do not,
by themselves, prove that every live MQTT-to-Backend message is
authenticated, that PostgreSQL persistence is secure, or that replay
attacks are prevented.
Limitations and Outstanding Work
- The files were executed directly with Python.
  pytest --collect-only reported no tests collected; therefore these
  results must not be described as a pytest test-suite run.
- This record does not include raw log files, screenshots, source
  commit SHA, or a Git repository revision.
- The working directory used for this execution did not contain a
  .git directory. Git-tracked-file and Git-history secret checks
  remain unverified.
- A separate secret scan previously reported no exact matches for
  loaded environment secret values in the scanned .log and .txt
  files. That scan covered six text/log files and is not proof that
  secrets are absent from all project files, runtime output, backups,
  or Git history.
- Six source-code pattern matches were identified during an earlier
  heuristic scan and classified as environment-variable references or
  possible test/placeholder values. Those classifications have not yet
  been confirmed by full contextual review.
- Dashboard authorization, PostgreSQL persistence, replay protection,
  and broader integration testing are outside the scope of this
  simulator execution record.
Recommended Evidence Handling
- Retain the PowerShell execution output with the project security
  evidence.
- Do not include .env contents, passwords, API tokens, HMAC keys, or
  other credentials in evidence files.
- Record the branch name and commit SHA when the Git-backed working
  copy becomes available.
- Re-run the relevant checks after material changes to the simulator
  or telemetry security implementation.
Reviewer
Khair --- Cybersecurity Lead, Q-IoT Sentinel

This record documents observed execution results and their limitations.
It is not a claim that the entire platform has passed a comprehensive
security assessment.
