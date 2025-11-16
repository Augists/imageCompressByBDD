"""
Phase 1 Step 3: Serialize BDDs, reconstruct images, and report compression metrics.
"""

from __future__ import annotations

import json
import os
import math
import sys
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parents[2]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from bdd.core import BDDBuilder, load_matrix


SAMPLE_DIR = ROOT / "data" / "samples" / "phase-1" / "samples"
COMPRESSED_DIR = ROOT / "data" / "samples" / "phase-1" / "compressed"
REPORT_DIR = ROOT / "reports" / "baseline" / "phase-1" / "step3"
PIXEL_SCALE = 12
ORDER_PATTERNS = ["x-first", "y-first", "interleaved"]


def ensure_dirs() -> None:
    COMPRESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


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


def select_best_builder(matrix: List[List[int]]) -> Dict:
    height = len(matrix)
    width = len(matrix[0])
    best: Dict | None = None
    for pattern in ORDER_PATTERNS:
        order = make_order(width, height, pattern)
        builder = BDDBuilder(matrix, order)
        root = builder.build()
        entry = {
            "pattern": pattern,
            "builder": builder,
            "root": root,
            "nodes": len(builder.nodes),
        }
        if best is None or entry["nodes"] < best["nodes"]:
            best = entry
    assert best is not None
    return best


def matrix_to_image(matrix: List[List[int]]) -> Image.Image:
    height = len(matrix)
    width = len(matrix[0])
    img = Image.new("L", (width, height))
    for y in range(height):
        for x in range(width):
            img.putpixel((x, y), 255 if matrix[y][x] else 0)
    return img


def serialize_bdd(builder: BDDBuilder, root_id: int, width: int, height: int) -> Dict:
    nodes_payload = []
    for node_id in sorted(builder.nodes.keys()):
        node = builder.nodes[node_id]
        nodes_payload.append(
            {
                "id": node_id,
                "level": node.level,
                "low": node.low,
                "high": node.high,
            }
        )
    return {
        "width": width,
        "height": height,
        "order": builder.order,
        "root": root_id,
        "nodes": nodes_payload,
    }


def reconstruct_matrix(serialized: Dict) -> List[List[int]]:
    width = serialized["width"]
    height = serialized["height"]
    order = serialized["order"]
    root = serialized["root"]
    nodes = {entry["id"]: entry for entry in serialized["nodes"]}
    matrix: List[List[int]] = []

    for y in range(height):
        row: List[int] = []
        for x in range(width):
            node_id = root
            for label in order:
                if node_id in (BDDBuilder.TERMINAL_FALSE, BDDBuilder.TERMINAL_TRUE):
                    break
                node = nodes[node_id]
                axis = label[0]
                bit_index = int(label[1:])
                bit = (x >> bit_index) & 1 if axis == "x" else (y >> bit_index) & 1
                node_id = node["high"] if bit else node["low"]
            row.append(1 if node_id == BDDBuilder.TERMINAL_TRUE else 0)
        matrix.append(row)
    return matrix


def render_comparison(name: str, original: Image.Image, reconstructed: Image.Image, path: Path) -> None:
    orig_bin = original.convert("L")
    recon_bin = reconstructed.convert("L")
    diff_mask = ImageChops.difference(orig_bin, recon_bin)
    diff_mask = diff_mask.point(lambda v: 255 if v > 0 else 0).convert("L")
    diff_colored = ImageOps.colorize(diff_mask, black="black", white="#FF4E50")
    width, height = orig_bin.size
    scale = PIXEL_SCALE
    orig_scaled = orig_bin.resize((width * scale, height * scale), Image.NEAREST).convert("RGB")
    recon_scaled = recon_bin.resize((width * scale, height * scale), Image.NEAREST).convert("RGB")
    diff_scaled = diff_colored.resize((width * scale, height * scale), Image.NEAREST)
    gap = 16
    canvas = Image.new("RGB", (orig_scaled.width * 3 + gap * 2, orig_scaled.height), color="white")
    canvas.paste(orig_scaled, (0, 0))
    canvas.paste(recon_scaled, (orig_scaled.width + gap, 0))
    canvas.paste(diff_scaled, (orig_scaled.width * 2 + gap * 2, 0))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
    labels = ["原图", "BDD 解码", "差异 (红色)"]
    for idx, label in enumerate(labels):
        x = idx * (orig_scaled.width + gap)
        if idx == 2:
            x += gap
        draw.text((x + 20, 20), label, fill="black", font=font)
    draw.text((20, canvas.height - 30), f"{name}", fill="black", font=font)
    canvas.save(path)


def summarize_metrics(entry: Dict) -> Dict:
    return {
        "name": entry["name"],
        "width": entry["width"],
        "height": entry["height"],
        "pixels": entry["width"] * entry["height"],
        "bdd_nodes": entry["bdd_nodes"],
        "original_png_bytes": entry["original_size"],
        "bdd_json_bytes": entry["compressed_size"],
        "size_ratio_vs_png": entry["compressed_size"] / entry["original_size"] if entry["original_size"] else None,
        "non_terminal_vs_pixels": entry["bdd_nodes"] / (entry["width"] * entry["height"]),
        "order_pattern": entry.get("order_pattern"),
    }


def run() -> None:
    ensure_dirs()
    metadata = json.loads((SAMPLE_DIR / "metadata.json").read_text(encoding="utf-8"))
    summaries = []
    order_choices = []
    for sample in metadata["samples"]:
        name = sample["name"]
        img_path = ROOT / sample["data_path"]
        matrix = load_matrix(img_path)
        best = select_best_builder(matrix)
        builder = best["builder"]
        root_id = best["root"]
        serialized = serialize_bdd(builder, root_id, len(matrix[0]), len(matrix))
        compressed_path = COMPRESSED_DIR / f"{name}.json"
        compressed_path.write_text(json.dumps(serialized, ensure_ascii=False), encoding="utf-8")
        reconstructed_matrix = reconstruct_matrix(serialized)
        recon_img = matrix_to_image(reconstructed_matrix)
        render_comparison(
            name,
            Image.open(img_path),
            recon_img,
            REPORT_DIR / f"{name}_comparison.png",
        )
        summary_entry = {
            "name": name,
            "width": len(matrix[0]),
            "height": len(matrix),
            "bdd_nodes": len(builder.nodes),
            "original_size": os.path.getsize(img_path),
            "compressed_size": os.path.getsize(compressed_path),
            "order_pattern": best["pattern"],
        }
        summaries.append(summary_entry)
        order_choices.append({"name": name, "pattern": best["pattern"], "nodes": best["nodes"]})
    metrics = [summarize_metrics(entry) for entry in summaries]
    (REPORT_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    (REPORT_DIR / "order_choices.json").write_text(json.dumps(order_choices, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    run()
