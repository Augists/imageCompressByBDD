# imageCompressByBDD

利用 BDD（Binary Decision Diagram）对图像像素进行逻辑建模，通过节点共享与去重实现压缩，覆盖 01、灰度、RGB 场景，并附带可视化与序列化工具链。

## 项目愿景
- 在空间连续性强的图像上验证 BDD 的压缩能力，与传统算法形成互补。
- 提供端到端流程：图像 → BDD → 压缩文件（含 BDF）→ 可视化分析 → 反解压。
- 每个阶段产出可视化（图像/曲线/表格），确保正确性与收益直观可见。

## 阶段划分与任务

### 阶段 1：01 图像基线
1. 数据与变量映射：棋盘、几何形状、文字等 01 测试图，定义 x/y 变量顺序。
2. 构建与化简 BDD：节点共享、层次化简，输出节点指标。
3. 压缩/解码与压缩率评估：序列化、逐像素验收、与 PNG/RLE 对比。
4. 基准报告：节点数随尺寸/复杂度变化的趋势。

### 阶段 2：灰度 / RGB 扩展
1. 按位拆分与多通道建模（bit-plane）。
2. 变量顺序与节点优化实验（bit-first vs 坐标优先等）。
3. 端到端压缩、解压与质量验证（误差热图、与 PNG/JPEG/WebP 对比）。
4. 性能与可扩展性分析（构建/解码时间、内存随分辨率变化）。

### 阶段 3：BDD I/O、格式与工具化
1. 格式设计：节点表、终端值、变量序与元数据。
2. 序列化/反序列化实现与验证（BDF）。
3. CLI / SDK 工具（批处理压缩、统计报告）。
4. 对比实验（PNG/JPEG/WebP/ZIP）。

### 阶段 4（优化与探索）
1. 变量重排启发式、自动顺序选择。
2. 进一步优化（可选：动态重排、混合方案）。

## 验证与追踪
- 每个步骤提供 notebook/脚本与可视化证据。
- `reports/phase-*/` 存放实验、原图与对比数据；`data/` 存放示例与压缩产物。

## 执行进度
- ✅ Phase 1 Step 1：`reports/phase-1/step1/README.md`
- ✅ Phase 1 Step 2：`reports/phase-1/step2/README.md`
- ✅ Phase 1 Step 3（自动顺序、压缩评估）：`reports/phase-1/step3/README.md`
- ✅ Phase 1 Step 4：`reports/phase-1/step4/README.md`
- ✅ Phase 2 Step 1：`reports/phase-2/step1/README.md`
- ✅ Phase 2 Step 2：`reports/phase-2/step2/README.md`
- ✅ Phase 2 Step 3（自动顺序、端到端解码）：`reports/phase-2/step3/README.md`
- ✅ Phase 2 Step 4：`reports/phase-2/step4/README.md`
- ✅ Phase 3 Step 1（格式草案）：`docs/bdd_format.md`
- ✅ Phase 3 Step 2（BDF 读写与样例）：`reports/phase-3/step2/README.md`
- ✅ Phase 3 Step 3（BDF vs PNG/JSON，含 varint 节点表）：`reports/phase-3/step3/README.md`
- ✅ Phase 3 Step 4（BDF CLI 工具，含批处理、auto/order、可选 zlib/zstd）：`reports/phase-3/step4/README.md`
- ✅ Phase 4 Step 1（变量重排启发式）：`reports/phase-4/step1/README.md`
- ✅ Phase 4 Step 2（灰度 bit-plane 重排）：`reports/phase-4/step2/README.md`
- ✅ Phase 4 Step 3（自动顺序推荐）：`reports/phase-4/step3/README.md`
- ⏳ 后续优化与探索：按需推进。

## 结果解读（真实样例）
- 我们做了什么：用 CLI 的自动顺序（x/y/interleaved）和 varint 节点表压缩真实灰度/彩色图（Lenna 256×256 灰度、Lenna 512×512 彩色、彩条 RGB），并在 BDF 基础上再选用 zlib/zstd 进行二次压缩。生成的 BDF/压缩文件可在 `data/bdf/real/` 查看。
- 编码方式：每个 bit-plane（灰度）或通道内的 bit-plane（RGB）构建 BDD，节点表使用 varint；终端固定 0/1；元数据记录尺寸、顺序、根节点。`--pack-zlib/--pack-zstd` 会在 BDF 旁生成额外压缩文件。
- 结果（核心数据见 `reports/phase-3/step3/real_world_summary.json`，图像见下方）：
  - Lenna 灰度：PNG 38.7 KB → BDF 341 KB → BDF+zlib 203 KB（nodes 49,342，顺序 interleaved）。
  - 彩条 RGB：PNG 689 B → BDF 5.3 KB → BDF+zlib 2.8 KB（nodes 792，顺序 y/x/y）。
  - Lenna RGB：PNG 463 KB → BDF 4.1 MB → BDF+zlib 2.3 MB（nodes 546,843，顺序 interleaved）。

![Real world size comparison](reports/phase-3/step3/real_world_sizes.png)

- 结论：当前 BDF（无损、结构化表示）在真实图上体积仍大于 PNG，但比原始 JSON 节点表小很多；叠加 zlib/zstd 可再降 25–80%。结构重复越强（如彩条），BDF 越接近 PNG；纹理复杂的彩色图需要更强的变量重排、动态重排或近似压缩才能进一步缩小。
