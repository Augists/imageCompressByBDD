"""
Phase 4 Step 2: Variable-order heuristics for grayscale bit-plane BDDs.
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Dict, List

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


META_PATH = ROOT / "data" / "phase-2" / "metadata.json"
REPORT_DIR = ROOT / "reports" / "heuristics" / "phase-4" / "step2"
PATTERNS = ["x-first", "y-first", "interleaved"]


def ensure_dir() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_metadata() -> List[Dict]:
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    return meta["grayscale"]


def load_bit_planes(path: Path) -> List[List[List[int]]]:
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
    if pattern == "interleaved":
        order: List[str] = []
        max_len = max(len(x_labels), len(y_labels))
        for i in range(max_len):
            if i < len(x_labels):
                order.append(x_labels[i])
            if i < len(y_labels):
                order.append(y_labels[i])
        return order
    raise ValueError(f"Unknown pattern {pattern}")


def evaluate() -> List[Dict]:
    results = []
    for entry in load_metadata():
        path = Path(entry["path"])
        if not path.is_absolute():
            path = ROOT / entry["path"]
        planes = load_bit_planes(path)
        width, height = entry["width"], entry["height"]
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
            results.append(
                {
                    "name": entry["name"],
                    "pattern": pattern,
                    "nodes": total_nodes,
                    "time": total_time,
                }
            )
    return results


def plot(results: List[Dict]) -> None:
    grouped: Dict[str, List[Dict]] = {}
    for res in results:
        grouped.setdefault(res["name"], []).append(res)
    for name, rows in grouped.items():
        rows = sorted(rows, key=lambda r: r["pattern"])
        patterns = [r["pattern"] for r in rows]
        nodes = [r["nodes"] for r in rows]
        times = [r["time"] * 1000 for r in rows]

        plt.figure(figsize=(5, 3))
        plt.bar(patterns, nodes, color="#55A868")
        plt.ylabel("总节点数 (8 bit-plane)")
        plt.title(f"{name} — 节点 vs. 顺序")
        for idx, val in enumerate(nodes):
            plt.text(idx, val + max(nodes) * 0.02, f"{val}", ha="center", va="bottom")
        plt.tight_layout()
        plt.savefig(REPORT_DIR / f"{name}_nodes.png", dpi=200)
        plt.close()

        plt.figure(figsize=(5, 3))
        plt.bar(patterns, times, color="#C44E52")
        plt.ylabel("构建时间 (ms)")
        plt.title(f"{name} — 构建时间 vs. 顺序")
        for idx, val in enumerate(times):
            plt.text(idx, val + max(times) * 0.05, f"{val:.2f}", ha="center", va="bottom")
        plt.tight_layout()
        plt.savefig(REPORT_DIR / f"{name}_time.png", dpi=200)
        plt.close()


def run() -> None:
    ensure_dir()
    results = evaluate()
    (REPORT_DIR / "grayscale_reordering.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    plot(results)


if __name__ == "__main__":
    run()
