# Q-IoT Sentinel — Network Traffic Detection Model Specification

**Author:** Zaid Kanaan  
**Role:** AI & Quantum Machine Learning Research Engineer  
**Version:** 1.0  
**Date:** 2026-12-16  
**Status:** Classical ML model implemented and internally tested.

## 1. Purpose

The Network Traffic Detection model identifies potentially malicious network traffic in Industrial Internet of Things (IIoT) environments using binary classification.

The classification labels are:

- `0`: Normal traffic.
- `1`: Attack traffic.

Network Traffic Detection and Sensor Anomaly Detection are maintained as separate machine learning pipelines.

## 2. Dataset

- Dataset: Edge-IIoTset.
- Source file: `ML-EdgeIIoT-dataset.csv`.
- Total records: 157,800.
- Original columns: 63.
- Selected input features: 42 numerical features.
- Target column: `Attack_label`.
- Attack category column: `Attack_type`.

The `Attack_type` column is excluded from model inputs and retained only for analysis.

### Class Distribution

| Class | Records |
|---|---:|
| Normal | 24,301 |
| Attack | 133,499 |
| Total | 157,800 |

## 3. Exact Input Feature Specification

The following feature names and order were verified directly from the saved preprocessor using `feature_names_in_`.

All 42 selected features have the `float64` data type in the source dataset.

| Index | Feature Name | Data Type |
|---:|---|---|
| 1 | arp.opcode | float64 |
| 2 | arp.hw.size | float64 |
| 3 | icmp.checksum | float64 |
| 4 | icmp.seq_le | float64 |
| 5 | icmp.transmit_timestamp | float64 |
| 6 | icmp.unused | float64 |
| 7 | http.content_length | float64 |
| 8 | http.response | float64 |
| 9 | http.tls_port | float64 |
| 10 | tcp.ack | float64 |
| 11 | tcp.ack_raw | float64 |
| 12 | tcp.checksum | float64 |
| 13 | tcp.connection.fin | float64 |
| 14 | tcp.connection.rst | float64 |
| 15 | tcp.connection.syn | float64 |
| 16 | tcp.connection.synack | float64 |
| 17 | tcp.dstport | float64 |
| 18 | tcp.flags | float64 |
| 19 | tcp.flags.ack | float64 |
| 20 | tcp.len | float64 |
| 21 | tcp.seq | float64 |
| 22 | udp.port | float64 |
| 23 | udp.stream | float64 |
| 24 | udp.time_delta | float64 |
| 25 | dns.qry.name | float64 |
| 26 | dns.qry.qu | float64 |
| 27 | dns.qry.type | float64 |
| 28 | dns.retransmission | float64 |
| 29 | dns.retransmit_request | float64 |
| 30 | dns.retransmit_request_in | float64 |
| 31 | mqtt.conflag.cleansess | float64 |
| 32 | mqtt.conflags | float64 |
| 33 | mqtt.hdrflags | float64 |
| 34 | mqtt.len | float64 |
| 35 | mqtt.msg_decoded_as | float64 |
| 36 | mqtt.msgtype | float64 |
| 37 | mqtt.proto_len | float64 |
| 38 | mqtt.topic_len | float64 |
| 39 | mqtt.ver | float64 |
| 40 | mbtcp.len | float64 |
| 41 | mbtcp.trans_id | float64 |
| 42 | mbtcp.unit_id | float64 |

## 4. Preprocessing Requirements

The saved preprocessing pipeline contains:

1. SimpleImputer with median strategy.
2. StandardScaler.

The preprocessing pipeline was fitted using training data only.

During inference, the saved preprocessor must be used without refitting.

Integration requirements:

- Provide all 42 feature names.
- Use numeric values consistent with the original dataset.
- Do not include target labels as input features.
- Do not manually standardize input values.
- Do not arbitrarily replace unavailable measurements with zeros.
- Preserve the original feature extraction semantics.
- Reject invalid or infinite numeric values before inference.

The predictor automatically reconstructs the original feature order.

Explicit numeric and finite-value validation should be strengthened in a future implementation update.

## 5. Random Forest Configuration

The following configuration was verified directly from the saved model.

| Parameter | Value |
|---|---|
| Model | RandomForestClassifier |
| n_estimators | 100 |
| random_state | 42 |
| class_weight | balanced |
| criterion | gini |
| max_features | sqrt |
| max_depth | None |
| bootstrap | True |
| min_samples_split | 2 |
| min_samples_leaf | 1 |
| n_jobs | -1 |
| Input features | 42 |
| Classes | [0, 1] |

The saved model and preprocessor both expect 42 input features.

## 6. Training and Data Leakage Prevention

The dataset was divided using StratifiedGroupKFold with:

- n_splits = 5.
- shuffle = True.
- random_state = 42.
- Groups generated from hashes of the selected input features.

The first fold was used to establish an approximately 80/20 training and testing split.

| Dataset | Records |
|---|---:|
| Training | 126,240 |
| Testing | 31,560 |

Identical feature-vector overlap between training and testing sets was reduced to zero.

Three feature groups with conflicting labels were previously identified.

This approach prevents identical feature vectors from appearing in both partitions but does not establish complete independence between related network sessions or eliminate every possible source of data leakage.

## 7. Classical Model Results

Previously recorded experimental results:

| Metric | Random Forest | Classical SVM |
|---|---:|---:|
| Accuracy | 99.0653% | 66.9930% |
| Precision | 99.6092% | 97.9165% |
| Recall | Pending verification | 62.3109% |
| F1-score | Pending verification | 76.1576% |
| False Positive Rate | Pending verification | 7.2840% |

