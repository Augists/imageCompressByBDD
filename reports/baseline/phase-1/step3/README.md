# Phase 1 Step 3 — 压缩 / 解码验证与压缩率度量

本阶段将 Phase 1 的 01 图像转换为 BDD，验证解码正确性并记录压缩指标。脚本已整合 **自动变量顺序**（尝试 x-first / y-first / interleaved，选择节点最少的方案），对应选择记录在 `reports/phase-1/step3/order_choices.json`。

## 运行方式

```powershell
python scripts/phase1_compress.py
```

输出内容：
- `data/phase-1/compressed/*.json`：包含尺寸、变量顺序、节点表与根节点。
- `reports/phase-1/step3/*_comparison.png`：原图、BDD 解码图、差异热图（红色）三联图，差异为全黑表示完全无损。
- `reports/phase-1/step3/metrics.json`：记录节点数、PNG/JSON 字节、以及自动选择的变量顺序。

## 指标概览

| 样例 | PNG (B) | BDD JSON (B) | Size Ratio (JSON / PNG) | 非终结节点 / 像素 | 备注 |
| --- | --- | --- | --- | --- | --- |
| chessboard | 80 | 342 | 4.28× | 0.49% | 任意顺序等价，自动选择 x-first。 |
| block_bdd | 137 | 2,158 | 15.75× | 1.91% | x-first 最优，捕捉重复笔画。 |
| diamond | 231 | **3,589** | **15.54×** | 4.9% | 自动选择 interleaved，节点减半（原来 147→75）。 |

说明：
1. `*_comparison.png` 的差异面板全黑，证明压缩/解码完全无损。
2. 节点数远少于像素数，表明 BDD 能利用空间结构共享。
3. JSON 仍大于 PNG（因包含结构化元数据）；Phase 3 的 BDF 格式将进一步压缩。

> 变量顺序记录：`reports/phase-1/step3/order_choices.json`

这些可视化和指标为 Phase 2 的灰度/RGB 扩展及后续格式优化提供了基准。
