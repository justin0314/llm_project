# 电商营销助手 - 第一阶段 CPT 数据生成

这是电商营销助手后训练项目的第一阶段：**领域持续预训练 (Continuous Pre-training)** 的训练数据构建工具集。

## 📋 目标

生成 **50M-100M tokens** 的电商营销领域语料，用于基础模型的领域持续预训练。

### 数据分布

| 数据类型 | 比例 | 目标Tokens | 说明 |
|---------|------|-----------|------|
| 电商营销知识文档 | 30% | 22.5M | 平台规则、最佳实践、案例复盘 |
| 行业知识语料 | 40% | 30M | 行业报告、营销理论、数据分析方法 |
| 合成领域对话 | 30% | 22.5M | 商家咨询-专家解答对话 |
| **总计** | **100%** | **75M** | - |

## ⚙️ 配置文件

本项目使用 `config/config.yaml` 统一管理所有配置参数。

### 配置优先级

**命令行参数 > 配置文件 > 硬编码默认值**

这意味着：
1. 如果在命令行指定了参数，使用命令行参数
2. 否则，使用配置文件中的值
3. 如果配置文件不存在或读取失败，使用代码中的默认值

### 主要配置项

```yaml
# API 配置
api:
  qwen3_max:          # 最新旗舰模型（万亿参数）
    model: "qwen3-max"
    temperature: 0.8
    max_tokens: 2000

# 生成参数
generation:
  batch_size: 10      # 批次大小
  max_workers: 5      # 最大并发数
  max_retries: 3      # 最大重试次数
  batch_delay: 1      # 批次间延迟（秒）

# 质量控制
quality_control:
  min_length: 100     # 最小文本长度
  max_length: 10000   # 最大文本长度
  filter_keywords:    # 过滤关键词
    - "我是AI"
    - "作为语言模型"

# 数据处理
processing:
  tokenizer: "Qwen/Qwen2.5-7B"
  dedup_threshold: 0.85
```

完整配置请参考：[config/config.yaml](config/config.yaml)

### 修改配置

**方法1：修改配置文件（推荐）**

直接编辑 `config/config.yaml`：

```yaml
api:
  qwen3_max:
    temperature: 0.9  # 修改温度参数
    max_tokens: 3000  # 修改最大token数

generation:
  max_retries: 5      # 增加重试次数
```

**方法2：命令行参数覆盖**

```bash
python data_generation/generate_knowledge_docs.py \
    --provider qwen_max          # 覆盖 API 提供商
    --num-platform 100           # 覆盖生成数量
```

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装依赖
pip install -r requirements.txt

# 设置API密钥
export DASHSCOPE_API_KEY="your-dashscope-api-key"
```

### 2. 测试配置加载

```bash
# 测试配置文件是否正确
python test_config_simple.py
```

### 3. 一键运行

```bash
cd /Users/yuandonghui/Desktop/llm_project/phase1_cpt_data
bash scripts/run_all.sh
```

这个脚本会自动完成：
1. 生成电商营销知识文档
2. 生成行业知识语料
3. 生成合成领域对话
4. 数据清洗和质量检查
5. 生成统计报告

### 3. 分步运行

如果需要单独运行某个步骤：

#### 生成知识文档

```bash
python data_generation/generate_knowledge_docs.py \
    --provider qwen3_max \
    --output-dir output/knowledge_docs \
    --num-platform 60 \
    --num-practice 50 \
    --num-case 40
```

参数说明：
- `--provider`: API提供商 (qwen3_max/qwen_max/qwen_plus/qwen_turbo)
- `--output-dir`: 输出目录
- `--num-platform`: 平台规则文档数量
- `--num-practice`: 最佳实践文档数量
- `--num-case`: 案例复盘文档数量

#### 生成行业语料

```bash
python data_generation/generate_industry_corpus.py \
    --provider qwen3_max \
    --output-dir output/industry_corpus \
    --num-report 50 \
    --num-theory 60 \
    --num-analysis 40
```

#### 生成对话数据

```bash
python data_generation/generate_synthetic_dialogs.py \
    --provider qwen3_max \
    --output-dir output/synthetic_dialogs \
    --num-standard 200 \
    --num-deep 100
```

参数说明：
- `--num-standard`: 标准对话数量
- `--num-deep`: 深度多轮对话数量

#### 数据处理

```bash
# 处理知识文档
python data_processing/process_data.py \
    --input output/knowledge_docs/knowledge_docs_xxx.jsonl \
    --output output/processed/knowledge_docs_processed.jsonl \
    --type docs

# 处理对话数据
python data_processing/process_data.py \
    --input output/synthetic_dialogs/synthetic_dialogs_xxx.jsonl \
    --output output/processed/dialogs_processed.jsonl \
    --type dialogs
