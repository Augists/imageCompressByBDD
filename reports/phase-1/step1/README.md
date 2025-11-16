# Phase 1 Step 1 — Data Prep & Variable Mapping

本阶段输出：

1. **01 测试图像**：保存在 `data/phase-1/samples/`
   - `chessboard.png`：8×8 棋盘纹理放大
   - `diamond.png`：菱形填充图案
   - `block_bdd.png`：块状 “BDD” 文字
2. **可视化网格**：`reports/phase-1/step1/*_grid.png` 展示放大网格与像素取值。
3. **变量顺序示意**：`reports/phase-1/step1/*_variable_order.png` 用方块展示 x/y 比特位的编码顺序 (MSB→LSB)。
4. **元数据**：`data/phase-1/samples/metadata.json` 记录尺寸、比特位数量以及对应可视化文件路径，供后续 BDD 构建与报告引用。

## 如何再生成

```powershell
python scripts/phase1_generate_samples.py
```

脚本会自动创建 / 更新数据与可视化文件，确保 Phase 1 Step 1 的输入工件一致可复现。后续步骤将基于这些图像进入 BDD 构建与压缩流程。***
