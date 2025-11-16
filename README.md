# imageCompressByBDD

BDD-based (ROBDD) image representation and compression for binary, grayscale, and RGB images. Includes visualizations, BDF serialization, and a CLI/batch pipeline.

## Goals
- Demonstrate how node sharing in BDDs captures spatial regularity in images.
- End-to-end flow with visuals at every stage: image -> BDD -> BDF (varint) -> optional zlib/zstd packing -> decode/compare.
- Benchmark against simple baselines (JSON, PNG) to understand when the approach helps or hurts.

## How it works
1) Map pixels to Boolean variables (binary: 1 bit; grayscale/RGB: bit-planes).  
2) Choose an order (auto heuristics: interleaved for RGB, y/x for checker-ish patterns) and build a reduced ordered BDD (ROBDD).  
3) Serialize to BDF: header + unique node table (varint encoding; optional packing flags).  
4) Optionally post-compress BDF with zlib/zstd.  
5) Decode: reconstruct BDD -> traverse -> image; compare sizes/metrics and save plots/tables.

## Current results (real images)
- Data and chart: `reports/format/phase-3/step3/real_world_summary.json`, `reports/format/phase-3/step3/real_world_sizes.png`.
- Lenna gray 256x256: PNG 38.7 KB -> BDF 341 KB -> BDF+zlib 203 KB (49,342 nodes, interleaved order).
- Color bars RGB: PNG 689 B -> BDF 5.3 KB -> BDF+zlib 2.8 KB (792 nodes, y/x/y order).
- Lenna RGB 512x512: PNG 463 KB -> BDF 4.1 MB -> BDF+zlib 2.3 MB (546,843 nodes, interleaved order).
- Takeaway: BDF is a structural, lossless form; it is larger than PNG but far smaller than raw JSON. Post zlib/zstd trims another 25–80%. Simple/regular patterns get closer to PNG; complex RGB needs better dynamic ordering or lossy modes to compete.

## Repo layout
- Core: `src/bdd/core.py` (ROBDD build, variable ordering), `src/bdd/serialize.py` (BDF read/write, varint tables).
- CLI/entry: `scripts/bdf_cli.py` (compress/decompress/batch, optional zlib/zstd); helpers `scripts/compress_binary.py`, `scripts/compress_gray_rgb.py`, `scripts/export_bdf.py`, `scripts/heuristics_binary.py`, `scripts/heuristics_grayscale.py`, `scripts/auto_order_report.py`.
- Data: `data/samples/phase-1/`, `data/samples/phase-2/`, real images in `data/real/`, generated BDFs in `data/bdf/`.
- Reports/visuals: `reports/baseline/phase-1/`, `reports/gray_rgb/phase-2/`, `reports/format/phase-3/`, `reports/heuristics/phase-4/`.
- Legacy scripts preserved in `scripts/legacy/` (original phase* flow); see `docs/structure.md`.
- Docs: `docs/structure.md` (layout/how to run), `docs/bdd_format.md` (BDF spec).

## Quick start
- Binary sample: `python scripts/compress_binary.py` (views land in `reports/baseline/phase-1/step3/`).
- Grayscale/RGB sample: `python scripts/compress_gray_rgb.py` (reports in `reports/gray_rgb/phase-2/step3/`).
- CLI help: `python scripts/bdf_cli.py --help`.
- Ordering experiments: `python scripts/heuristics_binary.py` and `python scripts/heuristics_grayscale.py`.

## Visuals and reports
- Real-world sizes chart: `reports/format/phase-3/step3/real_world_sizes.png`.
- Post-compression table (zlib/zstd): `reports/format/phase-3/step3/bdf_post_compress.json`.
- Phase walkthroughs: see per-phase README files under each `reports/.../step*/`.
