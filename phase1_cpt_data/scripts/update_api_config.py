#!/usr/bin/env python3
"""
批量替换数据生成脚本中的API配置
将OpenAI/Anthropic API替换为Qwen API
"""

import re
import sys
from pathlib import Path

def update_file(file_path):
    """更新单个文件"""
    print(f"正在处理: {file_path}")

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    original_content = content

    # 1. 替换import语句 - 移除Anthropic
    content = re.sub(
        r'from openai import OpenAI\nfrom anthropic import Anthropic',
        'from openai import OpenAI',
        content
    )

    # 2. 替换__init__方法
    init_pattern = r'def __init__\(self, api_provider="openai", api_key=None\):.*?logger\.info\(f".*?API"\)'

    init_replacement = '''def __init__(self, api_provider="qwen", api_key=None, base_url=None):
        self.api_provider = api_provider

        # 默认使用Qwen API (OpenAI兼容模式)
        api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
        base_url = base_url or "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"

        # 根据不同的provider选择模型
        model_mapping = {
            "qwen": "qwen-max-2025-01-25",  # 最新旗舰模型
            "qwen_plus": "qwen-plus",        # 性价比高
            "qwen_turbo": "qwen-turbo"       # 快速模型
        }

        self.model = model_mapping.get(api_provider, "qwen-max-2025-01-25")
        self.client = OpenAI(api_key=api_key, base_url=base_url)

        logger.info(f"初始化生成器，使用 {api_provider} API (模型: {self.model})")'''

    content = re.sub(init_pattern, init_replacement, content, flags=re.DOTALL)

    # 3. 替换_call_api方法
    call_api_pattern = r'def _call_api\(self, prompt: str,.*?\n\s+raise'

    call_api_replacement = '''def _call_api(self, prompt: str, max_tokens=2500, max_retries=3) -> str:
        """调用LLM API生成内容"""
        for attempt in range(max_retries):
            try:
                # 使用OpenAI兼容的API接口 (Qwen API)
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "你是专业的电商营销专家。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.8,
                    max_tokens=max_tokens
                )
                return response.choices[0].message.content

            except Exception as e:
                logger.warning(f"API调用失败 (尝试 {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise'''

    content = re.sub(call_api_pattern, call_api_replacement, content, flags=re.DOTALL)

    # 4. 替换main函数中的参数
    # 替换choices参数
    content = re.sub(
        r'parser\.add_argument\("--provider", choices=\["openai", "anthropic"\], default="openai",\s+help="API提供商"\)',
        'parser.add_argument("--provider", choices=["qwen", "qwen_plus", "qwen_turbo"], default="qwen",\n                        help="API提供商 (qwen=最新旗舰, qwen_plus=性价比高, qwen_turbo=快速)")',
        content
    )

    # 替换api-key参数help
    content = re.sub(
        r'parser\.add_argument\("--api-key", type=str, help="API密钥"\)',
        'parser.add_argument("--api-key", type=str, help="DashScope API密钥")',
        content
    )

    # 添加base-url参数
    if '--base-url' not in content and 'api-key' in content:
        content = re.sub(
            r'(parser\.add_argument\("--api-key", type=str, help="DashScope API密钥"\))',
            r'\1\n    parser.add_argument("--base-url", type=str, help="API基础URL")',
            content
        )

    # 替换generator初始化调用
    content = re.sub(
        r'generator = (\w+)\(\s+api_provider=args\.provider,\s+api_key=args\.api_key\s+\)',
        r'generator = \1(\n        api_provider=args.provider,\n        api_key=args.api_key,\n        base_url=args.base_url\n    )',
        content
    )

    # 检查是否有修改
    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ 已更新: {file_path}")
        return True
    else:
        print(f"⏭️  无需更新: {file_path}")
        return False

def main():
    # 需要更新的文件列表
    files_to_update = [
        "/Users/yuandonghui/Desktop/llm_project/phase1_cpt_data/data_generation/generate_industry_corpus.py",
        "/Users/yuandonghui/Desktop/llm_project/phase1_cpt_data/data_generation/generate_synthetic_dialogs.py",
    ]

    updated_count = 0
    for file_path in files_to_update:
        if Path(file_path).exists():
            if update_file(file_path):
                updated_count += 1
        else:
            print(f"❌ 文件不存在: {file_path}")

    print(f"\n完成！共更新 {updated_count} 个文件")

if __name__ == "__main__":
    main()
