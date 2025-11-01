"""
合成领域对话生成器
目标：生成 22.5M tokens 的电商营销场景对话

格式：商家咨询 - 专家解答
覆盖：多行业、多场景、多复杂度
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
import glob
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.config_loader import get_api_config, get_generation_config

# 配置日志：保留最近3天的日志，每个文件最大100MB
logger.add(
    "logs/synthetic_dialogs_{time}.log",
    rotation="100 MB",
    retention="3 days",  # 自动删除3天前的日志
    compression="zip"     # 压缩旧日志节省空间
)


class SyntheticDialogGenerator:
    """合成领域对话生成器"""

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

    def _write_single_dialog(self, dialog_data: Dict, output_file: str):
        """增量写入单条对话数据(线程安全)"""
        try:
            with self._write_lock:
                with open(output_file, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(dialog_data, ensure_ascii=False) + '\n')
        except Exception as e:
            logger.error(f"写入数据失败: {e}")
            raise

    def _generate_single_dialog(self, index: int, industries: List[str], scales: List[Dict],
                                goals: List[str], activity_types: List[str],
                                complexity_levels: List[Dict], scenarios: List[str],
                                avg_price_ranges: Dict, prompt_template: str,
                                output_file: str = None) -> Dict:
        """生成单个对话(用于并发执行)"""
        industry = random.choice(industries)
        scale = random.choice(scales)
        goal = random.choice(goals)
        activity_type = random.choice(activity_types)
        complexity = random.choice(complexity_levels)
        scenario = random.choice(scenarios)

        monthly_sales = random.randint(*scale["monthly_sales_range"])
        staff = random.randint(*scale["staff_range"])
        avg_price = random.randint(*avg_price_ranges.get(industry, (50, 500)))

        extra_turns = ""
        if complexity["turns"] >= 2:
            extra_turns = "   - 第2轮：商家追问细节 + 专家深入解答\n"
        if complexity["turns"] >= 3:
            extra_turns += "   - 第3轮：商家询问风险/执行问题 + 专家补充建议\n"

        prompt = prompt_template.format(
            industry=industry,
            scale_name=scale["name"],
            monthly_sales=monthly_sales,
            staff=staff,
            avg_price=avg_price,
            scenario=scenario,
            goal=goal,
            activity_type=activity_type,
            complexity=complexity["level"],
            turns=complexity["turns"],
            detail_level=complexity["detail"],
            extra_turns=extra_turns
        )

        try:
            response_text = self._call_api(prompt)

            # 处理markdown代码块
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            dialog_data = json.loads(response_text)
            dialog_data["complexity"] = complexity["level"]
            dialog_data["generated_at"] = datetime.now().isoformat()

            if output_file:
                self._write_single_dialog(dialog_data, output_file)

            logger.debug(f"生成对话 {index}: {scenario} - {industry}")
            time.sleep(self.batch_delay)
            return dialog_data

        except json.JSONDecodeError as e:
            logger.error(f"JSON解析失败 ({index}): {e}")
            logger.debug(f"原始响应: {response_text[:200]}...")
            return None
        except Exception as e:
            logger.error(f"生成对话失败 ({index}): {e}")
            return None

    def generate_dialogs(self, num_dialogs=200, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        生成商家咨询对话

        Args:
            num_dialogs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续（检查output_file中已有的数据量）
            max_workers: 并发线程数
        """
        logger.info(f"开始生成对话数据，目标数量：{num_dialogs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_dialogs:
                logger.info(f"已存在 {existing_count} 条数据，达到目标数量 {num_dialogs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 条开始生成")

        # 实际需要生成的数量
        actual_num = num_dialogs - existing_count

        # 行业类别
        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动", "图书", "珠宝", "宠物用品"]

        # 商家规模
        scales = [
            {"name": "小型", "monthly_sales_range": (50, 500), "staff_range": (1, 5)},
            {"name": "中型", "monthly_sales_range": (500, 5000), "staff_range": (5, 20)},
            {"name": "大型", "monthly_sales_range": (5000, 50000), "staff_range": (20, 100)}
        ]

        # 活动目标
        goals = ["拉新", "促活", "清库存", "提升客单价", "提升复购", "品牌曝光", "会员增长"]

        # 活动类型
        activity_types = ["满减", "单品直降", "优惠券", "赠品", "多单立减", "定金预售", "新人礼金"]

        # 复杂度级别
        complexity_levels = [
            {"level": "简单", "turns": 1, "detail": "基础"},
            {"level": "中等", "turns": 2, "detail": "详细"},
            {"level": "复杂", "turns": 3, "detail": "深入"}
        ]

        # 场景类型
        scenarios = [
            "日常促销活动策划",
            "大促活动准备",
            "新品上市推广",
            "清仓活动设计",
            "会员日活动",
            "节日营销",
            "店庆活动",
            "竞品应对策略",
            "活动效果优化",
            "用户运营提升"
        ]

        prompt_template = """你是专业的电商营销对话数据生成专家。请生成一组真实的商家咨询对话。

**对话设定**：
- 行业：{industry}
- 商家规模：{scale_name}（月销约{monthly_sales}单，团队{staff}人）
- 客单价：{avg_price}元
- 场景：{scenario}
- 活动目标：{goal}
- 活动类型：{activity_type}
- 复杂度：{complexity}（{turns}轮对话）

**生成要求**：
1. 对话要真实、自然，商家语言要口语化
2. 专家回答要专业、有深度，提供可执行建议
3. 包含具体的数据和案例
4. {turns}轮对话：
   - 第1轮：商家提出需求（{detail_level}）+ 专家给出方案
   {extra_turns}
5. 商家问题要具体，避免泛泛而谈
6. 专家回答要包含：分析、建议、数据预测、注意事项

**输出JSON格式**：
{{
  "scenario": "{scenario}",
  "merchant_profile": {{
    "industry": "{industry}",
    "scale": "{scale_name}",
    "monthly_sales": {monthly_sales},
    "avg_price": {avg_price},
    "staff_count": {staff}
  }},
  "goal": "{goal}",
  "activity_type": "{activity_type}",
  "dialog": [
    {{
      "turn": 1,
      "merchant": "商家的问题（100-200字，口语化，包含店铺具体数据）",
      "expert": "专家的回答（500-800字，专业详细，包含具体方案和数据预测）"
    }}
    // 如果是多轮对话，继续添加turn 2, 3...
  ]
}}

**开始生成对话**：
"""

        # 根据行业设定客单价
        avg_price_ranges = {
            "服装": (100, 500),
            "3C数码": (500, 3000),
            "食品": (30, 200),
            "美妆": (80, 500),
            "家居": (100, 1000),
            "母婴": (50, 300),
            "运动": (200, 800),
            "图书": (30, 150),
            "珠宝": (500, 5000),
            "宠物用品": (50, 300)
        }

        dialogs = []
        success_count = 0

        # 如果提供了输出文件且需要创建目录
        if output_file:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)

        # 使用线程池并发生成
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for i in range(actual_num):
                future = executor.submit(
                    self._generate_single_dialog,
                    existing_count + i + 1,
                    industries,
                    scales,
                    goals,
                    activity_types,
                    complexity_levels,
                    scenarios,
                    avg_price_ranges,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            with tqdm(total=num_dialogs, desc="生成对话数据", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        dialogs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"对话生成完成，本次成功生成 {success_count} 组，总计 {existing_count + success_count}/{num_dialogs} 组")
        return dialogs

    def _generate_single_deep_dialog(self, index: int, deep_scenarios: List[str],
                                     industries: List[str], problems: List[str],
                                     scales: List[str], prompt_template: str,
                                     output_file: str = None) -> Dict:
        """生成单个深度对话(用于并发执行)"""
        scenario = random.choice(deep_scenarios)
        industry = random.choice(industries)
        scale = random.choice(scales)
        problem = random.choice(problems)

        # 根据规模设定销量
        if scale == "小型":
            monthly_sales = random.randint(100, 500)
            avg_price = random.randint(50, 300)
        elif scale == "中型":
            monthly_sales = random.randint(500, 3000)
            avg_price = random.randint(100, 500)
        else:  # 大型
            monthly_sales = random.randint(3000, 10000)
            avg_price = random.randint(150, 800)

        prompt = prompt_template.format(
            scenario=scenario,
            industry=industry,
            scale=scale,
            monthly_sales=monthly_sales,
            avg_price=avg_price,
            problem=problem
        )

        try:
            response_text = self._call_api(prompt, max_tokens=3000)

            # 解析JSON
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0].strip()

            dialog_data = json.loads(response_text)
            dialog_data["type"] = "deep_consultation"
            dialog_data["generated_at"] = datetime.now().isoformat()

            if output_file:
                self._write_single_dialog(dialog_data, output_file)

            logger.debug(f"生成深度对话 {index}: {scenario}")
            time.sleep(self.batch_delay)
            return dialog_data

        except Exception as e:
            logger.error(f"生成深度对话失败 ({index}): {e}")
            return None

    def generate_multi_turn_dialogs(self, num_dialogs=100, output_file=None, resume=True, max_workers=5) -> List[Dict]:
        """
        专门生成多轮深度对话

        Args:
            num_dialogs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续（检查output_file中已有的数据量）
            max_workers: 并发线程数
        """
        logger.info(f"开始生成多轮深度对话，目标数量：{num_dialogs}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_dialogs:
                logger.info(f"已存在 {existing_count} 条深度对话，达到目标数量 {num_dialogs}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {existing_count + 1} 条开始生成深度对话")

        # 实际需要生成的数量
        actual_num = num_dialogs - existing_count

        # 深度咨询场景
        deep_scenarios = [
            "活动效果诊断与优化",
            "营销策略全面规划",
            "数据分析与决策支持",
            "竞品分析与应对",
            "用户运营体系搭建",
            "私域流量运营",
            "会员体系设计",
            "品牌定位咨询"
        ]

        industries = ["服装", "3C数码", "食品", "美妆", "家居", "母婴", "运动"]

        prompt_template = """你是资深电商营销咨询专家。请生成一组深度多轮咨询对话（3-4轮）。

**咨询场景**：{scenario}
**行业**：{industry}
**商家背景**：
- 规模：{scale}
- 月销量：{monthly_sales}单
- 客单价：{avg_price}元
- 当前困境：{problem}

**对话要求**：
1. 生成3-4轮深度对话
2. 第1轮：商家描述问题和困境 + 专家初步诊断
3. 第2轮：商家提供更多数据 + 专家深入分析
4. 第3轮：商家询问具体方案 + 专家给出详细策略
5. 第4轮（可选）：商家关注执行细节 + 专家补充要点

**对话质量要求**：
- 商家问题要真实、具体、有连贯性
- 专家回答要专业、有逻辑、可落地
- 包含数据分析、案例参考、效果预测
- 每轮对话商家100-150字，专家500-700字

**输出JSON格式**：
{{
  "scenario": "{scenario}",
  "industry": "{industry}",
  "merchant_profile": {{
    "scale": "{scale}",
    "monthly_sales": {monthly_sales},
    "avg_price": {avg_price},
    "problem": "{problem}"
  }},
  "dialog": [
    {{"turn": 1, "merchant": "...", "expert": "..."}},
    {{"turn": 2, "merchant": "...", "expert": "..."}},
    {{"turn": 3, "merchant": "...", "expert": "..."}},
    {{"turn": 4, "merchant": "...", "expert": "..."}}
  ]
}}

**开始生成对话**：
"""

        # 商家常见困境
        problems = [
            "活动ROI持续下降",
            "新客获取成本越来越高",
            "用户复购率低",
            "库存积压严重",
            "竞品压力大",
            "流量转化率低",
            "会员活跃度不高",
            "品牌认知度不够"
        ]

        scales = ["小型", "中型", "大型"]

        dialogs = []
        success_count = 0

        # 如果提供了输出文件且需要创建目录
        if output_file:
            os.makedirs(os.path.dirname(output_file), exist_ok=True)

        # 使用线程池并发生成
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = []
            for i in range(actual_num):
                future = executor.submit(
                    self._generate_single_deep_dialog,
                    existing_count + i + 1,
                    deep_scenarios,
                    industries,
                    problems,
                    scales,
                    prompt_template,
                    output_file
                )
                futures.append(future)

            with tqdm(total=num_dialogs, desc="生成多轮深度对话", initial=existing_count) as pbar:
                for future in as_completed(futures):
                    result = future.result()
                    if result:
                        dialogs.append(result)
                        success_count += 1
                    pbar.update(1)

        logger.info(f"深度对话生成完成，本次成功生成 {success_count} 组，总计 {existing_count + success_count}/{num_dialogs} 组")
        return dialogs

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

    def generate_all(self, output_dir="./output/synthetic_dialogs"):
        """生成所有对话数据"""
        os.makedirs(output_dir, exist_ok=True)

        all_dialogs = []

        # 1. 标准对话 (70%)
        standard_dialogs = self.generate_dialogs(num_dialogs=200)
        all_dialogs.extend(standard_dialogs)

        # 2. 深度多轮对话 (30%)
        deep_dialogs = self.generate_multi_turn_dialogs(num_dialogs=100)
        all_dialogs.extend(deep_dialogs)

        # 保存
        output_file = os.path.join(output_dir, f"synthetic_dialogs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl")

        with open(output_file, 'w', encoding='utf-8') as f:
            for dialog in all_dialogs:
                f.write(json.dumps(dialog, ensure_ascii=False) + '\n')

        logger.info(f"所有对话已保存到: {output_file}")
        logger.info(f"总计生成 {len(all_dialogs)} 组对话")

        return all_dialogs, output_file


def main():
    import argparse

    parser = argparse.ArgumentParser(description="生成电商营销对话数据")
    parser.add_argument("--provider", choices=["qwen3_30b_a3b", "qwen3_max"], default="qwen3_30b_a3b", help="API提供商 (qwen3_30b_a3b=Qwen3-30B高性价比, qwen3_max=Qwen3-Max万亿参数旗舰)")
    parser.add_argument("--api-key", type=str, help="DashScope API密钥")
    parser.add_argument("--base-url", type=str, help="API基础URL")
    parser.add_argument("--output-dir", type=str, default="./output/synthetic_dialogs")
    parser.add_argument("--num-standard", type=int, default=10000, help="标准对话数量")
    parser.add_argument("--num-deep", type=int, default=5000, help="深度对话数量")
    parser.add_argument("--no-resume", action="store_true", help="不使用断点续传，从头开始生成")
    parser.add_argument("--max-workers", type=int, default=5, help="并发线程数(默认5)")

    args = parser.parse_args()

    generator = SyntheticDialogGenerator(
        api_provider=args.provider,
        api_key=args.api_key,
        base_url=args.base_url
    )

    # 创建输出目录
    os.makedirs(args.output_dir, exist_ok=True)

    # 使用固定的文件名，支持断点续传
    standard_output_file = os.path.join(args.output_dir, "standard_dialogs.jsonl")
    deep_output_file = os.path.join(args.output_dir, "deep_dialogs.jsonl")
    resume = not args.no_resume

    # 生成标准对话
    if args.num_standard > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成标准对话")
        generator.generate_dialogs(
            num_dialogs=args.num_standard,
            output_file=standard_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    # 生成深度对话
    if args.num_deep > 0:
        logger.info(f"{'使用断点续传' if resume else '从头开始'}生成深度对话")
        generator.generate_multi_turn_dialogs(
            num_dialogs=args.num_deep,
            output_file=deep_output_file,
            resume=resume,
            max_workers=args.max_workers
        )

    # 统计最终结果
    standard_count = generator._count_existing_data(standard_output_file) if os.path.exists(standard_output_file) else 0
    deep_count = generator._count_existing_data(deep_output_file) if os.path.exists(deep_output_file) else 0
    total_count = standard_count + deep_count

    if total_count > 0:
        print(f"\n✅ 生成完成！")
        print(f"📁 输出文件:")
        if standard_count > 0:
            print(f"   - 标准对话: {standard_output_file} ({standard_count} 条)")
        if deep_count > 0:
            print(f"   - 深度对话: {deep_output_file} ({deep_count} 条)")
        print(f"📊 对话总数: {total_count}")
        print(f"   - 标准对话: {standard_count}")
        print(f"   - 深度对话: {deep_count}")
        print(f"\n💡 提示:")
        print(f"   - 如果中断，重新运行此命令会自动从断点继续")
        print(f"   - 使用 --no-resume 参数可以从头开始生成")
    else:
        print(f"\n❌ 生成失败，没有生成任何对话！")
        print("请检查错误日志: logs/synthetic_dialogs_*.log")
        import sys
        sys.exit(1)


if __name__ == "__main__":
    main()
