# 并发数据生成使用指南

本项目已经全面支持并发执行,包括:
1. **函数级并发**: 每个生成器内部的多个数据生成任务可以并发执行
2. **脚本级并发**: 三个数据生成脚本可以同时并发运行

## 架构说明

### 两级并发架构

```
主控脚本 (run_all_concurrent.py)
├── 脚本级并发 (--script-workers, 默认3)
│   ├── generate_industry_corpus.py
│   │   └── 任务级并发 (--max-workers, 默认5)
│   │       ├── 生成行业报告 x N (并发)
│   │       ├── 生成营销理论 x N (并发)
│   │       └── 生成数据分析 x N (并发)
│   ├── generate_synthetic_dialogs.py
│   │   └── 任务级并发 (--max-workers, 默认5)
│   │       ├── 生成标准对话 x N (并发)
│   │       └── 生成深度对话 x N (并发)
│   └── generate_knowledge_docs.py
│       └── 任务级并发 (--max-workers, 默认5)
│           ├── 生成平台规则 x N (并发)
│           ├── 生成最佳实践 x N (并发)
│           └── 生成案例复盘 x N (并发)
```

## 使用方法

### 方法一: 使用主控脚本(推荐)

主控脚本支持三个生成器同时并发运行,最大化利用系统资源。

#### 基本用法

```bash
cd /Users/yuandonghui/Desktop/llm_project/phase1_cpt_data

# 使用默认参数运行所有脚本
python scripts/run_all_concurrent.py

# 自定义并发数
python scripts/run_all_concurrent.py \
    --script-workers 3 \      # 3个脚本同时运行
    --task-workers 10         # 每个脚本内部10个任务并发
```

#### 高级用法

```bash
# 指定数据量和并发参数
python scripts/run_all_concurrent.py \
    --provider qwen3_30b_a3b \
    --script-workers 3 \
    --task-workers 10 \
    --num-report 100 \
    --num-theory 120 \
    --num-analysis 80 \
    --num-standard-dialog 400 \
    --num-deep-dialog 200 \
    --num-platform 120 \
    --num-practice 100 \
    --num-case 80

# 只运行特定脚本
python scripts/run_all_concurrent.py --only-industry  # 只生成行业语料
python scripts/run_all_concurrent.py --only-dialogs   # 只生成对话
python scripts/run_all_concurrent.py --only-knowledge # 只生成知识文档

# 从头开始生成(不使用断点续传)
python scripts/run_all_concurrent.py --no-resume
```

### 方法二: 单独运行每个脚本

每个生成脚本都支持独立运行,并且内部支持并发。

#### 1. 行业语料生成

```bash
python data_generation/generate_industry_corpus.py \
    --provider qwen3_30b_a3b \
    --num-report 50 \
    --num-theory 60 \
    --num-analysis 40 \
    --max-workers 10    # 并发线程数
```

#### 2. 对话生成

```bash
python data_generation/generate_synthetic_dialogs.py \
    --provider qwen3_30b_a3b \
    --num-standard 200 \
    --num-deep 100 \
    --max-workers 10
```

#### 3. 知识文档生成

```bash
python data_generation/generate_knowledge_docs.py \
    --provider qwen3_30b_a3b \
    --num-platform 60 \
    --num-practice 50 \
    --num-case 40 \
    --max-workers 10
```

## 并发参数调优建议

### 脚本级并发 (--script-workers)

- **默认值**: 3 (同时运行3个脚本)
- **推荐设置**:
  - CPU核心数 >= 8: 使用默认值3
  - CPU核心数 < 8: 设置为1或2
  - 内存充足时可以保持3

### 任务级并发 (--max-workers, --task-workers)

- **默认值**: 5
- **推荐设置**:
  - API限流较严: 3-5
  - API限流宽松: 10-20
  - 根据实际API响应速度调整

### 性能优化建议

1. **网络IO密集型**: 本项目主要是API调用,属于IO密集型,可以适当提高并发数
2. **API限流**: 注意API提供商的限流策略,避免过高的并发导致请求失败
3. **内存考虑**: 每个并发任务会占用一定内存,根据系统内存适当调整
4. **推荐配置**:
   ```bash
   # 高性能服务器
   --script-workers 3 --task-workers 20

   # 普通笔记本
   --script-workers 2 --task-workers 5

   # 低配置机器
   --script-workers 1 --task-workers 3
   ```

