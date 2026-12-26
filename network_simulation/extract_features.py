"""Extract raw feature observations from ONLY generated offline PCAP fixtures.

Missing, unregistered, repeated, and nonnumeric fields remain unavailable.
No inferred zeros, normalization, capture of live traffic, or model invocation.
"""
import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
from pathlib import Path

from .contract import FEATURE_NAMES

METADATA = ("frame.number", "frame.protocols")
MAX_CAPTURE_BYTES = 16 * 1024 * 1024


def parse_observation(raw):
    if not raw or not raw.strip():
        return None, "missing"
    raw = raw.strip()
    if "," in raw:
        return None, "multiple_or_ambiguous"
    try:
        value = float(int(raw, 16)) if raw.lower().startswith("0x") else float(raw)
    except (ValueError, OverflowError):
        return None, "nonnumeric"
    if not math.isfinite(value):
        return None, "nonfinite"
    return value, "observed"


def tshark_fields(executable):
    """Return only supported dissector field names and the installed version."""
    version = subprocess.run([executable, "--version"], check=True,
                             capture_output=True, text=True, timeout=30).stdout.splitlines()[0]
    listing = subprocess.run([executable, "-G", "fields"], check=True,
                             capture_output=True, text=True, timeout=60).stdout
    supported = set()
    for line in listing.splitlines():
        columns = line.split("\t")
        if len(columns) > 2 and columns[0] == "F":
            supported.add(columns[2])
    if not set(METADATA) <= supported:
        raise ValueError("TShark missing required frame metadata")
    return supported, version


def parse_rows(output, requested, manifest):
    """Join observations with manifest labels by exact frame number (not feature order)."""
    reader = csv.DictReader(io.StringIO(output), delimiter="\t", quotechar='"')
    if reader.fieldnames != list(requested):
        raise ValueError("unexpected TShark output header")
    by_frame = {}
    for event in manifest["events"]:
        number = event["frame_number"]
        if type(number) is not int or number < 1 or number in by_frame:
            raise ValueError("invalid or duplicate labeled frame")
        by_frame[number] = event
    results = []
    seen = set()
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("invalid TShark row width")
        frame = int(row["frame.number"])
        if frame in seen or frame < 1:
            raise ValueError("duplicate/invalid capture frame number")
        seen.add(frame)
        if frame not in by_frame:
            continue
        features, status = {}, {}
        for name in FEATURE_NAMES:
            if name not in requested:
                features[name], status[name] = None, "unsupported_field"
            else:
                features[name], status[name] = parse_observation(row[name])
        results.append({"metadata": by_frame[frame], "protocols": row["frame.protocols"].split(":"),
                        "features": features, "field_status": status,
                        "all_values_observed": all(v is not None for v in features.values()),
                        "model_compatibility_verified": False})
    if seen != set(range(1, manifest["frame_count"] + 1)) or len(results) != len(by_frame):
        raise ValueError("capture frames do not match manifest")
    return results


def extract(capture, manifest_path, executable="tshark"):
    capture, manifest_path = Path(capture), Path(manifest_path)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (manifest.get("source") != "synthetic_offline_mqtt"
            or manifest.get("capture") != capture.name
            or capture.stat().st_size > MAX_CAPTURE_BYTES
            or hashlib.sha256(capture.read_bytes()).hexdigest() != manifest.get("sha256")):
        raise ValueError("capture must match the generated synthetic manifest")
    supported, version = tshark_fields(executable)
    requested = METADATA + tuple(name for name in FEATURE_NAMES if name in supported)
    command = [executable, "-n", "-r", str(capture.resolve()), "-T", "fields",
               "-E", "header=y", "-E", "separator=/t", "-E", "quote=d", "-E", "occurrence=a"]
    for name in requested:
        command.extend(["-e", name])
    result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=60)
    rows = parse_rows(result.stdout, requested, manifest)
    return {"capture_sha256": manifest["sha256"], "extractor_version": version,
            "unsupported_fields": [name for name in FEATURE_NAMES if name not in supported],
            "observations": rows,
            "warning": "Raw observations only; Edge-IIoTset encoding and absent-field policy need ML owner review."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tshark", default="tshark", help="Path to local TShark executable")
    args = parser.parse_args()
    try:
        data = extract(args.capture, args.manifest, args.tshark)
    except FileNotFoundError:
        parser.exit(1, "Capture/manifest or TShark not found. Install Wireshark CLI or supply --tshark.\n")
    except (ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Extraction failed ({type(exc).__name__}); no samples produced.\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Extracted {len(data['observations'])} raw labeled observations; not certified inference inputs.")


if __name__ == "__main__":
    main()
