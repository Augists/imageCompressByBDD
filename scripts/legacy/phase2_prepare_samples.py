"""
Phase 2 Step 1: Generate grayscale & RGB samples plus bit-plane visualizations.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "phase-2"
REPORT_DIR = ROOT / "reports" / "gray_rgb" / "phase-2" / "step1"
SCALE = 12


def ensure_dirs() -> None:
    (DATA_DIR / "grayscale").mkdir(parents=True, exist_ok=True)
    (DATA_DIR / "rgb").mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


def gradient(size: int = 64) -> Image.Image:
    img = Image.new("L", (size, size))
    for y in range(size):
        for x in range(size):
            val = int(255 * (x + y) / (2 * (size - 1)))
            img.putpixel((x, y), val)
    return img


def concentric(size: int = 96) -> Image.Image:
    img = Image.new("L", (size, size))
    center = size / 2
    max_radius = size / 2
    for y in range(size):
        for x in range(size):
            dx = x - center
            dy = y - center
            dist = (dx * dx + dy * dy) ** 0.5
            val = int(255 * (1 - min(dist / max_radius, 1)))
            img.putpixel((x, y), val)
    return img


def rgb_blocks(width: int = 96, height: int = 64) -> Image.Image:
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    colors = [(255, 64, 64), (64, 255, 128), (64, 128, 255), (240, 200, 64)]
    block_w = width // len(colors)
    for idx, color in enumerate(colors):
        draw.rectangle(
            [idx * block_w, 0, (idx + 1) * block_w, height // 2], fill=color
        )
    draw.rectangle([0, height // 2, width // 2, height], fill=(255, 255, 255))
    draw.rectangle([width // 2, height // 2, width, height], fill=(32, 32, 32))
    return img


def rgb_rings(size: int = 96) -> Image.Image:
    img = Image.new("RGB", (size, size), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0)]
    thickness = max(2, size // (len(colors) * 3))
    for idx, color in enumerate(colors):
        inset = idx * thickness * 1.5
        inset = int(inset)
        if inset >= size // 2:
            break
        draw.ellipse(
            [inset, inset, size - inset, size - inset],
            outline=color,
            width=thickness,
        )
    draw.ellipse(
        [size // 3, size // 3, size * 2 // 3, size * 2 // 3],
        fill=(255, 255, 255),
    )
    return img


def bit_planes(image: Image.Image) -> List[Image.Image]:
    img = image.convert("L")
    width, height = img.size
    planes = []
    for bit in reversed(range(8)):
        plane = Image.new("L", (width, height))
        for y in range(height):
            for x in range(width):
                value = img.getpixel((x, y))
                plane.putpixel((x, y), 255 if (value >> bit) & 1 else 0)
        planes.append(plane)
    return planes


def save_bitplane_grid(planes: List[Image.Image], path: Path, title: str) -> None:
    cols = 4
    rows = (len(planes) + cols - 1) // cols
    width, height = planes[0].size
    cell_w = width * SCALE
    cell_h = height * SCALE
    canvas = Image.new(
        "RGB", (cols * cell_w, rows * cell_h + 60), color="white"
    )
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    draw.text((10, 10), title, fill="black", font=font)
    for idx, plane in enumerate(planes):
        row = idx // cols
        col = idx % cols
        resized = plane.resize((cell_w, cell_h), Image.NEAREST).convert("RGB")
        canvas.paste(resized, (col * cell_w, row * cell_h + 60))
        draw.text(
            (col * cell_w + 10, row * cell_h + 60 + 10),
            f"bit {7 - idx}",
            fill="red",
            font=font,
        )
    canvas.save(path)


def save_rgb_bitplanes(image: Image.Image, path: Path, title: str) -> None:
    channels = image.split()
    labels = ["R", "G", "B"]
    channel_planes = [bit_planes(chan) for chan in channels]
    cols = 8
    rows = len(labels)
    width, height = image.size
    cell_w = width * SCALE // 2
    cell_h = height * SCALE // 2
    canvas = Image.new(
        "RGB", (cols * cell_w, rows * cell_h + 60), color="white"
    )
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    draw.text((10, 10), title, fill="black", font=font)
    for row, (label, planes) in enumerate(zip(labels, channel_planes)):
        for col, plane in enumerate(planes):
            resized = plane.resize((cell_w, cell_h), Image.NEAREST).convert("RGB")
            canvas.paste(resized, (col * cell_w, row * cell_h + 60))
            draw.text(
                (col * cell_w + 8, row * cell_h + 60 + 8),
                f"{label} bit {7 - col}",
                fill="red",
                font=font,
            )
    canvas.save(path)


def run() -> None:
    ensure_dirs()
    grayscale_samples = {
        "gradient": gradient(),
        "concentric": concentric(),
    }
    rgb_samples = {
        "rgb_blocks": rgb_blocks(),
        "rgb_rings": rgb_rings(),
    }
    metadata = {"grayscale": [], "rgb": []}
    for name, img in grayscale_samples.items():
        path = DATA_DIR / "grayscale" / f"{name}.png"
        img.save(path)
        planes = bit_planes(img)
        save_bitplane_grid(planes, REPORT_DIR / f"{name}_bitplanes.png", f"{name} bit-plane")
        metadata["grayscale"].append(
            {
                "name": name,
                "path": path.as_posix(),
                "width": img.width,
                "height": img.height,
                "type": "grayscale",
            }
        )
    for name, img in rgb_samples.items():
        path = DATA_DIR / "rgb" / f"{name}.png"
        img.save(path)
        save_rgb_bitplanes(img, REPORT_DIR / f"{name}_bitplanes.png", f"{name} channel-bit planes")
        metadata["rgb"].append(
            {
                "name": name,
                "path": path.as_posix(),
                "width": img.width,
                "height": img.height,
                "type": "rgb",
            }
        )
    (DATA_DIR / "metadata.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8"
    )


if __name__ == "__main__":
    run()
