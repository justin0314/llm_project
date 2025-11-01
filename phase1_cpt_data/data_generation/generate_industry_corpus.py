"""
行业知识语料生成器
目标：生成 30M tokens 的行业知识语料

包含:
1. 电商行业报告内容
2. 营销理论和方法论
3. 数据分析方法文档
"""

import os
import json
import random
from typing import List, Dict
from openai import OpenAI
from tqdm import tqdm
from loguru import logger
import time
from datetime import datetime
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_api_config, get_generation_config

# 配置日志：保留最近3天的日志，每个文件最大100MB
logger.add(
    "logs/industry_corpus_{time}.log",
    rotation="100 MB",
    retention="3 days",  # 自动删除3天前的日志
    compression="zip"     # 压缩旧日志节省空间
)


class IndustryCorpusGenerator:
    """行业知识语料生成器"""

    def __init__(self, api_provider="qwen3-30b-a3b", api_key=None, base_url=None, config_path=None):
        """
        初始化生成器

        Args:
            api_provider: API提供商 ("qwen3_max", "qwen3-30b-a3b")
            api_key: API密钥 (可选，优先级高于配置文件)
            base_url: API基础URL (可选，优先级高于配置文件)
            config_path: 配置文件路径 (可选，默认使用 config/config.yaml)
        """
        self.api_provider = api_provider

        # 从配置文件加载配置
        try:
            api_config = get_api_config(api_provider, config_path, strict=False)
            gen_config = get_generation_config(config_path, strict=False)

            # 命令行参数优先级高于配置文件
            api_key = api_key or api_config.get('api_key') or os.getenv("DASHSCOPE_API_KEY")
            base_url = base_url or api_config.get('base_url', "https://dashscope.aliyuncs.com/compatible-mode/v1")

            self.model = api_config.get('model', "qwen3-30b-a3b")
            self.temperature = api_config.get('temperature', 0.8)
            self.max_tokens = api_config.get('max_tokens', 2000)
            self.max_retries = gen_config.get('max_retries', 3)
            self.batch_delay = gen_config.get('batch_delay', 1)

            logger.info(f"从配置文件加载配置: provider={api_provider}, model={self.model}")
        except Exception as e:
            # 如果配置文件加载失败，使用硬编码默认值
            logger.warning(f"配置文件加载失败，使用默认配置: {e}")
            api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
            base_url = base_url or "https://dashscope.aliyuncs.com/compatible-mode/v1"

            model_mapping = {
                "qwen3_30b_a3b": "qwen3-30b-a3b",
                "qwen3_max": "qwen3-max"
            }
            self.model = model_mapping.get(api_provider, "qwen3-30b-a3b")
            self.temperature = 0.8
            self.max_tokens = 2000
            self.max_retries = 3
            self.batch_delay = 1

        self.client = OpenAI(api_key=api_key, base_url=base_url)

        # 添加线程锁,用于并发写入文件时的同步
        self._write_lock = threading.Lock()

        logger.info(f"初始化生成器，使用 {api_provider} API (模型: {self.model})")

    def _count_existing_data(self, output_file: str) -> int:
        """统计已存在的数据数量"""
        if not os.path.exists(output_file):
            return 0

        count = 0
        try:
            with open(output_file, 'r', encoding='utf-8') as f:
                for _ in f:
                    count += 1
            logger.info(f"检测到已存在 {count} 条数据")
        except Exception as e:
            logger.warning(f"读取现有数据失败: {e}")
            return 0

        return count

    def _write_single_doc(self, doc_data: Dict, output_file: str):
        """增量写入单条文档数据(线程安全)"""
        try:
            with self._write_lock:
                with open(output_file, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(doc_data, ensure_ascii=False) + '\n')
        except Exception as e:
            logger.error(f"写入数据失败: {e}")
            raise

    def _generate_single_report(self, index: int, report_topics: List[str],
                                dimensions: List[str], industries: List[str],
                                prompt_template: str, output_file: str = None) -> Dict:
        """生成单个行业报告(用于并发执行)"""
        topic = random.choice(report_topics)
        dimension = random.choice(dimensions)
        industry = random.choice(industries)

        prompt = prompt_template.format(
            topic=topic,
            dimension=dimension,
            industry=industry
        )

        try:
            content = self._call_api(prompt)

            doc = {
                "type": "industry_report",
                "topic": topic,
                "dimension": dimension,
                "industry": industry,
                "content": content,
                "generated_at": datetime.now().isoformat()
            }

            # 增量写入到文件（如果提供了输出文件）
            if output_file:
                self._write_single_doc(doc, output_file)

            logger.debug(f"生成行业报告 {index}: {topic}")
            time.sleep(self.batch_delay)
            return doc

        except Exception as e:
            logger.error(f"生成行业报告失败 ({index}): {e}")
            return None

    def generate_industry_reports(self, num_docs=50, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        生成电商行业报告内容

        Args:
            num_docs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续
            max_workers: 并发线程数
        """
        logger.info(f"开始生成行业报告，目标数量：{num_docs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_docs:
                logger.info(f"已存在 {existing_count} 篇报告，达到目标数量 {num_docs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 篇开始生成")

        # 实际需要生成的数量
        actual_num = num_docs - existing_count

        # 报告主题
        report_topics = [
            "电商行业年度发展趋势",
            "消费者购物行为分析",
            "直播电商市场研究",
            "社交电商发展报告",
            "跨境电商市场分析",
            "移动电商用户洞察",
            "电商物流配送研究",
            "电商支付趋势分析",
            "私域流量运营报告",
            "电商会员体系研究"
        ]

        # 报告细分维度
        dimensions = [
            "用户画像与行为",
            "市场规模与增长",
            "竞争格局分析",
            "技术创新应用",
            "营销策略趋势",
            "供应链优化",
            "数据驱动运营"
        ]

        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动", "图书", "全行业"]

        prompt_template = """你是电商行业分析专家。请编写一份专业的行业研究报告内容。

**报告主题**：{topic}
**聚焦维度**：{dimension}
**目标行业**：{industry}

**内容要求**：
1. 专业的行业分析内容（1500-2000字）
2. 必须包含：
   - 背景与现状分析
   - 关键数据和趋势（市场规模、增长率、渗透率等）
   - 典型模式或案例
   - 发展趋势预测
   - 对商家的启示
3. 数据要真实合理，符合行业实际
4. 引用研究方法论（如用户调研、数据分析等）
5. 语言专业、客观、有洞察力

**输出格式**：
使用markdown格式，包含清晰的章节结构和数据表格。

**开始生成报告**：
"""

        docs = []
        success_count = 0

        # 如果提供了输出文件且需要创建目录
        if output_file:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)

        # 使用线程池并发生成
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            futures = []
            for i in range(actual_num):
                future = executor.submit(
                    self._generate_single_report,
                    existing_count + i + 1,
                    report_topics,
                    dimensions,
                    industries,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            # 使用tqdm显示进度
            with tqdm(total=num_docs, desc="生成行业报告", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        docs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"行业报告生成完成，本次成功生成 {success_count} 篇，总计 {existing_count + success_count}/{num_docs} 篇")
        return docs

    def _generate_single_theory(self, index: int, theory_topics: List[str],
                                scenarios: List[str], industries: List[str],
                                merchant_scales: List[str], problem_types: List[str],
                                prompt_template: str, output_file: str = None) -> Dict:
        """生成单个营销理论文档(用于并发执行,支持多维度组合)"""
        topic = random.choice(theory_topics)
        scenario = random.choice(scenarios)
        industry = random.choice(industries)
        scale = random.choice(merchant_scales)
        problem = random.choice(problem_types)

        prompt = prompt_template.format(
            topic=topic,
            scenario=scenario,
            industry=industry,
            scale=scale,
            problem=problem
        )

        try:
            content = self._call_api(prompt)

            doc = {
                "type": "marketing_theory",
                "topic": topic,
                "scenario": scenario,
                "industry": industry,
                "merchant_scale": scale,
                "problem_type": problem,
                "content": content,
                "generated_at": datetime.now().isoformat()
            }

            if output_file:
                self._write_single_doc(doc, output_file)

            logger.debug(f"生成营销理论 {index}: {topic} - {industry} - {problem}")
            time.sleep(self.batch_delay)
            return doc

        except Exception as e:
            logger.error(f"生成营销理论失败 ({index}): {e}")
            return None

    def generate_marketing_theory(self, num_docs=60, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        生成营销理论和方法论文档

        Args:
            num_docs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续
            max_workers: 并发线程数
        """
        logger.info(f"开始生成营销理论文档，目标数量：{num_docs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_docs:
                logger.info(f"已存在 {existing_count} 篇理论文档，达到目标数量 {num_docs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 篇开始生成")

        # 实际需要生成的数量
        actual_num = num_docs - existing_count

        # 营销理论主题 (扩充到25个)
        theory_topics = [
            "4P营销理论在电商中的应用",
            "STP市场细分策略",
            "用户生命周期价值管理(LTV)",
            "漏斗模型与转化优化",
            "AARRR增长模型实践",
            "精准营销与用户分层",
            "促销心理学原理",
            "定价策略与价格弹性",
            "品牌定位与差异化",
            "内容营销方法论",
            "社交媒体营销策略",
            "数据驱动的营销决策",
            "A/B测试方法论",
            "ROI与营销效果评估",
            "客户关系管理(CRM)",
            "用户留存策略与实践",
            "增长黑客方法论",
            "竞争策略与市场定位",
            "跨渠道营销整合",
            "用户激励体系设计",
            "口碑营销与裂变增长",
            "场景化营销策略",
            "情感营销与品牌故事",
            "精益营销与快速迭代",
            "营销自动化实践"
        ]

        # 应用场景 (扩充到15个)
        scenarios = [
            "新品上市",
            "大促活动",
            "日常运营",
            "会员运营",
            "拉新获客",
            "复购提升",
            "品牌建设",
            "存量激活",
            "流失召回",
            "淡季营销",
            "社群运营",
            "私域转化",
            "跨品类扩展",
            "用户升级",
            "危机应对"
        ]

        # 行业维度 (10个)
        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动", "图书", "珠宝", "宠物用品"]

        # 商家规模 (3个)
        merchant_scales = ["小型商家(月销<500)", "中型商家(月销500-5000)", "大型商家(月销>5000)"]

        # 具体问题类型 (20个)
        problem_types = [
            "如何提高转化率",
            "如何降低获客成本",
            "如何提升客单价",
            "如何优化广告投放",
            "如何设计促销活动",
            "如何做好用户分层",
            "如何提升复购率",
            "如何做数据分析",
            "如何选品和定价",
            "如何做内容营销",
            "如何提升品牌力",
            "如何应对竞争",
            "如何提高ROI",
            "如何做用户运营",
            "如何提升留存率",
            "如何做跨渠道营销",
            "如何设计会员体系",
            "如何做活动复盘",
            "如何优化营销流程",
            "如何做精准推荐"
        ]

        prompt_template = """你是营销理论专家。请编写一份关于营销理论在电商场景中应用的文档。

**理论主题**：{topic}
**应用场景**：{scenario}
**目标行业**：{industry}
**商家规模**：{scale}
**核心问题**：{problem}

**内容要求**：
1. 完整的理论应用文档（1200-1800字）
2. 必须包含：
   - 理论核心概念解释
   - 针对{industry}行业的应用方法
   - {scale}的具体实施步骤
   - 解决"{problem}"的关键路径
   - 关键指标与效果评估
   - 实际案例说明（数据脱敏）
   - 常见误区与注意事项
3. 理论讲解要清晰易懂
4. 实践方法要具体可操作
5. 结合{industry}行业和{scale}的实际情况

**输出格式**：
使用markdown格式，包含理论框架图示（文字描述）和数据示例。

**开始生成文档**：
"""

        docs = []
        success_count = 0

        # 如果提供了输出文件且需要创建目录
        if output_file:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)

        # 使用线程池并发生成
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for i in range(actual_num):
                future = executor.submit(
                    self._generate_single_theory,
                    existing_count + i + 1,
                    theory_topics,
                    scenarios,
                    industries,
                    merchant_scales,
                    problem_types,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            with tqdm(total=num_docs, desc="生成营销理论文档", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        docs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"营销理论文档生成完成，本次成功生成 {success_count} 篇，总计 {existing_count + success_count}/{num_docs} 篇")
        return docs

    def _generate_single_analysis(self, index: int, analysis_topics: List[str],
                                   methods: List[str], industries: List[str],
                                   scenarios: List[str], time_granularities: List[str],
                                   prompt_template: str, output_file: str = None) -> Dict:
        """生成单个数据分析方法文档(用于并发执行,支持多维度组合)"""
        topic = random.choice(analysis_topics)
        method = random.choice(methods)
        industry = random.choice(industries)
        scenario = random.choice(scenarios)
        time_granularity = random.choice(time_granularities)

        prompt = prompt_template.format(
            topic=topic,
            method=method,
            industry=industry,
            scenario=scenario,
            time_granularity=time_granularity
        )

        try:
            content = self._call_api(prompt)

            doc = {
                "type": "data_analysis",
                "topic": topic,
                "method": method,
                "industry": industry,
                "scenario": scenario,
                "time_granularity": time_granularity,
                "content": content,
                "generated_at": datetime.now().isoformat()
            }

            if output_file:
                self._write_single_doc(doc, output_file)

            logger.debug(f"生成数据分析文档 {index}: {topic} - {industry} - {scenario}")
            time.sleep(self.batch_delay)
            return doc

        except Exception as e:
            logger.error(f"生成数据分析文档失败 ({index}): {e}")
            return None

    def generate_data_analysis_methods(self, num_docs=40, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        生成数据分析方法文档

        Args:
            num_docs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续
            max_workers: 并发线程数
        """
        logger.info(f"开始生成数据分析方法文档，目标数量：{num_docs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_docs:
                logger.info(f"已存在 {existing_count} 篇分析文档，达到目标数量 {num_docs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 篇开始生成")

        # 实际需要生成的数量
        actual_num = num_docs - existing_count

        # 分析方法主题 (扩充到20个)
        analysis_topics = [
            "用户行为数据分析方法",
            "销售数据趋势分析",
            "活动效果归因分析",
            "用户分群与画像构建",
            "流失预警模型",
            "商品关联分析",
            "价格敏感度分析",
            "库存周转率优化",
            "渠道效果对比分析",
            "复购率提升分析",
            "用户留存分析方法",
            "GMV增长拆解分析",
            "转化漏斗分析",
            "RFM模型应用",
            "同期群分析(Cohort Analysis)",
            "流量来源分析",
            "商品评价分析",
            "竞品数据对标分析",
            "用户路径分析",
            "营销投放效果分析"
        ]

        # 分析工具/方法 (扩充到8个)
        methods = [
            "SQL数据查询",
            "Excel数据透视",
            "Python数据分析",
            "可视化报表",
            "统计检验方法",
            "机器学习建模",
            "BI工具分析",
            "实时数据监控"
        ]

        # 行业维度 (10个)
        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动", "图书", "珠宝", "宠物用品"]

        # 分析场景 (扩充到10个)
        scenarios = [
            "日常运营监控",
            "大促活动期间",
            "异常情况诊断",
            "效果预警提醒",
            "策略优化决策",
            "用户运营分析",
            "商品运营分析",
            "渠道投放分析",
            "会员体系分析",
            "竞争对标分析"
        ]

        # 时间粒度 (4个)
        time_granularities = ["实时", "日度", "周度", "月度"]

        prompt_template = """你是电商数据分析专家。请编写一份数据分析方法指南文档。

**分析主题**：{topic}
**主要方法**：{method}
**目标行业**：{industry}
**分析场景**：{scenario}
**时间粒度**：{time_granularity}

**内容要求**：
1. 完整的分析方法文档（1500-2000字）
2. 必须包含：
   - 分析目标与价值
   - 针对{industry}行业的所需数据指标
   - {scenario}的分析步骤与方法
   - 使用{method}的数据处理技巧
   - {time_granularity}分析的结果解读方法
   - 实际应用案例（包含{industry}行业示例数据）
   - 常见问题与解决方案
3. 提供具体的计算公式
4. 包含示例数据和分析结果
5. 强调可执行性和实用性

**输出格式**：
使用markdown格式，包含数据表格、公式和分析示例。

**开始生成文档**：
"""

        docs = []
        success_count = 0

        # 如果提供了输出文件且需要创建目录
        if output_file:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)

        # 使用线程池并发生成
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for i in range(actual_num):
                future = executor.submit(
                    self._generate_single_analysis,
                    existing_count + i + 1,
                    analysis_topics,
                    methods,
                    industries,
                    scenarios,
                    time_granularities,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            with tqdm(total=num_docs, desc="生成数据分析方法文档", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        docs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"数据分析方法文档生成完成，本次成功生成 {success_count} 篇，总计 {existing_count + success_count}/{num_docs} 篇")
        return docs

    def _call_api(self, prompt: str, max_tokens=None, max_retries=None) -> str:
        """调用LLM API生成内容"""
        max_retries = max_retries or self.max_retries
        for attempt in range(max_retries):
            try:
                # 使用OpenAI兼容的API接口 (Qwen API)
                # 明确禁用 enable_thinking 参数以支持 qwen3-30b-a3b 模型
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "你是专业的电商营销专家。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature,
                    max_tokens=max_tokens or self.max_tokens,
                    stream=False,  # 明确使用非流式调用
                    extra_body={"enable_thinking": False}  # 通过 extra_body 传递特定参数
                )
                return response.choices[0].message.content

            except Exception as e:
                logger.warning(f"API调用失败 (尝试 {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise

    def generate_all(self, output_dir="./output/industry_corpus"):
        """生成所有行业语料"""
        os.makedirs(output_dir, exist_ok=True)

        all_docs = []

        # 1. 行业报告 (35%)
        report_docs = self.generate_industry_reports(num_docs=50)
        all_docs.extend(report_docs)

        # 2. 营销理论 (45%)
        theory_docs = self.generate_marketing_theory(num_docs=60)
        all_docs.extend(theory_docs)

        # 3. 数据分析方法 (20%)
        analysis_docs = self.generate_data_analysis_methods(num_docs=40)
        all_docs.extend(analysis_docs)

        # 保存
        output_file = os.path.join(output_dir, f"industry_corpus_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl")

        with open(output_file, 'w', encoding='utf-8') as f:
            for doc in all_docs:
                f.write(json.dumps(doc, ensure_ascii=False) + '\n')

        logger.info(f"所有行业语料已保存到: {output_file}")
        logger.info(f"总计生成 {len(all_docs)} 篇文档")

        return all_docs, output_file


def main():
    import argparse

    parser = argparse.ArgumentParser(description="生成行业知识语料")
    parser.add_argument("--provider", choices=["qwen3_30b_a3b", "qwen3_max"], default="qwen3_30b_a3b",
                        help="API提供商 (qwen3_30b_a3b=Qwen3-30B高性价比, qwen3_max=Qwen3-Max万亿参数旗舰)")
    parser.add_argument("--api-key", type=str, help="DashScope API密钥")
    parser.add_argument("--base-url", type=str, help="API基础URL")
    parser.add_argument("--output-dir", type=str, default="./output/industry_corpus")
    parser.add_argument("--num-report", type=int, default=3000, help="行业报告数量")
    parser.add_argument("--num-theory", type=int, default=3000, help="营销理论数量")
    parser.add_argument("--num-analysis", type=int, default=2000, help="数据分析文档数量")
    parser.add_argument("--no-resume", action="store_true", help="不使用断点续传，从头开始生成")
    parser.add_argument("--max-workers", type=int, default=5, help="并发线程数(默认5)")

    args = parser.parse_args()

    generator = IndustryCorpusGenerator(
        api_provider=args.provider,
        api_key=args.api_key,
        base_url=args.base_url
    )

    # 创建输出目录
    os.makedirs(args.output_dir, exist_ok=True)

    # 使用固定的文件名，支持断点续传
    report_output_file = os.path.join(args.output_dir, "market_reports.jsonl")
    theory_output_file = os.path.join(args.output_dir, "marketing_theory.jsonl")
    analysis_output_file = os.path.join(args.output_dir, "data_analysis.jsonl")
    resume = not args.no_resume

    # 生成各类文档
    if args.num_report > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成行业报告")
        generator.generate_industry_reports(
            num_docs=args.num_report,
            output_file=report_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    if args.num_theory > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成营销理论")
        generator.generate_marketing_theory(
            num_docs=args.num_theory,
            output_file=theory_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    if args.num_analysis > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成数据分析")
        generator.generate_data_analysis_methods(
            num_docs=args.num_analysis,
            output_file=analysis_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    # 统计最终结果
    report_count = generator._count_existing_data(report_output_file) if os.path.exists(report_output_file) else 0
    theory_count = generator._count_existing_data(theory_output_file) if os.path.exists(theory_output_file) else 0
    analysis_count = generator._count_existing_data(analysis_output_file) if os.path.exists(analysis_output_file) else 0
    total_count = report_count + theory_count + analysis_count

    if total_count > 0:
        print(f"\n✅ 生成完成！")
        print(f"📁 输出文件:")
        if report_count > 0:
            print(f"   - 行业报告: {report_output_file} ({report_count} 篇)")
        if theory_count > 0:
            print(f"   - 营销理论: {theory_output_file} ({theory_count} 篇)")
        if analysis_count > 0:
            print(f"   - 数据分析: {analysis_output_file} ({analysis_count} 篇)")
        print(f"📊 文档总数: {total_count}")
        print(f"   - 行业报告: {report_count}")
        print(f"   - 营销理论: {theory_count}")
        print(f"   - 数据分析: {analysis_count}")
        print(f"\n💡 提示:")
        print(f"   - 如果中断，重新运行此命令会自动从断点继续")
        print(f"   - 使用 --no-resume 参数可以从头开始生成")
    else:
        print(f"\n❌ 生成失败，没有生成任何文档！")
        print("请检查错误日志: logs/industry_corpus_*.log")
        import sys
        sys.exit(1)


if __name__ == "__main__":
    main()
