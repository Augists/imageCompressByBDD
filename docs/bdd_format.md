# BDD Compact Format (Draft v0.1)

Phase 3 Step 1 的目标是定义一个可扩展、紧凑且跨语言友好的 BDD 序列化格式，为后续的读写实现、CLI 工具和跨阶段对比提供基准。以下为初始设计草案。

## 设计目标

1. **紧凑**：相较 JSON，减少键名冗余，通过二进制结构 / 表格编码压缩节点表。
2. **自描述**：包含必要的元数据（尺寸、通道数、bit-plane 顺序等），无需外部上下文即可解码。
3. **可扩展**：通过版本号、特性位或 TLV (type-length-value) 机制，便于将来增加压缩参数或统计信息。
4. **跨语言友好**：使用小端编码、结构化对齐，方便在 Python/C++/Rust 等环境实现。

## 整体结构

```
| magic (4 bytes) | version (u16) | flags (u16) |
| meta_length (u32) | node_section_length (u32) | checksum (u32, 可选) |
| metadata (CBOR/JSON/MsgPack 等) |
| node section (binary table) |
```

- **magic**：`b"BDF1"` 表示“BDD Format v1”。
- **version**：当前 `0x0001`。
- **flags**：按位表示是否包含通道/bit-plane、多根节点等特性。
- **meta_length / node_section_length**：方便直接跳读两个部分。
- **checksum**：可选 CRC32，主要用于快速校验节点表完整性。

## metadata 内容

建议使用 `CBOR` 或 `MessagePack`，兼顾紧凑与解析便利。字段示例：

```json
{
  "width": 96,
  "height": 96,
  "type": "rgb",        // "binary" / "grayscale" / "rgb"
  "planes": [
    {"name": "R", "bit": 0, "root": 12},
    {"name": "R", "bit": 1, "root": 34},
    ...
  ],
  "variable_order": ["x6", "x5", "x4", ... , "y0"],
  "compression": {
    "method": "raw"     // 将来可扩展为 "huffman", "delta" 等
  }
}
```

- **planes**：列出每个 bit-plane 对应的根节点 ID，支持多通道。二值图像可以只列一个 plane。
- **variable_order**：当前实现采用固定顺序，但保留字段以便将来验证/重排。
- **compression**：占位字段，用于指示节点表是否被进一步压缩（例如 RLE、delta 编码等）。

## Node Section

节点表为定长记录数组，每条记录 12 字节：

```
struct NodeEntry {
  uint32_t id;        // 节点 ID，建议拓扑排序后连续编号
  uint32_t low_id;    // low 分支指向的节点
  uint32_t high_id;   // high 分支指向的节点
  uint8_t  level;     // 对应的变量层级（0 = 第一层）
  uint8_t  reserved;  // 保留位（可作为特性标志）
  uint16_t repeat;    // 可选：用于记录共享次数或保留
}
```

为了进一步压缩，可考虑多种策略：

1. **ID Delta Encoding**：对 `low_id`/`high_id` 使用 ZigZag + varint 表示，减少小差值开销。
2. **层级表单独存储**：若同层节点大量连续，可另存 `levels` 数组。
3. **终端节点特殊化**：将 `0`/`1` 终端固定为 ID 0/1，不出现在表中。

初始版本可采用定长记录，确保实现简单，再按需扩展 delta/varint 版本。

## 示例流程

1. 构建 BDD，按拓扑排序节点。
2. 将 metadata 写为 CBOR（含 `planes`、`variable_order` 等）。
3. 节点表写入 node section。
4. 更新 `node_section_length`、`checksum`。
5. 读取时，验证 magic/version，解析 metadata，并按 ID map 还原节点。

## 下一步

- Phase 3 Step 2：实现 `bdd_format.py`，提供 `write_bdf(path, bdd_graph, metadata)` 与 `read_bdf(path) -> (metadata, nodes)`。
- Phase 3 Step 3：将现有 Phase 1/2 的 JSON 输出迁移至 BDF，并与 PNG/JSON 体积对比。
- Phase 3 Step 4：在 CLI/SDK 中引入该格式，支持批量压缩与自动生成报告。

该规范处于草案阶段，后续可能根据实现反馈调整字段与压缩策略。
