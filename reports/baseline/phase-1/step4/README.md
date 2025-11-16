# Phase 1 Step 4 — 基准报告与趋势可视化

本阶段聚合 Step 2/Step 3 的指标，生成节点密度与文件体积对比图，展示 BDD 压缩在不同复杂度图像上的表现趋势。

## 运行方式

```powershell
python scripts/phase1_report.py
```

输出目录 `reports/phase-1/step4/`：

- `node_density.png`：以百分比展示非终结节点占像素数的比例，可直观看到棋盘 << 块状文本 << 菱形的增长趋势。
- `file_ratio.png`：BDD JSON 文件与原 PNG 文件字节比，说明目前 JSON 仍显著大于 PNG，需要 Phase 3 的格式优化。
- `summary.json`：整合三幅图的分辨率、节点数、节点百分比、字节数等关键指标。

## 观察结论

1. **节点规模与图像复杂度**  
   - `node_density.png` 显示 chessboard 的节点仅 ~0.3%，block_bdd ~1.8%，diamond ~9.6%。越规则的图像，BDD 收敛越快。
2. **文件大小现状**  
   - `file_ratio.png` 的柱状图全部 > 1，最高的 diamond 达到 ~30x。虽然节点共享明显，但 JSON 元信息让体积偏大，印证了后续需要自定义二进制格式或与压缩器结合。
3. **基准数据沉淀**  
   - `summary.json` 为 Phase 2/3 的改进提供 baseline，可用于比较灰度/RGB 或新编码格式的收益。

该阶段完成后，Phase 1 的 4 个步骤已有完整的可视化证据，下一步可以进入 Phase 2 的 bit-plane 建模实验。
