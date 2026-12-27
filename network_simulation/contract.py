"""Exact network feature interface, separate from seven-field sensor telemetry.

Source: docs/ai/network-model-specification.md, feature/zaid-ai-qml.
No scaling, missing-value substitution or guesses about dissector semantics.
"""
import math
from numbers import Real

FEATURE_NAMES = (
    "arp.opcode", "arp.hw.size", "icmp.checksum", "icmp.seq_le",
    "icmp.transmit_timestamp", "icmp.unused", "http.content_length",
    "http.response", "http.tls_port", "tcp.ack", "tcp.ack_raw",
    "tcp.checksum", "tcp.connection.fin", "tcp.connection.rst",
    "tcp.connection.syn", "tcp.connection.synack", "tcp.dstport",
    "tcp.flags", "tcp.flags.ack", "tcp.len", "tcp.seq", "udp.port",
    "udp.stream", "udp.time_delta", "dns.qry.name", "dns.qry.qu",
    "dns.qry.type", "dns.retransmission", "dns.retransmit_request",
    "dns.retransmit_request_in", "mqtt.conflag.cleansess", "mqtt.conflags",
    "mqtt.hdrflags", "mqtt.len", "mqtt.msg_decoded_as", "mqtt.msgtype",
    "mqtt.proto_len", "mqtt.topic_len", "mqtt.ver", "mbtcp.len",
    "mbtcp.trans_id", "mbtcp.unit_id",
)


def validate_features(features):
    """Return an ordered float-valued mapping for the internal predictor."""
    if not isinstance(features, dict):
        raise ValueError("features must be a dictionary")
    if set(features) != set(FEATURE_NAMES):
        missing = sorted(set(FEATURE_NAMES) - set(features))
        extra = sorted(set(features) - set(FEATURE_NAMES), key=str)
        raise ValueError(f"feature keys differ: missing={missing}, extra={extra}")
    result = {}
    for name in FEATURE_NAMES:
        value = features[name]
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError(f"{name}: expected a number")
        try:
            number = float(value)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"{name}: invalid numeric value") from exc
        if not math.isfinite(number):
            raise ValueError(f"{name}: expected finite value")
        result[name] = number
    return result
