#!/bin/bash

# 测试断点续传功能的脚本

echo "=================================="
echo "测试断点续传功能"
echo "=================================="
echo ""

# 清理测试环境
echo "1. 清理测试环境..."
rm -f output/synthetic_dialogs/standard_dialogs.jsonl
rm -f output/synthetic_dialogs/deep_dialogs.jsonl
mkdir -p output/synthetic_dialogs

# 第一次运行：生成 5 条数据
echo ""
echo "2. 第一次运行：生成 5 条标准对话..."
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 5 \
    --num-deep 0

# 检查生成的数据量
COUNT1=$(wc -l < output/synthetic_dialogs/standard_dialogs.jsonl 2>/dev/null || echo 0)
echo "   已生成: $COUNT1 条"

# 第二次运行：目标 10 条（应该只生成 5 条新数据）
echo ""
echo "3. 第二次运行：目标 10 条（应该从第 6 条开始）..."
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 10 \
    --num-deep 0

# 检查最终数据量
COUNT2=$(wc -l < output/synthetic_dialogs/standard_dialogs.jsonl 2>/dev/null || echo 0)
echo "   最终数量: $COUNT2 条"

# 验证结果
echo ""
echo "=================================="
if [ "$COUNT2" -ge 10 ]; then
    echo "✅ 测试通过！断点续传功能正常工作"
    echo "   第一次生成: $COUNT1 条"
    echo "   第二次累计: $COUNT2 条"
else
    echo "❌ 测试失败！断点续传功能异常"
    echo "   期望: >= 10 条"
    echo "   实际: $COUNT2 条"
fi
echo "=================================="
echo ""

# 测试 --no-resume 参数
echo "4. 测试 --no-resume 参数（从头开始）..."
python data_generation/generate_synthetic_dialogs.py \
    --num-standard 3 \
    --num-deep 0 \
    --no-resume

COUNT3=$(wc -l < output/synthetic_dialogs/standard_dialogs.jsonl 2>/dev/null || echo 0)
echo "   使用 --no-resume 后的数量: $COUNT3 条"

if [ "$COUNT3" -eq 3 ]; then
    echo "✅ --no-resume 参数测试通过"
else
    echo "⚠️  --no-resume 参数可能未正常工作（期望3条，实际${COUNT3}条）"
fi

echo ""
echo "测试完成！"
