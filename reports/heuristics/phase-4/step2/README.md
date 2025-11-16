# Phase 4 Step 2 — 灰度 bit-plane 的变量重排

在 Phase 2 的灰度样例（gradient、concentric）上测试 x-first / y-first / interleaved 三种顺序，统计 8 个 bit-plane 的节点总数与构建时间。

运行：

```powershell
python scripts/phase4_grayscale_reordering.py
```

输出：

- `reports/phase-4/step2/grayscale_reordering.json`
- `gradient_*`, `concentric_*` 节点与时间柱状图

## 结果摘要

| 样例 | x-first 节点 | y-first 节点 | interleaved 节点 | 最优策略 | 时间 (ms) |
| --- | --- | --- | --- | --- | --- |
| gradient | 1484 | 1484 | **311** | interleaved | 15.6 -> **14.7** |
| concentric | 4332 | 4332 | 5720 | x-first / y-first | 76.5 -> 66.4 |

观察：

1. **交错对梯度图非常有效**：沿对角线的梯度与 Phase 1 的 diamond 类似，交错顺序显著减少节点（-79%）并带来轻微时间节省。
2. **同心圆不适合交错**：因为 x/y 都具有强耦合，交错反而导致节点更多，说明 heuristics 需按图像特征选择，避免“一刀切”。
3. **启发式策略**：可采用“先试 interleaved，若节点未降低则回退 x-first”的自动机制；或引入简单的图像特征（如检测对角梯度 vs. 放射图案）决定顺序。

该实验将 Phase 4 的变量优化扩展到多 bit-plane，继续验证不同结构下的顺序偏好。
