# Q-IoT Sentinel — Offline Network Traffic Simulator

**Owner:** Laith Nassar — IoT and Network Simulation Engineering.

**Scope:** Independent network pipeline, with a tested offline simulation and a conservative packet-feature handoff. Does not modify the live v0.2 sensor telemetry, MQTT broker, backend, security, ML models, dashboard or PQC interfaces.

## Reproducible offline fixtures

`generate_trace.py` serializes ordinary Ethernet/IPv4/TCP/MQTT 3.1.1 sessions directly into PCAP files. It sends **no packets** and opens no network connection. Two fixed scenarios cover the three existing devices and their topics:

| Scenario | Ground truth (only PUBLISH frames) | Per-device interval | Events per device |
|---|---|---:|---:|
| normal | normal | 1 second | 5 |
| abnormal_message_rate | attack (synthetic scenario label) | 0.2 seconds | 5 |

Each capture includes 78 frames, of which 15 are labeled PUBLISH events. TCP handshake, MQTT CONNECT/CONNACK, QoS 1 PUBLISH/PUBACK, and connection close are represented. All addresses are documentation-only TEST-NET addresses; payloads contain fixture-only values and a deliberately invalid placeholder signature. There are no broker credentials, real HMAC keys, or institutional data. Do not replay the captures or publish their payloads to any broker. The manifest associates device ID, microsecond timestamp, frame number and scenario label; other frames are context, not independently labeled attacks.

The abnormal-rate trace differs in its offline schedule, not in a malicious exploit. The current 42-feature model may not capture message frequency; no detection accuracy or generalization is asserted. The normal/anomaly scenario labels are **not predictions**.

## Files

