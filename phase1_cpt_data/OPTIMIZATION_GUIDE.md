# 代码优化说明

## 优化概览

针对您提出的问题，我已经对代码进行了以下优化：

### 1. ✅ 断点续传功能
**问题**: 如果中间中断，已生成的数据会丢失

**解决方案**:
- 添加了 `_count_existing_data()` 方法，自动检测已生成的数据量
- 生成器会自动从断点继续，不会重复生成
- 使用固定文件名（`standard_dialogs.jsonl`、`deep_dialogs.jsonl`），而不是带时间戳的文件名

**使用方法**:
```bash
# 如果中断，直接重新运行相同的命令即可继续
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 20000 \
    --num-deep 10000

# 如果想从头开始，使用 --no-resume 参数
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 20000 \
    --num-deep 10000 \
    --no-resume
```

### 2. ✅ 增量写入功能
**问题**: 数据存储在内存中，最后一次性写入，中断会丢失所有数据

**解决方案**:
- 添加了 `_write_single_dialog()` 方法
- 每生成一条数据立即追加写入文件（append mode）
- 即使程序中断，已生成的数据也会保存在文件中

**实现细节**:
```python
# 每条数据生成后立即写入
if output_file:
    self._write_single_dialog(dialog_data, output_file)
```

### 3. ✅ 日志管理优化
**问题**: 日志文件无限增长，占用大量空间

**解决方案**:
- 减小单个日志文件大小：从 500MB 改为 100MB
- 自动删除旧日志：保留最近 3 天的日志
- 自动压缩：旧日志自动压缩为 zip 格式节省空间

**配置**:
```python
logger.add(
    "logs/synthetic_dialogs_{time}.log",
    rotation="100 MB",      # 单文件最大100MB
    retention="3 days",     # 保留3天
    compression="zip"       # 压缩旧日志
)
```

### 4. ✅ 执行时间优化建议

**当前配置**: run_all.sh 生成 30,000 条对话需要 8-16 小时

**优化建议**:

#### 方案A: 分批次生成（推荐）
```bash
# 第一次运行生成 5000 条
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 3500 \
    --num-deep 1500

# 第二次运行会自动继续到 10000 条
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 7000 \
    --num-deep 3000

# 以此类推...
```

#### 方案B: 使用并行生成
可以同时运行多个脚本实例，生成不同类型的数据：
```bash
# 终端1: 生成标准对话
python data_generation/generate_synthetic_dialogs.py --num-standard 20000 --num-deep 0 &

# 终端2: 生成深度对话
python data_generation/generate_synthetic_dialogs.py --num-standard 0 --num-deep 10000 &
```

#### 方案C: 后台运行 + 使用 nohup
```bash
# 在后台运行，即使关闭终端也继续执行
nohup bash scripts/run_all.sh > run_all.log 2>&1 &

# 查看进度
tail -f run_all.log

# 查看已生成的数据量
wc -l output/synthetic_dialogs/standard_dialogs.jsonl
wc -l output/synthetic_dialogs/deep_dialogs.jsonl
```

## 优化效果总结

| 问题 | 优化前 | 优化后 |
|------|--------|--------|
| 中断数据丢失 | ❌ 全部丢失 | ✅ 已生成数据保留 |
| 断点续传 | ❌ 不支持 | ✅ 自动检测并继续 |
| 日志管理 | ❌ 无限增长 | ✅ 自动清理（3天） |
| 数据写入 | ❌ 最后一次性写入 | ✅ 实时增量写入 |
| 文件管理 | 每次生成新文件 | 使用固定文件名 |

## 使用示例

### 1. 正常使用（支持断点续传）
```bash
# 运行完整流程
bash scripts/run_all.sh

# 如果中断，重新运行相同命令即可继续
bash scripts/run_all.sh
```

### 2. 查看进度
```bash
# 查看标准对话已生成数量
wc -l output/synthetic_dialogs/standard_dialogs.jsonl

# 查看深度对话已生成数量
wc -l output/synthetic_dialogs/deep_dialogs.jsonl

# 查看日志
tail -f logs/synthetic_dialogs_*.log
```

### 3. 重新开始（清空数据）
```bash
# 删除已生成的数据
rm output/synthetic_dialogs/standard_dialogs.jsonl
rm output/synthetic_dialogs/deep_dialogs.jsonl

# 重新运行
bash scripts/run_all.sh
```

## 注意事项

1. **断点续传是默认开启的**
   - 如果想从头开始，需要手动删除输出文件或使用 `--no-resume` 参数

2. **日志自动清理**
   - 超过 3 天的日志会自动删除
   - 如需保留更长时间，可修改 `retention="3 days"` 参数

3. **文件名变化**
   - 优化后使用固定文件名，不再包含时间戳
   - 原始文件：
     - `output/synthetic_dialogs/standard_dialogs.jsonl`
     - `output/synthetic_dialogs/deep_dialogs.jsonl`

4. **run_all.sh 错误处理**
   - 移除了 `set -e`，允许某个步骤失败后继续执行
   - 每个步骤都有文件存在性检查

## 下一步优化建议

如果您还需要进一步优化其他两个生成脚本（`generate_knowledge_docs.py` 和 `generate_industry_corpus.py`），可以应用相同的模式：

1. 添加 `_count_existing_data()` 和 `_write_single_dialog()` 方法
2. 修改生成方法支持 `output_file` 和 `resume` 参数
3. 更新日志配置添加 `retention` 和 `compression`
4. 修改 main 函数使用固定文件名

需要我帮您继续优化这两个脚本吗？
