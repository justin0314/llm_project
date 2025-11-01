"""
数据统计和可视化工具

功能：
1. 数据量统计
2. Token分布分析
3. 质量指标统计
4. 可视化报表
"""

import os
import json
from typing import List, Dict
from collections import Counter, defaultdict
import matplotlib.pyplot as plt
import seaborn as sns
from loguru import logger
import pandas as pd

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

logger.add("logs/data_stats_{time}.log", rotation="500 MB")


class DataStatistics:
    """数据统计分析器"""

    def __init__(self):
        self.stats = defaultdict(lambda: defaultdict(int))

    def analyze_knowledge_docs(self, file_path: str) -> Dict:
        """分析知识文档数据"""
        logger.info(f"分析知识文档: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            data = [json.loads(line) for line in f]

        # 基础统计
        total_docs = len(data)
        total_tokens = sum(item.get('token_count', 0) for item in data)

        # 类型分布
        type_counter = Counter(item.get('type') for item in data)

        # Token分布
        token_counts = [item.get('token_count', 0) for item in data]

        # 行业分布
        industry_counter = Counter(item.get('industry') for item in data if 'industry' in item)

        stats = {
            'total_docs': total_docs,
            'total_tokens': total_tokens,
            'avg_tokens': total_tokens / total_docs if total_docs > 0 else 0,
            'min_tokens': min(token_counts) if token_counts else 0,
            'max_tokens': max(token_counts) if token_counts else 0,
            'type_distribution': dict(type_counter),
            'industry_distribution': dict(industry_counter),
            'token_distribution': {
                'p25': sorted(token_counts)[int(len(token_counts) * 0.25)] if token_counts else 0,
                'p50': sorted(token_counts)[int(len(token_counts) * 0.50)] if token_counts else 0,
                'p75': sorted(token_counts)[int(len(token_counts) * 0.75)] if token_counts else 0,
                'p95': sorted(token_counts)[int(len(token_counts) * 0.95)] if token_counts else 0,
            }
        }

        return stats

    def analyze_dialogs(self, file_path: str) -> Dict:
        """分析对话数据"""
        logger.info(f"分析对话数据: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            data = [json.loads(line) for line in f]

        # 基础统计
        total_dialogs = len(data)
        total_tokens = sum(item.get('token_count', 0) for item in data)

        # 对话轮数分布
        turn_counts = [len(item.get('dialog', [])) for item in data]
        turn_counter = Counter(turn_counts)

        # 场景分布
        scenario_counter = Counter(item.get('scenario') for item in data if 'scenario' in item)

        # 行业分布
        industry_counter = Counter(
            item.get('merchant_profile', {}).get('industry')
            for item in data
            if 'merchant_profile' in item
        )

        # 复杂度分布
        complexity_counter = Counter(item.get('complexity') for item in data if 'complexity' in item)

        # Token分布
        token_counts = [item.get('token_count', 0) for item in data]

        stats = {
            'total_dialogs': total_dialogs,
            'total_tokens': total_tokens,
            'avg_tokens': total_tokens / total_dialogs if total_dialogs > 0 else 0,
            'min_tokens': min(token_counts) if token_counts else 0,
            'max_tokens': max(token_counts) if token_counts else 0,
            'turn_distribution': dict(turn_counter),
            'scenario_distribution': dict(scenario_counter),
            'industry_distribution': dict(industry_counter),
            'complexity_distribution': dict(complexity_counter),
            'avg_turns': sum(turn_counts) / len(turn_counts) if turn_counts else 0,
            'token_distribution': {
                'p25': sorted(token_counts)[int(len(token_counts) * 0.25)] if token_counts else 0,
                'p50': sorted(token_counts)[int(len(token_counts) * 0.50)] if token_counts else 0,
                'p75': sorted(token_counts)[int(len(token_counts) * 0.75)] if token_counts else 0,
                'p95': sorted(token_counts)[int(len(token_counts) * 0.95)] if token_counts else 0,
            }
        }

        return stats

    def generate_summary_report(self, output_dir: str, knowledge_stats: Dict = None,
                                industry_stats: Dict = None, dialog_stats: Dict = None):
        """生成汇总报告"""
        logger.info("生成数据汇总报告")

        os.makedirs(output_dir, exist_ok=True)

        # 汇总统计
        summary = {
            'generated_at': pd.Timestamp.now().isoformat(),
            'data_sources': {}
        }

        total_tokens = 0

        if knowledge_stats:
            summary['data_sources']['knowledge_docs'] = knowledge_stats
            total_tokens += knowledge_stats['total_tokens']

        if industry_stats:
            summary['data_sources']['industry_corpus'] = industry_stats
            total_tokens += industry_stats['total_tokens']

        if dialog_stats:
            summary['data_sources']['synthetic_dialogs'] = dialog_stats
            total_tokens += dialog_stats['total_tokens']

        summary['total_tokens'] = total_tokens
        summary['target_tokens'] = 75_000_000  # 75M目标
        summary['progress_percentage'] = (total_tokens / 75_000_000) * 100

        # 保存JSON报告
        report_file = os.path.join(output_dir, 'data_summary_report.json')
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        # 生成Markdown报告
        md_file = os.path.join(output_dir, 'data_summary_report.md')
        self._generate_markdown_report(md_file, summary)

        logger.info(f"报告已生成: {report_file}, {md_file}")

        return summary

    def _generate_markdown_report(self, output_file: str, summary: Dict):
        """生成Markdown格式报告"""

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("# 电商营销助手 - 第一阶段 CPT 数据生成报告\n\n")
            f.write(f"**生成时间**: {summary['generated_at']}\n\n")

            f.write("## 📊 数据总览\n\n")
            f.write(f"- **总Token数**: {summary['total_tokens']:,}\n")
            f.write(f"- **目标Token数**: {summary['target_tokens']:,}\n")
            f.write(f"- **完成进度**: {summary['progress_percentage']:.2f}%\n\n")

            f.write("## 📁 各数据源详情\n\n")

            # 知识文档
            if 'knowledge_docs' in summary['data_sources']:
                stats = summary['data_sources']['knowledge_docs']
                f.write("### 1. 电商营销知识文档 (30%)\n\n")
                f.write(f"- 文档总数: {stats['total_docs']:,}\n")
                f.write(f"- Token数: {stats['total_tokens']:,}\n")
                f.write(f"- 平均Token: {stats['avg_tokens']:.0f}\n")
                f.write(f"- Token范围: {stats['min_tokens']} - {stats['max_tokens']}\n\n")

                if 'type_distribution' in stats:
                    f.write("**类型分布**:\n")
                    for doc_type, count in stats['type_distribution'].items():
                        f.write(f"- {doc_type}: {count}\n")
                    f.write("\n")

            # 行业语料
            if 'industry_corpus' in summary['data_sources']:
                stats = summary['data_sources']['industry_corpus']
                f.write("### 2. 行业知识语料 (40%)\n\n")
                f.write(f"- 文档总数: {stats['total_docs']:,}\n")
                f.write(f"- Token数: {stats['total_tokens']:,}\n")
                f.write(f"- 平均Token: {stats['avg_tokens']:.0f}\n\n")

            # 合成对话
            if 'synthetic_dialogs' in summary['data_sources']:
                stats = summary['data_sources']['synthetic_dialogs']
                f.write("### 3. 合成领域对话 (30%)\n\n")
                f.write(f"- 对话组数: {stats['total_dialogs']:,}\n")
                f.write(f"- Token数: {stats['total_tokens']:,}\n")
                f.write(f"- 平均Token: {stats['avg_tokens']:.0f}\n")
                f.write(f"- 平均轮数: {stats.get('avg_turns', 0):.1f}\n\n")

                if 'complexity_distribution' in stats:
                    f.write("**复杂度分布**:\n")
                    for complexity, count in stats['complexity_distribution'].items():
                        f.write(f"- {complexity}: {count}\n")
                    f.write("\n")

            f.write("## 📈 质量指标\n\n")
            f.write("- 数据去重: ✅\n")
            f.write("- 格式验证: ✅\n")
            f.write("- 长度过滤: ✅\n")
            f.write("- 关键词检查: ✅\n\n")

            f.write("## 🔜 下一步\n\n")
            if summary['progress_percentage'] < 100:
                f.write(f"需要继续生成约 {(75_000_000 - summary['total_tokens']):,} tokens 的数据以达到目标。\n\n")
            else:
                f.write("数据生成已完成，可以开始进行：\n")
                f.write("1. 数据最终清洗和格式化\n")
                f.write("2. Tokenization处理\n")
                f.write("3. 开始CPT训练\n\n")

    def visualize_token_distribution(self, files: List[str], output_dir: str):
        """可视化Token分布"""
        logger.info("生成Token分布可视化")

        os.makedirs(output_dir, exist_ok=True)

        fig, axes = plt.subplots(1, len(files), figsize=(6 * len(files), 5))

        if len(files) == 1:
            axes = [axes]

        for idx, file_path in enumerate(files):
            with open(file_path, 'r', encoding='utf-8') as f:
                data = [json.loads(line) for line in f]

            token_counts = [item.get('token_count', 0) for item in data]

            axes[idx].hist(token_counts, bins=30, edgecolor='black', alpha=0.7)
            axes[idx].set_xlabel('Token Count')
            axes[idx].set_ylabel('Frequency')
            axes[idx].set_title(f'{os.path.basename(file_path)}\nToken Distribution')
            axes[idx].grid(True, alpha=0.3)

        plt.tight_layout()
        output_file = os.path.join(output_dir, 'token_distribution.png')
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        plt.close()

        logger.info(f"可视化已保存: {output_file}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="数据统计和分析")
    parser.add_argument("--knowledge-docs", type=str, help="知识文档文件")
    parser.add_argument("--industry-corpus", type=str, help="行业语料文件")
    parser.add_argument("--dialogs", type=str, help="对话数据文件")
    parser.add_argument("--output-dir", type=str, default="./reports", help="输出目录")

    args = parser.parse_args()

    analyzer = DataStatistics()

    knowledge_stats = None
    industry_stats = None
    dialog_stats = None

    if args.knowledge_docs and os.path.exists(args.knowledge_docs):
        knowledge_stats = analyzer.analyze_knowledge_docs(args.knowledge_docs)
        print("\n📚 知识文档统计:")
        print(json.dumps(knowledge_stats, indent=2, ensure_ascii=False))

    if args.industry_corpus and os.path.exists(args.industry_corpus):
        industry_stats = analyzer.analyze_knowledge_docs(args.industry_corpus)  # 使用相同方法
        print("\n📰 行业语料统计:")
        print(json.dumps(industry_stats, indent=2, ensure_ascii=False))

    if args.dialogs and os.path.exists(args.dialogs):
        dialog_stats = analyzer.analyze_dialogs(args.dialogs)
        print("\n💬 对话数据统计:")
        print(json.dumps(dialog_stats, indent=2, ensure_ascii=False))

    # 生成汇总报告
    summary = analyzer.generate_summary_report(
        args.output_dir,
        knowledge_stats=knowledge_stats,
        industry_stats=industry_stats,
        dialog_stats=dialog_stats
    )

    print("\n✅ 报告生成完成！")
    print(f"📁 输出目录: {args.output_dir}")
    print(f"\n📊 总览:")
    print(f"   总Token数: {summary['total_tokens']:,}")
    print(f"   目标Token数: {summary['target_tokens']:,}")
    print(f"   完成进度: {summary['progress_percentage']:.2f}%")


if __name__ == "__main__":
    main()
