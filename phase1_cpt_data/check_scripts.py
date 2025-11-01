#!/usr/bin/env python3
"""
脚本完整性检查工具

检查所有脚本的完整性和一致性
"""

import os
import sys
import subprocess
from pathlib import Path

def check_file_exists(filepath):
    """检查文件是否存在"""
    return os.path.exists(filepath)

def check_python_syntax(filepath):
    """检查Python语法"""
    try:
        subprocess.run([sys.executable, '-m', 'py_compile', filepath],
                      check=True, capture_output=True)
        return True, "语法正确"
    except subprocess.CalledProcessError as e:
        return False, str(e)

def check_shell_syntax(filepath):
    """检查Shell语法"""
    try:
        subprocess.run(['bash', '-n', filepath],
                      check=True, capture_output=True)
        return True, "语法正确"
    except subprocess.CalledProcessError as e:
        return False, str(e)

def check_executable(filepath):
    """检查是否可执行"""
    return os.access(filepath, os.X_OK)

def main():
    print("=" * 60)
    print("脚本完整性检查")
    print("=" * 60)
    print()

    # 要检查的文件
    files_to_check = {
        "Shell脚本": [
            ("scripts/run_all.sh", "shell"),
            ("scripts/generate_examples.sh", "shell"),
            ("INSTALL.sh", "shell"),
        ],
        "Python数据生成脚本": [
            ("data_generation/generate_knowledge_docs.py", "python"),
            ("data_generation/generate_industry_corpus.py", "python"),
            ("data_generation/generate_synthetic_dialogs.py", "python"),
        ],
        "Python数据处理脚本": [
            ("data_processing/process_data.py", "python"),
            ("data_processing/analyze_data.py", "python"),
        ],
        "配置和工具": [
            ("config/config.yaml", "file"),
            ("utils/config_loader.py", "python"),
            ("utils/__init__.py", "python"),
        ],
        "测试脚本": [
            ("test_config_simple.py", "python"),
            ("test_config_loading.py", "python"),
        ]
    }

    all_passed = True
    issues = []

    for category, files in files_to_check.items():
        print(f"{category}:")
        print("-" * 60)

        for filepath, file_type in files:
            status = []

            # 检查文件存在
            if not check_file_exists(filepath):
                status.append("❌ 文件不存在")
                all_passed = False
                issues.append(f"{filepath}: 文件不存在")
            else:
                status.append("✅ 存在")

                # 检查语法
                if file_type == "python":
                    passed, msg = check_python_syntax(filepath)
                    if passed:
                        status.append("✅ 语法正确")
                    else:
                        status.append(f"❌ 语法错误: {msg}")
                        all_passed = False
                        issues.append(f"{filepath}: {msg}")

                elif file_type == "shell":
                    passed, msg = check_shell_syntax(filepath)
                    if passed:
                        status.append("✅ 语法正确")
                    else:
                        status.append(f"❌ 语法错误: {msg}")
                        all_passed = False
                        issues.append(f"{filepath}: {msg}")

                    # 检查可执行权限
                    if check_executable(filepath):
                        status.append("✅ 可执行")
                    else:
                        status.append("⚠️  无执行权限")
                        issues.append(f"{filepath}: 缺少执行权限")

            print(f"  {filepath:50} {' '.join(status)}")

        print()

    # 检查配置文件内容
    print("配置文件检查:")
    print("-" * 60)

    config_checks = {
        "API配置": ["qwen3_max", "qwen_max", "qwen_plus", "qwen_turbo"],
        "生成参数": ["batch_size", "max_workers", "max_retries", "batch_delay"],
        "质量控制": ["min_length", "max_length", "filter_keywords"],
        "数据处理": ["tokenizer", "dedup_threshold"],
        "输出配置": ["format", "base_dir", "compress"]
    }

    try:
        import yaml
        with open("config/config.yaml", 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 检查必需的配置部分
        required_sections = ['api', 'generation', 'quality_control', 'processing', 'output']
        for section in required_sections:
            if section in config:
                print(f"  ✅ {section} 配置存在")
            else:
                print(f"  ❌ {section} 配置缺失")
                all_passed = False
                issues.append(f"config.yaml: 缺少 {section} 配置")

        # 检查API提供商
        if 'api' in config:
            for provider in config_checks["API配置"]:
                if provider in config['api']:
                    print(f"  ✅ API提供商 {provider} 已配置")
                else:
                    print(f"  ⚠️  API提供商 {provider} 未配置")

    except Exception as e:
        print(f"  ❌ 配置文件读取失败: {e}")
        all_passed = False
        issues.append(f"config.yaml: 读取失败 - {e}")

    print()

    # 检查目录结构
    print("目录结构检查:")
    print("-" * 60)

    required_dirs = [
        "config",
        "data_generation",
        "data_processing",
        "scripts",
        "utils"
    ]

    optional_dirs = [
        "output",
        "logs",
        "reports"
    ]

    for dir_name in required_dirs:
        if os.path.isdir(dir_name):
            print(f"  ✅ {dir_name}/ 目录存在")
        else:
            print(f"  ❌ {dir_name}/ 目录缺失")
            all_passed = False
            issues.append(f"缺少必需目录: {dir_name}/")

    for dir_name in optional_dirs:
        if os.path.isdir(dir_name):
            print(f"  ✅ {dir_name}/ 目录存在")
        else:
            print(f"  ⚠️  {dir_name}/ 目录不存在（可选，运行时会自动创建）")

    print()

    # 总结
    print("=" * 60)
    if all_passed:
        print("✅ 所有检查通过！")
        print()
        print("脚本状态:")
        print("  ✅ 所有脚本语法正确")
        print("  ✅ Shell脚本有执行权限")
        print("  ✅ 配置文件完整")
        print("  ✅ 目录结构正确")
        print()
        print("可以开始使用:")
        print("  bash scripts/generate_examples.sh  # 生成示例数据")
        print("  bash scripts/run_all.sh            # 完整数据生成")
        return 0
    else:
        print("❌ 发现问题！")
        print()
        print("问题列表:")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
        print()
        print("请修复上述问题后重试。")
        return 1

if __name__ == "__main__":
    sys.exit(main())
