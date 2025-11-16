"""
Optional BDF post-compression benchmark using zlib/zstd (if available).
"""

from __future__ import annotations

import json
import os
import sys
import zlib
from pathlib import Path
from typing import Dict, List

try:
    import zstandard as zstd  # type: ignore
except ImportError:
    zstd = None


ROOT = Path(__file__).resolve().parents[1]
BDF_DIR = ROOT / "data" / "bdf"
REPORT_DIR = ROOT / "reports" / "phase-3" / "step3"


def compress_zlib(data: bytes) -> bytes:
    return zlib.compress(data, level=9)


def compress_zstd(data: bytes) -> bytes:
    if zstd is None:
        raise RuntimeError("zstandard not installed")
    compressor = zstd.ZstdCompressor(level=10, threads=-1)
    return compressor.compress(data)


def bench() -> List[Dict]:
    results = []
    for bdf_path in BDF_DIR.glob("*.bdf"):
        raw = bdf_path.read_bytes()
        zlib_c = compress_zlib(raw)
        entry = {
            "name": bdf_path.name,
            "bdf_bytes": len(raw),
            "zlib_bytes": len(zlib_c),
            "saved_vs_bdf_zlib_pct": (1 - len(zlib_c) / len(raw)) * 100 if len(raw) else 0,
        }
        if zstd is not None:
            zstd_c = compress_zstd(raw)
            entry["zstd_bytes"] = len(zstd_c)
            entry["saved_vs_bdf_zstd_pct"] = (1 - len(zstd_c) / len(raw)) * 100 if len(raw) else 0
        results.append(entry)
    return results


def run() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    results = bench()
    (REPORT_DIR / "bdf_post_compress.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    for row in results:
        zstd_info = ""
        if "zstd_bytes" in row:
            zstd_info = f", zstd {row['zstd_bytes']}B (-{row['saved_vs_bdf_zstd_pct']:.1f}%)"
        print(
            f"{row['name']}: bdf {row['bdf_bytes']}B, "
            f"zlib {row['zlib_bytes']}B (-{row['saved_vs_bdf_zlib_pct']:.1f}%)"
            f"{zstd_info}"
        )


if __name__ == "__main__":
    run()
