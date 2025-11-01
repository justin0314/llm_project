#!/bin/bash

# 电商营销助手 - 第一阶段 CPT 数据生成主脚本

# 注意：不使用 set -e，允许脚本在错误后继续（支持断点续传）

echo "=================================="
echo "电商营销助手 - 第一阶段数据生成"
echo "=================================="
echo ""

# 检查环境变量
if [ -z "$DASHSCOPE_API_KEY" ]; then
    echo "❌ 错误: 请设置 DASHSCOPE_API_KEY 环境变量"
    echo ""
    echo "设置方法:"
    echo "  export DASHSCOPE_API_KEY='your-api-key'"
    echo ""
    echo "获取API密钥: https://dashscope.console.aliyun.com/apiKey"
    exit 1
fi

# 创建必要目录
echo "📁 创建输出目录..."
mkdir -p output/knowledge_docs
mkdir -p output/industry_corpus
mkdir -p output/synthetic_dialogs
mkdir -p output/processed
mkdir -p reports
mkdir -p logs

# 使用Qwen API
API_PROVIDER="qwen3_30b_a3b"
echo "✅ 使用 Qwen3-30B-A3B API (模型: qwen3-30b-a3b, 高性价比)"
echo "💡 支持断点续传：如果中断，重新运行此脚本会自动继续生成"

echo ""
echo "=================================="
echo "第1步: 生成电商营销知识文档 (30%)"
echo "=================================="
python data_generation/generate_knowledge_docs.py \
    --provider $API_PROVIDER \
    --output-dir output/knowledge_docs \
    --num-platform 6000 \
    --num-practice 5000 \
    --num-case 4000

echo ""
echo "=================================="
echo "第2步: 生成行业知识语料 (40%)"
echo "=================================="
python data_generation/generate_industry_corpus.py \
    --provider $API_PROVIDER \
    --output-dir output/industry_corpus \
    --num-report 5000 \
    --num-theory 6000 \
    --num-analysis 4000

echo ""
echo "=================================="
echo "第3步: 生成合成领域对话 (30%)"
echo "=================================="
python data_generation/generate_synthetic_dialogs.py \
    --provider $API_PROVIDER \
    --output-dir output/synthetic_dialogs \
    --num-standard 20000 \
    --num-deep 10000

echo ""
echo "=================================="
echo "第4步: 数据处理和质量检查"
echo "=================================="

# 使用固定的文件名（支持断点续传）
# 知识文档有3个文件
PLATFORM_RULES_FILE="output/knowledge_docs/platform_rules.jsonl"
BEST_PRACTICES_FILE="output/knowledge_docs/best_practices.jsonl"
CASE_STUDIES_FILE="output/knowledge_docs/case_studies.jsonl"

# 行业语料有3个文件
MARKET_REPORTS_FILE="output/industry_corpus/market_reports.jsonl"
MARKETING_THEORY_FILE="output/industry_corpus/marketing_theory.jsonl"
DATA_ANALYSIS_FILE="output/industry_corpus/data_analysis.jsonl"

# 对话数据有2个文件
STANDARD_DIALOG_FILE="output/synthetic_dialogs/standard_dialogs.jsonl"
DEEP_DIALOG_FILE="output/synthetic_dialogs/deep_dialogs.jsonl"

# 合并所有知识文档
echo "合并知识文档文件..."
> output/knowledge_docs/all_knowledge_docs.jsonl
for file in "$PLATFORM_RULES_FILE" "$BEST_PRACTICES_FILE" "$CASE_STUDIES_FILE"; do
    if [ -f "$file" ]; then
        cat "$file" >> output/knowledge_docs/all_knowledge_docs.jsonl
    fi
done

# 合并所有行业语料
echo "合并行业语料文件..."
> output/industry_corpus/all_industry_corpus.jsonl
for file in "$MARKET_REPORTS_FILE" "$MARKETING_THEORY_FILE" "$DATA_ANALYSIS_FILE"; do
    if [ -f "$file" ]; then
        cat "$file" >> output/industry_corpus/all_industry_corpus.jsonl
    fi
