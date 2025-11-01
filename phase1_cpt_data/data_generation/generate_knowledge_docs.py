"""
电商营销知识文档生成器
目标：生成 22.5M tokens 的电商营销知识文档

包含：
1. 平台官方营销规则文档
2. 活动配置指南和最佳实践
3. 历史成功案例复盘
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
    "logs/knowledge_docs_{time}.log",
    rotation="100 MB",
    retention="3 days",  # 自动删除3天前的日志
    compression="zip"     # 压缩旧日志节省空间
)


class KnowledgeDocsGenerator:
    """电商营销知识文档生成器"""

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

        logger.info(f"初始化知识文档生成器，使用 {api_provider} API (模型: {self.model})")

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

    def _generate_single_platform_rule(self, index: int, rule_types: List[str],
                                       industries: List[str], merchant_scales: List[str],
                                       application_scenarios: List[str], prompt_template: str,
                                       output_file: str = None) -> Dict:
        """生成单个平台规则文档(用于并发执行,支持多维度组合)"""
        rule_type = random.choice(rule_types)
        industry = random.choice(industries)
        scale = random.choice(merchant_scales)
        scenario = random.choice(application_scenarios)

        prompt = prompt_template.format(
            rule_type=rule_type,
            industry=industry,
            scale=scale,
            scenario=scenario
        )

        try:
            content = self._call_api(prompt)

            doc = {
                "type": "platform_rules",
                "rule_type": rule_type,
                "industry": industry,
                "merchant_scale": scale,
                "application_scenario": scenario,
                "content": content,
                "generated_at": datetime.now().isoformat()
            }

            if output_file:
                self._write_single_doc(doc, output_file)

            logger.debug(f"生成规则文档 {index}: {rule_type} - {industry} - {scenario}")
            time.sleep(self.batch_delay)
            return doc

        except Exception as e:
            logger.error(f"生成规则文档失败 ({index}): {e}")
            return None

    def generate_platform_rules(self, num_docs=50, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        生成平台营销规则文档

        Args:
            num_docs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续
            max_workers: 并发线程数
        """
        logger.info(f"开始生成平台营销规则文档，目标数量：{num_docs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_docs:
                logger.info(f"已存在 {existing_count} 篇文档，达到目标数量 {num_docs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 篇开始生成")

        # 实际需要生成的数量
        actual_num = num_docs - existing_count

        # 规则类型 (扩充到15个)
        rule_types = [
            "满减活动规则",
            "优惠券使用规则",
            "单品直降规则",
            "赠品活动规则",
            "多单立减规则",
            "定金预售规则",
            "新人礼金规则",
            "会员专享规则",
            "限时秒杀规则",
            "跨店满减规则",
            "积分抵扣规则",
            "拼团活动规则",
            "老带新奖励规则",
            "N件M折规则",
            "买赠组合规则"
        ]

        # 行业类别 (扩充到10个)
        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动", "图书", "珠宝", "宠物用品"]

        # 商家规模 (NEW - 3个)
        merchant_scales = ["小型商家(月销<500)", "中型商家(月销500-5000)", "大型商家(月销>5000)"]

        # 应用场景 (NEW - 10个)
        application_scenarios = [
            "日常营销",
            "大促活动",
            "新品上市",
            "清仓促销",
            "节日营销",
            "会员日活动",
            "店庆活动",
            "周年庆典",
            "季末促销",
            "预售活动"
        ]

        prompt_template = """你是电商平台的营销规则专家。请编写一份详细的营销规则文档。

**规则类型**：{rule_type}
**适用行业**：{industry}
**商家规模**：{scale}
**应用场景**：{scenario}

**文档要求**：
1. 包含完整的规则说明（1000-1500字）
2. 必须包含：规则定义、适用范围、配置方法、注意事项、案例说明
3. 针对指定的商家规模和应用场景提供专业建议
4. 语言专业、准确，符合电商平台官方文档风格
5. 包含具体的数字和参数示例

**输出格式**：
直接输出文档内容，不要输出JSON格式，不要添加任何元信息。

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
                    self._generate_single_platform_rule,
                    existing_count + i + 1,
                    rule_types,
                    industries,
                    merchant_scales,
                    application_scenarios,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            with tqdm(total=num_docs, desc="生成平台规则文档", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        docs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"平台规则文档生成完成，本次成功生成 {success_count} 篇，总计 {existing_count + success_count}/{num_docs} 篇")
        return docs

    def _generate_single_best_practice(self, index: int, practice_topics: List[str],
                                       merchant_scales: List[str], industries: List[str],
                                       activity_stages: List[str], marketing_goals: List[str],
                                       prompt_template: str, output_file: str = None) -> Dict:
        """生成单个最佳实践文档(用于并发执行,支持多维度组合)"""
        topic = random.choice(practice_topics)
        scale = random.choice(merchant_scales)
        industry = random.choice(industries)
        stage = random.choice(activity_stages)
        goal = random.choice(marketing_goals)

        prompt = prompt_template.format(
            topic=topic,
            scale=scale,
            industry=industry,
            stage=stage,
            goal=goal
        )

        try:
            content = self._call_api(prompt)

            doc = {
                "type": "best_practices",
                "topic": topic,
                "merchant_scale": scale,
                "industry": industry,
                "activity_stage": stage,
                "marketing_goal": goal,
                "content": content,
                "generated_at": datetime.now().isoformat()
            }

            if output_file:
                self._write_single_doc(doc, output_file)

            logger.debug(f"生成最佳实践文档 {index}: {topic} - {industry} - {goal}")
            time.sleep(self.batch_delay)
            return doc

        except Exception as e:
            logger.error(f"生成最佳实践文档失败 ({index}): {e}")
            return None

    def generate_best_practices(self, num_docs=50, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        生成活动配置最佳实践文档

        Args:
            num_docs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续
            max_workers: 并发线程数
        """
        logger.info(f"开始生成最佳实践文档，目标数量：{num_docs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_docs:
                logger.info(f"已存在 {existing_count} 篇文档，达到目标数量 {num_docs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 篇开始生成")

        # 实际需要生成的数量
        actual_num = num_docs - existing_count

        # 最佳实践主题
        practice_topics = [
            "满减活动力度设置指南",
            "优惠券发放策略",
            "赠品赠送策略",
            "活动时间节奏规划",
            "商品定价策略",
            "库存管理最佳实践",
            "用户分层营销",
            "复购率提升技巧",
            "新客转化策略",
            "大促备战指南",
            "活动数据分析方法"
        ]

        # 商家规模
        merchant_scales = ["小型商家(月销<500)", "中型商家(月销500-5000)", "大型商家(月销>5000)"]

        # 行业维度 (NEW - 10个行业)
        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动", "图书", "珠宝", "宠物用品"]

        # 活动阶段 (NEW - 4个阶段)
        activity_stages = ["活动筹备期", "活动执行期", "活动优化期", "活动复盘期"]

        # 营销目标 (NEW - 8个目标)
        marketing_goals = [
            "拉新获客",
            "促进转化",
            "提升复购",
            "用户留存",
            "品牌提升",
            "清理库存",
            "GMV增长",
            "利润优化"
        ]

        prompt_template = """你是资深的电商营销顾问。请编写一份详细的营销最佳实践文档。

**主题**：{topic}
**目标商家**：{scale}
**适用行业**：{industry}
**活动阶段**：{stage}
**营销目标**：{goal}

**文档要求**：
1. 包含完整的实践指南（1200-1800字）
2. 必须包含：核心策略、具体方法、参数建议、效果预期、风险提示
3. 提供真实的数据参考（ROI、转化率、提升比例等）
4. 包含至少2个具体案例说明
5. 针对指定的行业、阶段和目标提供专业建议
6. 语言专业但易懂，实操性强

**输出格式**：
直接输出文档内容，使用markdown格式，包含标题和章节。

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
                    self._generate_single_best_practice,
                    existing_count + i + 1,
                    practice_topics,
                    merchant_scales,
                    industries,
                    activity_stages,
                    marketing_goals,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            with tqdm(total=num_docs, desc="生成最佳实践文档", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        docs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"最佳实践文档生成完成，本次成功生成 {success_count} 篇，总计 {existing_count + success_count}/{num_docs} 篇")
        return docs

    def _generate_single_case_study(self, index: int, scenarios: List[str],
                                    industries: List[str], activity_types: List[str],
                                    prompt_template: str, output_file: str = None) -> Dict:
        """生成单个案例复盘文档(用于并发执行)"""
        scenario = random.choice(scenarios)
        industry = random.choice(industries)
        activity_type = random.choice(activity_types)

        prompt = prompt_template.format(
            scenario=scenario,
            industry=industry,
            activity_type=activity_type
        )

        try:
            content = self._call_api(prompt)

            doc = {
                "type": "case_studies",
                "scenario": scenario,
                "industry": industry,
                "activity_type": activity_type,
                "content": content,
                "generated_at": datetime.now().isoformat()
            }

            if output_file:
                self._write_single_doc(doc, output_file)

            logger.debug(f"生成案例复盘 {index}: {scenario} - {industry}")
            time.sleep(self.batch_delay)
            return doc

        except Exception as e:
            logger.error(f"生成案例复盘失败 ({index}): {e}")
            return None

    def generate_case_studies(self, num_docs=50, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        生成成功案例复盘文档

        Args:
            num_docs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续
            max_workers: 并发线程数
        """
        logger.info(f"开始生成案例复盘文档，目标数量：{num_docs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_docs:
                logger.info(f"已存在 {existing_count} 篇文档，达到目标数量 {num_docs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 篇开始生成")

        # 实际需要生成的数量
        actual_num = num_docs - existing_count

        # 案例场景
        scenarios = [
            "618大促活动",
            "双11预售活动",
            "周年庆活动",
            "清仓促销",
            "新品上市",
            "会员日活动",
            "日常促销",
            "节日营销"
        ]

        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动", "图书"]
        activity_types = ["满减", "优惠券", "单品直降", "赠品", "多单立减", "定金预售", "新人礼金"]

        prompt_template = """你是电商营销案例分析专家。请编写一份真实的营销活动成功案例复盘。

**场景**：{scenario}
**行业**：{industry}
**活动类型**：{activity_type}

**文档要求**：
1. 完整的案例复盘（1500-2000字）
2. 必须包含：
   - 商家背景（规模、主营类别、客单价等，数据已脱敏）
   - 活动目标（拉新/促活/清库存等）
   - 活动策略（具体配置、时间节奏）
   - 执行过程（关键动作、调整决策）
   - 效果数据（销量、GMV、ROI、转化率等具体数字）
   - 经验总结（成功因素、可复制经验）
   - 改进建议
3. 数据要真实合理（ROI: 2-5, 销量提升: 80-200%, 转化率: 3-8%）
4. 语言专业，逻辑清晰

**输出格式**：
使用markdown格式，包含完整的章节结构。

**开始生成案例**：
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
                    self._generate_single_case_study,
                    existing_count + i + 1,
                    scenarios,
                    industries,
                    activity_types,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            with tqdm(total=num_docs, desc="生成案例复盘文档", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        docs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"案例复盘文档生成完成，本次成功生成 {success_count} 篇，总计 {existing_count + success_count}/{num_docs} 篇")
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
                        {"role": "system", "content": "你是专业的电商营销文档编写专家。"},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=self.temperature,  # 使用配置中的温度
                    max_tokens=max_tokens or self.max_tokens,  # 使用配置中的max_tokens
                    stream=False,  # 明确使用非流式调用
                    extra_body={"enable_thinking": False}  # 通过 extra_body 传递特定参数
                )
                return response.choices[0].message.content

            except Exception as e:
                logger.warning(f"API调用失败 (尝试 {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                else:
                    raise

    def generate_all(self, output_dir="./output/knowledge_docs"):
        """生成所有知识文档"""
        os.makedirs(output_dir, exist_ok=True)

        # 生成各类文档
        all_docs = []

        # 1. 平台规则文档 (40%)
        platform_docs = self.generate_platform_rules(num_docs=60)
        all_docs.extend(platform_docs)

        # 2. 最佳实践文档 (35%)
        practice_docs = self.generate_best_practices(num_docs=50)
        all_docs.extend(practice_docs)

        # 3. 案例复盘文档 (25%)
        case_docs = self.generate_case_studies(num_docs=40)
        all_docs.extend(case_docs)

        # 保存到文件
        output_file = os.path.join(output_dir, f"knowledge_docs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl")

        with open(output_file, 'w', encoding='utf-8') as f:
            for doc in all_docs:
                f.write(json.dumps(doc, ensure_ascii=False) + '\n')

        logger.info(f"所有知识文档已保存到: {output_file}")
        logger.info(f"总计生成 {len(all_docs)} 篇文档")

        return all_docs, output_file


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="生成电商营销知识文档")
    parser.add_argument("--provider", choices=["qwen3_30b_a3b", "qwen3_max"], default="qwen3_30b_a3b",
                        help="API提供商 (qwen3_30b_a3b=Qwen3-30B高性价比, qwen3_max=Qwen3-Max万亿参数旗舰)")
    parser.add_argument("--api-key", type=str, help="DashScope API密钥")
    parser.add_argument("--base-url", type=str, help="API基础URL")
    parser.add_argument("--output-dir", type=str, default="./output/knowledge_docs",
                        help="输出目录")
    parser.add_argument("--num-platform", type=int, default=3000, help="平台规则文档数量")
    parser.add_argument("--num-practice", type=int, default=3000, help="最佳实践文档数量")
    parser.add_argument("--num-case", type=int, default=2000, help="案例复盘文档数量")
    parser.add_argument("--no-resume", action="store_true", help="不使用断点续传，从头开始生成")
    parser.add_argument("--max-workers", type=int, default=5, help="并发线程数(默认5)")

    args = parser.parse_args()

    # 创建生成器
    generator = KnowledgeDocsGenerator(
        api_provider=args.provider,
        api_key=args.api_key,
        base_url=args.base_url
    )

    # 创建输出目录
    os.makedirs(args.output_dir, exist_ok=True)

    # 使用固定的文件名，支持断点续传
    platform_output_file = os.path.join(args.output_dir, "platform_rules.jsonl")
    practice_output_file = os.path.join(args.output_dir, "best_practices.jsonl")
    case_output_file = os.path.join(args.output_dir, "case_studies.jsonl")
    resume = not args.no_resume

    # 生成各类文档
    if args.num_platform > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成平台规则文档")
        generator.generate_platform_rules(
            num_docs=args.num_platform,
            output_file=platform_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    if args.num_practice > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成最佳实践文档")
        generator.generate_best_practices(
            num_docs=args.num_practice,
            output_file=practice_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    if args.num_case > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成案例复盘文档")
        generator.generate_case_studies(
            num_docs=args.num_case,
            output_file=case_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    # 统计最终结果
    platform_count = generator._count_existing_data(platform_output_file) if os.path.exists(platform_output_file) else 0
    practice_count = generator._count_existing_data(practice_output_file) if os.path.exists(practice_output_file) else 0
    case_count = generator._count_existing_data(case_output_file) if os.path.exists(case_output_file) else 0
    total_count = platform_count + practice_count + case_count

    if total_count > 0:
        print(f"\n✅ 生成完成！")
        print(f"📁 输出文件:")
        if platform_count > 0:
            print(f"   - 平台规则: {platform_output_file} ({platform_count} 篇)")
        if practice_count > 0:
            print(f"   - 最佳实践: {practice_output_file} ({practice_count} 篇)")
        if case_count > 0:
            print(f"   - 案例复盘: {case_output_file} ({case_count} 篇)")
        print(f"📊 文档总数: {total_count}")
        print(f"   - 平台规则: {platform_count}")
        print(f"   - 最佳实践: {practice_count}")
        print(f"   - 案例复盘: {case_count}")
        print(f"\n💡 提示:")
        print(f"   - 如果中断，重新运行此命令会自动从断点继续")
        print(f"   - 使用 --no-resume 参数可以从头开始生成")
    else:
        print(f"\n❌ 生成失败，没有生成任何文档！")
        print("请检查错误日志: logs/knowledge_docs_*.log")
        import sys
        sys.exit(1)


if __name__ == "__main__":
    main()
