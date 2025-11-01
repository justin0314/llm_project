# 问题修复总结

## 修复的问题

### 问题1: 并发死锁

**原因**: 主控脚本使用`subprocess.run(check=True)`同步执行子进程,在线程池中可能导致死锁。

**解决方案**:
- 将`subprocess.run()`改为`subprocess.Popen()`
- 使用`process.communicate()`异步等待进程完成
- 检查`process.returncode`判断执行结果

**修改文件**:
- `scripts/run_all_concurrent.py` (第28-104行)

**关键改动**:
```python
# 旧代码 (可能死锁)
result = subprocess.run(cmd, capture_output=True, text=True, check=True)

# 新代码 (避免死锁)
process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, bufsize=1)
stdout, stderr = process.communicate()
if process.returncode == 0:
    # 成功
else:
    # 失败
```

### 问题2: 默认生成数量不对

**原因**:
- 主控脚本设置了新的默认值(3000, 10000等)
- 但各个生成器脚本自己的默认值还是旧的(50, 200等)
- 单独运行生成器时使用的是生成器自己的默认值

**解决方案**:
统一所有脚本的默认参数,使其与主控脚本一致。

**修改文件**:
1. `data_generation/generate_industry_corpus.py`
   - `--num-report`: 50 → 3000
   - `--num-theory`: 60 → 3000
   - `--num-analysis`: 40 → 2000

2. `data_generation/generate_synthetic_dialogs.py`
   - `--num-standard`: 200 → 10000
   - `--num-deep`: 100 → 5000

3. `data_generation/generate_knowledge_docs.py`
   - `--num-platform`: 60 → 3000
   - `--num-practice`: 50 → 3000
   - `--num-case`: 40 → 2000

## 验证修复

### 验证方法1: 检查默认参数

```bash
cd /Users/yuandonghui/Desktop/llm_project/phase1_cpt_data

# 查看行业语料生成器的默认参数
python data_generation/generate_industry_corpus.py --help

# 查看对话生成器的默认参数
python data_generation/generate_synthetic_dialogs.py --help

# 查看知识文档生成器的默认参数
python data_generation/generate_knowledge_docs.py --help
```

应该看到新的默认值(3000, 10000, 5000等)。

### 验证方法2: 小规模测试

```bash
# 测试单独运行(使用小数量)
python data_generation/generate_industry_corpus.py \
    --num-report 5 \
    --num-theory 5 \
    --num-analysis 3 \
    --max-workers 3

# 测试并发运行(使用小数量)
python scripts/run_all_concurrent.py \
    --script-workers 2 \
    --task-workers 3 \
    --num-report 3 \
    --num-theory 3 \
    --num-analysis 2 \
    --num-standard-dialog 3 \
    --num-deep-dialog 2 \
    --num-platform 3 \
    --num-practice 3 \
    --num-case 2
```

### 验证方法3: 检查生成的数据量

```bash
# 查看已生成的数据量
wc -l output/industry_corpus/*.jsonl
wc -l output/synthetic_dialogs/*.jsonl
wc -l output/knowledge_docs/*.jsonl
```

## 现在可以使用的命令

### 1. 使用主控脚本并发运行(推荐)

```bash
cd /Users/yuandonghui/Desktop/llm_project/phase1_cpt_data

# 使用默认参数(大数据量)
python scripts/run_all_concurrent.py

# 自定义参数
python scripts/run_all_concurrent.py \
    --script-workers 3 \
    --task-workers 10 \
    --num-report 3000 \
    --num-theory 3000
```

### 2. 单独运行某个生成器

```bash
# 行业语料生成器(现在默认生成3000+3000+2000条)
python data_generation/generate_industry_corpus.py --max-workers 10

# 对话生成器(现在默认生成10000+5000条)
python data_generation/generate_synthetic_dialogs.py --max-workers 10

# 知识文档生成器(现在默认生成3000+3000+2000条)
python data_generation/generate_knowledge_docs.py --max-workers 10
```

## 性能建议

### 并发参数调优

1. **脚本级并发** (`--script-workers`):
   - 默认: 3 (三个脚本同时运行)
   - 高性能服务器: 3
   - 普通机器: 2
   - 低配置: 1

2. **任务级并发** (`--task-workers` 或 `--max-workers`):
   - 默认: 5
   - API限流宽松: 10-20
   - API限流严格: 3-5
   - 根据实际响应速度调整

### 推荐配置

```bash
# 高性能服务器
python scripts/run_all_concurrent.py --script-workers 3 --task-workers 20

# 普通笔记本
python scripts/run_all_concurrent.py --script-workers 2 --task-workers 10

# 低配置机器
python scripts/run_all_concurrent.py --script-workers 1 --task-workers 5
```

## 故障排除

### 如果还是出现死锁

1. 降低脚本级并发:
   ```bash
   python scripts/run_all_concurrent.py --script-workers 1
   ```

2. 单独运行各个脚本:
   ```bash
   python data_generation/generate_industry_corpus.py &
   python data_generation/generate_synthetic_dialogs.py &
   python data_generation/generate_knowledge_docs.py &
   ```

### 如果生成数量还是不对

1. 检查是否使用了命令行参数覆盖默认值
2. 查看脚本帮助信息确认默认值:
   ```bash
   python data_generation/generate_industry_corpus.py --help | grep default
   ```

## 日志查看

```bash
# 查看主控脚本日志
tail -f logs/run_all_concurrent_*.log

# 查看各个生成器日志
tail -f logs/industry_corpus_*.log
tail -f logs/synthetic_dialogs_*.log
tail -f logs/knowledge_docs_*.log
```

## 预期数据量(使用默认参数)

- 行业语料: 3000 + 3000 + 2000 = 8000条
- 对话数据: 10000 + 5000 = 15000条
- 知识文档: 3000 + 3000 + 2000 = 8000条
- **总计: 31000条**

使用并发执行,预计总耗时取决于API响应速度:
- API响应2秒/条: 约2-3小时(使用max_workers=10)
- API响应1秒/条: 约1-1.5小时(使用max_workers=10)