## 断点续传

所有脚本都支持断点续传功能:

- **自动检测**: 运行时会自动检测已生成的数据量
- **增量生成**: 只生成剩余部分,避免重复
- **线程安全**: 使用文件锁确保并发写入安全

```bash
# 第一次运行(生成50%后中断)
python scripts/run_all_concurrent.py --num-report 100

# 第二次运行(自动从50%继续)
python scripts/run_all_concurrent.py --num-report 100

# 从头开始(忽略已有数据)
python scripts/run_all_concurrent.py --num-report 100 --no-resume
```

## 输出结构

```
output/
├── industry_corpus/
│   ├── market_reports.jsonl        # 行业报告
│   ├── marketing_theory.jsonl      # 营销理论
│   └── data_analysis.jsonl         # 数据分析
├── synthetic_dialogs/
│   ├── standard_dialogs.jsonl      # 标准对话
│   └── deep_dialogs.jsonl          # 深度对话
└── knowledge_docs/
    ├── platform_rules.jsonl        # 平台规则
    ├── best_practices.jsonl        # 最佳实践
    └── case_studies.jsonl          # 案例复盘
```

## 日志文件

- 主控脚本: `logs/run_all_concurrent_{time}.log`
- 行业语料: `logs/industry_corpus_{time}.log`
- 对话生成: `logs/synthetic_dialogs_{time}.log`
- 知识文档: `logs/knowledge_docs_{time}.log`

日志自动管理:
- 单文件最大100MB
- 保留最近3天
- 自动压缩旧日志

## 性能对比

### 串行执行 vs 并发执行

假设单个API调用耗时2秒,需要生成总计600条数据:

**串行执行** (无并发):
- 总耗时: 600 × 2秒 = 1200秒 ≈ 20分钟

**函数级并发** (max-workers=10):
- 总耗时: (600 ÷ 10) × 2秒 = 120秒 ≈ 2分钟
- **提速10倍**

**两级并发** (script-workers=3, task-workers=10):
- 每个脚本200条数据
- 单脚本耗时: (200 ÷ 10) × 2秒 = 40秒
- 三个脚本并发: max(40秒) = 40秒
- **提速30倍**

## 故障排除

### 常见问题

1. **API限流错误**
   ```bash
   # 降低并发数
   python scripts/run_all_concurrent.py --task-workers 3
   ```

2. **内存不足**
   ```bash
   # 减少脚本级并发
   python scripts/run_all_concurrent.py --script-workers 1
   ```

3. **网络超时**
   - 检查网络连接
   - 降低并发数
   - 增加API重试次数(修改配置文件)

4. **文件写入冲突**
   - 本项目使用线程锁,理论上不会发生
   - 如果出现,请检查文件系统权限

## 监控和调试

```bash
# 实时查看日志
tail -f logs/run_all_concurrent_*.log

# 查看进度
# 各脚本会显示进度条,实时显示完成情况

# 查看已生成数据量
wc -l output/industry_corpus/*.jsonl
wc -l output/synthetic_dialogs/*.jsonl
wc -l output/knowledge_docs/*.jsonl
```

## 最佳实践

1. **首次运行**: 使用较小的数据量测试(如--num-report 10)
2. **调优并发**: 根据API响应速度逐步提高并发数
3. **监控资源**: 观察CPU、内存、网络使用情况
4. **定期检查**: 查看日志文件,及时发现问题
5. **断点续传**: 充分利用断点续传,避免从头开始

## 技术细节

### 线程安全

- 使用`threading.Lock()`保护文件写入
- 每个生成器实例有独立的锁
- 并发写入同一文件时自动排队

### 异常处理

- 单个任务失败不影响其他任务
- 自动重试机制(默认3次)
- 详细的错误日志记录

### 资源管理

- 使用`ThreadPoolExecutor`管理线程池
- 自动清理已完成的线程
- `with`语句确保资源正确释放

## 贡献

如有问题或建议,请查看项目文档或联系开发团队。
