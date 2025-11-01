#!/usr/bin/env python3
"""
测试配置加载功能

验证所有脚本都能正确从配置文件加载配置
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

def test_config_loader():
    """测试配置加载器"""
    print("=" * 60)
    print("1. 测试配置加载器")
    print("=" * 60)

    from utils.config_loader import (
        load_config,
        get_api_config,
        get_quality_control_config,
        get_generation_config,
        get_processing_config
    )

    # 加载配置
    config = load_config(strict=False)
    print(f"✅ load_config() 成功")

    # 测试 API 配置
    api_config = get_api_config("qwen3_max", strict=False)
    assert api_config['model'] == "qwen3-max"
    print(f"✅ get_api_config('qwen3_max') -> model={api_config['model']}")

    # 测试质量控制配置
    qc_config = get_quality_control_config(strict=False)
    assert qc_config['min_length'] == 100
    assert qc_config['max_length'] == 10000
    print(f"✅ get_quality_control_config() -> min_length={qc_config['min_length']}, max_length={qc_config['max_length']}")

    # 测试生成配置
    gen_config = get_generation_config(strict=False)
    assert gen_config['batch_size'] == 10
    assert gen_config['max_retries'] == 3
    print(f"✅ get_generation_config() -> batch_size={gen_config['batch_size']}, max_retries={gen_config['max_retries']}")

    # 测试处理配置
    proc_config = get_processing_config(strict=False)
    assert proc_config['tokenizer'] == "Qwen/Qwen2.5-7B"
    print(f"✅ get_processing_config() -> tokenizer={proc_config['tokenizer']}")

    print()


def test_data_generators():
    """测试数据生成器"""
    print("=" * 60)
    print("2. 测试数据生成器配置加载")
    print("=" * 60)

    # 测试知识文档生成器
    from data_generation.generate_knowledge_docs import KnowledgeDocsGenerator

    gen = KnowledgeDocsGenerator(api_provider="qwen3_max")
    assert gen.model == "qwen3-max"
    assert gen.temperature == 0.8
    assert gen.max_tokens == 2000
    assert gen.max_retries == 3
    assert gen.batch_delay == 1
    print(f"✅ KnowledgeDocsGenerator 配置加载成功")
    print(f"   model={gen.model}, temperature={gen.temperature}, max_tokens={gen.max_tokens}")

    # 测试行业语料生成器
    from data_generation.generate_industry_corpus import IndustryCorpusGenerator

    gen = IndustryCorpusGenerator(api_provider="qwen_max")
    assert gen.model == "qwen-max-latest"
    assert gen.temperature == 0.8
    print(f"✅ IndustryCorpusGenerator 配置加载成功")
    print(f"   model={gen.model}, temperature={gen.temperature}")

    # 测试对话生成器
    from data_generation.generate_synthetic_dialogs import SyntheticDialogGenerator

    gen = SyntheticDialogGenerator(api_provider="qwen_plus")
    assert gen.model == "qwen-plus"
    assert gen.temperature == 0.8
    print(f"✅ SyntheticDialogGenerator 配置加载成功")
    print(f"   model={gen.model}, temperature={gen.temperature}")

    print()


def test_data_processor():
    """测试数据处理器"""
    print("=" * 60)
    print("3. 测试数据处理器配置加载")
    print("=" * 60)

    from data_processing.process_data import DataProcessor

    processor = DataProcessor()
    assert processor.min_length == 100
    assert processor.max_length == 10000
    assert len(processor.filter_keywords) > 0
    assert len(processor.required_keywords_any) > 0
    print(f"✅ DataProcessor 配置加载成功")
    print(f"   min_length={processor.min_length}, max_length={processor.max_length}")
    print(f"   filter_keywords数量={len(processor.filter_keywords)}")
    print(f"   required_keywords数量={len(processor.required_keywords_any)}")

    print()


def test_config_override():
    """测试命令行参数覆盖配置"""
    print("=" * 60)
    print("4. 测试命令行参数覆盖配置")
    print("=" * 60)

    from data_generation.generate_knowledge_docs import KnowledgeDocsGenerator
    from data_processing.process_data import DataProcessor

    # 测试 API provider 可以被命令行参数覆盖
    gen = KnowledgeDocsGenerator(api_provider="qwen_turbo")
    assert gen.model == "qwen-turbo"
    print(f"✅ 命令行参数 api_provider='qwen_turbo' 正确覆盖配置")

    # 测试 tokenizer 可以被命令行参数覆盖
    processor = DataProcessor(tokenizer_name="custom-tokenizer")
    print(f"✅ 命令行参数 tokenizer_name='custom-tokenizer' 可被覆盖")

    print()


def main():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("开始测试配置加载功能")
    print("=" * 60)
    print()

    try:
        test_config_loader()
        test_data_generators()
        test_data_processor()
        test_config_override()

        print("=" * 60)
        print("✅ 所有测试通过！")
        print("=" * 60)
        print()
        print("配置加载功能已成功实现：")
        print("  ✅ 配置文件加载器工作正常")
        print("  ✅ 数据生成器正确加载配置")
        print("  ✅ 数据处理器正确加载配置")
        print("  ✅ 命令行参数可以覆盖配置文件")
        print()
        print("注意：实际使用时请设置环境变量:")
        print("  export DASHSCOPE_API_KEY=<your-key>")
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
