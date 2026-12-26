"""Collect actual dissector output from bounded synthetic offline fixtures only.

No sockets, live captures, packet sending, secrets or model preprocessing.
All additional protocol examples are ordinary, benign synthetic requests.
"""
import argparse
import csv
import hashlib
import io
import json
import struct
import subprocess
from pathlib import Path

from .contract import FEATURE_NAMES
from .extract_features import parse_observation, tshark_fields
from .generate_trace import START, internet_checksum, write_trace

SRC = bytes((192, 0, 2, 1))
DST = bytes((198, 51, 100, 10))
SRC_MAC = bytes.fromhex("020000000001")
DST_MAC = bytes.fromhex("02000000000a")


def ipv4_frame(protocol, payload, ident):
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), ident,
                     0, 64, protocol, 0, SRC, DST)
    ip = ip[:10] + struct.pack("!H", internet_checksum(ip)) + ip[12:]
    return (DST_MAC + SRC_MAC + b"\x08\x00" + ip + payload).ljust(60, b"\0")


def benign_protocol_capture(path):
    arp = (b"\xff" * 6 + SRC_MAC + b"\x08\x06" +
           struct.pack("!HHBBH", 1, 0x0800, 6, 4, 1) +
           SRC_MAC + SRC + b"\0" * 6 + DST).ljust(60, b"\0")
    ping = struct.pack("!BBHHH", 8, 0, 0, 123, 1) + b"synthetic-fixture"
    ping = ping[:2] + struct.pack("!H", internet_checksum(ping)) + ping[4:]
    dns = struct.pack("!HHHHHH", 1234, 0x0100, 1, 0, 0, 0)
    dns += b"\x06sensor\x04test\x00" + struct.pack("!HH", 1, 1)
    udp = struct.pack("!HHHH", 40001, 53, 8 + len(dns), 0) + dns
    udp_checksum = internet_checksum(SRC + DST + struct.pack("!BBH", 0, 17, len(udp)) + udp)
    udp = udp[:6] + struct.pack("!H", udp_checksum or 0xffff) + udp[8:]
    frames = (arp, ipv4_frame(1, ping, 1), ipv4_frame(17, udp, 2))
    with path.open("wb") as out:
        out.write(struct.pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1))
        for index, frame in enumerate(frames):
            out.write(struct.pack("<IIII", START + index, 0, len(frame), len(frame)))
            out.write(frame)


def decode_publish(capture, number):
    """Decode only generator's MQTT PUBLISH bytes from the synthetic PCAP."""
    raw = capture.read_bytes()
    offset = 24
    for i in range(1, number + 1):
        _, _, size, _ = struct.unpack_from("<IIII", raw, offset)
        offset += 16
        frame = raw[offset:offset + size]
        offset += size
    ip_len = (frame[14] & 15) * 4
    tcp_offset = 14 + ip_len
    payload = frame[tcp_offset + (frame[tcp_offset + 12] >> 4) * 4:]
    flags = payload[0]
    if flags >> 4 != 3:
        raise ValueError("not MQTT PUBLISH")
    idx, remaining, multiplier = 1, 0, 1
    while True:
        digit = payload[idx]
        idx += 1
        remaining += (digit & 127) * multiplier
        if not digit & 128:
            break
        multiplier *= 128
    end = idx + remaining
    count = struct.unpack_from("!H", payload, idx)[0]
    idx += 2
    topic = payload[idx:idx + count].decode("utf-8")
    idx += count
    qos = (flags >> 1) & 3
    packet_id = struct.unpack_from("!H", payload, idx)[0] if qos else None
    idx += 2 if qos else 0
    return {"message_type": "PUBLISH", "topic": topic, "qos": qos,
            "packet_id": packet_id, "payload": json.loads(payload[idx:end])}


def dissect(capture, selections, executable, supported):
    metadata = ("frame.number", "frame.protocols", "frame.time_epoch")
    requested = metadata + tuple(name for name in FEATURE_NAMES if name in supported)
    args = [executable, "-n", "-r", str(capture.resolve()), "-T", "fields",
            "-E", "header=y", "-E", "separator=/t", "-E", "quote=d", "-E", "occurrence=a"]
    for name in requested:
        args += ["-e", name]
    output = subprocess.run(args, check=True, capture_output=True, text=True, timeout=60).stdout
    reader = csv.DictReader(io.StringIO(output), delimiter="\t", quotechar='"')
    if reader.fieldnames != list(requested):
        raise ValueError("unexpected TShark header")
    selected = {}
    digest = hashlib.sha256(capture.read_bytes()).hexdigest()
    for row in reader:
        number = int(row["frame.number"])
        if number not in selections:
            continue
        raw, values, statuses = {}, {}, {}
        for name in FEATURE_NAMES:
            raw[name] = row[name] if name in requested else None
            if name not in requested:
                values[name], statuses[name] = None, "unsupported_field"
            else:
                values[name], statuses[name] = parse_observation(raw[name])
        metadata_record = selections[number]
        record = {"capture": capture.name, "capture_sha256": digest,
                  "frame_number": number, "timestamp_epoch": row["frame.time_epoch"],
                  "protocols": row["frame.protocols"].split(":"),
                  "metadata": metadata_record, "features": values, "raw_tshark_values": raw,
                  "field_status": statuses,
                  "numeric_fields": [k for k in FEATURE_NAMES if statuses[k] == "observed"],
                  "missing_fields": [k for k in FEATURE_NAMES if statuses[k] == "missing"],
                  "nonnumeric_fields": {k: raw[k] for k in FEATURE_NAMES if statuses[k] == "nonnumeric"},
                  "model_compatibility_verified": False}
        if metadata_record.get("message_type") == "PUBLISH":
            record["mqtt_message"] = decode_publish(capture, number)
        selected[number] = record
    if set(selected) != set(selections):
        raise ValueError("missing selected frame")
    return [selected[n] for n in selections]


def collect(directory, executable="tshark"):
    directory.mkdir(parents=True, exist_ok=True)
    supported, version = tshark_fields(executable)
    records = []
    for scenario in ("normal", "abnormal_message_rate"):
        manifest = write_trace(directory, scenario)
        capture = directory / manifest["capture"]
        events = [event for event in manifest["events"]
                  if event["device_id"] == "device01" and event["event_index"] in (1, 2)]
        selections = {event["frame_number"]: dict(event, message_type="PUBLISH") for event in events}
        if scenario == "normal":
            selections[1] = {"scenario": "normal", "ground_truth_label": None,
                             "message_type": "TCP SYN", "note": "context frame, not labeled for ML"}
        records.extend(dissect(capture, selections, executable, supported))
    capture = directory / "benign_protocols.pcap"
    benign_protocol_capture(capture)
    selections = {i: {"scenario": "ordinary_benign_fixture", "ground_truth_label": "normal",
                      "message_type": name} for i, name in enumerate(("ARP request", "ICMP echo request", "DNS query"), 1)}
    records.extend(dissect(capture, selections, executable, supported))
    return {"source": "actual TShark output from synthetic offline PCAPs",
            "extractor_version": version, "feature_order": list(FEATURE_NAMES),
            "note": "Raw evidence only. Missing is an empty TShark field, not a chosen zero or NaN. "
                    "Attack labels describe the synthetic MQTT rate scenario, not model predictions. "
                    "No actual attacks or live network capture; no Edge-IIoTset parity claim.",
            "samples": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tshark", default="tshark")
    args = parser.parse_args()
    data = collect(args.directory, args.tshark)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("REVIEW_VERSION", data["extractor_version"])
    for sample in data["samples"]:
        print("REVIEW_SAMPLE", json.dumps(sample, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    main()
