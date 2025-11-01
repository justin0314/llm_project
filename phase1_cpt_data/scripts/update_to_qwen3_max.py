#!/usr/bin/env python3
"""
更新所有脚本到Qwen3-Max模型
"""

import re
from pathlib import Path

def update_python_files():
    """更新Python数据生成脚本"""
    files = [
        "data_generation/generate_knowledge_docs.py",
        "data_generation/generate_industry_corpus.py",
        "data_generation/generate_synthetic_dialogs.py"
    ]

    for file_path in files:
        print(f"更新: {file_path}")
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 更新__init__方法的默认provider
        content = re.sub(
            r'def __init__\(self, api_provider="qwen"',
            r'def __init__(self, api_provider="qwen3_max"',
            content
        )

        # 更新model_mapping
        old_mapping = '''model_mapping = {
            "qwen": "qwen-max-2025-01-25",  # 最新旗舰模型
            "qwen_plus": "qwen-plus",        # 性价比高
            "qwen_turbo": "qwen-turbo"       # 快速模型
        }'''

        new_mapping = '''model_mapping = {
            "qwen3_max": "qwen3-max",           # 最新旗舰 Qwen3-Max (万亿参数)
            "qwen_max": "qwen-max-latest",      # Qwen2.5-Max (降价88%)
            "qwen_plus": "qwen-plus",            # 性价比高
            "qwen_turbo": "qwen-turbo"           # 快速模型
        }'''

        content = content.replace(old_mapping, new_mapping)

        # 更新默认模型
        content = re.sub(
            r'self\.model = model_mapping\.get\(api_provider, "qwen-max-2025-01-25"\)',
            r'self.model = model_mapping.get(api_provider, "qwen3-max")',
            content
        )

        # 更新argparse choices
        content = re.sub(
            r'parser\.add_argument\("--provider", choices=\["qwen", "qwen_plus", "qwen_turbo"\], default="qwen"',
            r'parser.add_argument("--provider", choices=["qwen3_max", "qwen_max", "qwen_plus", "qwen_turbo"], default="qwen3_max"',
            content
        )

        # 更新help信息
        content = re.sub(
            r'help="API提供商 \(qwen=最新旗舰, qwen_plus=性价比高, qwen_turbo=快速\)"',
            r'help="API提供商 (qwen3_max=Qwen3-Max万亿参数, qwen_max=Qwen2.5-Max降价88%, qwen_plus=性价比, qwen_turbo=快速)"',
            content
        )

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        print(f"✅ 已更新: {file_path}")

def update_shell_scripts():
    """更新Shell脚本"""
    files = [
        "scripts/run_all.sh",
        "scripts/generate_examples.sh"
    ]

    for file_path in files:
        print(f"更新: {file_path}")
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 更新API_PROVIDER
        content = re.sub(
            r'API_PROVIDER="qwen"',
            r'API_PROVIDER="qwen3_max"',
            content
        )

        # 更新说明文本
        content = re.sub(
            r'echo "✅ 使用 Qwen API \(模型: qwen-max-2025-01-25\)"',
            r'echo "✅ 使用 Qwen3-Max API (模型: qwen3-max, 万亿参数)"',
            content
        )

        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        print(f"✅ 已更新: {file_path}")

def main():
    print("=" * 50)
    print("更新到Qwen3-Max模型")
    print("=" * 50)
    print()

    update_python_files()
    print()
    update_shell_scripts()

    print()
    print("=" * 50)
    print("✅ 所有文件已更新到Qwen3-Max")
    print("=" * 50)

if __name__ == "__main__":
    main()
