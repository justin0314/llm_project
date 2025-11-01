"""
配置文件加载器

用于加载和处理 config.yaml 配置文件。
如果需要启用配置文件支持，可以在数据生成脚本中使用此模块。

使用示例：
    from utils.config_loader import load_config

    # 加载配置
    config = load_config()

    # 获取 API 配置
    api_config = config['api']['qwen3_max']
    model = api_config['model']
    api_key = api_config['api_key']

    # 获取质量控制配置
    qc_config = config['quality_control']
    min_length = qc_config['min_length']
"""

import yaml
import os
from pathlib import Path
from typing import Dict, Any


def load_config(config_path: str = None, strict: bool = True) -> Dict[str, Any]:
    """
    加载配置文件

    Args:
        config_path: 配置文件路径，默认为 config/config.yaml
        strict: 如果为 True，环境变量未设置时抛出异常；否则保留 None

    Returns:
        配置字典

    Raises:
        FileNotFoundError: 配置文件不存在
        yaml.YAMLError: YAML 解析错误
    """
    if config_path is None:
        # 默认配置路径
        project_root = Path(__file__).parent.parent
        config_path = project_root / "config" / "config.yaml"

    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件不存在: {config_path}")

    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)

    # 处理环境变量引用
    config = _process_env_vars(config, strict=strict)

    return config


def _process_env_vars(config: Dict[str, Any], strict: bool = True) -> Dict[str, Any]:
    """
    递归处理配置中的环境变量引用

    将 ${ENV_VAR} 格式的字符串替换为实际的环境变量值

    Args:
        config: 配置字典
        strict: 如果为 True，环境变量未设置时抛出异常；否则保留原值

    Returns:
        处理后的配置字典
    """
    if isinstance(config, dict):
        return {k: _process_env_vars(v, strict) for k, v in config.items()}
    elif isinstance(config, list):
        return [_process_env_vars(item, strict) for item in config]
    elif isinstance(config, str):
        # 检查是否为环境变量引用格式
        if config.startswith('${') and config.endswith('}'):
            env_var_name = config[2:-1]
            env_value = os.getenv(env_var_name)
            if env_value is None:
                if strict:
                    raise ValueError(
                        f"环境变量 {env_var_name} 未设置，"
                        f"请设置后重试: export {env_var_name}=<value>"
                    )
                else:
                    # 非严格模式，保留原值
                    return None
            return env_value
        return config
    else:
        return config


def get_api_config(provider: str = "qwen3_max", config_path: str = None, strict: bool = False) -> Dict[str, Any]:
    """
    获取指定 API 提供商的配置

    Args:
        provider: API 提供商名称
        config_path: 配置文件路径
        strict: 是否严格模式（环境变量必须设置）

    Returns:
        API 配置字典

    Example:
        >>> api_config = get_api_config("qwen3_max")
        >>> print(api_config['model'])
        qwen3-max
    """
    config = load_config(config_path, strict=strict)

    if 'api' not in config:
        raise KeyError("配置文件中缺少 'api' 部分")

    if provider not in config['api']:
        available = ', '.join(config['api'].keys())
        raise KeyError(
            f"未找到提供商 '{provider}' 的配置。"
            f"可用的提供商: {available}"
        )

    return config['api'][provider]


def get_quality_control_config(config_path: str = None, strict: bool = False) -> Dict[str, Any]:
    """
    获取质量控制配置

    Args:
        config_path: 配置文件路径
        strict: 是否严格模式

    Returns:
        质量控制配置字典
    """
    config = load_config(config_path, strict=strict)

    if 'quality_control' not in config:
        raise KeyError("配置文件中缺少 'quality_control' 部分")

    return config['quality_control']


def get_generation_config(config_path: str = None, strict: bool = False) -> Dict[str, Any]:
    """
    获取数据生成配置

    Args:
        config_path: 配置文件路径
        strict: 是否严格模式

    Returns:
        生成配置字典
    """
    config = load_config(config_path, strict=strict)

    if 'generation' not in config:
        raise KeyError("配置文件中缺少 'generation' 部分")

    return config['generation']


def get_processing_config(config_path: str = None, strict: bool = False) -> Dict[str, Any]:
    """
    获取数据处理配置

    Args:
        config_path: 配置文件路径
        strict: 是否严格模式

    Returns:
        处理配置字典
    """
    config = load_config(config_path, strict=strict)

    if 'processing' not in config:
        raise KeyError("配置文件中缺少 'processing' 部分")

    return config['processing']


def get_output_config(config_path: str = None, strict: bool = False) -> Dict[str, Any]:
    """
    获取输出配置

    Args:
        config_path: 配置文件路径
        strict: 是否严格模式

    Returns:
        输出配置字典
    """
    config = load_config(config_path, strict=strict)

    if 'output' not in config:
        raise KeyError("配置文件中缺少 'output' 部分")

    return config['output']


# 使用示例
if __name__ == "__main__":
    import json

    # 加载配置（非严格模式，允许环境变量未设置）
    config = load_config(strict=False)

    print("=" * 50)
    print("配置文件加载测试")
    print("=" * 50)
    print()

    # 显示 API 配置
    print("API 配置:")
    for provider, settings in config['api'].items():
        print(f"  {provider}:")
        print(f"    模型: {settings['model']}")
        print(f"    Base URL: {settings['base_url']}")
        print(f"    Temperature: {settings['temperature']}")
        print(f"    Max Tokens: {settings['max_tokens']}")
        api_key = settings.get('api_key', '')
        if api_key:
            print(f"    API Key: {api_key[:10]}...")
        print()

    # 显示质量控制配置
    print("质量控制配置:")
    qc = config['quality_control']
    print(f"  最小长度: {qc['min_length']}")
    print(f"  最大长度: {qc['max_length']}")
    print(f"  过滤关键词: {', '.join(qc['filter_keywords'][:3])}...")
    print()

    # 显示生成配置
    print("生成配置:")
    gen = config['generation']
    print(f"  批次大小: {gen['batch_size']}")
    print(f"  最大并发数: {gen['max_workers']}")
    print(f"  最大重试次数: {gen['max_retries']}")
    print()

    # 测试辅助函数
    print("测试辅助函数:")
    try:
        api_config = get_api_config("qwen3_max")
        print(f"  ✅ get_api_config('qwen3_max'): {api_config['model']}")

        qc_config = get_quality_control_config()
        print(f"  ✅ get_quality_control_config(): min_length={qc_config['min_length']}")

        gen_config = get_generation_config()
        print(f"  ✅ get_generation_config(): batch_size={gen_config['batch_size']}")

        print()
        print("✅ 所有测试通过！")
        print()
        print("注意: API密钥测试跳过（环境变量未设置）")
        print("如需测试 API 密钥加载，请设置环境变量:")
        print("  export DASHSCOPE_API_KEY=<your-key>")
    except Exception as e:
        print(f"  ❌ 测试失败: {e}")
