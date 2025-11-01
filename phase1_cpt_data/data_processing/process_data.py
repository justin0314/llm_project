"""
数据处理和质量检查工具

功能：
1. 数据清洗和格式化
2. 去重处理
3. 质量过滤
4. Token统计
5. 数据转换(JSONL -> 训练格式)
"""

import os
import json
import re
from typing import List, Dict, Set
from collections import defaultdict
import jieba
from tqdm import tqdm
from loguru import logger
from transformers import AutoTokenizer
import hashlib
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_quality_control_config, get_processing_config

logger.add("logs/data_processing_{time}.log", rotation="500 MB")


class DataProcessor:
    """数据处理器"""

    def __init__(self, tokenizer_name=None, config_path=None):
        """
        初始化数据处理器

        Args:
            tokenizer_name: 分词器名称 (可选，优先级高于配置文件)
            config_path: 配置文件路径 (可选，默认使用 config/config.yaml)
        """
        # 从配置文件加载配置
        try:
            proc_config = get_processing_config(config_path, strict=False)
            qc_config = get_quality_control_config(config_path, strict=False)

            # 命令行参数优先级高于配置文件
            tokenizer_name = tokenizer_name or proc_config.get('tokenizer', "Qwen/Qwen2.5-7B")

            # 加载质量控制参数
            self.min_length = qc_config.get('min_length', 100)
            self.max_length = qc_config.get('max_length', 10000)
            self.filter_keywords = qc_config.get('filter_keywords', [
                "我是AI", "作为语言模型", "我不能", "抱歉"
            ])
            self.required_keywords_any = qc_config.get('required_keywords_any', [
                "营销", "活动", "促销", "电商", "商家",
                "用户", "销量", "ROI", "转化", "流量",
                "优惠", "折扣", "客单价", "GMV"
            ])

            logger.info(f"从配置文件加载配置: tokenizer={tokenizer_name}")
            logger.info(f"质量控制参数: min_length={self.min_length}, max_length={self.max_length}")
        except Exception as e:
            # 如果配置文件加载失败，使用硬编码默认值
            logger.warning(f"配置文件加载失败，使用默认配置: {e}")
            tokenizer_name = tokenizer_name or "Qwen/Qwen2.5-7B"

            # 硬编码的质量控制参数
            self.min_length = 100
            self.max_length = 10000
            self.filter_keywords = [
                "我是AI", "作为语言模型", "我不能", "抱歉", "无法提供", "不能回答"
            ]
            self.required_keywords_any = [
                "营销", "活动", "促销", "电商", "商家",
                "用户", "销量", "ROI", "转化", "流量",
                "优惠", "折扣", "客单价", "GMV"
            ]

        logger.info(f"加载分词器: {tokenizer_name}")
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(
                tokenizer_name,
                trust_remote_code=True
            )
        except Exception as e:
            logger.warning(f"加载分词器失败: {e}，使用jieba作为备选")
            self.tokenizer = None

        self.stats = defaultdict(int)

    def clean_text(self, text: str) -> str:
        """清洗文本"""
        if not text:
            return ""

        # 移除多余空白
        text = re.sub(r'\s+', ' ', text)

        # 移除特殊字符（保留中文、英文、数字、常用标点）
        # text = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9\s，。！？；：、,.!?;:\-\(\)\[\]【】《》""'']', '', text)

        # 移除AI相关的元信息
        ai_patterns = [
            r'作为(一个)?AI(助手|模型|语言模型)',
            r'我是(一个)?AI',
            r'我不能',
            r'抱歉，',
            r'对不起，'
        ]

        for pattern in ai_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)

        return text.strip()

    def is_valid_content(self, text: str, min_length=None, max_length=None) -> bool:
        """检查内容是否有效"""

        # 使用配置中的长度限制
        min_length = min_length or self.min_length
        max_length = max_length or self.max_length

        # 长度检查
        if len(text) < min_length or len(text) > max_length:
            self.stats['filtered_by_length'] += 1
            return False

        # 过滤低质量关键词（使用配置）
        for keyword in self.filter_keywords:
            if keyword in text:
                self.stats['filtered_by_keyword'] += 1
                return False

        # 检查是否包含必要的领域关键词（使用配置）
        if not any(keyword in text for keyword in self.required_keywords_any):
            self.stats['filtered_by_relevance'] += 1
            return False

        return True

    def calculate_text_hash(self, text: str) -> str:
        """计算文本哈希值（用于去重）"""
        # 归一化文本（移除空白和标点，转小写）
        normalized = re.sub(r'[^\u4e00-\u9fa5a-zA-Z0-9]', '', text.lower())
        return hashlib.md5(normalized.encode('utf-8')).hexdigest()

    def deduplicate(self, data_list: List[Dict], content_key='content') -> List[Dict]:
        """去重处理"""
        logger.info(f"开始去重，原始数据量: {len(data_list)}")

        seen_hashes: Set[str] = set()
        deduplicated = []

        for item in tqdm(data_list, desc="去重处理"):
            content = item.get(content_key, '')

            # 提取实际内容
            if isinstance(content, dict):
                # 如果是对话格式，提取dialog内容
                if 'dialog' in content:
                    content_str = json.dumps(content['dialog'], ensure_ascii=False)
                else:
                    content_str = json.dumps(content, ensure_ascii=False)
            else:
                content_str = str(content)

            # 计算哈希
            content_hash = self.calculate_text_hash(content_str)

            # 检查是否重复
            if content_hash not in seen_hashes:
                seen_hashes.add(content_hash)
                deduplicated.append(item)
            else:
                self.stats['duplicates_removed'] += 1

        logger.info(f"去重完成，剩余数据量: {len(deduplicated)}, 移除重复: {self.stats['duplicates_removed']}")
        return deduplicated

    def count_tokens(self, text: str) -> int:
        """统计token数量"""
        if self.tokenizer:
            tokens = self.tokenizer.encode(text, add_special_tokens=False)
            return len(tokens)
        else:
            # 使用jieba作为备选
            words = jieba.lcut(text)
            return len(words)

    def process_knowledge_docs(self, input_file: str, output_file: str) -> Dict:
        """处理知识文档数据"""
        logger.info(f"处理知识文档: {input_file}")

        with open(input_file, 'r', encoding='utf-8') as f:
            data = [json.loads(line) for line in f]

        logger.info(f"加载数据: {len(data)} 条")

        # 清洗和过滤
        processed_data = []
        total_tokens = 0

        for item in tqdm(data, desc="处理知识文档"):
            content = item.get('content', '')

            # 清洗
            cleaned_content = self.clean_text(content)

            # 验证
            if not self.is_valid_content(cleaned_content):
                continue

            # 统计tokens
            tokens = self.count_tokens(cleaned_content)
            total_tokens += tokens

            # 更新数据
            item['content'] = cleaned_content
            item['token_count'] = tokens

            processed_data.append(item)
            self.stats['valid_docs'] += 1

        # 去重
        processed_data = self.deduplicate(processed_data, content_key='content')

        # 保存
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            for item in processed_data:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')

        logger.info(f"处理完成，保存到: {output_file}")
        logger.info(f"有效数据: {len(processed_data)}, 总tokens: {total_tokens:,}")

        return {
            'total_docs': len(processed_data),
            'total_tokens': total_tokens,
            'avg_tokens_per_doc': total_tokens / len(processed_data) if processed_data else 0
        }

    def process_dialogs(self, input_file: str, output_file: str) -> Dict:
        """处理对话数据"""
        logger.info(f"处理对话数据: {input_file}")

        with open(input_file, 'r', encoding='utf-8') as f:
            data = [json.loads(line) for line in f]

        logger.info(f"加载对话: {len(data)} 组")

        processed_data = []
        total_tokens = 0

        for item in tqdm(data, desc="处理对话"):
            dialog = item.get('dialog', [])

            if not dialog:
                continue

            # 清洗对话内容
            cleaned_dialog = []
            dialog_tokens = 0

            for turn in dialog:
                merchant_text = self.clean_text(turn.get('merchant', ''))
                expert_text = self.clean_text(turn.get('expert', ''))

                # 验证
                if not merchant_text or not expert_text:
                    continue

                # 统计tokens
                turn_tokens = self.count_tokens(merchant_text + expert_text)
                dialog_tokens += turn_tokens

                cleaned_dialog.append({
                    'turn': turn.get('turn'),
                    'merchant': merchant_text,
                    'expert': expert_text
                })

            # 验证对话有效性
            if not cleaned_dialog or dialog_tokens < 100:
                self.stats['filtered_by_length'] += 1
                continue

            # 更新数据
            item['dialog'] = cleaned_dialog
            item['token_count'] = dialog_tokens
            total_tokens += dialog_tokens

            processed_data.append(item)
            self.stats['valid_dialogs'] += 1

        # 去重
        processed_data = self.deduplicate(processed_data, content_key='dialog')

        # 保存
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            for item in processed_data:
                f.write(json.dumps(item, ensure_ascii=False) + '\n')

        logger.info(f"处理完成，保存到: {output_file}")
        logger.info(f"有效对话: {len(processed_data)}, 总tokens: {total_tokens:,}")

        return {
            'total_dialogs': len(processed_data),
            'total_tokens': total_tokens,
            'avg_tokens_per_dialog': total_tokens / len(processed_data) if processed_data else 0
        }

    def convert_to_pretrain_format(self, input_files: List[str], output_file: str):
        """
        转换为预训练格式
        预训练格式：纯文本，每行一个文档
        """
        logger.info(f"转换为预训练格式，输入文件数: {len(input_files)}")

        all_texts = []
        total_tokens = 0

        for input_file in input_files:
            logger.info(f"处理文件: {input_file}")

            with open(input_file, 'r', encoding='utf-8') as f:
                data = [json.loads(line) for line in f]

            for item in tqdm(data, desc=f"转换 {os.path.basename(input_file)}"):
                # 提取文本内容
                text = ""

                if 'content' in item:
                    # 知识文档格式
                    text = item['content']

                elif 'dialog' in item:
                    # 对话格式，转换为连续文本
                    dialog_texts = []
                    for turn in item['dialog']:
                        merchant = turn.get('merchant', '')
                        expert = turn.get('expert', '')
                        dialog_texts.append(f"商家：{merchant}\n\n营销专家：{expert}")

                    text = "\n\n".join(dialog_texts)

                if text:
                    all_texts.append(text)
                    total_tokens += self.count_tokens(text)

        # 保存为纯文本格式
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            for text in all_texts:
                # 每个文档一行，文档之间用换行分隔
                f.write(text.replace('\n', ' ') + '\n')

        logger.info(f"转换完成，保存到: {output_file}")
        logger.info(f"总文档数: {len(all_texts)}, 总tokens: {total_tokens:,}")

        return {
            'total_documents': len(all_texts),
            'total_tokens': total_tokens
        }

    def get_statistics(self) -> Dict:
        """获取处理统计信息"""
        return dict(self.stats)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="数据处理和质量检查")
    parser.add_argument("--input", type=str, required=True, help="输入文件路径")
    parser.add_argument("--output", type=str, required=True, help="输出文件路径")
    parser.add_argument("--type", choices=["docs", "dialogs"], required=True,
                        help="数据类型")
    parser.add_argument("--tokenizer", type=str, default="Qwen/Qwen2.5-7B",
                        help="分词器")

    args = parser.parse_args()

    processor = DataProcessor(tokenizer_name=args.tokenizer)

    if args.type == "docs":
        stats = processor.process_knowledge_docs(args.input, args.output)
    elif args.type == "dialogs":
        stats = processor.process_dialogs(args.input, args.output)

    print("\n✅ 处理完成！")
    print(f"📊 统计信息:")
    for key, value in stats.items():
        print(f"   {key}: {value:,}")

    print(f"\n📋 过滤统计:")
    for key, value in processor.get_statistics().items():
        print(f"   {key}: {value:,}")


if __name__ == "__main__":
    main()
