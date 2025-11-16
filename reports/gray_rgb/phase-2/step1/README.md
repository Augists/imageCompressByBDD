# Phase 2 Step 1 — 灰度 / RGB 样例与 bit-plane 可视化

目标：为 Phase 2 的 bit-plane 模型实验准备可复现的灰度与 RGB 测试图，并输出每个图像的 bit-plane/通道可视化，帮助设计变量顺序与 BDD 构建策略。

## 生成方式

```powershell
python scripts/phase2_prepare_samples.py
```

脚本会在 `data/phase-2/` 下生成：

- `grayscale/gradient.png`：64×64 斜向渐变。
- `grayscale/concentric.png`：96×96 同心圆亮度分布。
- `rgb/rgb_blocks.png`：多色矩形与亮/暗区域组合。
- `rgb/rgb_rings.png`：彩色环叠合亮色内芯。
- `metadata.json`：记录每幅图的路径、尺寸、类型，供后续 BDD / bit-plane 构建脚本引用。

可视化输出位于 `reports/phase-2/step1/`：

- `*_bitplanes.png`（灰度）：8 个 bit-plane 的放大 mosaics，标注 bit 编号。
- `rgb_*_bitplanes.png`：R/G/B 三行 × 8 列的 bit-plane 网格，展示各通道特征分布。

## 观察与用途

1. **渐变 vs. 同心圆**：高位 bit-plane 保留大块结构，低位呈现噪点；有助于讨论以 bit 优先 vs. 坐标优先的变量顺序。
2. **RGB 示例**：不同通道的高位 plane 分布差异明显，便于实验「按 channel 分组」与「交错 bits」对 BDD 节点数的影响。
3. **数据可复现**：运行脚本即可重新生成样例和可视化，为后续 Phase 2 步骤（变量顺序实验、端到端压缩）提供一致输入。
