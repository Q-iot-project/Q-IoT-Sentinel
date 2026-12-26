# Q-IoT Sentinel — Network Simulator Compatibility Report

**Author:** Zaid Kanaan
**Role:** AI & Quantum Machine Learning Research Engineer
**Date:** December 26, 2026
**Branch:** feature/zaid-ai-qml
**Network Simulator Reference:** 3e77908
**Status:** Preliminary compatibility verified; final live integration pending.

## 1. Objective

Evaluate the compatibility of the network simulator's TShark feature observations with the existing Edge-IIoTset Random Forest model and preprocessing pipeline.

## 2. Existing Model

- Dataset: ML-EdgeIIoT-dataset.csv
- Total records: 157,800
- Input features: 42 numerical features
- Target: Binary classification (Normal = 0, Attack = 1)
- Preprocessing: SimpleImputer (median) and StandardScaler
- Classifier: Random Forest
- Existing trained artifacts retained without modification.

## 3. Network Simulator Observations

The simulator provides the expected 42 feature keys. Actual TShark extraction produced the following coverage per MQTT PUBLISH observation:

| Status | Count |
|---|---:|
| Observed numerical values | 11 |
| Missing values | 30 |
| Nonnumeric values | 1 |
| Total | 42 |

The nonnumeric field is tcp.flags.ack.

The simulator's reported GitHub Actions validation passed all 14 tests, including actual offline TShark extraction.

## 4. Original Dataset Analysis

All 42 selected numerical features in the original dataset contain zero missing values.

The 30 unavailable fields identified in the simulator samples have training medians equal to zero.

The original dataset contains 1,246 MQTT PUBLISH records, identified using mqtt.msgtype = 3.

All 1,246 records are labeled Normal.

For these records, all 30 fields reported missing in the reviewed simulator observations are represented by zeros.

This supports a restricted zero-filling policy for the identified fields in the reviewed MQTT PUBLISH context. It does not establish a universal missing-value policy for other protocols or extraction failures.

## 5. TCP ACK Encoding Verification

The tcp.flags.ack feature was verified against the ACK bit in tcp.flags using the following expression:

```python
int(bool(int(tcp_flags) & 16))
```

Results across all 157,800 dataset records:

- ACK enabled: 100,242
- ACK disabled: 57,558
- Encoding mismatches: 0

The derived ACK value is consistent with the original dataset encoding.

## 6. Feature Distribution Differences

Several measured simulator features differ from the observed MQTT PUBLISH values in the original dataset.

| Feature | Dataset | Reviewed Simulator Sample |
|---|---:|---:|
| tcp.ack | 5 | 5 |
| tcp.flags | 24 | 24 |
| tcp.len | 41 | 249 |
| tcp.seq | 15 | 31 |
| mqtt.hdrflags | 48 | 50 |
| mqtt.len | 39 | 246 |
| mqtt.topic_len | 24 | 35 |

The simulator's measured values must be preserved. Artificially replacing them with training dataset values is not acceptable.

These differences represent potential distribution shifts and require further validation.

## 7. Preliminary Processing Policy

For the reviewed MQTT PUBLISH observations:

1. Preserve all observed numerical values.
2. Fill the 30 specifically identified unavailable fields with zero, subject to the reviewed protocol context.
3. Derive tcp.flags.ack from the observed tcp.flags value.
4. Validate the exact 42-feature schema.
5. Use the existing fitted preprocessing artifact.
6. Pass the resulting feature vector to the existing Random Forest predictor.
7. Keep metadata and ground-truth labels outside the model input.

Unexpected missing fields, unsupported protocols, ambiguous values and extraction failures must not be silently converted to zero.

This policy is preliminary and requires implementation review before live deployment.

## 8. Actual Predictor Smoke Test

Two measured simulator observations were processed using the preliminary policy and passed to the existing backend predictor.

| Scenario | Expected Label | Predicted Label | Confidence |
|---|---|---|---:|
| Normal | Normal | Normal | 0.88 |
| Abnormal Message Rate | Attack | Normal | 0.88 |

