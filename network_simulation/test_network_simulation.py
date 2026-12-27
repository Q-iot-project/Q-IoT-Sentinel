"""Focused standard-library tests; TShark integration runs only if installed."""
import csv
import hashlib
import io
import json
import shutil
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from .contract import FEATURE_NAMES, validate_features
from .dataset_samples import select_samples, predict_samples
from .extract_features import METADATA, extract, parse_observation, parse_rows
from .generate_trace import DEVICES, SCENARIOS, SAMPLES, internet_checksum, write_trace

SAMPLE_DIR = Path(__file__).parent / "samples"


def read_pcap(path):
    data = path.read_bytes()
    assert struct.unpack("<IHHIIII", data[:24]) == (0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    offset = 24
    frames = []
    while offset < len(data):
        seconds, micros, included, original = struct.unpack_from("<IIII", data, offset)
        offset += 16
        assert included == original and 60 <= included <= 65535
        frame = data[offset:offset + included]
        assert len(frame) == included
        offset += included
        frames.append((seconds * 1_000_000 + micros, frame))
    assert offset == len(data)
    return frames


def tsv(fields, rows):
    out = io.StringIO()
    writer = csv.writer(out, delimiter="\t", quotechar='"', quoting=csv.QUOTE_ALL)
    writer.writerow(fields)
    writer.writerows(rows)
    return out.getvalue()


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.reference = json.loads((SAMPLE_DIR / "reference_inputs.json").read_text())["samples"]
        self.normal = self.reference[0]["features"]

    def test_exact_feature_order_matches_documented_example(self):
        self.assertEqual(len(FEATURE_NAMES), 42)
        self.assertEqual(len(set(FEATURE_NAMES)), 42)
        self.assertEqual(tuple(self.normal), FEATURE_NAMES)
        self.assertEqual(tuple(validate_features(dict(reversed(list(self.normal.items()))))), FEATURE_NAMES)

    def test_reject_missing_and_extra_keys(self):
        bad = self.normal.copy()
        bad.pop(FEATURE_NAMES[0])
        with self.assertRaises(ValueError):
            validate_features(bad)
        with self.assertRaises(ValueError):
            validate_features(dict(self.normal, Attack_label=1))

    def test_reject_invalid_values(self):
        for invalid in (None, "1", True, float("nan"), float("inf"), float("-inf")):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_features(dict(self.normal, **{FEATURE_NAMES[0]: invalid}))

    def test_internal_predictor_boundary_excludes_metadata(self):
        predictor = Mock()
        predictor.predict.return_value = {"prediction": 0}
        output = predict_samples(self.reference, predictor)
        self.assertEqual(len(output), 2)
        for call in predictor.predict.call_args_list:
            self.assertEqual(tuple(call.args[0]), FEATURE_NAMES)
            self.assertNotIn("Attack_label", call.args[0])
        with self.assertRaises(ValueError):
            predict_samples([{"metadata": {}, "features": {}}], predictor)
        self.assertEqual(predictor.predict.call_count, 2)


class TraceTests(unittest.TestCase):
    def test_fixture_reproducibility_and_committed_hashes(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            for scenario in SCENARIOS:
                m1 = write_trace(first, scenario)
                m2 = write_trace(second, scenario)
                self.assertEqual(m1, m2)
                self.assertEqual(m1, json.loads((SAMPLE_DIR / (scenario + ".json")).read_text()))
                self.assertEqual((Path(first) / m1["capture"]).read_bytes(),
                                 (Path(second) / m2["capture"]).read_bytes())
                self.assertEqual(hashlib.sha256((SAMPLE_DIR / m1["capture"]).read_bytes()).hexdigest(), m1["sha256"])

    def test_frame_lengths_ip_and_tcp_checksums(self):
        for scenario in SCENARIOS:
            frames = read_pcap(SAMPLE_DIR / (scenario + ".pcap"))
            self.assertEqual(len(frames), 78)
            self.assertEqual([t for t, _ in frames], sorted(t for t, _ in frames))
            for _, frame in frames:
                self.assertEqual(frame[12:14], b"\x08\x00")
                ip = frame[14:34]
                length = struct.unpack("!H", ip[2:4])[0]
                tcp = frame[34:14 + length]
                self.assertEqual(len(tcp), length - 20)
                self.assertEqual(internet_checksum(ip), 0)
                self.assertEqual(internet_checksum(ip[12:20] + struct.pack("!BBH", 0, 6, len(tcp)) + tcp), 0)
                self.assertIn(ip[12:15], (b"\xc0\x00\x02", b"\xc6\x33\x64"))
                self.assertIn(ip[16:19], (b"\xc0\x00\x02", b"\xc6\x33\x64"))

    def test_labeled_frames_are_qos1_mqtt_publish_and_intervals(self):
        for scenario, interval in SCENARIOS.items():
            manifest = json.loads((SAMPLE_DIR / (scenario + ".json")).read_text())
            frames = read_pcap(SAMPLE_DIR / manifest["capture"])
            self.assertEqual(len(manifest["events"]), len(DEVICES) * SAMPLES)
            self.assertEqual(len({e["frame_number"] for e in manifest["events"]}), 15)
            for device, sensor, *_ in DEVICES:
                events = [e for e in manifest["events"] if e["device_id"] == device]
                self.assertEqual(len(events), SAMPLES)
                self.assertEqual([b["timestamp_us"] - a["timestamp_us"] for a, b in zip(events, events[1:])], [interval] * (SAMPLES - 1))
                for event in events:
                    stamp, frame = frames[event["frame_number"] - 1]
                    self.assertEqual(stamp, event["timestamp_us"])
                    total_length = struct.unpack("!H", frame[16:18])[0]
                    mqtt = frame[54:14 + total_length]
                    self.assertEqual(mqtt[0], 0x32)
                    self.assertIn(f"qiot/telemetry/{device}/{sensor}".encode(), mqtt)
                    self.assertEqual(event["ground_truth_label"], "normal" if scenario == "normal" else "attack")


class ExtractionTests(unittest.TestCase):
    def test_field_status(self):
        for raw, expected in [("0x0018", (24.0, "observed")), ("12.5", (12.5, "observed")),
                              ("", (None, "missing")), ("1,2", (None, "multiple_or_ambiguous")),
                              ("not_numeric", (None, "nonnumeric")), ("inf", (None, "nonfinite"))]:
            self.assertEqual(parse_observation(raw), expected)

    def test_parse_labeled_frames_without_inventing_missing_fields(self):
        fields = METADATA + ("tcp.flags", "mqtt.msgtype", "mqtt.topic_len")
        manifest = {"frame_count": 2, "events": [{"frame_number": 2, "ground_truth_label": "normal"}]}
        output = tsv(fields, [["1", "eth:ip:tcp", "0x02", "", ""], ["2", "eth:ip:tcp:mqtt", "0x18", "3", ""]])
        result = parse_rows(output, fields, manifest)[0]
        self.assertEqual(tuple(result["features"]), FEATURE_NAMES)
        self.assertEqual(result["features"]["tcp.flags"], 24.0)
        self.assertEqual(result["features"]["mqtt.msgtype"], 3.0)
        self.assertIsNone(result["features"]["mqtt.topic_len"])
        self.assertEqual(result["field_status"]["mqtt.topic_len"], "missing")
        self.assertEqual(result["field_status"]["arp.opcode"], "unsupported_field")
        self.assertFalse(result["all_values_observed"])
        self.assertFalse(result["model_compatibility_verified"])
        with self.assertRaises(ValueError):
            validate_features(result["features"])

    def test_mismatched_manifest_frame_rejected(self):
        fields = METADATA
        manifest = {"frame_count": 2, "events": [{"frame_number": 2}]}
        with self.assertRaises(ValueError):
            parse_rows(tsv(fields, [["1", "eth"]]), fields, manifest)

    def test_tampered_capture_refused_before_subprocess(self):
        with tempfile.TemporaryDirectory() as folder:
            manifest = write_trace(folder, "normal")
            capture = Path(folder) / manifest["capture"]
            capture.write_bytes(capture.read_bytes() + b"bad")
            with patch("network_simulation.extract_features.subprocess.run") as run:
                with self.assertRaises(ValueError):
                    extract(capture, Path(folder) / "normal.json")
                run.assert_not_called()

    @unittest.skipUnless(shutil.which("tshark"), "TShark executable not installed")
    def test_real_tshark_extracts_publish_fields(self):
        for scenario in SCENARIOS:
            result = extract(SAMPLE_DIR / (scenario + ".pcap"), SAMPLE_DIR / (scenario + ".json"))
            self.assertEqual(len(result["observations"]), 15)
            for row in result["observations"]:
                self.assertEqual(tuple(row["features"]), FEATURE_NAMES)
                self.assertEqual(row["features"]["mqtt.msgtype"], 3.0)
                self.assertFalse(row["model_compatibility_verified"])


class SourceSampleTests(unittest.TestCase):
    def test_source_samples_raw_features_and_labels(self):
        # Unit-test CSV only. Do not present these rows as captured or Edge-IIoTset data.
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fixture.csv"
            with path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.writer(stream)
                writer.writerow([*FEATURE_NAMES, "Attack_label", "Attack_type", "discarded"])
                writer.writerow([0] * 42 + [1, "smoke", "ignored"])
                writer.writerow(["nan"] + [1] * 41 + [0, "", "ignored"])
                writer.writerow([1] * 42 + [0, "", "ignored"])
                writer.writerow([2] * 42 + [1, "synthetic_fixture", "ignored"])
            result = select_samples(path, 1)
            self.assertEqual([s["metadata"]["Attack_label"] for s in result["samples"]], [0, 1])
            self.assertEqual([s["metadata"]["source_row"] for s in result["samples"]], [3, 4])
            self.assertEqual(result["samples"][1]["features"][FEATURE_NAMES[0]], 2.0)
            self.assertEqual(result["source_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            with self.assertRaises(ValueError):
                select_samples(path, 2)

    def test_missing_schema_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.csv"
            path.write_text("Attack_label,temperature\n1,25\n")
            with self.assertRaises(ValueError):
                select_samples(path, 1)


if __name__ == "__main__":
    unittest.main()
