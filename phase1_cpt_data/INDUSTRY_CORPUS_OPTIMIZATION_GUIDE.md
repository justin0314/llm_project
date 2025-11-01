# generate_industry_corpus.py 优化指南

由于此文件与 generate_knowledge_docs.py 结构完全相同，请按照以下步骤手动应用优化：

## 需要修改的部分

### 1. 更新日志配置（第27行）

```python
# 替换
logger.add("logs/industry_corpus_{time}.log", rotation="500 MB")

# 为
logger.add(
    "logs/industry_corpus_{time}.log",
    rotation="100 MB",
    retention="3 days",
    compression="zip"
)
```

### 2. 添加辅助方法（在 __init__ 方法之后）

复制 generate_knowledge_docs.py 中的：
- `_count_existing_data()`
- `_write_single_doc()`

### 3. 修改三个生成方法

为以下方法添加 `output_file=None, resume=True` 参数：
- `generate_industry_reports()`
- `generate_marketing_theory()`
- `generate_data_analysis_methods()`

每个方法需要：
1. 在开始添加断点续传逻辑（检查 existing_count）
2. 使用 actual_num = num_docs - existing_count
3. 循环使用 tqdm(range(actual_num), initial=existing_count, total=num_docs)
4. 每次生成后调用 `self._write_single_doc(doc, output_file)`
5. 更新日志输出格式

### 4. 更新 main() 函数（第405行开始）

```python
def main():
    import argparse

    parser = argparse.ArgumentParser(description="生成行业知识语料")
    parser.add_argument("--provider", choices=["qwen3_30b_a3b", "qwen3_max"], default="qwen3_30b_a3b")
    parser.add_argument("--api-key", type=str, help="DashScope API密钥")
    parser.add_argument("--base-url", type=str, help="API基础URL")
    parser.add_argument("--output-dir", type=str, default="./output/industry_corpus")
    parser.add_argument("--num-report", type=int, default=50)
    parser.add_argument("--num-theory", type=int, default=60)
    parser.add_argument("--num-analysis", type=int, default=40)
    parser.add_argument("--no-resume", action="store_true", help="不使用断点续传")

    args = parser.parse_args()

    generator = IndustryCorpusGenerator(
        api_provider=args.provider,
        api_key=args.api_key,
        base_url=args.base_url
    )

    # 创建输出目录
    os.makedirs(args.output_dir, exist_ok=True)

    # 使用固定的文件名，支持断点续传
    report_output_file = os.path.join(args.output_dir, "market_reports.jsonl")
    theory_output_file = os.path.join(args.output_dir, "marketing_theory.jsonl")
    analysis_output_file = os.path.join(args.output_dir, "data_analysis.jsonl")
    resume = not args.no_resume

    # 生成各类文档
    if args.num_report > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成行业报告")
        generator.generate_industry_reports(
            num_docs=args.num_report,
            output_file=report_output_file,
            resume=resume
        )

    if args.num_theory > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成营销理论")
        generator.generate_marketing_theory(
            num_docs=args.num_theory,
            output_file=theory_output_file,
            resume=resume
        )

    if args.num_analysis > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成数据分析")
        generator.generate_data_analysis_methods(
            num_docs=args.num_analysis,
            output_file=analysis_output_file,
            resume=resume
        )

    # 统计最终结果
    report_count = generator._count_existing_data(report_output_file) if os.path.exists(report_output_file) else 0
    theory_count = generator._count_existing_data(theory_output_file) if os.path.exists(theory_output_file) else 0
    analysis_count = generator._count_existing_data(analysis_output_file) if os.path.exists(analysis_output_file) else 0
    total_count = report_count + theory_count + analysis_count

    if total_count > 0:
        print(f"\n✅ 生成完成！")
        print(f"📁 输出文件:")
        if report_count > 0:
            print(f"   - 行业报告: {report_output_file} ({report_count} 篇)")
        if theory_count > 0:
            print(f"   - 营销理论: {theory_output_file} ({theory_count} 篇)")
        if analysis_count > 0:
            print(f"   - 数据分析: {analysis_output_file} ({analysis_count} 篇)")
        print(f"📊 文档总数: {total_count}")
        print(f"💡 提示:")
        print(f"   - 如果中断，重新运行此命令会自动从断点继续")
        print(f"   - 使用 --no-resume 参数可以从头开始生成")
    else:
        print(f"\n❌ 生成失败！")
        print("请检查错误日志: logs/industry_corpus_*.log")
        import sys
        sys.exit(1)
```

## 参考

完整实现请参考 `generate_knowledge_docs.py` 的优化版本。
所有优化模式完全一致。
