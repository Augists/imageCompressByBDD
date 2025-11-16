"""
Phase 1 Step 4: Aggregate benchmark metrics and generate visualizations.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
STEP2_DIR = ROOT / "reports" / "baseline" / "phase-1" / "step2"
STEP3_DIR = ROOT / "reports" / "baseline" / "phase-1" / "step3"
REPORT_DIR = ROOT / "reports" / "baseline" / "phase-1" / "step4"


def ensure_dirs() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_data() -> List[Dict]:
    with open(STEP2_DIR / "summary.json", encoding="utf-8") as f:
        step2_entries = json.load(f)
    with open(STEP3_DIR / "metrics.json", encoding="utf-8") as f:
        step3_entries = json.load(f)
    metrics_by_name = {entry["name"]: entry for entry in step3_entries}
    combined = []
    for entry in step2_entries:
        name = entry["name"]
        metrics = metrics_by_name.get(name, {})
        combined.append(
            {
                "name": name,
                "width": entry["dimensions"]["width"],
                "height": entry["dimensions"]["height"],
                "pixels": entry["dimensions"]["width"] * entry["dimensions"]["height"],
                "bdd_nodes": entry["nodes"]["non_terminal"],
                "compression_ratio_vs_pixels": entry["compression_ratio_vs_pixels"],
                "file_ratio_vs_png": metrics.get("size_ratio_vs_png"),
                "png_bytes": metrics.get("original_png_bytes"),
                "json_bytes": metrics.get("bdd_json_bytes"),
            }
        )
    return combined


def plot_node_density(data: List[Dict]) -> None:
    names = [d["name"] for d in data]
    values = [d["compression_ratio_vs_pixels"] * 100 for d in data]
    plt.figure(figsize=(6, 4))
    plt.bar(names, values, color="#4C72B0")
    plt.ylabel("Non-terminal nodes (% of pixels)")
    plt.title("BDD Node Density per Sample")
    plt.ylim(0, max(values) * 1.2 if values else 1)
    for idx, val in enumerate(values):
        plt.text(idx, val + 0.1, f"{val:.2f}%", ha="center", va="bottom")
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "node_density.png", dpi=200)
    plt.close()


def plot_file_ratio(data: List[Dict]) -> None:
    names = [d["name"] for d in data]
    ratios = [d["file_ratio_vs_png"] for d in data]
    plt.figure(figsize=(6, 4))
    plt.bar(names, ratios, color="#C44E52")
    plt.ylabel("BDD JSON size / PNG size")
    plt.title("File Size Ratio (JSON vs PNG)")
    for idx, val in enumerate(ratios):
        plt.text(idx, val + 0.2, f"{val:.1f}x", ha="center", va="bottom")
    plt.tight_layout()
    plt.savefig(REPORT_DIR / "file_ratio.png", dpi=200)
    plt.close()


def summarize(data: List[Dict]) -> None:
    table = []
    for item in data:
        table.append(
            {
                "name": item["name"],
                "resolution": f"{item['width']}x{item['height']}",
                "pixels": item["pixels"],
                "bdd_nodes": item["bdd_nodes"],
                "node_pct_vs_pixels": item["compression_ratio_vs_pixels"] * 100,
                "png_bytes": item["png_bytes"],
                "bdd_json_bytes": item["json_bytes"],
                "size_ratio": item["file_ratio_vs_png"],
            }
        )
    (REPORT_DIR / "summary.json").write_text(json.dumps(table, indent=2, ensure_ascii=False), encoding="utf-8")


def run() -> None:
    ensure_dirs()
    data = load_data()
    summarize(data)
    if data:
        plot_node_density(data)
        plot_file_ratio(data)


if __name__ == "__main__":
    run()