These results were obtained from earlier classical ML experiments.

A complete reproducible evaluation report, including verified timing measurements and remaining metrics, will be maintained separately.

## 8. Backend Predictor Interface

Implementation path:

`backend/app/ai/predictor.py`

Class:

`IoTAttackPredictor`

Shared instance:

`predictor`

Prediction method:

`predictor.predict(features)`

The method accepts a dictionary containing exactly the 42 required feature names.

Missing or additional feature names are rejected.

The predictor performs feature ordering, preprocessing, classification, and probability extraction.

### 8.1 Verified Input Example — Normal Traffic

The following input was extracted from the original Edge-IIoTset dataset and successfully processed by the backend predictor.

```json
{
  "arp.opcode": 0.0,
  "arp.hw.size": 0.0,
  "icmp.checksum": 0.0,
  "icmp.seq_le": 0.0,
  "icmp.transmit_timestamp": 0.0,
  "icmp.unused": 0.0,
  "http.content_length": 0.0,
  "http.response": 0.0,
  "http.tls_port": 0.0,
  "tcp.ack": 0.0,
  "tcp.ack_raw": 0.0,
  "tcp.checksum": 54976.0,
  "tcp.connection.fin": 0.0,
  "tcp.connection.rst": 1.0,
  "tcp.connection.syn": 0.0,
  "tcp.connection.synack": 0.0,
  "tcp.dstport": 64858.0,
  "tcp.flags": 4.0,
  "tcp.flags.ack": 0.0,
  "tcp.len": 0.0,
  "tcp.seq": 6.0,
  "udp.port": 0.0,
  "udp.stream": 0.0,
  "udp.time_delta": 0.0,
  "dns.qry.name": 0.0,
  "dns.qry.qu": 0.0,
  "dns.qry.type": 0.0,
  "dns.retransmission": 0.0,
  "dns.retransmit_request": 0.0,
  "dns.retransmit_request_in": 0.0,
  "mqtt.conflag.cleansess": 0.0,
  "mqtt.conflags": 0.0,
  "mqtt.hdrflags": 0.0,
  "mqtt.len": 0.0,
  "mqtt.msg_decoded_as": 0.0,
  "mqtt.msgtype": 0.0,
  "mqtt.proto_len": 0.0,
  "mqtt.topic_len": 0.0,
  "mqtt.ver": 0.0,
  "mbtcp.len": 0.0,
  "mbtcp.trans_id": 0.0,
  "mbtcp.unit_id": 0.0
}
```

### 8.2 Verified Normal Output

```json
{
  "prediction": 0,
  "label": "normal",
  "confidence": 0.999
}
```

### 8.3 Verified Attack Output

```json
{
  "prediction": 1,
  "label": "attack",
  "confidence": 0.9641
}
```

The attack sample selected from the original dataset contained zeros across all 42 features. This sample is suitable for functional verification but should not be considered representative of all network attacks.

Confidence represents the model's estimated probability for the predicted class, not overall model accuracy or a calibrated security guarantee.

## 9. Integration Test Results

Test date: 2026-12-16.

| Test | Result |
|---|---|
| Model loading | Passed |
| Preprocessor loading | Passed |
| Feature count verification | Passed |
| Feature order verification | Passed |
| Source feature data type verification | Passed |
| Preprocessing transformation | Passed |
| Normal sample prediction | Passed |
| Attack sample prediction | Passed |
| Internal predictor interface | Passed |

The functional test used two records from the original dataset.

These tests do not constitute independent model evaluation or complete MQTT/HTTP integration testing.

## 10. Model Artifacts

- `backend/app/ai/models/random_forest_model.pkl`
- `backend/app/ai/models/preprocessor.pkl`
- `backend/app/ai/predictor.py`
- `backend/tests/ai/test_predictor.py`

Development branch:

`feature/zaid-ai-qml`

Repository:

https://github.com/Q-iot-project/Q-IoT-Sentinel

## 11. Network Simulator Integration Requirements

The network simulator should provide measurements compatible with the exact feature specification.

The feature extraction process must preserve the meaning, units, encoding, and expected value ranges of the original dataset.

The network simulator must not generate arbitrary numerical values solely to satisfy the required feature count.

The current predictor is an internal Python interface. Any HTTP endpoint or MQTT integration must be coordinated with the backend and IoT development teams.

The existing approved telemetry contract must remain unchanged unless a new version is formally approved.

## 12. Research Limitations

- The dataset has an imbalanced class distribution.
- Identical feature-vector leakage has been addressed, but session-level independence has not been established.
- Some numerical features may encode dataset-specific patterns.
- Generalization to independently generated network traffic remains unverified.
- Feature extraction compatibility with the network simulator requires additional validation.
- The current functional test uses only two samples.
- Prediction confidence has not been independently calibrated.
- Quantum Machine Learning performance has not yet been evaluated.

## 13. Next Research Steps

1. Complete the reproducible classical ML evaluation report.
2. Verify network simulator feature extraction compatibility.
3. Evaluate the revised synthetic sensor dataset.
4. Develop a separate Sensor Anomaly Detection model.
5. Implement a simulated Quantum Kernel SVM experiment.
6. Compare classical and quantum models using equivalent features and data partitions.
7. Report accuracy, precision, recall, F1-score, false positive rate, and computational performance.

No quantum advantage is assumed before experimental evaluation.

---

**Maintainer:** Zaid Kanaan  
**Project:** Q-IoT Sentinel  
**Research Area:** Artificial Intelligence and Quantum Machine Learning.