# 配置文件快速参考指南

## 📁 配置文件位置

```
config/config.yaml
```

## ⚙️ 配置优先级

```
命令行参数 > 配置文件 > 硬编码默认值
```

## 🔧 如何修改配置

### 方法 1: 编辑配置文件（推荐）

```bash
vi config/config.yaml
```

### 方法 2: 命令行参数覆盖

```bash
python script.py --provider qwen_max --num-platform 100
```

## 📋 主要配置项速查

### API 配置

```yaml
api:
  qwen3_max:          # 提供商名称
    model: "qwen3-max"         # 模型名称
    api_key: "${DASHSCOPE_API_KEY}"  # API密钥（环境变量）
    base_url: "https://..."    # API端点
    temperature: 0.8            # 温度参数
    max_tokens: 2000            # 最大token数
```

**可用提供商**:
- `qwen3_max` - 万亿参数旗舰模型
- `qwen_max` - 降价88%的性价比模型
- `qwen_plus` - 对标GPT-4o
- `qwen_turbo` - 快速模型

### 生成参数

```yaml
generation:
  batch_size: 10      # 批次大小
  max_workers: 5      # 最大并发数
  max_retries: 3      # 最大重试次数
  batch_delay: 1      # 批次间延迟（秒）
```

### 质量控制

```yaml
quality_control:
  min_length: 100     # 最小文本长度
  max_length: 10000   # 最大文本长度
  filter_keywords:    # 过滤关键词列表
    - "我是AI"
    - "作为语言模型"
  required_keywords_any:  # 必需关键词列表（满足任一即可）
    - "营销"
    - "活动"
```

### 数据处理

```yaml
processing:
  dedup_threshold: 0.85      # 去重相似度阈值
  tokenizer: "Qwen/Qwen2.5-7B"  # 分词器
  max_seq_length: 2048       # 最大序列长度
```

### 输出配置

```yaml
output:
  format: "jsonl"     # 输出格式
  base_dir: "./output"  # 输出基础目录
  compress: true      # 是否压缩
```

## 💡 常见场景

### 场景 1: 切换到性价比模型

```bash
# 方法1：修改配置文件
# 不需要修改，直接用命令行参数

# 方法2：命令行
python data_generation/generate_knowledge_docs.py --provider qwen_max
```

### 场景 2: 增加重试次数

编辑 `config/config.yaml`:

```yaml
generation:
  max_retries: 5  # 从 3 改为 5
```

### 场景 3: 调整质量控制

编辑 `config/config.yaml`:

```yaml
quality_control:
  min_length: 200     # 从 100 改为 200
  max_length: 15000   # 从 10000 改为 15000
```

### 场景 4: 添加过滤关键词

编辑 `config/config.yaml`:

```yaml
quality_control:
  filter_keywords:
    - "我是AI"
    - "作为语言模型"
    - "我不能"
    - "抱歉"
    - "你自己定义的关键词"  # 新增
```

### 场景 5: 修改生成速度

编辑 `config/config.yaml`:

```yaml
generation:
  batch_delay: 0.5  # 从 1 改为 0.5，加快速度
```

## ✅ 验证配置

```bash
# 测试配置加载
python test_config_simple.py

# 查看脚本使用的配置（从日志）
python data_generation/generate_knowledge_docs.py --num-platform 1
# 查看日志输出：INFO: 从配置文件加载配置: ...
```

## 🔍 常见问题

### Q: 配置没有生效？

**A: 检查以下几点**:
1. 配置文件路径是否正确（config/config.yaml）
2. YAML 格式是否正确（缩进、冒号后有空格）
3. 是否有命令行参数覆盖了配置
4. 查看日志确认是否加载成功

### Q: 如何确认使用了哪个配置值？

**A: 查看日志输出**:

```bash
python script.py 2>&1 | grep "配置"
# 输出：INFO: 从配置文件加载配置: provider=qwen3_max, model=qwen3-max
```

### Q: 环境变量如何设置？

**A: 使用 export**:

```bash
export DASHSCOPE_API_KEY="your-api-key"
```

或在 `.env` 文件中（需要安装 python-dotenv）。

### Q: 配置文件损坏了怎么办？

**A: 代码会自动降级**:
- 如果配置文件加载失败，代码会使用硬编码的默认值
- 查看日志会有警告：`WARNING: 配置文件加载失败，使用默认配置`

## 📖 完整文档

- [config/config.yaml](config/config.yaml) - 完整配置文件
- [README.md](README.md) - 详细使用说明
- [CONFIG_IMPLEMENTATION_SUMMARY.md](CONFIG_IMPLEMENTATION_SUMMARY.md) - 实现总结

---

**提示**: 修改配置文件后无需重启，每次运行脚本都会重新加载配置。
