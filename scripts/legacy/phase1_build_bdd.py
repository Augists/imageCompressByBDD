"""
Build ROBDDs for the Phase 1 sample images and produce visual reports.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "samples" / "phase-1" / "samples"
REPORT_DIR = ROOT / "reports" / "baseline" / "phase-1" / "step2"


@dataclass
class Node:
    level: int
    low: int
    high: int


class BDDBuilder:
    TERMINAL_FALSE = 0
    TERMINAL_TRUE = 1

    def __init__(self, matrix: List[List[int]], order: List[str]) -> None:
        self.matrix = matrix
        self.height = len(matrix)
        self.width = len(matrix[0])
        self.order = order
        self.x_bits = sum(1 for label in order if label.startswith("x"))
        self.y_bits = sum(1 for label in order if label.startswith("y"))
        self.full_width = 1 << self.x_bits
        self.full_height = 1 << self.y_bits
        self.nodes: Dict[int, Node] = {}
        self.unique: Dict[Tuple[int, int, int], int] = {}
        self.memo: Dict[Tuple[int, int, int, int, int], int] = {}
        self.nodes[self.TERMINAL_FALSE] = Node(len(order), 0, 0)
        self.nodes[self.TERMINAL_TRUE] = Node(len(order), 1, 1)

    def build(self) -> int:
        return self._build(
            0,
            0,
            self.full_width - 1 if self.full_width else 0,
            0,
            self.full_height - 1 if self.full_height else 0,
        )

    def _build(self, level: int, x_low: int, x_high: int, y_low: int, y_high: int) -> int:
        key = (level, x_low, x_high, y_low, y_high)
        if key in self.memo:
            return self.memo[key]
        if level == len(self.order):
            result = self._evaluate_leaf(x_low, y_low)
            self.memo[key] = result
            return result
        axis = self.order[level][0]
        if axis == "x":
            mid = (x_low + x_high) // 2
            low_child = self._build(level + 1, x_low, mid, y_low, y_high)
            high_child = self._build(level + 1, mid + 1, x_high, y_low, y_high)
        else:
            mid = (y_low + y_high) // 2
            low_child = self._build(level + 1, x_low, x_high, y_low, mid)
            high_child = self._build(level + 1, x_low, x_high, mid + 1, y_high)

        if low_child == high_child:
            node_id = low_child
        else:
            unique_key = (level, low_child, high_child)
            node_id = self.unique.get(unique_key)
            if node_id is None:
                node_id = len(self.nodes)
                self.nodes[node_id] = Node(level, low_child, high_child)
                self.unique[unique_key] = node_id
        self.memo[key] = node_id
        return node_id

    def _evaluate_leaf(self, x: int, y: int) -> int:
        if x >= self.width or y >= self.height:
            return self.TERMINAL_FALSE
        return self.TERMINAL_TRUE if self.matrix[y][x] else self.TERMINAL_FALSE

    def level_counts(self) -> Dict[int, int]:
        counts: Dict[int, int] = {len(self.order): 2}  # terminals
        for node_id, node in self.nodes.items():
            if node_id in (self.TERMINAL_FALSE, self.TERMINAL_TRUE):
                continue
            counts[node.level] = counts.get(node.level, 0) + 1
        return counts


def ensure_dirs() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def load_matrix(path: Path) -> List[List[int]]:
    img = Image.open(path).convert("L")
    width, height = img.size
    pixels = list(img.getdata())
    matrix = []
    for y in range(height):
        row = []
        for x in range(width):
            row.append(1 if pixels[y * width + x] > 127 else 0)
        matrix.append(row)
    return matrix


def compute_order(width: int, height: int) -> List[str]:
    x_bits = 0 if width <= 1 else math.ceil(math.log2(width))
    y_bits = 0 if height <= 1 else math.ceil(math.log2(height))
    order = [f"x{idx}" for idx in reversed(range(x_bits))]
    order += [f"y{idx}" for idx in reversed(range(y_bits))]
    return order


def render_level_chart(sample: str, levels: Dict[int, int], order: List[str], path: Path) -> None:
    labels = order + ["terminal"]
    values = [levels.get(i, 0) for i in range(len(order))] + [levels.get(len(order), 2)]
    plt.figure(figsize=(max(4, len(labels) * 0.8), 3))
    plt.bar(range(len(labels)), values, color="#4C72B0")
    plt.xticks(range(len(labels)), labels, rotation=45, ha="right")
    plt.ylabel("节点数量")
    plt.title(f"{sample} — 各层节点统计")
    plt.tight_layout()
    plt.savefig(path, dpi=200)
    plt.close()


def render_bdd_diagram(sample: str, builder: BDDBuilder, path: Path) -> None:
    order = builder.order
    levels: Dict[int, List[int]] = {i: [] for i in range(len(order))}
    for node_id, node in builder.nodes.items():
        if node_id in (builder.TERMINAL_FALSE, builder.TERMINAL_TRUE):
            continue
        levels[node.level].append(node_id)
    levels[len(order)] = [builder.TERMINAL_FALSE, builder.TERMINAL_TRUE]
    max_nodes = max(len(v) for v in levels.values())
    width = max(600, max_nodes * 160)
    height = max(400, (len(order) + 1) * 160)
    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    margin_x = 80
    margin_y = 60
    positions: Dict[int, Tuple[int, int]] = {}
    for level_idx in range(len(order) + 1):
        nodes_here = levels.get(level_idx, [])
        count = max(1, len(nodes_here))
        for idx, node_id in enumerate(nodes_here):
            x = margin_x + int(((width - 2 * margin_x) * (idx + 0.5)) / count)
            y = margin_y + level_idx * ((height - 2 * margin_y) // len(levels))
            positions[node_id] = (x, y)

    for node_id, node in builder.nodes.items():
        if node_id in (builder.TERMINAL_FALSE, builder.TERMINAL_TRUE):
            continue
        x0, y0 = positions[node_id]
        for branch_value, child_id, color in (("0", node.low, "#C44E52"), ("1", node.high, "#55A868")):
            x1, y1 = positions[child_id]
            draw.line((x0, y0, x1, y1), fill=color, width=3)
            mid = ((x0 + x1) // 2, (y0 + y1) // 2)
            draw.text(mid, branch_value, fill=color, font=font, anchor="mm")

    radius = 20
    for node_id, (x, y) in positions.items():
        if node_id in (builder.TERMINAL_FALSE, builder.TERMINAL_TRUE):
            fill = "#F2B134" if node_id == builder.TERMINAL_TRUE else "#4C72B0"
            label = "1" if node_id == builder.TERMINAL_TRUE else "0"
        else:
            fill = "#999999"
            label = order[builder.nodes[node_id].level]
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill, outline="black", width=2)
        draw.text((x, y), label, fill="black", font=font, anchor="mm")

    title = f"{sample} BDD 结构"
    draw.text((margin_x, 20), title, fill="black", font=font, anchor="lm")
    img.save(path)


def summarize(builder: BDDBuilder, root_id: int, order: List[str]) -> Dict:
    total_nodes = len(builder.nodes)
    non_terminal = total_nodes - 2
    full_tree = (1 << (len(order) + 1)) - 2  # excluding terminal duplicates
    ratio = non_terminal / max(1, builder.width * builder.height)
    level_counts = builder.level_counts()
    return {
        "root": root_id,
        "order": order,
        "nodes": {
            "total": total_nodes,
            "non_terminal": non_terminal,
            "terminals": 2,
            "full_binary_nodes": full_tree,
        },
        "compression_ratio_vs_pixels": ratio,
        "level_counts": {str(k): v for k, v in level_counts.items()},
    }


def run() -> None:
    ensure_dirs()
    metadata = json.loads((DATA_DIR / "metadata.json").read_text(encoding="utf-8"))
    summaries = []
    for sample in metadata["samples"]:
        name = sample["name"]
        data_path = ROOT / sample["data_path"]
        matrix = load_matrix(data_path)
        order = compute_order(len(matrix[0]), len(matrix))
        builder = BDDBuilder(matrix, order)
        root_id = builder.build()
        summary = summarize(builder, root_id, order)
        summary["name"] = name
        summary["dimensions"] = {"width": len(matrix[0]), "height": len(matrix)}
        summaries.append(summary)
        (REPORT_DIR / f"{name}_stats.json").write_text(
            json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        render_bdd_diagram(name, builder, REPORT_DIR / f"{name}_bdd.png")
        render_level_chart(name, builder.level_counts(), order, REPORT_DIR / f"{name}_levels.png")

    (REPORT_DIR / "summary.json").write_text(json.dumps(summaries, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    run()
