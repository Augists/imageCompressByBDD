"""
Generate phase-1 sample images and variable-order visualizations for the
BDD image compression project.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable, Dict, List

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "samples" / "phase-1" / "samples"
REPORT_DIR = ROOT / "reports" / "baseline" / "phase-1" / "step1"
PIXEL_SCALE = 16


def chessboard(size: int = 32) -> List[List[int]]:
    return [[(x + y) % 2 for x in range(size)] for y in range(size)]


def diamond(size: int = 39) -> List[List[int]]:
    center = size // 2
    result: List[List[int]] = []
    for y in range(size):
        row: List[int] = []
        for x in range(size):
            active = int(abs(x - center) + abs(y - center) <= center)
            row.append(active)
        result.append(row)
    return result


def logo(size: int = 48) -> List[List[int]]:
    canvas = [[0 for _ in range(size)] for _ in range(size)]
    stroke = max(1, size // 16)
    # Draw a bold "BDD" style blocky text using rectangles.
    def fill_rect(x0: int, y0: int, x1: int, y1: int) -> None:
        for y in range(y0, min(y1, size)):
            for x in range(x0, min(x1, size)):
                canvas[y][x] = 1

    # Vertical bar
    fill_rect(stroke * 1, stroke * 1, stroke * 3, size - stroke)
    # Two D-like bulges
    fill_rect(stroke * 3, stroke * 1, stroke * 6, stroke * 3)
    fill_rect(stroke * 3, stroke * 6, stroke * 6, stroke * 8)
    fill_rect(stroke * 6, stroke * 2, stroke * 8, stroke * 7)
    fill_rect(stroke * 8, stroke * 1, stroke * 10, stroke * 3)
    fill_rect(stroke * 8, stroke * 6, stroke * 10, stroke * 8)
    fill_rect(stroke * 10, stroke * 2, stroke * 12, stroke * 7)
    fill_rect(stroke * 12, stroke * 1, stroke * 15, stroke * 3)
    fill_rect(stroke * 12, stroke * 6, stroke * 15, stroke * 8)
    fill_rect(stroke * 15, stroke * 2, stroke * 18, stroke * 7)
    return canvas


SAMPLES: Dict[str, Callable[[], List[List[int]]]] = {
    "chessboard": chessboard,
    "diamond": diamond,
    "block_bdd": logo,
}


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def matrix_to_image(matrix: List[List[int]]) -> Image.Image:
    height = len(matrix)
    width = len(matrix[0])
    img = Image.new("L", (width, height))
    for y in range(height):
        row = matrix[y]
        for x in range(width):
            img.putpixel((x, y), 255 if row[x] else 0)
    return img


def render_grid(matrix: List[List[int]], path: Path) -> None:
    base = matrix_to_image(matrix).resize(
        (len(matrix[0]) * PIXEL_SCALE, len(matrix) * PIXEL_SCALE), Image.NEAREST
    ).convert("RGB")
    draw = ImageDraw.Draw(base)
    width, height = base.size
    for x in range(0, width + 1, PIXEL_SCALE):
        draw.line([(x, 0), (x, height)], fill=(128, 128, 128), width=1)
    for y in range(0, height + 1, PIXEL_SCALE):
        draw.line([(0, y), (width, y)], fill=(128, 128, 128), width=1)
    draw.rectangle([(0, 0), (width - 1, height - 1)], outline=(255, 0, 0), width=2)
    base.save(path)


def render_variable_order(width: int, height: int, path: Path) -> None:
    x_bits = max(1, math.ceil(math.log2(width)))
    y_bits = max(1, math.ceil(math.log2(height)))
    order = [f"x{idx}" for idx in reversed(range(x_bits))]
    order += [f"y{idx}" for idx in reversed(range(y_bits))]

    cell_w, cell_h = 80, 50
    margin = 20
    img = Image.new(
        "RGB",
        (margin * 2 + cell_w * len(order), margin * 2 + cell_h),
        color="white",
    )
    draw = ImageDraw.Draw(img)
    for i, label in enumerate(order):
        x0 = margin + i * cell_w
        y0 = margin
        draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], outline="black", width=2)
        text_x = x0 + cell_w / 2
        text_y = y0 + cell_h / 2
        draw.text((text_x, text_y), label, fill="black", anchor="mm")
    draw.text(
        (margin, margin / 2),
        "Variable order (MSB -> LSB)",
        fill="black",
        anchor="lm",
    )
    img.save(path)


def save_metadata(metadata: dict) -> None:
    (DATA_DIR / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def generate() -> None:
    ensure_dirs()
    sample_entries = []
    for name, fn in SAMPLES.items():
        matrix = fn()
        width, height = len(matrix[0]), len(matrix)
        raw_path = DATA_DIR / f"{name}.png"
        viz_path = REPORT_DIR / f"{name}_grid.png"
        matrix_to_image(matrix).save(raw_path)
        render_grid(matrix, viz_path)
        render_variable_order(width, height, REPORT_DIR / f"{name}_variable_order.png")
        sample_entries.append(
            {
                "name": name,
                "width": width,
                "height": height,
                "data_path": raw_path.as_posix(),
                "grid_visualization": viz_path.as_posix(),
                "variable_order_visualization": (
                    REPORT_DIR / f"{name}_variable_order.png"
                ).as_posix(),
                "variable_order": {
                    "x_bits": math.ceil(math.log2(width)),
                    "y_bits": math.ceil(math.log2(height)),
                    "ordering": "x-descending-then-y-descending",
                },
            }
        )
    save_metadata({"samples": sample_entries})


if __name__ == "__main__":
    generate()
