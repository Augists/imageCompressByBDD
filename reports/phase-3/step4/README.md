# Phase 3 Step 4 — BDF CLI 工具

`scripts/bdf_cli.py` 在 PNG 与 BDF 之间互转、查看元数据，并支持自动变量顺序、批处理以及可选 zlib 打包。

## 常用命令

```powershell
# 1. 压缩 PNG -> BDF（自动判断模式与变量顺序）
python scripts/bdf_cli.py compress data/phase-1/samples/chessboard.png data/bdf/chessboard_cli.bdf --mode auto

# 灰度 / RGB 压缩（auto 判别或显式指定）
python scripts/bdf_cli.py compress data/phase-2/grayscale/gradient.png data/bdf/gradient_cli.bdf --mode auto
python scripts/bdf_cli.py compress data/phase-2/rgb/rgb_blocks.png data/bdf/rgb_blocks_cli.bdf --mode auto

# 指定顺序：--order x-first / y-first / interleaved / auto (默认)
python scripts/bdf_cli.py compress data/phase-1/samples/diamond.png data/bdf/diamond_cli.bdf --order auto

# 可选打包：--pack-zlib 会额外生成 .zlib 文件

# 2. 查看 BDF 元数据
python scripts/bdf_cli.py info data/bdf/chessboard_cli.bdf

# 3. 从 BDF 还原 PNG（支持 binary / grayscale / RGB）
python scripts/bdf_cli.py decompress data/bdf/gradient_grayscale.bdf reports/phase-3/step4/gradient_cli.png
python scripts/bdf_cli.py decompress data/bdf/rgb_blocks_rgb.bdf reports/phase-3/step4/rgb_blocks_cli.png

# 4. 批量压缩 / 批量解压
python scripts/bdf_cli.py batch data/phase-1/samples/*.png --outdir data/bdf/batch --order auto --mode auto --pack-zlib [--pack-zstd]
python scripts/bdf_cli.py decompress-batch data/bdf/*.bdf --outdir reports/phase-3/step4/decoded
```

## 说明

- `compress`：自动检测图像模式（二值/灰度/RGB），可指定或自动变量顺序；输出 BDF（varint 节点表），可选 `--pack-zlib`/`--pack-zstd` 额外生成压缩文件。
- `info`：查看 metadata 与节点数量。
- `decompress`：按 metadata 的 `type` 和 `planes` 重建 PNG，验证 round-trip。
- `batch` / `decompress-batch`：批量时自动识别模式与顺序，批量压缩会写 `batch_summary.json`，记录输入大小、节点数、顺序、BDF/zlib/zstd 体积等。

示例输出（重建 PNG、批量摘要等）位于 `reports/phase-3/step4/`。结合 `reports/phase-3/step3/bdf_post_compress.json` 可了解 zlib 对 BDF 体积的进一步压缩比例。