done

# 检查文件是否存在并处理
if [ -f "output/knowledge_docs/all_knowledge_docs.jsonl" ] && [ -s "output/knowledge_docs/all_knowledge_docs.jsonl" ]; then
    echo "处理知识文档..."
    python data_processing/process_data.py \
        --input output/knowledge_docs/all_knowledge_docs.jsonl \
        --output output/processed/knowledge_docs_processed.jsonl \
        --type docs
else
    echo "⚠️  警告: 知识文档文件不存在或为空，跳过处理"
fi

if [ -f "output/industry_corpus/all_industry_corpus.jsonl" ] && [ -s "output/industry_corpus/all_industry_corpus.jsonl" ]; then
    echo "处理行业语料..."
    python data_processing/process_data.py \
        --input output/industry_corpus/all_industry_corpus.jsonl \
        --output output/processed/industry_corpus_processed.jsonl \
        --type docs
else
    echo "⚠️  警告: 行业语料文件不存在或为空，跳过处理"
fi

# 合并标准对话和深度对话到一个文件
if [ -f "$STANDARD_DIALOG_FILE" ] || [ -f "$DEEP_DIALOG_FILE" ]; then
    echo "合并对话数据..."
    # 先清空或创建目标文件
    > output/synthetic_dialogs/all_dialogs.jsonl

    if [ -f "$STANDARD_DIALOG_FILE" ]; then
        cat "$STANDARD_DIALOG_FILE" >> output/synthetic_dialogs/all_dialogs.jsonl
    fi

    if [ -f "$DEEP_DIALOG_FILE" ]; then
        cat "$DEEP_DIALOG_FILE" >> output/synthetic_dialogs/all_dialogs.jsonl
    fi

    echo "处理对话数据..."
    python data_processing/process_data.py \
        --input output/synthetic_dialogs/all_dialogs.jsonl \
        --output output/processed/synthetic_dialogs_processed.jsonl \
        --type dialogs
else
    echo "⚠️  警告: 对话数据文件不存在，跳过处理"
fi

echo ""
echo "=================================="
echo "第5步: 生成统计报告"
echo "=================================="
python data_processing/analyze_data.py \
    --knowledge-docs output/processed/knowledge_docs_processed.jsonl \
    --industry-corpus output/processed/industry_corpus_processed.jsonl \
    --dialogs output/processed/synthetic_dialogs_processed.jsonl \
    --output-dir reports

echo ""
echo "=================================="
echo "✅ 数据生成流程完成！"
echo "=================================="
echo ""
echo "📁 输出文件:"
echo "   - 知识文档: output/processed/knowledge_docs_processed.jsonl"
echo "   - 行业语料: output/processed/industry_corpus_processed.jsonl"
echo "   - 对话数据: output/processed/synthetic_dialogs_processed.jsonl"
echo ""
echo "📊 统计报告: reports/data_summary_report.md"
echo ""
echo "💡 提示:"
echo "   - 如果生成中断，重新运行此脚本会自动从断点继续"
echo "   - 日志文件保留最近3天，自动压缩和清理"
echo "   - 原始数据文件："
echo "     知识文档："
echo "       • output/knowledge_docs/platform_rules.jsonl"
echo "       • output/knowledge_docs/best_practices.jsonl"
echo "       • output/knowledge_docs/case_studies.jsonl"
echo "     行业语料："
echo "       • output/industry_corpus/market_reports.jsonl"
echo "       • output/industry_corpus/marketing_theory.jsonl"
echo "       • output/industry_corpus/data_analysis.jsonl"
echo "     对话数据："
echo "       • output/synthetic_dialogs/standard_dialogs.jsonl"
echo "       • output/synthetic_dialogs/deep_dialogs.jsonl"
echo ""
echo "🔜 下一步:"
echo "   1. 查看统计报告评估数据质量"
echo "   2. 如需要可继续生成更多数据"
echo "   3. 转换为预训练格式开始训练"
echo ""
