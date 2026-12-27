# Q-IoT Sentinel — Synthetic Sensor Dataset V2

## Overview

This dataset supports the IoT Sensor Anomaly Detection pipeline independently of the Network Traffic Attack Detection pipeline.

Version 2 introduces multiple simulation runs, improved temporal anomaly distribution, sequence tracking, and extended dataset validation.

## Dataset Specifications

| Parameter | Value |
|---|---|
| Total records | 30,000 |
| Normal records | 15,000 |
| Anomalous records | 15,000 |
| Simulation runs | 5 |
| Records per run | 6,000 |
| Records per sensor per run | 2,000 |
| Normal records per sensor per run | 1,000 |
| Anomalous records per sensor per run | 1,000 |
| Sampling interval | 1 second |
| Random seeds | 42, 43, 44, 45, 46 |
| Inter-run gap | 3,600 seconds |
| Format | CSV |
| Number of columns | 10 |
| Tested Python version | 3.13.9 |

## Sensor Configuration

| Device | Sensor | Unit | Normal range | Operating range |
|---|---|---|---|---|
| device01 | Temperature | C | 20–35 | 0–60 |
| device02 | Pressure | bar | 2–6 | 0–10 |
| device03 | Water Flow | L/min | 10–50 | 0–100 |

Anomalous readings are not clipped to the operating range. Negative water-flow readings are explicitly generated in the sudden-drop scenario to represent simulated reverse flow.

## Dataset Schema

| Field | Description |
|---|---|
| device_id | Device identifier |
| sensor_id | Sensor identifier |
| sensor_type | Sensor category |
| value | Simulated sensor reading |
| unit | Measurement unit |
| timestamp | Simulated Unix timestamp in seconds |
| ground_truth_label | normal or attack |
| attack_type | Anomaly category; empty for normal records |
| sequence_id | Anomaly sequence identifier; empty for normal records |
| simulation_run_id | Deterministic simulation run identifier |

## Anomaly Scenarios

- Spike
- Sudden Drop
- Sensor Manipulation
- Stuck Sensor
- Gradual Drift
- Excessive Noise

Anomaly sequences contain between 10 and 80 consecutive readings. Normal batches contain up to 80 readings, with a nominal randomly selected batch size of 20–80.

## Simulation Run Design

Each simulation run uses a distinct deterministic random seed and UUIDv5 identifier.

Sensor states are reinitialized for each run. Simulation time ranges do not overlap.

The simulation_run_id field supports group-based machine learning evaluation.

The sequence_id field identifies individual anomaly sequences and supports sequence-level analysis.
## Generation Methodology

- Each simulation run uses a separate deterministic random seed.
- Sensor states are reset at the beginning of each run.
- Normal readings are generated using mean-reverting
  sensor behavior with Gaussian noise.
- Normal readings are constrained to their normal ranges.
- Anomalies are generated using six distinct scenarios.
- Normal and anomalous batches are interleaved to improve
  temporal distribution.
- Anomaly sequences contain 10–80 consecutive readings.
- Anomalous readings are not clipped to operating ranges.
- Negative water-flow readings represent simulated reverse
  flow in the sudden-drop scenario.
- Out-of-range readings represent simulated abnormal
  measurements, not necessarily physically achievable states.
## Generation

Run from the repository root:

`python iot_simulation/dataset/generate_dataset.py`

## Validation

`python iot_simulation/dataset/validate_dataset.py`

## Validation Results

| Test | Result |
|---|---|
| Record count | PASSED |
| Schema validation | PASSED |
| Device validation | PASSED |
| Timestamp validation | PASSED |
| Run ID validation | PASSED |
| Run class balance | PASSED |
| Sequence integrity | PASSED |
| Normal value validation | PASSED |
| Anomaly coverage | PASSED |
| Per-run anomaly coverage | 90/90 |
| Missing anomaly coverage | 0 |
| Total anomaly sequences | 317 |
| Short anomaly sequences | 0 |
| SHA-256 reproducibility | PASSED |

## Temporal Distribution

Temporal anomaly distribution was evaluated using ten equal-sized periods for each sensor within each simulation run, resulting in 150 evaluation periods.

| Metric | Before optimization | After optimization |
|---|---|---|
| Minimum anomaly ratio | 6.5% | 26.5% |
| Maximum anomaly ratio | 100% | 75.5% |
| Distribution range | 93.5 percentage points | 49 percentage points |

