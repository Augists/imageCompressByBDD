"""
Phase 2 Step 2: Evaluate different variable orders for grayscale/RGB images.
"""

from __future__ import annotations

import json
import math
from itertools import permutations
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image

import sys
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
from bdd.core import BDDBuilder


DATA_META = ROOT / "data" / "samples" / "phase-2" / "metadata.json"
REPORT_DIR = ROOT / "reports" / "gray_rgb" / "phase-2" / "step2"


def ensure_dir() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_metadata() -> Dict:
    return json.loads(DATA_META.read_text(encoding="utf-8"))


def load_matrix(path: str) -> List[List[int]]:
    img = Image.open(path).convert("L")
    width, height = img.size
    data = []
    for y in range(height):
        row = []
        for x in range(width):
            row.append(img.getpixel((x, y)))
        data.append(row)
    return data


def matrix_to_planes(matrix: List[List[int]]) -> List[List[List[int]]]:
    height = len(matrix)
    width = len(matrix[0])
    planes = []
    for bit in reversed(range(8)):
        plane = []
        for y in range(height):
            row = []
            for x in range(width):
                row.append((matrix[y][x] >> bit) & 1)
            plane.append(row)
        planes.append(plane)
    return planes


def combine_planes(
    planes: List[List[List[int]]], channel_idx: int, total_channels: int
) -> List[List[int]]:
    height = len(planes[0])
    width = len(planes[0][0])
    result = [[0] * width for _ in range(height)]
    for bit_idx, plane in enumerate(planes):
        shift = (total_channels - channel_idx - 1) * 8 + (7 - bit_idx)
        for y in range(height):
            for x in range(width):
                if plane[y][x]:
                    result[y][x] |= 1 << shift
    return result


def build_bdd(matrix: List[List[int]], order: List[str]) -> Tuple[BDDBuilder, int]:
    builder = BDDBuilder(matrix, order)
    root = builder.build()
    return builder, root


def order_scheme(width: int, height: int, pattern: str) -> List[str]:
    x_bits = math.ceil(math.log2(width)) if width > 1 else 1
    y_bits = math.ceil(math.log2(height)) if height > 1 else 1
    elements = []
    for axis, count in (("x", x_bits), ("y", y_bits)):
        for i in reversed(range(count)):
            elements.append(f"{axis}{i}")
    orderings = []
    if pattern == "xy-first":
        orderings = elements
    elif pattern == "yx-first":
        y_elements = [label for label in elements if label.startswith("y")]
        x_elements = [label for label in elements if label.startswith("x")]
        orderings = y_elements + x_elements
    else:
        orderings = elements
    return orderings


def bit_priority_order(width: int, height: int, bits: int, pattern: str) -> List[str]:
    x_bits = math.ceil(math.log2(width)) if width > 1 else 1
    y_bits = math.ceil(math.log2(height)) if height > 1 else 1
    order = []
    if pattern == "bit-xy":
        for b in range(bits):
            order.append(f"b{b}")
        for axis, count in (("x", x_bits), ("y", y_bits)):
            for i in reversed(range(count)):
                order.append(f"{axis}{i}")
    elif pattern == "xy-bit":
        for axis, count in (("x", x_bits), ("y", y_bits)):
            for i in reversed(range(count)):
                order.append(f"{axis}{i}")
        for b in range(bits):
            order.append(f"b{b}")
    return order


def flatten_to_binary(matrix: List[List[int]], bit_index: int) -> List[List[int]]:
    height = len(matrix)
    width = len(matrix[0])
    result = []
    for y in range(height):
        row = []
        for x in range(width):
            row.append((matrix[y][x] >> bit_index) & 1)
        result.append(row)
    return result


def evaluate_grayscale(entry: Dict) -> List[Dict]:
    matrix = load_matrix(entry["path"])
    width, height = entry["width"], entry["height"]
    planes = matrix_to_planes(matrix)
    patterns = ["bit-xy", "xy-bit"]
    results = []
    for pattern in patterns:
        order = bit_priority_order(width, height, bits=8, pattern=pattern)
        flattened = []
        for plane_idx, plane in enumerate(planes):
            flattened += plane
        builder = BDDBuilder(flattened, order)
        root = builder.build()
        results.append(
            {
                "name": entry["name"],
                "type": "grayscale",
                "order": pattern,
                "nodes": len(builder.nodes),
            }
        )
    return results


def evaluate_rgb(entry: Dict) -> List[Dict]:
    img = Image.open(entry["path"]).convert("RGB")
    width, height = img.size
    channels = img.split()
    channel_names = ["R", "G", "B"]
    patterns = ["channel-bit-xy", "bit-channel-xy"]
    results = []
    for pattern in patterns:
        order = []
        if pattern == "channel-bit-xy":
            for channel in channel_names:
                for bit in range(8):
                    order.append(f"{channel}{bit}")
        elif pattern == "bit-channel-xy":
            for bit in range(8):
                for channel in channel_names:
                    order.append(f"{channel}{bit}")
        x_bits = math.ceil(math.log2(width)) if width > 1 else 1
        y_bits = math.ceil(math.log2(height)) if height > 1 else 1
        for axis, count in (("x", x_bits), ("y", y_bits)):
            for i in reversed(range(count)):
                order.append(f"{axis}{i}")
        bits = []
        for channel_data in channels:
            channel_matrix = [
                [channel_data.getpixel((x, y)) for x in range(width)] for y in range(height)
            ]
            channel_planes = [
                flatten_to_binary(channel_matrix, bit_index)
                for bit_index in reversed(range(8))
            ]
            bits.extend(channel_planes)
        merged_height = len(bits)
        merged_width = len(bits[0])
        builder = BDDBuilder(bits, order)
        builder.build()
        results.append(
            {
                "name": entry["name"],
                "type": "rgb",
                "order": pattern,
                "nodes": len(builder.nodes),
            }
        )
    return results


def plot_results(results: List[Dict]) -> None:
    grouped: Dict[str, List[Dict]] = {}
    for res in results:
        grouped.setdefault(res["name"], []).append(res)
    for name, entries in grouped.items():
        plt.figure(figsize=(6, 4))
        orders = [e["order"] for e in entries]
        nodes = [e["nodes"] for e in entries]
        plt.bar(orders, nodes, color="#4C72B0")
        plt.ylabel("Nodes")
        plt.title(f"{name} variable-order comparison")
        for idx, val in enumerate(nodes):
            plt.text(idx, val + max(nodes) * 0.02, str(val), ha="center", va="bottom")
        plt.tight_layout()
        plt.savefig(REPORT_DIR / f"{name}_orders.png", dpi=200)
        plt.close()


def run() -> None:
    ensure_dir()
    metadata = load_metadata()
    all_results = []
    for entry in metadata["grayscale"]:
        all_results.extend(evaluate_grayscale(entry))
    for entry in metadata["rgb"]:
        all_results.extend(evaluate_rgb(entry))
    (REPORT_DIR / "results.json").write_text(json.dumps(all_results, indent=2, ensure_ascii=False), encoding="utf-8")
    plot_results(all_results)


if __name__ == "__main__":
    run()
