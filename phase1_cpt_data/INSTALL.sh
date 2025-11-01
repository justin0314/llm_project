#!/bin/bash

echo "=================================="
echo "第一阶段 CPT 数据构建工具 - 安装向导"
echo "=================================="
echo ""

# 检查Python版本
echo "🔍 检查Python版本..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.10"

if [ -z "$python_version" ]; then
    echo "❌ 未找到Python3，请先安装Python 3.10或更高版本"
    exit 1
fi

echo "✅ Python版本: $python_version"
echo ""

# 创建虚拟环境（可选）
read -p "是否创建虚拟环境？(y/n): " create_venv
if [ "$create_venv" = "y" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
    source venv/bin/activate
    echo "✅ 虚拟环境已创建并激活"
fi

echo ""
echo "📦 安装依赖包..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ 依赖安装成功"
else
    echo "❌ 依赖安装失败，请检查错误信息"
    exit 1
fi

echo ""
echo "🔑 配置API密钥..."
if [ ! -f .env ]; then
    cp .env.template .env
    echo "✅ 已创建 .env 文件"
    echo ""
    echo "请编辑 .env 文件并填入你的DashScope API密钥："
    echo "  vim .env"
    echo "或"
    echo "  export DASHSCOPE_API_KEY='your-key'"
    echo ""
    echo "获取API密钥: https://dashscope.console.aliyun.com/apiKey"
else
    echo "✅ .env 文件已存在"
fi

echo ""
echo "📁 创建必要目录..."
mkdir -p output/{knowledge_docs,industry_corpus,synthetic_dialogs,processed,examples}
mkdir -p reports
mkdir -p logs

echo "✅ 目录创建完成"

echo ""
echo "=================================="
echo "✅ 安装完成！"
echo "=================================="
echo ""
echo "🚀 下一步："
echo "  1. 配置API密钥:"
echo "     export DASHSCOPE_API_KEY='your-key'"
echo "     获取: https://dashscope.console.aliyun.com/apiKey"
echo ""
echo "  2. 测试运行（生成示例数据）:"
echo "     bash scripts/generate_examples.sh"
echo ""
echo "  3. 查看快速入门指南:"
echo "     cat QUICKSTART.md"
echo ""
echo "  4. 运行完整数据生成:"
echo "     bash scripts/run_all.sh"
echo ""
