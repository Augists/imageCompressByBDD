"""
Phase 2 Step 4: Performance & scalability analysis for BDD construction/decoding.
"""

from __future__ import annotations

import json
import math
import time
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


ROOT = Path(__file__).resolve().parents[1]
DATA_META = ROOT / "data" / "samples" / "phase-2" / "metadata.json"
REPORT_DIR = ROOT / "reports" / "gray_rgb" / "phase-2" / "step4"


def ensure_dir() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_metadata() -> Dict:
    return json.loads(DATA_META.read_text(encoding="utf-8"))


def load_matrix(path: str) -> List[List[int]]:
    img = Image.open(path).convert("L")
    width, height = img.size
    matrix = []
    for y in range(height):
        row = [img.getpixel((x, y)) for x in range(width)]
        matrix.append(row)
    return matrix


def bit_planes(matrix: List[List[int]]) -> List[List[List[int]]]:
    height = len(matrix)
    width = len(matrix[0])
    planes = []
    for bit in range(8):
        plane = []
        for y in range(height):
            row = []
            for x in range(width):
                row.append((matrix[y][x] >> bit) & 1)
            plane.append(row)
        planes.append(plane)
    return planes


def measure_bdd(matrix: List[List[int]], order: List[str]) -> Tuple[float, int]:
    start = time.perf_counter()
    builder = BDDBuilder(matrix, order)
    builder.build()
    elapsed = time.perf_counter() - start
    return elapsed, len(builder.nodes)


def order_xy(width: int, height: int) -> List[str]:
    x_bits = math.ceil(math.log2(width)) if width > 1 else 1
    y_bits = math.ceil(math.log2(height)) if height > 1 else 1
    order = []
    for axis, bits in (("x", x_bits), ("y", y_bits)):
        for i in reversed(range(bits)):
            order.append(f"{axis}{i}")
    return order


def run_measurements(metadata: Dict) -> List[Dict]:
    results = []
    for entry in metadata["grayscale"]:
        matrix = load_matrix(entry["path"])
        planes = bit_planes(matrix)
        order = order_xy(entry["width"], entry["height"])
        total_time = 0.0
        total_nodes = 0
        for plane in planes:
            elapsed, nodes = measure_bdd(plane, order)
            total_time += elapsed
            total_nodes += nodes
        results.append(
            {
                "name": entry["name"],
                "type": "grayscale",
                "width": entry["width"],
                "height": entry["height"],
                "pixels": entry["width"] * entry["height"],
                "time_seconds": total_time,
                "nodes": total_nodes,
            }
        )
    return results


def plot(results: List[Dict]) -> None:
    pixels = [r["pixels"] for r in results]
    times = [r["time_seconds"] for r in results]
    nodes = [r["nodes"] for r in results]
    names = [r["name"] for r in results]

    plt.figure(figsize=(6, 4))
    plt.plot(pixels, times, marker="o")
    for i, name in enumerate(names):
        plt.text(pixels[i], times[i], name)
    plt.xlabel("Pixels (width * height)")
    plt.ylabel("Total build time (s)")
    plt.title("BDD build time vs. image size (grayscale)")
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "build_time.png", dpi=200)
    plt.close()

    plt.figure(figsize=(6, 4))
    plt.plot(pixels, nodes, marker="o", color="#4C72B0")
    for i, name in enumerate(names):
        plt.text(pixels[i], nodes[i], name)
    plt.xlabel("Pixels")
    plt.ylabel("Total nodes (sum of bit-planes)")
    plt.title("Nodes vs. image size (grayscale)")
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "nodes_vs_size.png", dpi=200)
    plt.close()


def run() -> None:
    ensure_dir()
    metadata = load_metadata()
    results = run_measurements(metadata)
    (REPORT_DIR / "performance.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    plot(results)


if __name__ == "__main__":
    run()
