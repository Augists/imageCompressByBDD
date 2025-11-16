# 代码结构与功能入口

## 核心库
- `src/bdd/core.py`：ROBDD 构建与变量顺序辅助。
- `src/bdd/serialize.py`：BDF 读写（含 varint 节点表）。

## 功能脚本（推荐入口）
- `scripts/compress_binary.py`：二值图像压缩与可视化（自动变量顺序）。
- `scripts/compress_gray_rgb.py`：灰度 / RGB bit-plane 压缩与可视化（自动变量顺序）。
- `scripts/export_bdf.py`：批量将已有 JSON 输出转换为 BDF。
- `scripts/heuristics_binary.py`：二值变量顺序实验（x-first / y-first / interleaved）。
- `scripts/heuristics_grayscale.py`：灰度 bit-plane 变量顺序实验。
- `scripts/auto_order_report.py`：自动顺序推荐报告生成。
- `scripts/bdf_cli.py`：CLI 主工具（压缩/解压/批处理，支持 zlib/zstd）。

## Legacy（历史 phase 脚本）
- 位于 `scripts/legacy/`，保留原 phase1/2/3/4 脚本及旧的 `bdf_format.py`，便于兼容与参考。推荐优先使用上述功能化入口。

## 数据与报告
- `data/`：样例、真实图、BDF 产物（含 varint 及可选 zlib/zstd）。
- `reports/`：阶段报告、指标与图表（baseline、gray/RGB、格式、启发式等）。

## 兼容性
- 旧的 `phase*_*.py` 脚本仍保留，可逐步迁移到上述入口。推荐优先使用 `scripts/` 下功能化命名的入口以减少混淆。