The observed distribution range decreased by approximately 47.6%.

These results demonstrate improved temporal balance in the generated dataset, but do not independently establish industrial realism.

## Reproducibility

The dataset was regenerated using the same configuration and random seeds. SHA-256 comparison returned an identical hash.

Tested environment: Python 3.13.9 on Windows.

Dataset SHA-256:

`0CC86CD3F0EC78F2F2713DEE06DE1638993F3AA789600E1DF235CBCC188D771E`

To verify the dataset hash using PowerShell:

`Get-FileHash iot_simulation/dataset/sensor_dataset.csv -Algorithm SHA256`

## Machine Learning Integration

- Use simulation_run_id for group-based train/test splitting.
- Keep records from the same simulation run within the same evaluation partition.
- Do not use ground_truth_label, attack_type, sequence_id, or simulation_run_id as predictive input features.
- Compute temporal features within each sensor and simulation run.
- Prevent rolling windows from crossing simulation run boundaries.
- Fit preprocessing transformations using training data only.
- Five simulation runs are approved for the planned experimental evaluation.
- Evaluation includes an 80/20 group-based split and five-fold group-based cross-validation.

## Limitations

The dataset contains synthetic observations rather than real industrial measurements.

Anomaly parameters, operating ranges, class balance, and scenario scheduling are provisional and may introduce artificial patterns.

Distinct random seeds and reset sensor states do not establish complete statistical independence or represent different industrial environments.

Reproducibility was verified on Windows with Python 3.13.9, independently by the ML team with Python 3.13.5, and in the local review environment with Python 3.12.16. Other platforms and versions are not implied.

The five-run configuration was approved by the ML team
on December 24, 2026.

Ten or more simulation runs may provide greater flexibility
for future evaluation.

Independent ML dataset validation and model training are reported complete in the ML owner’s December 25–26 evaluation report, linked below. Live integration remains separate.
## ML Integration Agreement

Agreement date: December 24, 2026.

- sequence_id is mandatory for attack records only.
- Normal records may have empty sequence identifiers.
- simulation_run_id is mandatory for all records.
- Five simulation runs meet the current ML requirements.

ML pipeline reference:

- Branch: feature/zaid-ai-qml
- Commit: 059f4c8
- Reported automated tests: 36/36 PASSED.

### ML Integration Test Results

Test date: December 25, 2026.

Pipeline commit: 059f4c8.

- Data preparation: PASSED.
- Training records after feature extraction: 23,772.
- Testing records after feature extraction: 5,943.
- Simulation run overlap: 0.
- Sequence overlap: 0.
- Identical feature-vector groups: 0.
- Process exit code: 0.

No model training was performed in this historical simulator-side test.

### Independent ML handoff (December 26, 2026)

[Zaid’s evaluation report at commit `494e34c`](https://github.com/Q-iot-project/Q-IoT-Sentinel/blob/494e34c1cba922f6531b17336113d1b0e91a8a13/docs/ai/sensor_ml_evaluation_report.md) records independent validation of the exact dataset blob, including 90/90 coverage, 317 sequences (observed lengths 11–80), and five independent-seed runs. The report includes holdout results and leave-one-run-out evaluation; these are the ML owner’s measured results, not additional experiments run by the simulator team.

The original CRLF file checksum is above. Git may normalize line endings to LF; Zaid verified the Git-extracted LF checksum `bffaeb20c5f857462fff742c49af717b5f190bfbc1ad560a3b1efcdc383567a6`. Regenerate using the script to obtain the canonical CRLF CSV. No dataset records changed in the validator follow-up.

For an anomaly event, the start and end timestamps are respectively the minimum and maximum timestamps grouped by `(simulation_run_id, device_id, sequence_id)` for attack rows. The duration in readings is the number of rows; elapsed seconds is end minus start. This avoids changing the agreed 10-column CSV schema.

The validator now fails on missing run/device anomaly coverage or a temporal bin lacking either class. See `review_validation_2026-12-26.txt` for the rerun and negative test.
## Compatibility

The existing v0.2 MQTT telemetry implementation remains unchanged.

Dataset labels and simulation metadata are stored separately from live telemetry.

The v0.3 message_id field remains pending contract approval.

## References

- Python Random: https://docs.python.org/3/library/random.html
- Python UUID: https://docs.python.org/3/library/uuid.html
- Scikit-learn GroupKFold: https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html
- Microsoft Get-FileHash: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash