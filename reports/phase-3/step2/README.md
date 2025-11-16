# Phase 3 Step 2 — BDF 读写工具与样例

依据 Phase 3 Step 1 的格式草案，编写了 `scripts/bdf_format.py`（读写 API）与 `scripts/phase3_export_bdf.py`（将现有 JSON 输出批量转换为 `.bdf`），并生成了首批样例文件。

## 如何使用

```powershell
python scripts/phase3_export_bdf.py
```

- 自动遍历 `data/phase-1/compressed/` 与 `data/phase-2/compressed/` 中的 JSON，写入 `data/bdf/*.bdf`。
- `scripts/bdf_format.py` 提供 `write_bdf(path, metadata, nodes)` 与 `read_bdf(path)`，后续 CLI/SDK 可直接复用。

## 格式要点回顾

- 头部：`BDF1` 魔数 + 版本 + flags + metadata/node section 长度。
- metadata：暂以 UTF-8 JSON 表示，包含 `width/height/type/variable_order`、各 bit-plane 或通道平面的 root ID 等。
- node section：以定长记录存储 `id/low/high/level`，终端节点固定为 0/1，可以不写入或留在表中（当前实现保留）。

## 生成样例（`data/bdf/`）

| 文件 | 大小 (bytes) | 来源 | 备注 |
| --- | --- | --- | --- |
| `chessboard.bdf` | 272 | Phase 1 01 图 | 5 个节点，metadata 中记录单一 root。 |
| `block_bdd.bdf` | 908 | Phase 1 | “BDD” 文本，结构性强。 |
| `gradient_grayscale.bdf` | 24 KB | Phase 2 灰度 | 含 8 个 bit-plane roots。 |
| `rgb_rings_rgb.bdf` | 103 KB | Phase 2 RGB | 3 个通道，每通道 8 个 root。 |

通过 `python -c "from scripts.bdf_format import read_bdf; read_bdf('data/bdf/chessboard.bdf')"` 可验证 round-trip。下一步将比较 `.bdf` 与 JSON/PNG 体积、并在 CLI/SDK 中集成该格式。
