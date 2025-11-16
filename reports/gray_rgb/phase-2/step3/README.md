# Phase 2 Step 3 — 灰度 / RGB 端到端压缩与误差可视化

对 Phase 2 样例的每个 bit-plane 构建 BDD，序列化并解码验证，同时记录 PNG/JSON 字节、节点数等指标。脚本现支持自动变量顺序（x-first / y-first / interleaved），选择结果见 `reports/phase-2/step3/order_choices.json`。

## 运行方式

```powershell
python scripts/phase2_compress.py
```

输出：
- `data/phase-2/compressed/*.json`：灰度 (`*_grayscale.json`) 记录各 bit-plane 的 BDD；RGB (`*_rgb.json`) 记录每个通道 8 个 bit-plane 的节点。
- `reports/phase-2/step3/*_comparison.png`：原图 / 解码 / 差异三联图，差异面板为全黑表示逐像素一致。
- `reports/phase-2/step3/metrics.json`：PNG 与 JSON 字节、节点数、以及自动选取的变量顺序。

## 指标概览

| 样例 | 类型 | PNG (B) | BDD JSON (B) | 非终结节点 | 非终结节点 / 像素 | 备注 |
| --- | --- | --- | --- | --- | --- | --- |
| gradient | 灰度 | 107 | **15,411** | 311 | 7.6% | 自动选择 interleaved，节点从 1,484 降到 311。 |
| concentric | 灰度 | 1,855 | 213,558 | 4,316 | 46.8% | x-first 与 y-first 节点相同，脚本选 x-first。 |
| rgb_blocks | RGB | 247 | 13,484 | 178 | 1.95% | 三个通道均选 x-first。 |
| rgb_rings | RGB | 1,113 | 312,739 | 6,392 | 69.3% | 彩色环仍产生大量节点。 |

说明：
1. 可视化确认压缩 → 解码完全无损。
2. 自动顺序对梯度类图像帮助极大；对同心圆则更适合保持坐标优先。
3. JSON 仍比 PNG 大（因包含结构化节点表），但 BDF 格式已在 Phase 3 中实现。

> 顺序记录：`reports/phase-2/step3/order_choices.json`

这些数据为 Phase 2 Step 4（性能分析）和 Phase 3 的 BDF 对比提供了更合理的起点。
