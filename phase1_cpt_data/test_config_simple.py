#!/usr/bin/env python3
"""
测试配置加载功能（简化版，不依赖外部库）

验证配置加载器功能正常
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

def test_config_loader():
    """测试配置加载器"""
    print("=" * 60)
    print("测试配置加载器")
    print("=" * 60)

    from utils.config_loader import (
        load_config,
        get_api_config,
        get_quality_control_config,
        get_generation_config,
        get_processing_config,
        get_output_config
    )

    # 加载完整配置
    config = load_config(strict=False)
    print(f"✅ load_config() 成功")
    print(f"   配置包含的部分: {list(config.keys())}")
    print()

    # 测试 API 配置
    print("API 配置测试:")
    for provider in ['qwen3_max', 'qwen_max', 'qwen_plus', 'qwen_turbo']:
        api_config = get_api_config(provider, strict=False)
        print(f"  ✅ {provider:15} -> model={api_config['model']}, temp={api_config['temperature']}")
    print()

    # 测试质量控制配置
    qc_config = get_quality_control_config(strict=False)
    assert qc_config['min_length'] == 100
    assert qc_config['max_length'] == 10000
    assert 'filter_keywords' in qc_config
    assert 'required_keywords_any' in qc_config
    print(f"✅ 质量控制配置:")
    print(f"   min_length: {qc_config['min_length']}")
    print(f"   max_length: {qc_config['max_length']}")
    print(f"   filter_keywords数量: {len(qc_config['filter_keywords'])}")
    print(f"   required_keywords数量: {len(qc_config['required_keywords_any'])}")
    print()

    # 测试生成配置
    gen_config = get_generation_config(strict=False)
    assert gen_config['batch_size'] == 10
    assert gen_config['max_workers'] == 5
    assert gen_config['max_retries'] == 3
    assert gen_config['batch_delay'] == 1
    print(f"✅ 生成配置:")
    print(f"   batch_size: {gen_config['batch_size']}")
    print(f"   max_workers: {gen_config['max_workers']}")
    print(f"   max_retries: {gen_config['max_retries']}")
    print(f"   batch_delay: {gen_config['batch_delay']}")
    print()

    # 测试处理配置
    proc_config = get_processing_config(strict=False)
    assert proc_config['tokenizer'] == "Qwen/Qwen2.5-7B"
    assert proc_config['dedup_threshold'] == 0.85
    print(f"✅ 处理配置:")
    print(f"   tokenizer: {proc_config['tokenizer']}")
    print(f"   dedup_threshold: {proc_config['dedup_threshold']}")
    print()

    # 测试输出配置
    output_config = get_output_config(strict=False)
    assert output_config['format'] == "jsonl"
    assert output_config['base_dir'] == "./output"
    assert output_config['compress'] == True
    print(f"✅ 输出配置:")
    print(f"   format: {output_config['format']}")
    print(f"   base_dir: {output_config['base_dir']}")
    print(f"   compress: {output_config['compress']}")
    print()


def main():
    """运行测试"""
    print("\n" + "=" * 60)
    print("开始测试配置加载功能")
    print("=" * 60)
    print()

    try:
        test_config_loader()

        print("=" * 60)
        print("✅ 所有测试通过！")
        print("=" * 60)
        print()
        print("配置加载功能已成功实现：")
        print("  ✅ 配置文件可以正确加载")
        print("  ✅ 所有配置部分都能正确读取")
        print("  ✅ API配置支持多个提供商")
        print("  ✅ 质量控制配置正确")
        print("  ✅ 生成参数配置正确")
        print("  ✅ 处理配置正确")
        print("  ✅ 输出配置正确")
        print()
        print("注意：")
        print("  - config.yaml 现在被代码正式使用")
        print("  - 命令行参数优先级高于配置文件")
        print("  - 环境变量 DASHSCOPE_API_KEY 需要单独设置")
        print()

        return 0

    except Exception as e:
        print()
        print("=" * 60)
        print(f"❌ 测试失败: {e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
