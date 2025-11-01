# 快速入门指南

## 🚀 5分钟快速开始

### 第1步：克隆项目（如果需要）

```bash
cd /Users/yuandonghui/Desktop/llm_project/phase1_cpt_data
```

### 第2步：安装依赖

```bash
pip install -r requirements.txt
```

依赖安装时间：约1-2分钟

### 第3步：配置API密钥

选择以下方式之一：

**方式1：环境变量（推荐）**
```bash
export OPENAI_API_KEY="sk-your-key-here"
```

**方式2：.env文件**
```bash
cp .env.template .env
# 编辑 .env 文件，填入你的API密钥
```

### 第4步：测试运行（生成少量示例）

```bash
bash scripts/generate_examples.sh
```

这会生成约15条示例数据（2-3分钟），用于验证环境配置。

输出示例：
```
✅ 生成完成！
📁 输出目录: output/examples/
📊 文档总数: 5
   - 平台规则: 2
   - 最佳实践: 2
   - 案例复盘: 1
```

### 第5步：检查生成的数据

```bash
# 查看文件列表
ls -lh output/examples/

# 查看数据内容
head -1 output/examples/knowledge_docs_*.jsonl | python -m json.tool
```

### 第6步：如果满意，运行完整数据生成

```bash
bash scripts/run_all.sh
```

完整运行时间：约2-4小时（取决于API速度）

## 📊 预期输出

完整运行后，你会得到：

```
phase1_cpt_data/
├── output/
│   └── processed/
│       ├── knowledge_docs_processed.jsonl    (~150篇文档)
│       ├── industry_corpus_processed.jsonl   (~150篇文档)
│       └── synthetic_dialogs_processed.jsonl (~300组对话)
│
└── reports/
    └── data_summary_report.md                (统计报告)
```

## ⚙️ 自定义配置

### 调整生成数量

编辑 `scripts/run_all.sh`，修改参数：

```bash
# 例如：生成更多数据
--num-platform 100   # 原来60
--num-practice 80    # 原来50
--num-case 60        # 原来40
```

### 调整质量标准

编辑 `config/config.yaml`：

```yaml
quality_control:
  min_length: 100      # 最小长度
  max_length: 10000    # 最大长度
  manual_review_ratio: 0.10  # 抽检比例
```

### 使用不同的API

```bash
# 使用Anthropic Claude
export ANTHROPIC_API_KEY="your-key"
bash scripts/run_all.sh
```

## 🐛 故障排查

### 问题1: ModuleNotFoundError

```bash
# 解决方案：重新安装依赖
pip install -r requirements.txt
```

### 问题2: API密钥错误

```bash
# 检查密钥是否正确设置
echo $OPENAI_API_KEY

# 重新设置
export OPENAI_API_KEY="your-correct-key"
```

### 问题3: 生成数据为空

```bash
# 查看日志
tail -100 logs/knowledge_docs_*.log

# 常见原因：API限流、网络问题
# 解决：稍后重试，或调整并发参数
```

### 问题4: Token统计不准

```bash
# 如果transformers安装失败，会使用jieba备选
# 重新安装transformers
pip install transformers -U
```

## 📈 监控进度

运行时可以实时监控：

```bash
# 终端1: 运行脚本
bash scripts/run_all.sh

# 终端2: 监控日志
tail -f logs/knowledge_docs_*.log

# 终端3: 查看已生成数据
watch -n 10 'ls -lh output/*/知识文档*.jsonl'
```

## ✅ 验证数据质量

```bash
# 查看统计报告
cat reports/data_summary_report.md

# 抽查数据内容
head -1 output/processed/knowledge_docs_processed.jsonl | python -m json.tool

# 检查Token数
python -c "
import json
with open('output/processed/knowledge_docs_processed.jsonl') as f:
    total = sum(json.loads(line).get('token_count', 0) for line in f)
    print(f'Total tokens: {total:,}')
"
```

## 🔜 下一步

数据生成完成后：

1. **查看报告**:
   ```bash
   cat reports/data_summary_report.md
   ```

2. **转换为训练格式**:
   ```python
   from data_processing.process_data import DataProcessor

   processor = DataProcessor()
   processor.convert_to_pretrain_format(
       input_files=[
           "output/processed/knowledge_docs_processed.jsonl",
           "output/processed/industry_corpus_processed.jsonl",
           "output/processed/synthetic_dialogs_processed.jsonl"
       ],
       output_file="output/pretrain_data.txt"
   )
   ```

3. **开始训练**: 参考项目计划的训练部分

## 💡 提示和技巧

### 节省成本

- 先运行 `generate_examples.sh` 验证质量
- 使用更小的数量参数进行测试
- 复用已生成的数据，避免重复调用API

### 提高质量

- 人工抽检10%的数据
- 根据抽检结果调整生成Prompt
- 确保覆盖多样化场景

### 提高效率

- 使用并发生成（已内置）
- 合理设置批次大小
- 分批运行，逐步积累数据

## 📞 获取帮助

遇到问题？

1. 查看日志文件：`logs/`
2. 检查配置文件：`config/config.yaml`
3. 阅读完整文档：`README.md`
4. 查看项目结构：`PROJECT_STRUCTURE.md`

---

**祝你使用顺利！** 🎉
