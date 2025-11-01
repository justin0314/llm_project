# 快速使用指南

## 主要改进

✅ **断点续传**: 中断后重新运行会自动继续，不会丢失数据
✅ **增量写入**: 每生成一条数据立即保存到文件
✅ **日志管理**: 自动清理3天前的日志，压缩节省空间
✅ **固定文件名**: 便于断点续传和数据管理

## 常用命令

### 1. 运行完整流程（支持断点续传）
```bash
# 从项目根目录运行
cd /Users/yuandonghui/Desktop/llm_project/phase1_cpt_data

# 确保设置了 API Key
export DASHSCOPE_API_KEY='your-api-key'

# 运行完整流程
bash scripts/run_all.sh
```

### 2. 单独生成对话数据
```bash
# 生成标准对话和深度对话（支持断点续传）
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 20000 \
    --num-deep 10000

# 如果中断，重新运行相同命令会自动继续
# 不需要任何额外参数！
```

### 3. 查看进度
```bash
# 方法1: 查看文件行数
wc -l output/synthetic_dialogs/standard_dialogs.jsonl
wc -l output/synthetic_dialogs/deep_dialogs.jsonl

# 方法2: 实时查看日志
tail -f logs/synthetic_dialogs_*.log

# 方法3: 查看最新的几条数据
tail -n 5 output/synthetic_dialogs/standard_dialogs.jsonl | jq .
```

### 4. 从头重新开始
```bash
# 方法1: 删除输出文件
rm output/synthetic_dialogs/standard_dialogs.jsonl
rm output/synthetic_dialogs/deep_dialogs.jsonl

# 方法2: 使用 --no-resume 参数
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 20000 \
    --num-deep 10000 \
    --no-resume
```

### 5. 后台运行（推荐用于长时间任务）
```bash
# 使用 nohup 在后台运行
nohup bash scripts/run_all.sh > run_all.log 2>&1 &

# 查看后台进程
jobs -l
# 或
ps aux | grep run_all

# 实时查看输出
tail -f run_all.log

# 终止后台进程（如果需要）
kill <PID>
```

## 文件结构

```
output/
├── synthetic_dialogs/
│   ├── standard_dialogs.jsonl    # 标准对话（固定文件名）
│   ├── deep_dialogs.jsonl        # 深度对话（固定文件名）
│   └── all_dialogs.jsonl         # 合并后的所有对话
├── knowledge_docs/
│   └── platform_rules.jsonl      # 知识文档
├── industry_corpus/
│   └── market_reports.jsonl      # 行业语料
└── processed/
    ├── knowledge_docs_processed.jsonl
    ├── industry_corpus_processed.jsonl
    └── synthetic_dialogs_processed.jsonl

logs/
└── synthetic_dialogs_*.log       # 日志文件（保留3天）
```

## 常见问题

### Q1: 如何知道还需要生成多少条数据？
```bash
# 查看当前数量
CURRENT=$(wc -l < output/synthetic_dialogs/standard_dialogs.jsonl)
TARGET=20000
REMAINING=$((TARGET - CURRENT))
echo "已生成: $CURRENT, 剩余: $REMAINING"
```

### Q2: 可以同时运行多个生成脚本吗？
可以！但要注意输出到不同的文件。例如：
```bash
# 终端1: 只生成标准对话
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 20000 --num-deep 0 &

# 终端2: 只生成深度对话
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 0 --num-deep 10000 &
```

### Q3: 日志文件太多怎么办？
日志已经自动配置为：
- 保留最近 3 天
- 单个文件最大 100MB
- 旧文件自动压缩为 zip

如需手动清理：
```bash
# 删除所有日志
rm logs/synthetic_dialogs_*.log*

# 只删除压缩的日志
rm logs/synthetic_dialogs_*.log.zip
```

### Q4: 如何验证断点续传功能？
```bash
# 运行测试脚本
bash test_resume.sh
```

### Q5: 执行时间太长怎么办？
**方案A**: 分批次生成
```bash
# 第一批：5000条
python data_generation/generate_synthetic_dialogs.py --num-standard 5000 --num-deep 0

# 第二批：10000条（会自动从第5001条开始）
python data_generation/generate_synthetic_dialogs.py --num-standard 10000 --num-deep 0
```

**方案B**: 后台运行
```bash
nohup bash scripts/run_all.sh > run_all.log 2>&1 &
```

## 估算时间

假设每条数据生成需要 1.5 秒：

| 数据量 | 预计时间 | 建议 |
|--------|----------|------|
| 1000条 | 25分钟 | 前台运行 |
| 5000条 | 2小时 | 前台或后台 |
| 10000条 | 4小时 | 后台运行 |
| 30000条 | 12.5小时 | 后台运行，分批次 |

## 监控和调试

### 监控生成速度
```bash
# 记录当前数量
COUNT1=$(wc -l < output/synthetic_dialogs/standard_dialogs.jsonl)
sleep 300  # 等待5分钟
COUNT2=$(wc -l < output/synthetic_dialogs/standard_dialogs.jsonl)
SPEED=$(( (COUNT2 - COUNT1) / 5 ))  # 每分钟生成数量
echo "生成速度: $SPEED 条/分钟"
```

### 查看错误日志
```bash
# 查看最新错误
grep -i "error\|failed" logs/synthetic_dialogs_*.log | tail -20

# 统计错误数量
grep -c "error\|failed" logs/synthetic_dialogs_*.log
```

## 最佳实践

1. **定期检查进度** - 每小时查看一次生成数量
2. **使用后台运行** - 对于大量数据生成，使用 nohup
3. **备份数据** - 定期备份 output 目录
4. **监控日志** - 定期查看错误日志
5. **分批次生成** - 对于超大数据量，建议分批次生成

## 技术支持

如遇问题，请检查：
1. 日志文件：`logs/synthetic_dialogs_*.log`
2. API 密钥是否正确设置
3. 网络连接是否正常
4. 磁盘空间是否充足