```

#### 生成统计报告

```bash
python data_processing/analyze_data.py \
    --knowledge-docs output/processed/knowledge_docs_processed.jsonl \
    --industry-corpus output/processed/industry_corpus_processed.jsonl \
    --dialogs output/processed/synthetic_dialogs_processed.jsonl \
    --output-dir reports
```

## 📊 输出文件

运行完成后，会生成以下文件：

```
phase1_cpt_data/
├── output/
│   ├── knowledge_docs/           # 原始知识文档
│   ├── industry_corpus/          # 原始行业语料
│   ├── synthetic_dialogs/        # 原始对话数据
│   └── processed/                # 处理后的数据
│       ├── knowledge_docs_processed.jsonl
│       ├── industry_corpus_processed.jsonl
│       └── synthetic_dialogs_processed.jsonl
├── reports/
│   ├── data_summary_report.json  # JSON格式报告
│   └── data_summary_report.md    # Markdown格式报告
└── logs/                         # 运行日志
```

## 📈 数据格式

### 知识文档格式

```json
{
  "type": "platform_rules",
  "rule_type": "满减活动规则",
  "industry": "服装",
  "content": "详细的规则文档内容...",
  "token_count": 1500,
  "generated_at": "2025-11-01T10:00:00"
}
```

### 对话数据格式

```json
{
  "scenario": "日常促销活动策划",
  "merchant_profile": {
    "industry": "服装",
    "scale": "中型",
    "monthly_sales": 1200,
    "avg_price": 200
  },
  "goal": "提升销量",
  "activity_type": "满减",
  "dialog": [
    {
      "turn": 1,
      "merchant": "商家的问题...",
      "expert": "专家的回答..."
    }
  ],
  "token_count": 800,
  "generated_at": "2025-11-01T10:00:00"
}
```

## 🔧 配置说明

配置文件位于 [config/config.yaml](config/config.yaml)，包含：

- 数据生成目标和分布比例
- API配置（模型、参数等）
- 质量控制标准
- 数据处理参数

## 📋 质量控制

数据处理包含以下质量检查：

1. **长度过滤**: 最小100字符，最大10000字符
2. **关键词检查**: 必须包含电商营销相关关键词
3. **去重处理**: 基于内容哈希去重
4. **格式验证**: 检查JSON格式和必需字段
5. **文本清洗**: 移除AI元信息和特殊字符

## 📊 数据统计示例

生成的报告包含：

- 总数据量和Token统计
- 各数据源的详细分布
- Token长度分布（P25, P50, P75, P95）
- 行业、类型、场景分布
- 质量指标统计

示例报告：[reports/data_summary_report.md](reports/data_summary_report.md)

## 🎯 下一步

数据生成完成后：

1. **查看报告**: 检查 `reports/data_summary_report.md` 评估数据质量
2. **调整数量**: 如未达到75M目标，可继续生成更多数据
3. **数据转换**: 转换为预训练格式（纯文本）
4. **开始训练**: 使用处理后的数据进行CPT训练

### 转换为预训练格式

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

## 💡 最佳实践

### API成本优化

1. **批量生成**: 使用 `--num-*` 参数控制生成数量
2. **分批运行**: 可以分多次运行，逐步积累数据
3. **使用缓存**: 已生成的数据会保存，避免重复生成

### 数据质量提升

1. **人工抽检**: 建议抽检10%的数据，确保质量
2. **迭代优化**: 根据抽检结果调整生成Prompt
3. **多样性**: 确保覆盖不同行业、场景、复杂度

### 性能优化

1. **并发控制**: 在代码中调整 `max_workers` 参数
2. **批次大小**: 调整 `batch_size` 平衡速度和稳定性
3. **API限流**: 注意API调用频率限制

## 🐛 故障排查

### 常见问题

**Q: API调用失败**
```
A: 检查API密钥是否正确设置，网络连接是否正常
   export OPENAI_API_KEY="your-key"
```

**Q: 生成的数据质量不高**
```
A: 调整生成Prompt，增加具体要求和示例
   可以在各生成脚本中修改 prompt_template
```

**Q: Token统计不准确**
```
A: 确保安装了正确的tokenizer
   pip install transformers
   或使用 --tokenizer 参数指定其他分词器
```

**Q: 内存不足**
```
A: 分批处理数据，减少单次加载的数据量
   或增加虚拟内存/交换空间
```

## 📚 参考资料

- [项目总体计划](../电商营销助手后训练项目计划.md)
- [Qwen2.5 模型文档](https://github.com/QwenLM/Qwen2.5)
- [HuggingFace Datasets](https://huggingface.co/docs/datasets)

## 📝 许可证

MIT License

## 👥 贡献

欢迎提交Issue和Pull Request！

## 📮 联系方式

如有问题，请在项目中创建Issue。

---

**版本**: v1.0
**更新时间**: 2025-11-01
