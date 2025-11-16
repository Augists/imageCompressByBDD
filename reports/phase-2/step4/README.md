# Phase 2 Step 4 — 性能与可扩展性分析

目标：测量在 “坐标优先” 顺序下，为灰度图的每个 bit-plane 构建 BDD 所需的时间与节点规模，初步评估随分辨率增长的可扩展性。

## 运行方式

```powershell
python scripts/phase2_performance.py
```

脚本会读取 Phase 2 样例的元数据，对每个灰度图的 8 个 bit-plane 依次执行 BDD 构建并累积时间 / 节点量，输出：

- `reports/phase-2/step4/performance.json`
- `build_time.png`：像素数量 vs. 构建总时间的折线图。
- `nodes_vs_size.png`：像素数量 vs. 总节点数（bit-plane 节点总和）的折线图。

## 主要观察

- **时间增长**：`build_time.png` 显示在当前样例（64×64、96×96）下，构建时间仍处于毫秒级，但同心圆图像的非线性结构让时间约为渐变图的 5 倍。说明节点共享程度直接影响构建时间。
- **节点规模**：`nodes_vs_size.png` 中，像素翻倍时总节点数增加更快，尤其是结构复杂的 concentric。进一步扩大分辨率或引入更多细节时，需要考虑 bit-plane 策略与变量重排以控制节点增长。
- **基准数据**：`performance.json` 可作为后续优化或 C++/Rust 版本的对照。将来引入缓存、批量构建、并行等优化后，可与该基准进行比较。

下一步可以进入 Phase 3 的 BDD I/O 格式设计，或在 Phase 2 中尝试更大图像 / 更多顺序策略来扩充性能曲线。
