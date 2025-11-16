# Phase 4 Step 3 — 自动变量顺序推荐

在前两步的手动实验基础上，提供了 `scripts/phase4_auto_order.py`，对 Phase 1（01 图）和 Phase 2（灰度）样例分别尝试 x-first / y-first / interleaved 并自动推荐节点最少（若相同则耗时最小）的顺序。

运行：

```powershell
python scripts/phase4_auto_order.py
```

输出 `reports/phase-4/step3/auto_order.json`，示例：

```json
{
  "name": "diamond",
  "type": "binary",
  "recommendation": {"pattern": "interleaved", "nodes": 75, "time": 0.00183},
  "candidates": [...]
}
```

结果总结：

| 样例 | 推荐顺序 | 节点 (推荐 vs. 次优) | 备注 |
| --- | --- | --- | --- |
| chessboard | y-first (与其他等价) | 5 vs. 5 | 取耗时最低的顺序。 |
| diamond | interleaved | **75 vs. 147** | 交错显著压缩节点。 |
| block_bdd | x-first | **44 vs. 56/105** | 横向笔画更适合 x 优先。 |
| gradient (灰度) | interleaved | **311 vs. 1484** | 对角梯度受益明显。 |
| concentric (灰度) | y-first | 4332 vs. 4332/5720 | y-first 速度更快，节点与 x-first 相同。 |

用途：

- 可将 `recommendation.pattern` 作为 Phase 1/2 构建器的默认变量顺序（避免手动检查）。
- 若压缩脚本收到 `--auto-order` 参数，可先调用此模块快速评估 2~3 种顺序，再选择节点最少的结果。
- 为后续更先进的动态重排或学习型策略提供初始数据集。
