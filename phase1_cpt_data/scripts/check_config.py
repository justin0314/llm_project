#!/usr/bin/env python
"""
快速检查脚本配置
验证各个脚本的默认参数是否正确
"""

import subprocess
import sys
from pathlib import Path


def check_script_defaults(script_name, expected_help_output):
    """检查脚本的默认参数"""
    script_path = Path(__file__).parent.parent / "data_generation" / script_name

    cmd = ["python", str(script_path), "--help"]

    result = subprocess.run(cmd, capture_output=True, text=True)

    print(f"\n{'='*60}")
    print(f"脚本: {script_name}")
    print(f"{'='*60}")

    # 检查关键参数
    for key, expected_value in expected_help_output.items():
        if f"default: {expected_value}" in result.stdout or f"(默认{expected_value}" in result.stdout:
            print(f"✅ {key}: {expected_value}")
        else:
            # 尝试找到实际值
            lines = result.stdout.split('\n')
            for line in lines:
                if key in line.lower():
                    print(f"❌ {key}: 期望 {expected_value}, 但在帮助中找到: {line.strip()}")
                    break
            else:
                print(f"⚠️  {key}: 未找到相关信息")


def main():
    print("检查各脚本的默认参数配置...")

    # 检查 generate_industry_corpus.py
    check_script_defaults("generate_industry_corpus.py", {
        "num-report": 3000,
        "num-theory": 3000,
        "num-analysis": 2000,
        "max-workers": 5
    })

    # 检查 generate_synthetic_dialogs.py
    check_script_defaults("generate_synthetic_dialogs.py", {
        "num-standard": 10000,
        "num-deep": 5000,
        "max-workers": 5
    })

    # 检查 generate_knowledge_docs.py
    check_script_defaults("generate_knowledge_docs.py", {
        "num-platform": 3000,
        "num-practice": 3000,
        "num-case": 2000,
        "max-workers": 5
    })

    # 检查主控脚本
    check_script_defaults("../scripts/run_all_concurrent.py", {
        "script-workers": 3,
        "task-workers": 5,
        "num-report": 3000,
        "num-standard-dialog": 10000
    })

    print("\n" + "="*60)
    print("检查完成!")
    print("="*60)


if __name__ == "__main__":
    main()
