# Phase 4 Step 1 — 变量重排启发式初探

在 Phase 1 的 01 图像上对三种变量顺序进行了基线评估：

1. `x-first`：所有 x 位优先，再遍历 y 位。
2. `y-first`
3. `interleaved`：x、y 位交替（x4, y4, x3, y3,...），模拟更“空间局部”的分裂方式。

运行脚本：

```powershell
python scripts/phase4_reordering.py
```

输出：

- `reports/phase-4/step1/reordering.json`
- 每个样例的节点/时间柱状图 (`*_nodes.png`, `*_time.png`)

## 结果摘要

| 样例 | x-first 节点 | y-first 节点 | interleaved 节点 | 最优策略 | 时间 (ms) 变化 |
| --- | --- | --- | --- | --- | --- |
| chessboard | 5 | 5 | 5 | 任意 | 差异 < 0.2 ms |
| diamond | 147 | 147 | **75** | interleaved | 与 x-first 相比构建时间略降 (~0.39→0.35 ms) |
| block_bdd | **44** | 56 | 105 | x-first | interleaved 反而放大节点 |

## 观察

1. **结构决定最佳策略**：棋盘高度规则，三种顺序等价；菱形存在强烈对角线结构，交错顺序显著降低节点；块状“BDD” 文本在 x 方向延展更多，因此 x-first 最优。
2. **计算代价与节点数相关**：节点越少的策略，构建时间略低；但差异主要在 10^-3 秒量级，提示重排开销对小图可忽略，未来对大图才需重点优化。
3. **下一步方向**：在此启发式基础上，可实现自动试验（例如先跑 interleaved 与 x-first，看哪种更小）或引入动态重排（sifting）算法；还可扩展到灰度/RGB bit-plane。

该步骤为 Phase 4 的“优化与研究”奠定了实验框架，后续可继续添加更多顺序或在构建过程中执行局部重排。