- `contract.py`: exact 42 feature names/order from the [ML specification](https://github.com/Q-iot-project/Q-IoT-Sentinel/blob/494e34c1cba922f6531b17336113d1b0e91a8a13/docs/ai/network-model-specification.md). Strict finite numeric validation, no scaling, no label leakage.
- `generate_trace.py`: standard-library offline PCAP generator.
- `extract_features.py`: local TShark adapter; packet observations joined with synthetic manifest labels by frame number.
- `dataset_samples.py`: extracts a small deterministic set of unique, finite, nonzero rows per class from the team's *existing* local raw Edge-IIoTset CSV, and exposes an internal Python predictor handoff. No dataset redistribution, no artificial replacement for measured features.
- `samples/`: two reproducible PCAP files with manifests and two documented ML interface reference inputs. The documented all-zero attack reference is a smoke-test input, **not a representative attack**.
- `test_network_simulation.py`, `validation_results.txt`: tests and actual local evidence.

## Run and test

From the repository root, Python 3.12+ (standard library only for simulation and unit tests):

```powershell
python -m network_simulation.generate_trace --output network_simulation/samples
python -m unittest network_simulation.test_network_simulation -v
```

For raw packet feature observations, install the Wireshark command-line TShark tool from the official distribution. Record `tshark --version`; the target version and Edge-IIoTset capture settings are not yet certified. No packet capture privileges are needed. The optional real extraction test runs only if `tshark` is on PATH. The isolated CI workflow pins CPython 3.12.16 and Ubuntu TShark package `4.2.2-1.1build3` (TShark 4.2.2), which passed the first real-extraction run. It uploads sanitized observations for review. The original local environment did not have TShark. No new Python packages are required.

```powershell
python -m network_simulation.extract_features --capture network_simulation/samples/normal.pcap --manifest network_simulation/samples/normal.json --output results/normal-network-observations.json
python -m network_simulation.extract_features --capture network_simulation/samples/abnormal_message_rate.pcap --manifest network_simulation/samples/abnormal_message_rate.json --output results/anomaly-network-observations.json
```

Use `--tshark 'C:\Program Files\Wireshark\tshark.exe'` on Windows if needed; add TShark to PATH for the optional integration test. The adapter uses offline `-r`, checks the manifest's SHA-256 and frame count, disables DNS lookups, consults the local dissector's field registry, and exposes the exact 42 requested keys. Real missing fields, nonnumeric values, multi-occurrence values and unregistered fields are `null` with explicit `field_status`. No arbitrary zero filling. Unavailable values are **not** model-ready; even completely observed rows require semantic parity review with Zaid. Raw outputs are never automatically passed into the model.

For fully numeric model-interface samples using the original dataset (provided locally by ML owner; not included here):

```powershell
python -m network_simulation.dataset_samples --source data/raw/ML-EdgeIIoT-dataset.csv --output results/network-source-samples.json --per-class 2
```

The selector chooses unique nonzero finite raw feature vectors, records source-row indices and SHA-256, and keeps `Attack_label` and `Attack_type` outside the feature dictionary. These convenience examples are **not** an independent held-out test. Use only the existing approved predictor and preprocessing artifact, not new normalization or retraining. For a local interpreter configured with the backend on the Python path, the integration interface is:

```python
import json
from network_simulation.dataset_samples import predict_samples
from app.ai.predictor import predictor  # existing backend internal interface

with open("results/network-source-samples.json", encoding="utf-8") as file:
    source = json.load(file)
print(predict_samples(source["samples"], predictor))
```

On Windows PowerShell, set `$env:PYTHONPATH = "backend;."` first and use the backend's verified dependency environment. The predictor receives only the ordered 42 finite numbers. Any backend endpoint or live MQTT-to-model route requires coordination with Qusai and Zaid; none is introduced here.

## Actual observation handoff

The [second CI run](https://github.com/Q-iot-project/Q-IoT-Sentinel/actions/runs/51960369077) passed all 14 tests with the pinned TShark package and uploaded both [complete observation files](https://github.com/Q-iot-project/Q-IoT-Sentinel/actions/runs/51960369077/artifacts/17916429460) (artifact retention 30 days). Two actual examples plus per-field statuses are permanently recorded in `samples/tshark_observations.json`.

Each 15-row capture has 165 numeric observations (11 per PUBLISH row), 450 missing values (30 per row), and 15 nonnumeric representations (one per row). These 42-key observations are intentionally not model-ready vectors. The first example from each scenario has identical numerical features; the difference lies in the event schedule. The 42-feature network model does not directly include MQTT publish frequency, so a separate temporal detection method or approved feature contract would be required to test this scenario as a network-rate attack. We have not modified the model or substituted zeros.

The CI workflow also defines an isolated model-reference smoke job using the existing backend predictor with the documented source-dataset inputs, not the incomplete packet observations. Results should be reported only after that job runs.

## Status and limitations

- Implemented: deterministic offline packet fixtures and manifest, packet checksums, strict input contract, offline extraction adapter, source-dataset sample selection, mock predictor boundary tests.
- Local validation: 13 tests passed; one real-TShark test skipped (executable unavailable). Both fixture files were regenerated and byte-compared. [GitHub Actions run 51959704624](https://github.com/Q-iot-project/Q-IoT-Sentinel/actions/runs/51959704624) subsequently passed all 14 tests, including real TShark 4.2.2 extraction of 15 PUBLISH observations per capture (30 total). No live MQTT, HTTP or trained-model inference was executed for this network component.
- Required for final live network model acceptance: confirm the version and settings used to produce Edge-IIoTset, how absent protocol fields and categorical fields were encoded, multi-occurrence handling, and check observed feature values against matched raw/processed reference data. Validate a genuine labeled attack sample from Zaid's local raw dataset; the all-zero smoke sample does not satisfy this. Run the real extractor with TShark and review the observations; do not change the live telemetry contract.
- This is an offline simulation-first MVP, not a production traffic capture or intrusion detection system.

References: [Zaid's model specification](https://github.com/Q-iot-project/Q-IoT-Sentinel/blob/494e34c1cba922f6531b17336113d1b0e91a8a13/docs/ai/network-model-specification.md), [TShark manual](https://www.wireshark.org/docs/man-pages/tshark.html), [IETF RFC 5737](https://www.rfc-editor.org/rfc/rfc5737) (documentation addresses).
