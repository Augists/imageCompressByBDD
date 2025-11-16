"""
Phase 4 Step 3: Auto-select variable-order heuristics per sample.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Dict, List

from PIL import Image

import sys

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bdd.core import BDDBuilder


PHASE1_META = ROOT / "data" / "phase-1" / "samples" / "metadata.json"
PHASE2_META = ROOT / "data" / "phase-2" / "metadata.json"
REPORT_DIR = ROOT / "reports" / "heuristics" / "phase-4" / "step3"
PATTERNS = ["x-first", "y-first", "interleaved"]


def ensure_dir() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_binary_samples() -> List[Dict]:
    return json.loads(PHASE1_META.read_text(encoding="utf-8"))["samples"]


def load_grayscale_samples() -> List[Dict]:
    return json.loads(PHASE2_META.read_text(encoding="utf-8"))["grayscale"]


def load_matrix(path: Path) -> List[List[int]]:
    img = Image.open(path).convert("L")
    width, height = img.size
    return [[1 if img.getpixel((x, y)) > 127 else 0 for x in range(width)] for y in range(height)]


def bit_planes(path: Path) -> List[List[List[int]]]:
    img = Image.open(path).convert("L")
    width, height = img.size
    planes = []
    for bit in range(8):
        plane = []
        for y in range(height):
            row = []
            for x in range(width):
                row.append((img.getpixel((x, y)) >> bit) & 1)
            plane.append(row)
        planes.append(plane)
    return planes


def make_order(width: int, height: int, pattern: str) -> List[str]:
    x_bits = math.ceil(math.log2(width)) if width > 1 else 1
    y_bits = math.ceil(math.log2(height)) if height > 1 else 1
    x_labels = [f"x{idx}" for idx in reversed(range(x_bits))]
    y_labels = [f"y{idx}" for idx in reversed(range(y_bits))]
    if pattern == "x-first":
        return x_labels + y_labels
    if pattern == "y-first":
        return y_labels + x_labels
    order: List[str] = []
    max_len = max(len(x_labels), len(y_labels))
    for i in range(max_len):
        if i < len(x_labels):
            order.append(x_labels[i])
        if i < len(y_labels):
            order.append(y_labels[i])
    return order


def evaluate_matrix(matrix: List[List[int]], width: int, height: int) -> List[Dict]:
    rows = []
    for pattern in PATTERNS:
        order = make_order(width, height, pattern)
        start = time.perf_counter()
        builder = BDDBuilder(matrix, order)
        builder.build()
        elapsed = time.perf_counter() - start
        rows.append({"pattern": pattern, "nodes": len(builder.nodes), "time": elapsed})
    return rows


def evaluate_samples() -> List[Dict]:
    results = []
    for entry in load_binary_samples():
        path = Path(entry["data_path"])
        if not path.is_absolute():
            path = ROOT / entry["data_path"]
        matrix = load_matrix(path)
        width, height = len(matrix[0]), len(matrix)
        rows = evaluate_matrix(matrix, width, height)
        best = min(rows, key=lambda r: (r["nodes"], r["time"]))
        results.append(
            {
                "name": entry["name"],
                "type": "binary",
                "width": width,
                "height": height,
                "recommendation": best,
                "candidates": rows,
            }
        )
    for entry in load_grayscale_samples():
        path = Path(entry["path"])
        if not path.is_absolute():
            path = ROOT / entry["path"]
        width, height = entry["width"], entry["height"]
        planes = bit_planes(path)
        rows = []
        for pattern in PATTERNS:
            order = make_order(width, height, pattern)
            total_nodes = 0
            total_time = 0.0
            for plane in planes:
                start = time.perf_counter()
                builder = BDDBuilder(plane, order)
                builder.build()
                total_time += time.perf_counter() - start
                total_nodes += len(builder.nodes)
            rows.append({"pattern": pattern, "nodes": total_nodes, "time": total_time})
        best = min(rows, key=lambda r: (r["nodes"], r["time"]))
        results.append(
            {
                "name": entry["name"],
                "type": "grayscale",
                "width": width,
                "height": height,
                "recommendation": best,
                "candidates": rows,
            }
        )
    return results


def run() -> None:
    ensure_dir()
    results = evaluate_samples()
    (REPORT_DIR / "auto_order.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    run()
