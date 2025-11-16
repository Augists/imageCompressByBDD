# Phase 3 Step 3 — BDF vs. JSON/PNG 体积对比（含 varint 节点表）

比较 `.bdf` 与原始 JSON/PNG 的体积，评估格式紧凑性。最新的 BDF 已开启节点表 varint/delta 编码（`FLAG_VARINT`），数据位于：
- `reports/phase-3/step3/size_comparison.json`（旧定长记录）
- `reports/phase-3/step3/size_comparison_varint.json`（varint 版本）
- `reports/phase-3/step3/bdf_post_compress.json`（在 varint 基础上再用 zlib，若需进一步压缩）

## 生成
```powershell
python scripts/phase3_export_bdf.py              # 重新导出 BDF（默认使用 varint）
python -c "...写 size_comparison_varint.json"    # 已执行，文件就绪
```

## 结果（varint）

| 样例 | PNG (B) | JSON (B) | BDF-varint (B) | BDF / JSON | 说明 |
| --- | --- | --- | --- | --- | --- |
| chessboard | 80 | 342 | 212 | 0.62× | 高规则性，表头占主导。 |
| block_bdd | 137 | 2,158 | 380 | 0.18× | 节点少，varint 收益明显。 |
| diamond | 231 | 3,589 | 502 | 0.14× | interleaved 顺序后节点少。 |
| gradient_grayscale | 107 | 15,411 | 1,628 | 0.11× | 交错顺序后节点 311。 |
| concentric_grayscale | 1,855 | 213,558 | 22,332 | 0.10× | 节点多但 varint 仍显著压缩。 |
| rgb_blocks_rgb | 247 | 13,484 | 1,744 | 0.13× | 三通道重复度高。 |
| rgb_rings_rgb | 1,113 | 312,739 | 30,793 | 0.10× | 通道细节大，BDF 仍远小于 JSON。 |

## 结论
1. 节点表 varint/delta 编码让 BDF 进一步缩小到 JSON 的约 10–60%，对节点稀少的案例尤为明显。
2. PNG 仍更小（有专用图像编码），但 BDF 关注结构化可解码性；若需要更小，`bdf_post_compress.json` 显示在 varint 基础上用 zlib 还能再缩 ~25–87%。
3. `size_comparison_varint.json` 与 `size_comparison.json` 可并排对比，量化 varint 收益；`bdf_post_compress.json` 供评估额外通用压缩的潜力。

## 真实样例（real_world_summary.json）

对 Lenna 灰度、色条、Lenna 彩色进行压缩，记录在 `real_world_summary.json`，并生成可视化 `real_world_sizes.png`：

| 样例 | 模式 | 输入 PNG | BDF (varint) | BDF+zlib | 顺序 | 节点 |
| --- | --- | --- | --- | --- | --- | --- |
| lenna_gray | 灰度 256×256 | 38.7 KB | 341 KB | 203 KB | interleaved | 49,342 |
| colorbars | RGB 350×200 | 689 B | 5.3 KB | 2.8 KB | y/x/y | 792 |
| lenna | RGB 512×512 | 463 KB | 4.1 MB | 2.3 MB | interleaved | 546,843 |

图表：`reports/phase-3/step3/real_world_sizes.png`（对数坐标展示 PNG vs BDF vs BDF+zlib）。

BDF 仍显著大于 PNG（PNG 是专用图像编码），但 varint + zlib 相比原始 JSON 大幅降低存储；这些基准可用于后续探索更强的结构压缩或动态重排。
