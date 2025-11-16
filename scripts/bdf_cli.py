"""
Simple CLI interface for BDF compression/decompression workflows.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.append(str(SCRIPT_DIR))

from bdf_format import NodeEntry, read_bdf, write_bdf
from phase1_build_bdd import BDDBuilder, load_matrix

ORDER_PATTERNS = ["x-first", "y-first", "interleaved"]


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


def auto_select_order(matrix: List[List[int]]) -> Dict:
    height = len(matrix)
    width = len(matrix[0])
    best = None
    for pattern in ORDER_PATTERNS:
        order = make_order(width, height, pattern)
        builder = BDDBuilder(matrix, order)
        root = builder.build()
        entry = {"pattern": pattern, "builder": builder, "root": root, "nodes": len(builder.nodes)}
        if best is None or entry["nodes"] < best["nodes"]:
            best = entry
    assert best is not None
    return best


def build_bdd_from_image(image_path: Path, order_mode: str) -> tuple[dict, list[NodeEntry], str]:
    matrix = load_matrix(str(image_path))
    width = len(matrix[0])
    height = len(matrix)
    if order_mode == "auto":
        selection = auto_select_order(matrix)
        builder = selection["builder"]
        root = selection["root"]
        pattern = selection["pattern"]
    else:
        if order_mode not in ORDER_PATTERNS:
            raise ValueError(f"Unsupported order mode: {order_mode}")
        order = make_order(width, height, order_mode)
        builder = BDDBuilder(matrix, order)
        root = builder.build()
        pattern = order_mode
    metadata = {
        "name": image_path.stem,
        "type": "binary",
        "width": width,
        "height": height,
        "variable_order": builder.order,
        "root": root,
        "order_pattern": pattern,
    }
    nodes = [
        NodeEntry(node_id, node.level, node.low, node.high)
        for node_id, node in builder.nodes.items()
    ]
    return metadata, nodes, pattern


def guess_mode_from_image(image: Image.Image) -> str:
    if image.mode.upper() == "RGB":
        return "rgb"
    # For single-channel images, decide binary vs grayscale by sampling uniqueness.
    sample = list(image.convert("L").getdata())[0:2048]
    unique = set(sample)
    # If only two intensity levels (0/255 typical), treat as binary.
    if len(unique) <= 2:
        return "binary"
    return "grayscale"


def write_with_optional_compress(bdf_path: Path, data: bytes, pack_zlib: bool, pack_zstd: bool) -> Dict[str, int]:
    bdf_path.write_bytes(data)
    sizes: Dict[str, int] = {"bdf_bytes": len(data)}
    if pack_zlib:
        import zlib

        zlib_path = bdf_path.with_suffix(bdf_path.suffix + ".zlib")
        zlib_data = zlib.compress(data, level=9)
        zlib_path.write_bytes(zlib_data)
        sizes["zlib_bytes"] = len(zlib_data)
    if pack_zstd:
        try:
            import zstandard as zstd  # type: ignore
        except ImportError:
            print("zstandard not installed; skipping zstd compression")
        else:
            zstd_path = bdf_path.with_suffix(bdf_path.suffix + ".zst")
            compressor = zstd.ZstdCompressor(level=10, threads=-1)
            zstd_data = compressor.compress(data)
            zstd_path.write_bytes(zstd_data)
            sizes["zstd_bytes"] = len(zstd_data)
    return sizes


def make_bit_planes(img: Image.Image) -> List[List[List[int]]]:
    img = img.convert("L")
    width, height = img.size
    planes: List[List[List[int]]] = []
    for bit in range(8):
        plane = []
        for y in range(height):
            row = []
            for x in range(width):
                row.append((img.getpixel((x, y)) >> bit) & 1)
            plane.append(row)
        planes.append(plane)
    return planes


def select_order_for_planes(planes: List[List[List[int]]], width: int, height: int, mode: str) -> Tuple[str, List[Tuple[BDDBuilder, int]]]:
    if mode != "auto":
        order = make_order(width, height, mode)
        builders = []
        for plane in planes:
            builder = BDDBuilder(plane, order)
            root = builder.build()
            builders.append((builder, root))
        return mode, builders
    best = None
    for pattern in ORDER_PATTERNS:
        order = make_order(width, height, pattern)
        builders = []
        total_nodes = 0
        for plane in planes:
            builder = BDDBuilder(plane, order)
            root = builder.build()
            builders.append((builder, root))
            total_nodes += len(builder.nodes)
        entry = {"pattern": pattern, "builders": builders, "nodes": total_nodes}
        if best is None or entry["nodes"] < best["nodes"]:
            best = entry
    assert best is not None
    return best["pattern"], best["builders"]


def merge_nodes_with_offset(builders: List[Tuple[BDDBuilder, int]], start_offset: int = 2) -> Tuple[List[NodeEntry], List[int], int]:
    merged: List[NodeEntry] = []
    roots: List[int] = []
    offset = start_offset
    for builder, root in builders:
        id_map: Dict[int, int] = {0: 0, 1: 1}
        for node_id in sorted(builder.nodes.keys()):
            if node_id in (0, 1):
                continue
            id_map[node_id] = node_id + offset
        roots.append(id_map.get(root, root))
        for node_id, node in builder.nodes.items():
            if node_id in (0, 1):
                continue
            merged.append(
                NodeEntry(
                    id_map[node_id],
                    node.level,
                    id_map.get(node.low, node.low),
                    id_map.get(node.high, node.high),
                )
            )
        offset = max(id_map.values()) + 1 if id_map else offset
    return merged, roots, offset


def compress_grayscale(image_path: Path, order_mode: str) -> tuple[dict, List[NodeEntry]]:
    img = Image.open(image_path).convert("L")
    width, height = img.size
    planes = make_bit_planes(img)
    pattern, builders = select_order_for_planes(planes, width, height, order_mode)
    nodes, roots, _ = merge_nodes_with_offset(builders, start_offset=2)
    metadata = {
        "name": image_path.stem,
        "type": "grayscale",
        "width": width,
        "height": height,
        "variable_order": builders[0][0].order if builders else [],
        "planes": [{"bit": bit, "root": roots[bit]} for bit in range(8)],
        "order_pattern": pattern,
    }
    return metadata, nodes


def compress_rgb(image_path: Path, order_mode: str) -> tuple[dict, List[NodeEntry]]:
    img = Image.open(image_path).convert("RGB")
    width, height = img.size
    channels = []
    all_nodes: List[NodeEntry] = []
    offset = 2
    for channel_index, band in enumerate(img.split()):
        planes = make_bit_planes(band)
        pattern, builders = select_order_for_planes(planes, width, height, order_mode)
        nodes, roots, offset = merge_nodes_with_offset(builders, start_offset=offset)
        all_nodes.extend(nodes)
        channels.append(
            {
                "channel": ["R", "G", "B"][channel_index],
                "planes": [{"bit": bit, "root": roots[bit]} for bit in range(8)],
                "order_pattern": pattern,
                "variable_order": builders[0][0].order if builders else [],
            }
        )
    metadata = {
        "name": image_path.stem,
        "type": "rgb",
        "width": width,
        "height": height,
        "planes": channels,
    }
    return metadata, all_nodes


def reconstruct_image(metadata: dict, nodes: list[NodeEntry], out_path: Path) -> None:
    node_map = {n.node_id: n for n in nodes}
    width = metadata["width"]
    height = metadata["height"]
    mtype = metadata.get("type", "binary")

    def walk(root: int, x: int, y: int, order: List[str]) -> int:
        node_id = root
        for label in order:
            if node_id in (0, 1):
                break
            node = node_map[node_id]
            axis = label[0]
            bit_idx = int(label[1:])
            bit = (x >> bit_idx) & 1 if axis == "x" else (y >> bit_idx) & 1
            node_id = node.high if bit else node.low
        return node_id

    if mtype == "binary":
        order = metadata["variable_order"]
        image = Image.new("L", (width, height))
        root = metadata["root"]
        for y in range(height):
            for x in range(width):
                image.putpixel((x, y), 255 if walk(root, x, y, order) == 1 else 0)
        image.save(out_path)
        return

    if mtype == "grayscale":
        order = metadata.get("variable_order", [])
        planes = metadata["planes"]
        accum = [[0 for _ in range(width)] for _ in range(height)]
        for plane in planes:
            root = plane["root"]
            bit = plane["bit"]
            for y in range(height):
                for x in range(width):
                    if walk(root, x, y, order) == 1:
                        accum[y][x] |= 1 << bit
        img = Image.new("L", (width, height))
        for y in range(height):
            for x in range(width):
                img.putpixel((x, y), accum[y][x])
        img.save(out_path)
        return

    if mtype == "rgb":
        channels = metadata["planes"]  # each entry has channel + planes
        channel_images = []
        for channel in channels:
            plane_data = channel["planes"]
            order = channel.get("variable_order", metadata.get("variable_order", []))
            accum = [[0 for _ in range(width)] for _ in range(height)]
            for plane in plane_data:
                root = plane["root"]
                bit = plane["bit"]
                for y in range(height):
                    for x in range(width):
                        if walk(root, x, y, order) == 1:
                            accum[y][x] |= 1 << bit
            band = Image.new("L", (width, height))
            for y in range(height):
                for x in range(width):
                    band.putpixel((x, y), accum[y][x])
            channel_images.append(band)
        Image.merge("RGB", channel_images).save(out_path)
        return

    raise ValueError(f"Unsupported type: {mtype}")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="BDF CLI tools")
    subparsers = parser.add_subparsers(dest="command", required=True)

    compress_parser = subparsers.add_parser("compress", help="Compress image into BDF")
    compress_parser.add_argument("image", type=Path)
    compress_parser.add_argument("output", type=Path)
    compress_parser.add_argument(
        "--order",
        choices=["auto"] + ORDER_PATTERNS,
        default="auto",
        help="Variable order heuristic for binary/grayscale/RGB (default: auto)",
    )
    compress_parser.add_argument(
        "--mode",
        choices=["auto", "binary", "grayscale", "rgb"],
        default="auto",
        help="Force image mode; auto infers from file",
    )
    compress_parser.add_argument(
        "--pack-zlib",
        action="store_true",
        help="Optional: write an additional .zlib alongside BDF for smaller storage",
    )

    batch_parser = subparsers.add_parser("batch", help="Batch compress images into BDF")
    batch_parser.add_argument("inputs", nargs="+", type=Path, help="Image files or glob patterns")
    batch_parser.add_argument(
        "--outdir", type=Path, default=Path("data/bdf"), help="Output directory for .bdf files"
    )
    batch_parser.add_argument(
        "--order",
        choices=["auto"] + ORDER_PATTERNS,
        default="auto",
        help="Variable order heuristic for binary/grayscale/RGB (default: auto)",
    )
    batch_parser.add_argument(
        "--mode",
        choices=["auto", "binary", "grayscale", "rgb"],
        default="auto",
        help="Force image mode; auto infers per file",
    )
    batch_parser.add_argument(
        "--pack-zlib",
        action="store_true",
        help="Optional: write .zlib files alongside BDF outputs",
    )
    batch_parser.add_argument(
        "--pack-zstd",
        action="store_true",
        help="Optional: write .zst files alongside BDF outputs (requires zstandard)",
    )

    decompress_parser = subparsers.add_parser("decompress", help="Reconstruct image from BDF")
    decompress_parser.add_argument("bdf", type=Path)
    decompress_parser.add_argument("output", type=Path)

    batch_dec_parser = subparsers.add_parser("decompress-batch", help="Batch reconstruct PNGs from BDF files")
    batch_dec_parser.add_argument("inputs", nargs="+", type=Path, help="BDF files or glob patterns")
    batch_dec_parser.add_argument(
        "--outdir", type=Path, default=Path("reports/phase-3/step4/decoded"), help="Output directory for PNGs"
    )

    info_parser = subparsers.add_parser("info", help="Show metadata for BDF file")
    info_parser.add_argument("bdf", type=Path)

    args = parser.parse_args(argv)
    if args.command == "compress":
        mode = args.mode
        image = Image.open(args.image)
        if mode == "auto":
            mode = guess_mode_from_image(image)
        if mode == "binary":
            metadata, nodes, pattern = build_bdd_from_image(args.image, args.order)
            buffer = bytearray()
            write_bdf(args.output, metadata, nodes, use_varint=True)
            data = Path(args.output).read_bytes()
            sizes = write_with_optional_compress(Path(args.output), data, args.pack_zlib, args.pack_zstd)
            print(f"Wrote {args.output} ({len(nodes)} nodes) using order '{pattern}' [binary], sizes={sizes}")
        elif mode == "grayscale":
            metadata, nodes = compress_grayscale(args.image, args.order)
            write_bdf(args.output, metadata, nodes, use_varint=True)
            data = Path(args.output).read_bytes()
            sizes = write_with_optional_compress(Path(args.output), data, args.pack_zlib, args.pack_zstd)
            print(f"Wrote {args.output} ({len(nodes)} nodes) mode=grayscale pattern={metadata.get('order_pattern')} sizes={sizes}")
        elif mode == "rgb":
            metadata, nodes = compress_rgb(args.image, args.order)
            write_bdf(args.output, metadata, nodes, use_varint=True)
            data = Path(args.output).read_bytes()
            sizes = write_with_optional_compress(Path(args.output), data, args.pack_zlib, args.pack_zstd)
            print(f"Wrote {args.output} ({len(nodes)} nodes) mode=rgb sizes={sizes}")
        else:
            raise ValueError(f"Unsupported mode: {mode}")
    elif args.command == "batch":
        outdir = args.outdir
        outdir.mkdir(parents=True, exist_ok=True)
        expanded: List[Path] = []
        for p in args.inputs:
            if "*" in str(p):
                expanded.extend(Path(".").glob(str(p)))
            else:
                expanded.append(p)
        summary = []
        for image_path in expanded:
            try:
                image = Image.open(image_path)
            except Exception as exc:
                print(f"Skip {image_path}: {exc}")
                continue
            mode = args.mode
            if mode == "auto":
                mode = guess_mode_from_image(image)
            output_path = outdir / f"{image_path.stem}.bdf"
            img_size = os.path.getsize(image_path) if image_path.exists() else None
            if mode == "binary":
                metadata, nodes, pattern = build_bdd_from_image(image_path, args.order)
                write_bdf(output_path, metadata, nodes, use_varint=True)
                data = output_path.read_bytes()
                sizes = write_with_optional_compress(output_path, data, args.pack_zlib, args.pack_zstd)
                print(f"[batch] {image_path} -> {output_path} nodes={len(nodes)} order={pattern} mode=binary sizes={sizes}")
                summary.append(
                    {
                        "input": str(image_path),
                        "output": str(output_path),
                        "mode": "binary",
                        "nodes": len(nodes),
                        "order_pattern": pattern,
                        "zlib": args.pack_zlib,
                        "zstd": args.pack_zstd,
                        "input_bytes": img_size,
                        "bdf_bytes": sizes.get("bdf_bytes"),
                        "zlib_bytes": sizes.get("zlib_bytes"),
                        "zstd_bytes": sizes.get("zstd_bytes"),
                        **sizes,
                    }
                )
            elif mode == "grayscale":
                metadata, nodes = compress_grayscale(image_path, args.order)
                write_bdf(output_path, metadata, nodes, use_varint=True)
                data = output_path.read_bytes()
                sizes = write_with_optional_compress(output_path, data, args.pack_zlib, args.pack_zstd)
                print(f"[batch] {image_path} -> {output_path} nodes={len(nodes)} mode=grayscale order={metadata.get('order_pattern')} sizes={sizes}")
                summary.append(
                    {
                        "input": str(image_path),
                        "output": str(output_path),
                        "mode": "grayscale",
                        "nodes": len(nodes),
                        "order_pattern": metadata.get("order_pattern"),
                        "zlib": args.pack_zlib,
                        "zstd": args.pack_zstd,
                        "input_bytes": img_size,
                        "bdf_bytes": sizes.get("bdf_bytes"),
                        "zlib_bytes": sizes.get("zlib_bytes"),
                        "zstd_bytes": sizes.get("zstd_bytes"),
                        **sizes,
                    }
                )
            elif mode == "rgb":
                metadata, nodes = compress_rgb(image_path, args.order)
                write_bdf(output_path, metadata, nodes, use_varint=True)
                data = output_path.read_bytes()
                sizes = write_with_optional_compress(output_path, data, args.pack_zlib, args.pack_zstd)
                print(f"[batch] {image_path} -> {output_path} nodes={len(nodes)} mode=rgb sizes={sizes}")
                summary.append(
                    {
                        "input": str(image_path),
                        "output": str(output_path),
                        "mode": "rgb",
                        "nodes": len(nodes),
                        "order_patterns": [p.get("order_pattern") for p in metadata.get("planes", [])],
                        "zlib": args.pack_zlib,
                        "zstd": args.pack_zstd,
                        "input_bytes": img_size,
                        "bdf_bytes": sizes.get("bdf_bytes"),
                        "zlib_bytes": sizes.get("zlib_bytes"),
                        "zstd_bytes": sizes.get("zstd_bytes"),
                        **sizes,
                    }
                )
            else:
                print(f"Unsupported mode for {image_path}: {mode}")
                continue
        if summary:
            (outdir / "batch_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    elif args.command == "decompress":
        metadata, nodes = read_bdf(args.bdf)
        reconstruct_image(metadata, nodes, args.output)
        print(f"Wrote reconstructed image to {args.output}")
    elif args.command == "decompress-batch":
        outdir = args.outdir
        outdir.mkdir(parents=True, exist_ok=True)
        expanded: List[Path] = []
        for p in args.inputs:
            if "*" in str(p):
                expanded.extend(Path(".").glob(str(p)))
            else:
                expanded.append(p)
        for bdf_path in expanded:
            try:
                metadata, nodes = read_bdf(bdf_path)
            except Exception as exc:
                print(f"Skip {bdf_path}: {exc}")
                continue
            output_path = outdir / f"{bdf_path.stem}.png"
            reconstruct_image(metadata, nodes, output_path)
            print(f"[batch-decompress] {bdf_path} -> {output_path} ({metadata.get('type')})")
    elif args.command == "info":
        metadata, nodes = read_bdf(args.bdf)
        print(json.dumps({"metadata": metadata, "nodes": len(nodes)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
