"""Create bounded, deterministic synthetic MQTT packet captures without networking.

Only writes local file fixtures. No sockets, packet transmission, broker access,
real credentials, or third-party traffic. Documentation-only IP addresses.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

START = 1795737600
DEVICES = (
    ("device01", "temperature", "temp_sensor_01", "C", 25.6),
    ("device02", "pressure", "pressure_sensor_01", "bar", 4.5),
    ("device03", "water-flow", "flow_sensor_01", "L/min", 32.5),
)
SCENARIOS = {"normal": 1_000_000, "abnormal_message_rate": 200_000}
SAMPLES = 5


def internet_checksum(data):
    """RFC 1071 one's complement checksum."""
    if len(data) % 2:
        data += b"\0"
    total = sum(struct.unpack(f"!{len(data) // 2}H", data))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return (~total) & 0xFFFF


def tcp_frame(src, dst, src_port, dst_port, seq, ack, flags, payload, ip_id):
    """Serialize Ethernet/IPv4/TCP bytes with measured lengths and checksums."""
    tcp = struct.pack("!HHIIBBHHH", src_port, dst_port, seq, ack, 0x50,
                      flags, 8192, 0, 0) + payload
    pseudo = src + dst + struct.pack("!BBH", 0, 6, len(tcp))
    checksum = internet_checksum(pseudo + tcp)
    tcp = tcp[:16] + struct.pack("!H", checksum) + tcp[18:]
    ip = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), ip_id,
                     0x4000, 64, 6, 0, src, dst)
    ip = ip[:10] + struct.pack("!H", internet_checksum(ip)) + ip[12:]
    src_mac = bytes((2, 0, 0, 0, 0, src[-1]))
    dst_mac = bytes((2, 0, 0, 0, 0, dst[-1]))
    return (dst_mac + src_mac + b"\x08\x00" + ip + tcp).ljust(60, b"\0")


def mqtt_string(value):
    encoded = value.encode("utf-8")
    return struct.pack("!H", len(encoded)) + encoded


def mqtt_packet(header, body=b""):
    size = len(body)
    remaining = bytearray()
    while True:
        digit = size % 128
        size //= 128
        remaining.append(digit | (0x80 if size else 0))
        if not size:
            return bytes([header]) + bytes(remaining) + body


def synthetic_payload(device, timestamp, index):
    device_id, sensor_type, sensor_id, unit, value = device
    # Explicit fixture marker: no real credential or valid HMAC is included.
    # Packet-size representation only; never publish this fixture to the live API.
    return json.dumps({"device_id": device_id, "sensor_id": sensor_id,
                       "sensor_type": sensor_type, "value": round(value + index / 100, 2),
                       "unit": unit, "timestamp": timestamp, "signature": "0" * 64},
                      separators=(",", ":")).encode("utf-8")


def build_trace(scenario):
    """Return sorted frames and per-PUBLISH scenario labels (not predictions)."""
    interval = SCENARIOS[scenario]
    packets = []
    for index, device in enumerate(DEVICES, 1):
        client = bytes((192, 0, 2, index))
        server = bytes((198, 51, 100, 10))
        ports = (40000 + index, 1883)
        sequences = [1000 + index * 1000, 8000 + index * 1000]
        base = START * 1_000_000 + index * 100_000
        packet_id = 0

        def add(t, direction, flags, payload=b"", event=None):
            nonlocal packet_id
            packet_id += 1
            addresses = (client, server)
            other = 1 - direction
            ack = sequences[other] if flags & 0x10 else 0
            frame = tcp_frame(addresses[direction], addresses[other],
                              ports[direction], ports[other], sequences[direction],
                              ack, flags, payload, index * 100 + packet_id)
            sequences[direction] += len(payload) + bool(flags & 0x02) + bool(flags & 0x01)
            packets.append((t, frame, event))

        add(base, 0, 0x02)
        add(base + 1_000, 1, 0x12)
        add(base + 2_000, 0, 0x10)
        connect = mqtt_packet(0x10, mqtt_string("MQTT") + b"\x04\x02\x00\x3c"
                              + mqtt_string("offline-" + device[0]))
        add(base + 3_000, 0, 0x18, connect)
        add(base + 4_000, 1, 0x18, mqtt_packet(0x20, b"\x00\x00"))
        add(base + 5_000, 0, 0x10)
        for sample in range(SAMPLES):
            t = base + 100_000 + sample * interval
            topic = f"qiot/telemetry/{device[0]}/{device[1]}"
            message_id = struct.pack("!H", sample + 1)
            payload = synthetic_payload(device, t // 1_000_000, sample)
            publish = mqtt_packet(0x32, mqtt_string(topic) + message_id + payload)
            event = {"device_id": device[0], "scenario": scenario,
                     "ground_truth_label": "normal" if scenario == "normal" else "attack",
                     "timestamp_us": t, "event_index": sample + 1}
            add(t, 0, 0x18, publish, event)
            add(t + 1_000, 1, 0x18, mqtt_packet(0x40, message_id))
            add(t + 2_000, 0, 0x10)
        end = base + 100_000 + (SAMPLES - 1) * interval + 10_000
        add(end, 0, 0x18, mqtt_packet(0xE0))
        add(end + 1_000, 1, 0x10)
        add(end + 2_000, 0, 0x11)
        add(end + 3_000, 1, 0x11)
        add(end + 4_000, 0, 0x10)
    packets.sort(key=lambda packet: packet[0])
    return packets


def write_trace(directory, scenario):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    capture = directory / (scenario + ".pcap")
    packets = build_trace(scenario)
    events = []
    with capture.open("wb") as output:
        # Classic PCAP v2.4, little endian, microseconds, Ethernet.
        output.write(struct.pack("<IHHIIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
        for frame_number, (timestamp, frame, event) in enumerate(packets, 1):
            seconds, micros = divmod(timestamp, 1_000_000)
            output.write(struct.pack("<IIII", seconds, micros, len(frame), len(frame)))
            output.write(frame)
            if event:
                events.append(dict(event, frame_number=frame_number))
    manifest = {"source": "synthetic_offline_mqtt", "scenario": scenario,
                "capture": capture.name, "sha256": hashlib.sha256(capture.read_bytes()).hexdigest(),
                "frame_count": len(packets), "events": events,
                "note": "Synthetic labels describe schedule only; not model predictions or live traffic."}
    (directory / (scenario + ".json")).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    for scenario in SCENARIOS:
        manifest = write_trace(args.output, scenario)
        print(f"{scenario}: {manifest['frame_count']} frames, {len(manifest['events'])} labeled PUBLISH events, SHA-256 {manifest['sha256']}")


if __name__ == "__main__":
    main()
