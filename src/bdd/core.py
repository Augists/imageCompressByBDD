"""
Core BDD (ROBDD) construction utilities.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image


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


def load_matrix(path: Path | str) -> List[List[int]]:
    img = Image.open(path).convert("L")
    width, height = img.size
    pixels = img.getdata()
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


def make_order(width: int, height: int, pattern: str = "x-first") -> List[str]:
    x_bits = 0 if width <= 1 else math.ceil(math.log2(width))
    y_bits = 0 if height <= 1 else math.ceil(math.log2(height))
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