Both observations successfully passed through the preprocessing and prediction pipeline.

However, both produced the same prediction because their processed feature vectors were identical.

The current model does not directly include MQTT message frequency or publish intervals.

The abnormal-message-rate scenario was therefore not detected in this smoke test.

## 9. Original Dataset Attack Smoke Test

One nonzero feature vector was selected from each of the 14 attack categories in the original dataset.

| Attack Category | Prediction | Confidence |
|---|---|---:|
| MITM | Attack | 1.0000 |
| Fingerprinting | Attack | 1.0000 |
| Ransomware | Attack | 0.9200 |
| Uploading | Attack | 0.9744 |
| SQL_injection | Attack | 1.0000 |
| DDoS_HTTP | Attack | 1.0000 |
| DDoS_TCP | Attack | 1.0000 |
| Password | Attack | 1.0000 |
| Port_Scanning | Attack | 1.0000 |
| Vulnerability_scanner | Attack | 1.0000 |
| Backdoor | Attack | 1.0000 |
| XSS | Attack | 0.8910 |
| DDoS_UDP | Attack | 1.0000 |
| DDoS_ICMP | Attack | 1.0000 |

All 14 selected attack samples were classified as Attack.

These results demonstrate successful predictor execution on nonzero source-dataset examples.

The samples were not restricted to the independent held-out test set. Therefore, these results must not be interpreted as 100% classification accuracy or independent generalization evidence.

Reported confidence values are model outputs and are not established calibrated probabilities.

## 10. Abnormal Message Rate Detection

The existing 42-feature classifier cannot distinguish observations with identical feature vectors solely on the basis of different message transmission schedules.

A separate temporal detection mechanism is recommended for team review.

Potential temporal features include:

- Inter-message interval
- Messages per time window
- Average message rate
- Deviation from the expected message rate

Any additional detection mechanism must be evaluated independently and approved before changing the existing feature contract.

## 11. Integration Responsibilities

### AI and ML — Zaid

- Maintain the existing trained model and preprocessing artifacts.
- Review feature encoding compatibility.
- Define the restricted preprocessing policy.
- Validate predictor behavior.
- Support joint integration testing.

### IoT and Network Simulation — Laith

- Preserve actual measured feature values.
- Provide protocol context and field availability information.
- Provide representative simulator observations.
- Coordinate any additional temporal detection requirements.

### Backend — Qusai

- Coordinate implementation of the approved feature-processing interface.
- Validate model inputs before inference.
- Handle unsupported or incomplete observations appropriately.
- Integrate prediction outputs with backend services.
- Participate in end-to-end validation.

These integration responsibilities are proposed for team coordination.

## 12. Limitations

- Only two measured simulator observations were tested with the trained predictor.
- The full 30-observation extraction artifact was not evaluated by the predictor.
- Complete Edge-IIoTset extraction and encoding parity has not been established.
- The MQTT PUBLISH subset contains no attack-labeled records.
- The current classifier does not directly measure message frequency.
- Source-dataset smoke samples are not independent evaluation samples.
- Live network MQTT-to-backend-to-model integration has not been verified by these experiments.
- No model retraining or preprocessing artifact modification was performed.

## 13. Final Technical Decision

Retain the existing Random Forest model and fitted preprocessing pipeline.

Accept the reviewed MQTT PUBLISH processing policy for controlled preliminary compatibility testing only.

Do not certify general simulator compatibility or abnormal-message-rate detection at this stage.

Proceed with team coordination, implementation review and joint end-to-end testing.

## 14. References

- docs/ai/network-model-specification.md
- network_simulation/README.md
- network_simulation/contract.py
- network_simulation/extract_features.py
- network_simulation/samples/tshark_observations.json
- network_simulation/validation_results.txt
- Network simulator branch: feature/network-simulation
- Network simulator commit: 3e77908
- Network simulator PR: #11

**Conclusion:** Preliminary predictor compatibility has been demonstrated. Final live network detection acceptance remains pending further validation.
