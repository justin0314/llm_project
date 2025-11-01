# 项目结构总览

```
phase1_cpt_data/
│
├── README.md                      # 项目说明文档
├── requirements.txt               # Python依赖
├── .env.template                  # 环境变量模板
├── .gitignore                     # Git忽略文件
│
├── config/
│   └── config.yaml               # 配置文件
│
├── data_generation/              # 数据生成脚本
│   ├── generate_knowledge_docs.py      # 生成电商营销知识文档
│   ├── generate_industry_corpus.py     # 生成行业知识语料
│   └── generate_synthetic_dialogs.py   # 生成合成领域对话
│
├── data_processing/              # 数据处理脚本
│   ├── process_data.py           # 数据清洗和质量检查
│   └── analyze_data.py           # 数据统计和分析
│
├── scripts/                      # 运行脚本
│   ├── run_all.sh               # 一键运行所有步骤
│   └── generate_examples.sh     # 生成示例数据（测试用）
│
├── output/                       # 输出目录（自动创建）
│   ├── knowledge_docs/          # 原始知识文档
│   ├── industry_corpus/         # 原始行业语料
│   ├── synthetic_dialogs/       # 原始对话数据
│   ├── processed/               # 处理后的数据
│   └── examples/                # 示例数据
│
├── reports/                      # 报告目录（自动创建）
│   ├── data_summary_report.json  # JSON格式统计报告
│   └── data_summary_report.md    # Markdown格式统计报告
│
└── logs/                         # 日志目录（自动创建）
    ├── knowledge_docs_*.log
    ├── industry_corpus_*.log
    ├── synthetic_dialogs_*.log
    ├── data_processing_*.log
    └── data_stats_*.log
```

## 核心文件说明

### 数据生成脚本

| 文件 | 功能 | 输出 |
|-----|------|------|
| `generate_knowledge_docs.py` | 生成电商营销知识文档 | 平台规则、最佳实践、案例复盘 |
| `generate_industry_corpus.py` | 生成行业知识语料 | 行业报告、营销理论、数据分析方法 |
| `generate_synthetic_dialogs.py` | 生成合成对话 | 商家咨询-专家解答对话 |

### 数据处理脚本

| 文件 | 功能 |
|-----|------|
| `process_data.py` | 数据清洗、去重、质量过滤、Token统计 |
| `analyze_data.py` | 数据统计分析、生成报告 |

### 运行脚本

| 文件 | 功能 |
|-----|------|
| `run_all.sh` | 一键运行完整数据生成流程 |
| `generate_examples.sh` | 生成少量示例数据用于测试 |

## 数据流程

```
1. 数据生成
   ├── generate_knowledge_docs.py  → knowledge_docs_*.jsonl
   ├── generate_industry_corpus.py → industry_corpus_*.jsonl
   └── generate_synthetic_dialogs.py → synthetic_dialogs_*.jsonl
          ↓
2. 数据处理
   └── process_data.py
       ├── 清洗（移除AI元信息、特殊字符）
       ├── 验证（长度、关键词检查）
       ├── 去重（基于内容哈希）
       └── 统计（Token计数）
          ↓
3. 处理后数据
   ├── knowledge_docs_processed.jsonl
   ├── industry_corpus_processed.jsonl
   └── synthetic_dialogs_processed.jsonl
          ↓
4. 数据分析
   └── analyze_data.py
       ├── 统计分析（数量、分布、质量）
       └── 生成报告（JSON + Markdown）
          ↓
5. 输出报告
   ├── data_summary_report.json
   └── data_summary_report.md
```

## 使用方式

### 快速测试

```bash
# 生成少量示例数据
bash scripts/generate_examples.sh
```

### 完整运行

```bash
# 一键生成所有数据
bash scripts/run_all.sh
```

### 分步运行

```bash
# 1. 生成知识文档
python data_generation/generate_knowledge_docs.py --provider openai --output-dir output/knowledge_docs

# 2. 生成行业语料
python data_generation/generate_industry_corpus.py --provider openai --output-dir output/industry_corpus

# 3. 生成对话数据
python data_generation/generate_synthetic_dialogs.py --provider openai --output-dir output/synthetic_dialogs

# 4. 数据处理
python data_processing/process_data.py --input <input_file> --output <output_file> --type <docs|dialogs>

# 5. 生成报告
python data_processing/analyze_data.py --knowledge-docs <file1> --industry-corpus <file2> --dialogs <file3>
```

## 配置说明

所有配置参数都在 [config/config.yaml](config/config.yaml) 中，包括：

- **数据目标**: 总Token数、各部分比例
- **API配置**: 模型选择、参数设置
- **质量控制**: 长度限制、关键词过滤
- **处理参数**: 去重阈值、分词器选择

## 日志和监控

所有脚本都会生成详细日志，保存在 `logs/` 目录：

- 生成进度
- API调用情况
- 错误和警告
- 处理统计

查看日志：
```bash
tail -f logs/knowledge_docs_*.log
```

## 输出数据格式

### JSONL格式
每行一个JSON对象，方便流式处理和增量更新。

### 预训练格式
可使用 `DataProcessor.convert_to_pretrain_format()` 转换为纯文本格式，用于模型训练。

## 质量保证

- ✅ 自动去重
- ✅ 长度过滤
- ✅ 关键词验证
- ✅ 格式检查
- ✅ Token统计
- ✅ 数据报告

建议：人工抽检10%的数据确保质量。
