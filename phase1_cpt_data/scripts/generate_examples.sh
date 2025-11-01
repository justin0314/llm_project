#!/bin/bash

# 生成少量示例数据用于测试和验证

echo "=================================="
echo "生成示例数据（用于测试）"
echo "=================================="
echo ""

# 检查环境变量
if [ -z "$DASHSCOPE_API_KEY" ]; then
    echo "❌ 错误: 请设置 DASHSCOPE_API_KEY 环境变量"
    echo ""
    echo "设置方法："
    echo "  export DASHSCOPE_API_KEY='your-api-key'"
    echo ""
    echo "获取API密钥: https://dashscope.console.aliyun.com/apiKey"
    exit 1
fi

# 使用Qwen API
API_PROVIDER="qwen3_30b_a3b"
echo "✅ 使用 Qwen3-30B-A3B API (模型: qwen3-30b-a3b, 高性价比)"

# 创建示例输出目录
mkdir -p output/examples
mkdir -p logs

echo ""
echo "📝 生成示例知识文档（5篇）..."
python data_generation/generate_knowledge_docs.py \
    --provider $API_PROVIDER \
    --output-dir output/examples \
    --num-platform 2 \
    --num-practice 2 \
    --num-case 1

echo ""
echo "📝 生成示例行业语料（5篇）..."
python data_generation/generate_industry_corpus.py \
    --provider $API_PROVIDER \
    --output-dir output/examples \
    --num-report 2 \
    --num-theory 2 \
    --num-analysis 1

echo ""
echo "📝 生成示例对话数据（5组）..."
python data_generation/generate_synthetic_dialogs.py \
    --provider $API_PROVIDER \
    --output-dir output/examples \
    --num-standard 3 \
    --num-deep 2

echo ""
echo "=================================="
echo "✅ 示例数据生成完成！"
echo "=================================="
echo ""
echo "📁 输出目录: output/examples/"
echo ""
echo "查看生成的数据："
echo "  ls -lh output/examples/"
echo ""
echo "查看数据内容："
echo "  cat output/examples/*.jsonl | head -20"
echo ""
echo "🔜 如果示例数据质量满意，可以运行完整数据生成："
echo "  bash scripts/run_all.sh"
echo ""
