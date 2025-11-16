"""
Phase 2 Step 3: Compress grayscale and RGB samples using per-bit-plane BDDs.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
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

from bdd.core import BDDBuilder


META_PATH = ROOT / "data" / "samples" / "phase-2" / "metadata.json"
COMPRESSED_DIR = ROOT / "data" / "samples" / "phase-2" / "compressed"
REPORT_DIR = ROOT / "reports" / "gray_rgb" / "phase-2" / "step3"
PIXEL_SCALE = 8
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


def select_order_for_planes(planes: List[List[List[int]]], width: int, height: int) -> Dict:
    best: Dict | None = None
    for pattern in ORDER_PATTERNS:
        order = make_order(width, height, pattern)
        plane_builders = []
        total_nodes = 0
        total_time = 0.0
        for plane in planes:
            start = time.perf_counter()
            builder = BDDBuilder(plane, order)
            root = builder.build()
            total_time += time.perf_counter() - start
            total_nodes += len(builder.nodes)
            plane_builders.append((builder, root))
        entry = {
            "pattern": pattern,
            "order": order,
            "builders": plane_builders,
            "nodes": total_nodes,
            "time": total_time,
        }
        if best is None or entry["nodes"] < best["nodes"]:
            best = entry
    assert best is not None
    return best


def load_metadata() -> Dict:
    return json.loads(META_PATH.read_text(encoding="utf-8"))


def image_bit_planes(img: Image.Image) -> List[List[List[int]]]:
    img = img.convert("L")
    width, height = img.size
    planes: List[List[List[int]]] = []
    for bit in range(8):
        plane: List[List[int]] = []
        for y in range(height):
            row: List[int] = []
            for x in range(width):
                row.append((img.getpixel((x, y)) >> bit) & 1)
            plane.append(row)
        planes.append(plane)
    return planes


def serialize_builder(builder: BDDBuilder, root_id: int) -> Dict:
    return {
        "root": root_id,
        "order": builder.order,
        "nodes": [
            {"id": node_id, "level": node.level, "low": node.low, "high": node.high}
            for node_id, node in builder.nodes.items()
        ],
    }


def reconstruct_plane(plane_data: Dict, width: int, height: int) -> List[List[int]]:
    order = plane_data["order"]
    nodes = {n["id"]: n for n in plane_data["nodes"]}
    root = plane_data["root"]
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
                bit_idx = int(label[1:])
                bit = (x >> bit_idx) & 1 if axis == "x" else (y >> bit_idx) & 1
                node_id = node["high"] if bit else node["low"]
            row.append(1 if node_id == BDDBuilder.TERMINAL_TRUE else 0)
        matrix.append(row)
    return matrix


def matrix_to_image(matrices: List[List[List[int]]], width: int, height: int) -> Image.Image:
    img = Image.new("L", (width, height))
    for bit, matrix in enumerate(matrices):
        for y in range(height):
            for x in range(width):
                if matrix[y][x]:
                    current = img.getpixel((x, y))
                    img.putpixel((x, y), current | (1 << bit))
    return img


def render_comparison(name: str, original: Image.Image, reconstructed: Image.Image, path: Path) -> None:
    original = original.convert(original.mode)
    reconstructed = reconstructed.convert(original.mode)
    diff = ImageChops.difference(original, reconstructed)
    diff_gray = diff.convert("L").point(lambda v: min(255, v * 4))
    diff_color = ImageOps.colorize(diff_gray, black="black", white="#FF4E50")

    def scale(img: Image.Image) -> Image.Image:
        return img.resize(
            (img.width * PIXEL_SCALE, img.height * PIXEL_SCALE), Image.NEAREST
        ).convert("RGB")

    orig_scaled = scale(original.convert("RGB"))
    recon_scaled = scale(reconstructed.convert("RGB"))
    diff_scaled = scale(diff_color)

    gap = 16
    width = orig_scaled.width * 3 + gap * 2
    height = orig_scaled.height
    canvas = Image.new("RGB", (width, height + 60), "white")
    canvas.paste(orig_scaled, (0, 40))
    canvas.paste(recon_scaled, (orig_scaled.width + gap, 40))
    canvas.paste(diff_scaled, (orig_scaled.width * 2 + gap * 2, 40))
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 24)
    except OSError:
        font = ImageFont.load_default()
    labels = ["原图", "BDD 解码", "差异 (红色)"]
    for idx, label in enumerate(labels):
        x = idx * (orig_scaled.width + gap)
        if idx == 2:
            x += gap
        draw.text((x + 10, 10), label, fill="black", font=font)
    draw.text((10, height + 30), name, fill="black", font=font)
    canvas.save(path)


def process_grayscale(entry: Dict) -> Dict:
    img = Image.open(entry["path"]).convert("L")
    width, height = img.size
    planes = image_bit_planes(img)
    selection = select_order_for_planes(planes, width, height)
    plane_payload = []
    total_nodes = 0
    total_non_terminal = 0
    reconstructed_planes: List[List[List[int]]] = []
    for bit, (builder, root) in enumerate(selection["builders"]):
        plane_payload.append({"bit": bit, "bdd": serialize_builder(builder, root)})
        total_nodes += len(builder.nodes)
        total_non_terminal += max(0, len(builder.nodes) - 2)
        reconstructed_planes.append(reconstruct_plane(plane_payload[-1]["bdd"], width, height))
    reconstructed = matrix_to_image(reconstructed_planes, width, height)
    serialized = {
        "type": "grayscale",
        "name": entry["name"],
        "width": width,
        "height": height,
        "planes": plane_payload,
        "order_pattern": selection["pattern"],
    }
    output_path = COMPRESSED_DIR / f"{entry['name']}_grayscale.json"
    output_path.write_text(json.dumps(serialized, ensure_ascii=False), encoding="utf-8")
    render_comparison(
        f"{entry['name']} (grayscale)",
        img,
        reconstructed,
        REPORT_DIR / f"{entry['name']}_comparison.png",
    )
    return {
        "name": entry["name"],
        "type": "grayscale",
        "original_bytes": os.path.getsize(entry["path"]),
        "compressed_bytes": os.path.getsize(output_path),
        "total_nodes": total_nodes,
        "non_terminal_nodes": total_non_terminal,
        "pixels": width * height,
        "order_pattern": selection["pattern"],
    }


def reconstruct_rgb_channel(channel_data: Dict, width: int, height: int) -> Image.Image:
    channel_planes = []
    for plane in channel_data["planes"]:
        channel_planes.append(reconstruct_plane(plane["bdd"], width, height))
    combined = Image.new("L", (width, height))
    for bit, matrix in enumerate(channel_planes):
        for y in range(height):
            for x in range(width):
                if matrix[y][x]:
                    combined.putpixel((x, y), combined.getpixel((x, y)) | (1 << bit))
    return combined


def process_rgb(entry: Dict) -> Dict:
    img = Image.open(entry["path"]).convert("RGB")
    width, height = img.size
    channels = []
    total_nodes = 0
    total_non_terminal = 0
    reconstructed_channels = []
    channel_patterns = []
    for idx, band in enumerate(img.split()):
        planes = image_bit_planes(band)
        plane_payload = []
        channel_name = ["R", "G", "B"][idx]
        selection = select_order_for_planes(planes, width, height)
        channel_patterns.append({"channel": channel_name, "pattern": selection["pattern"]})
        for bit, (builder, root) in enumerate(selection["builders"]):
            plane_payload.append({"bit": bit, "bdd": serialize_builder(builder, root)})
            total_nodes += len(builder.nodes)
            total_non_terminal += max(0, len(builder.nodes) - 2)
        channels.append({"channel": channel_name, "planes": plane_payload})
        reconstructed_channels.append(reconstruct_rgb_channel(channels[-1], width, height))
    reconstructed = Image.merge("RGB", reconstructed_channels)
    serialized = {
        "type": "rgb",
        "name": entry["name"],
        "width": width,
        "height": height,
        "channels": channels,
        "order_patterns": channel_patterns,
    }
    output_path = COMPRESSED_DIR / f"{entry['name']}_rgb.json"
    output_path.write_text(json.dumps(serialized, ensure_ascii=False), encoding="utf-8")
    render_comparison(
        f"{entry['name']} (RGB)",
        img,
        reconstructed,
        REPORT_DIR / f"{entry['name']}_comparison.png",
    )
    return {
        "name": entry["name"],
        "type": "rgb",
        "original_bytes": os.path.getsize(entry["path"]),
        "compressed_bytes": os.path.getsize(output_path),
        "total_nodes": total_nodes,
        "non_terminal_nodes": total_non_terminal,
        "pixels": width * height,
        "order_patterns": channel_patterns,
    }


def run() -> None:
    ensure_dirs()
    metadata = load_metadata()
    summaries = []
    order_choices = []
    for entry in metadata["grayscale"]:
        result = process_grayscale(entry)
        summaries.append(result)
        order_choices.append(
            {"name": result["name"], "type": "grayscale", "pattern": result.get("order_pattern")}
        )
    for entry in metadata["rgb"]:
        result = process_rgb(entry)
        summaries.append(result)
        order_choices.append(
            {"name": result["name"], "type": "rgb", "patterns": result.get("order_patterns")}
        )
    metrics_path = REPORT_DIR / "metrics.json"
    metrics_path.write_text(json.dumps(summaries, indent=2, ensure_ascii=False), encoding="utf-8")
    (REPORT_DIR / "order_choices.json").write_text(json.dumps(order_choices, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    run()
