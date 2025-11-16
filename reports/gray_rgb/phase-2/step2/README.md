# Phase 2 Step 2 — 变量顺序对 BDD 节点数的影响

本阶段使用 `scripts/phase2_variable_order.py` 对 Phase 2 样例分别应用多种变量顺序，测量 ROBDD 节点数量，并可视化对比图表，探索在灰度 / RGB 场景下 “bit 优先” 与 “坐标优先” 等策略的差异。

## 运行方式

```powershell
python scripts/phase2_variable_order.py
```

输出：

- `reports/phase-2/step2/results.json`：记录每个样例在不同顺序下的节点数。
- `*_orders.png`：柱状图直观对比各顺序对节点数量的影响。

## 关键发现

| 样例 | 顺序 | 节点数 | 观察 |
| --- | --- | --- | --- |
| gradient (灰度) | bit-xy | 456 | 先枚举 bit 再进坐标，导致高位 plane 重复探索，节点多。 |
| gradient | xy-bit | 267 | 先按照坐标划分，再进入 bit-plane，充分共享相邻像素，节点减少 ~41%。 |
| concentric (灰度) | bit-xy | 676 | 同心圆包含大量低位变化，bit-first 更不利。 |
| concentric | xy-bit | 238 | 坐标优先可共享整圈结构，节点下降 ~65%。 |
| rgb_blocks | channel-bit-xy vs bit-channel-xy | 均 34 | 该图颜色块大、通道间独立，通道/bit 顺序影响不明显。 |
| rgb_rings | channel-bit-xy vs bit-channel-xy | 均 37 | 彩色环同样对通道顺序不敏感；更复杂图像需进一步实验。 |

`gradient_orders.png`、`concentric_orders.png`、`rgb_*_orders.png` 中的柱状图展示了上述差异。灰度样例表明：在高空间相关性图像上，先按坐标再展开 bit-plane 能显著减少节点数。RGB 样例初步结果差异不大，后续将换用纹理更细/通道耦合更强的图像，继续测试 channel/bit 交错策略。

这些结论为 Phase 2 Step 3 的端到端压缩实现提供指导，可优先选择在空间坐标上二分、再展开 bit-plane 的变量顺序，以降低 ROBDD 节点规模。
