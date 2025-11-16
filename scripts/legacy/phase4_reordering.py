"""
Phase 4 Step 1: Evaluate heuristic variable orders for binary images.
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


ROOT = Path(__file__).resolve().parents[1]
SAMPLES_META = ROOT / "data" / "phase-1" / "samples" / "metadata.json"
REPORT_DIR = ROOT / "reports" / "heuristics" / "phase-4" / "step1"

PATTERNS = ["x-first", "y-first", "interleaved"]


def ensure_dir() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_samples() -> List[Dict]:
    metadata = json.loads(SAMPLES_META.read_text(encoding="utf-8"))
    return metadata["samples"]


def load_matrix(path: Path) -> List[List[int]]:
    img = Image.open(path).convert("L")
    width, height = img.size
    return [[1 if img.getpixel((x, y)) > 127 else 0 for x in range(width)] for y in range(height)]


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
        max_bits = max(len(x_labels), len(y_labels))
        for i in range(max_bits):
            if i < len(x_labels):
                order.append(x_labels[i])
            if i < len(y_labels):
                order.append(y_labels[i])
        return order
    raise ValueError(f"Unknown pattern {pattern}")


def evaluate_samples() -> List[Dict]:
    samples = load_samples()
    results = []
    for entry in samples:
        path = Path(entry["data_path"])
        if not path.is_absolute():
            path = ROOT / entry["data_path"]
        matrix = load_matrix(path)
        width, height = len(matrix[0]), len(matrix)
        for pattern in PATTERNS:
            order = make_order(width, height, pattern)
            start = time.perf_counter()
            builder = BDDBuilder(matrix, order)
            builder.build()
            elapsed = time.perf_counter() - start
            results.append(
                {
                    "name": entry["name"],
                    "pattern": pattern,
                    "nodes": len(builder.nodes),
                    "time": elapsed,
                }
            )
    return results


def plot_results(results: List[Dict]) -> None:
    grouped: Dict[str, List[Dict]] = {}
    for row in results:
        grouped.setdefault(row["name"], []).append(row)
    for name, rows in grouped.items():
        rows = sorted(rows, key=lambda r: r["pattern"])
        patterns = [r["pattern"] for r in rows]
        nodes = [r["nodes"] for r in rows]
        times = [r["time"] * 1000 for r in rows]

        plt.figure(figsize=(5, 3))
        plt.bar(patterns, nodes, color="#4C72B0")
        plt.ylabel("节点数")
        plt.title(f"{name} — 节点 vs. 变量顺序")
        for idx, value in enumerate(nodes):
            plt.text(idx, value + max(nodes) * 0.02, str(value), ha="center", va="bottom")
        plt.tight_layout()
        plt.savefig(REPORT_DIR / f"{name}_nodes.png", dpi=200)
        plt.close()

        plt.figure(figsize=(5, 3))
        plt.bar(patterns, times, color="#C44E52")
        plt.ylabel("构建时间 (ms)")
        plt.title(f"{name} — 构建时间 vs. 变量顺序")
        for idx, value in enumerate(times):
            plt.text(idx, value + max(times) * 0.05, f"{value:.2f}", ha="center", va="bottom")
        plt.tight_layout()
        plt.savefig(REPORT_DIR / f"{name}_time.png", dpi=200)
        plt.close()


def run() -> None:
    ensure_dir()
    results = evaluate_samples()
    (REPORT_DIR / "reordering.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    plot_results(results)


if __name__ == "__main__":
    run()
