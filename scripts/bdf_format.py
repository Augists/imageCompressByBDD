"""
Utilities to write/read the compact BDD format described in docs/bdd_format.md.
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

MAGIC = b"BDF1"
VERSION = 1
ENTRY_STRUCT = struct.Struct("<I I I B B H")
FLAG_VARINT = 1


@dataclass
class NodeEntry:
    node_id: int
    level: int
    low: int
    high: int


def encode_metadata(metadata: Dict) -> bytes:
    return json.dumps(metadata, ensure_ascii=False).encode("utf-8")


def decode_metadata(data: bytes) -> Dict:
    return json.loads(data.decode("utf-8"))


def _encode_varint(value: int) -> bytes:
    out = bytearray()
    v = value
    while True:
        byte = v & 0x7F
        v >>= 7
        if v:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            break
    return bytes(out)


def _decode_varint(buffer: bytes, offset: int) -> tuple[int, int]:
    shift = 0
    result = 0
    pos = offset
    while True:
        byte = buffer[pos]
        pos += 1
        result |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            break
        shift += 7
    return result, pos


def _encode_nodes_varint(nodes: List[NodeEntry]) -> bytes:
    buf = bytearray()
    prev_id = 0
    for entry in sorted(nodes, key=lambda n: n.node_id):
        id_delta = entry.node_id - prev_id
        prev_id = entry.node_id
        buf += _encode_varint(id_delta)
        buf += _encode_varint(entry.low)
        buf += _encode_varint(entry.high)
        buf += _encode_varint(entry.level)
    return bytes(buf)


def _decode_nodes_varint(data: bytes) -> List[NodeEntry]:
    nodes: List[NodeEntry] = []
    offset = 0
    current_id = 0
    while offset < len(data):
        id_delta, offset = _decode_varint(data, offset)
        current_id += id_delta
        low, offset = _decode_varint(data, offset)
        high, offset = _decode_varint(data, offset)
        level, offset = _decode_varint(data, offset)
        nodes.append(NodeEntry(current_id, level, low, high))
    return nodes


def write_bdf(path: Path, metadata: Dict, nodes: List[NodeEntry], use_varint: bool = False) -> None:
    meta_bytes = encode_metadata(metadata)
    if use_varint:
        node_section = _encode_nodes_varint(nodes)
        flags = FLAG_VARINT
    else:
        node_section = bytearray()
        for entry in nodes:
            node_section += ENTRY_STRUCT.pack(
                entry.node_id,
                entry.low,
                entry.high,
                entry.level,
                0,
                0,
            )
        flags = 0
    with path.open("wb") as f:
        f.write(MAGIC)
        f.write(struct.pack("<H", VERSION))
        f.write(struct.pack("<H", flags))
        f.write(struct.pack("<I", len(meta_bytes)))
        f.write(struct.pack("<I", len(node_section)))
        f.write(struct.pack("<I", 0))  # checksum placeholder
        f.write(meta_bytes)
        f.write(node_section)


def read_bdf(path: Path) -> Tuple[Dict, List[NodeEntry]]:
    data = path.read_bytes()
    offset = 0
    if data[offset : offset + 4] != MAGIC:
        raise ValueError("Invalid magic")
    offset += 4
    version, flags = struct.unpack_from("<H H", data, offset)
    if version != VERSION:
        raise ValueError(f"Unsupported version {version}")
    offset += 4
    meta_len, node_len, checksum = struct.unpack_from("<I I I", data, offset)
    offset += 12
    meta_bytes = data[offset : offset + meta_len]
    offset += meta_len
    node_bytes = data[offset : offset + node_len]
    metadata = decode_metadata(meta_bytes)
    if flags & FLAG_VARINT:
        nodes = _decode_nodes_varint(node_bytes)
    else:
        nodes = []
        for i in range(0, len(node_bytes), ENTRY_STRUCT.size):
            node_id, low, high, level, _, _ = ENTRY_STRUCT.unpack_from(node_bytes, i)
            nodes.append(NodeEntry(node_id, level, low, high))
    return metadata, nodes
