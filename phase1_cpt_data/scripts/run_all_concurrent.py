"""
并发运行所有数据生成脚本
支持三个生成器并发执行,每个生成器内部也支持并发
"""

import os
import sys
import argparse
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from loguru import logger
from datetime import datetime
import time
import threading
import queue

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

# 配置日志
logger.add(
    "logs/run_all_concurrent_{time}.log",
    rotation="100 MB",
    retention="3 days",
    compression="zip"
)


def stream_output(pipe, prefix, output_queue):
    """
    从管道中读取输出并实时打印

    Args:
        pipe: subprocess的stdout或stderr管道
        prefix: 输出前缀(用于标识脚本)
        output_queue: 用于收集所有输出的队列
    """
    try:
        for line in iter(pipe.readline, ''):
            if line:
                # 打印到控制台(带前缀)
                print(f"[{prefix}] {line}", end='', flush=True)
                # 保存到队列
                output_queue.put(line)
    except Exception as e:
        logger.error(f"读取输出时出错 [{prefix}]: {e}")
    finally:
        pipe.close()


def run_script(script_name: str, args: dict) -> dict:
    """
    运行单个生成脚本,实时输出到控制台

    Args:
        script_name: 脚本名称
        args: 命令行参数字典

    Returns:
        dict: 执行结果 {"success": bool, "script": str, "message": str, "duration": float}
    """
    start_time = time.time()
    script_path = Path(__file__).parent.parent / "data_generation" / script_name

    # 构建命令行参数
    cmd = ["python", str(script_path)]

    for key, value in args.items():
        if value is not None:
            if isinstance(value, bool):
                if value:
                    cmd.append(f"--{key}")
            else:
                cmd.append(f"--{key}")
                cmd.append(str(value))

    # 脚本前缀(用于区分不同脚本的输出)
    prefix = script_name.replace("generate_", "").replace(".py", "")

    print(f"\n{'='*80}")
    print(f"🚀 开始执行: {script_name}")
    print(f"{'='*80}\n")
    logger.info(f"开始执行脚本: {script_name}")
    logger.debug(f"命令: {' '.join(cmd)}")

    try:
        # 使用Popen异步运行脚本,实时捕获输出
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,  # 行缓冲
            universal_newlines=True
        )

        # 创建队列收集输出
        stdout_queue = queue.Queue()
        stderr_queue = queue.Queue()

        # 创建线程读取stdout和stderr
        stdout_thread = threading.Thread(
            target=stream_output,
            args=(process.stdout, prefix, stdout_queue),
            daemon=True
        )
        stderr_thread = threading.Thread(
            target=stream_output,
            args=(process.stderr, f"{prefix}-ERR", stderr_queue),
            daemon=True
        )

        stdout_thread.start()
        stderr_thread.start()

        # 等待进程完成
        returncode = process.wait()

        # 等待输出线程完成
        stdout_thread.join(timeout=5)
        stderr_thread.join(timeout=5)

        duration = time.time() - start_time

        # 收集所有输出
        stdout_lines = []
        stderr_lines = []

        while not stdout_queue.empty():
            stdout_lines.append(stdout_queue.get())
        while not stderr_queue.empty():
            stderr_lines.append(stderr_queue.get())

        stdout = ''.join(stdout_lines)
        stderr = ''.join(stderr_lines)

        if returncode == 0:
            print(f"\n{'='*80}")
            print(f"✅ {script_name} 执行成功，耗时: {duration:.2f}秒 ({duration/60:.1f}分钟)")
            print(f"{'='*80}\n")
            logger.info(f"脚本 {script_name} 执行成功，耗时: {duration:.2f}秒")

            return {
                "success": True,
                "script": script_name,
                "message": f"成功完成，耗时 {duration:.2f}秒",
                "duration": duration,
                "stdout": stdout
            }
        else:
            print(f"\n{'='*80}")
            print(f"❌ {script_name} 执行失败，返回码: {returncode}")
            print(f"{'='*80}\n")
            logger.error(f"脚本 {script_name} 执行失败，返回码: {returncode}")
            logger.error(f"错误输出: {stderr}")

            return {
                "success": False,
                "script": script_name,
                "message": f"执行失败，返回码: {returncode}",
                "duration": duration,
                "stderr": stderr
            }

    except Exception as e:
        duration = time.time() - start_time
        print(f"\n{'='*80}")
        print(f"❌ {script_name} 发生异常: {e}")
        print(f"{'='*80}\n")
        logger.error(f"脚本 {script_name} 发生异常: {e}")

        return {
            "success": False,
            "script": script_name,
            "message": f"发生异常: {str(e)}",
            "duration": duration
        }


def main():
    parser = argparse.ArgumentParser(description="并发运行所有数据生成脚本")

    # 通用参数
    parser.add_argument("--provider", choices=["qwen3_30b_a3b", "qwen3_max"],
                       default="qwen3_30b_a3b",
                       help="API提供商")
    parser.add_argument("--api-key", type=str, help="DashScope API密钥")
    parser.add_argument("--base-url", type=str, help="API基础URL")
    parser.add_argument("--output-dir", type=str, default="./output",
                       help="输出根目录")
    parser.add_argument("--no-resume", action="store_true",
                       help="不使用断点续传，从头开始生成")

    # 并发控制参数
    parser.add_argument("--script-workers", type=int, default=3,
                       help="脚本级并发数(同时运行几个脚本, 默认3表示三个脚本同时运行)")
    parser.add_argument("--task-workers", type=int, default=5,
                       help="任务级并发数(每个脚本内部的并发数, 默认5)")

    # 各个脚本的数量参数
    parser.add_argument("--num-report", type=int, default=3000, help="行业报告数量")
    parser.add_argument("--num-theory", type=int, default=3000, help="营销理论数量")
    parser.add_argument("--num-analysis", type=int, default=2000, help="数据分析文档数量")
    parser.add_argument("--num-standard-dialog", type=int, default=10000, help="标准对话数量")
    parser.add_argument("--num-deep-dialog", type=int, default=5000, help="深度对话数量")
    parser.add_argument("--num-platform", type=int, default=3000, help="平台规则文档数量")
    parser.add_argument("--num-practice", type=int, default=3000, help="最佳实践文档数量")
    parser.add_argument("--num-case", type=int, default=2000, help="案例复盘文档数量")

    # 选择性运行脚本
    parser.add_argument("--only-industry", action="store_true", help="只运行行业语料生成")
    parser.add_argument("--only-dialogs", action="store_true", help="只运行对话生成")
    parser.add_argument("--only-knowledge", action="store_true", help="只运行知识文档生成")

    args = parser.parse_args()

    # 准备输出目录
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # 准备执行的脚本和参数
    scripts_to_run = []

    # 1. 行业语料生成
    if not (args.only_dialogs or args.only_knowledge):
        scripts_to_run.append({
            "name": "generate_industry_corpus.py",
            "args": {
                "provider": args.provider,
                "api-key": args.api_key,
                "base-url": args.base_url,
                "output-dir": str(output_dir / "industry_corpus"),
                "num-report": args.num_report,
                "num-theory": args.num_theory,
                "num-analysis": args.num_analysis,
                "max-workers": args.task_workers,
                "no-resume": args.no_resume
            }
        })

    # 2. 对话生成
    if not (args.only_industry or args.only_knowledge):
        scripts_to_run.append({
            "name": "generate_synthetic_dialogs.py",
            "args": {
                "provider": args.provider,
                "api-key": args.api_key,
                "base-url": args.base_url,
                "output-dir": str(output_dir / "synthetic_dialogs"),
                "num-standard": args.num_standard_dialog,
                "num-deep": args.num_deep_dialog,
                "max-workers": args.task_workers,
                "no-resume": args.no_resume
            }
        })

    # 3. 知识文档生成
    if not (args.only_industry or args.only_dialogs):
        scripts_to_run.append({
            "name": "generate_knowledge_docs.py",
            "args": {
                "provider": args.provider,
                "api-key": args.api_key,
                "base-url": args.base_url,
                "output-dir": str(output_dir / "knowledge_docs"),
                "num-platform": args.num_platform,
                "num-practice": args.num_practice,
                "num-case": args.num_case,
                "max-workers": args.task_workers,
                "no-resume": args.no_resume
            }
        })

    if not scripts_to_run:
        logger.error("没有选择要运行的脚本！")
        sys.exit(1)

    # 计算总数据量
    total_items = 0
    if not (args.only_dialogs or args.only_knowledge):
        total_items += args.num_report + args.num_theory + args.num_analysis
    if not (args.only_industry or args.only_knowledge):
        total_items += args.num_standard_dialog + args.num_deep_dialog
    if not (args.only_industry or args.only_dialogs):
        total_items += args.num_platform + args.num_practice + args.num_case

    print("\n" + "=" * 80)
    print("📋 数据生成任务总览")
    print("=" * 80)
    print(f"将要运行的脚本数: {len(scripts_to_run)}")
    print(f"脚本级并发数: {args.script_workers} (同时运行 {min(args.script_workers, len(scripts_to_run))} 个脚本)")
    print(f"任务级并发数: {args.task_workers} (每个脚本内部并发)")
    print(f"总数据量: {total_items} 条")
    print()

    print("📝 具体任务:")
    if not (args.only_dialogs or args.only_knowledge):
        print(f"  • 行业语料: {args.num_report + args.num_theory + args.num_analysis} 条")
        print(f"    - 行业报告: {args.num_report}")
        print(f"    - 营销理论: {args.num_theory}")
        print(f"    - 数据分析: {args.num_analysis}")
    if not (args.only_industry or args.only_knowledge):
        print(f"  • 对话数据: {args.num_standard_dialog + args.num_deep_dialog} 条")
        print(f"    - 标准对话: {args.num_standard_dialog}")
        print(f"    - 深度对话: {args.num_deep_dialog}")
    if not (args.only_industry or args.only_dialogs):
        print(f"  • 知识文档: {args.num_platform + args.num_practice + args.num_case} 条")
        print(f"    - 平台规则: {args.num_platform}")
        print(f"    - 最佳实践: {args.num_practice}")
        print(f"    - 案例复盘: {args.num_case}")
    print()
    print(f"⏱️  预计耗时: 取决于API响应速度 (约 {total_items * 2 / args.task_workers / 60:.1f}-{total_items * 5 / args.task_workers / 60:.1f} 分钟)")
    print("=" * 80)

    logger.info(f"准备并发运行 {len(scripts_to_run)} 个脚本")
    logger.info(f"脚本级并发数: {args.script_workers}")
    logger.info(f"任务级并发数: {args.task_workers}")
    logger.info(f"总数据量: {total_items} 条")

    overall_start_time = time.time()

    # 使用线程池并发执行脚本
    results = []
    completed_count = 0

    print("\n🚀 开始执行数据生成任务...\n")

    with ThreadPoolExecutor(max_workers=min(args.script_workers, len(scripts_to_run))) as executor:
        # 提交所有任务
        futures = {}
        for script_info in scripts_to_run:
            future = executor.submit(run_script, script_info["name"], script_info["args"])
            futures[future] = script_info["name"]

        # 等待完成并收集结果
        for future in as_completed(futures):
            script_name = futures[future]
            completed_count += 1

            try:
                result = future.result()
                results.append(result)

                # 显示进度
                elapsed = time.time() - overall_start_time
                avg_time = elapsed / completed_count
                remaining = len(scripts_to_run) - completed_count
                eta = avg_time * remaining

                if result["success"]:
                    logger.info(f"✅ {script_name} - {result['message']}")
                    print(f"\n📊 总进度: {completed_count}/{len(scripts_to_run)} 完成")
                    print(f"⏱️  已用时间: {elapsed/60:.1f} 分钟")
                    if remaining > 0:
                        print(f"⏳ 预计剩余: {eta/60:.1f} 分钟")
                    print()
                else:
                    logger.error(f"❌ {script_name} - {result['message']}")
                    print(f"\n⚠️  警告: {script_name} 执行失败")
                    print(f"📊 总进度: {completed_count}/{len(scripts_to_run)} (含失败)")
                    print()
            except Exception as e:
                logger.error(f"❌ {script_name} - 发生未知异常: {e}")
                results.append({
                    "success": False,
                    "script": script_name,
                    "message": f"未知异常: {str(e)}",
                    "duration": 0
                })
                print(f"\n⚠️  错误: {script_name} 发生异常: {e}")
                print()

    overall_duration = time.time() - overall_start_time

    # 打印汇总结果
    print("\n" + "=" * 80)
    print("📊 执行汇总")
    print("=" * 80)

    success_count = sum(1 for r in results if r["success"])
    fail_count = len(results) - success_count

    print(f"总执行时间: {overall_duration:.2f}秒")
    print(f"成功: {success_count}/{len(results)}")
    print(f"失败: {fail_count}/{len(results)}")
    print()

    print("详细结果:")
    for result in results:
        status = "✅ 成功" if result["success"] else "❌ 失败"
        print(f"  {status} - {result['script']}: {result['message']}")

    print("=" * 80)

    if fail_count > 0:
        print(f"\n⚠️  有 {fail_count} 个脚本执行失败，请检查日志文件获取详细信息")
        sys.exit(1)
    else:
        print(f"\n🎉 所有脚本执行成功！")
        print(f"\n📁 输出目录: {output_dir.absolute()}")
        print(f"\n💡 提示:")
        print(f"   - 如果中断，重新运行此命令会自动从断点继续")
        print(f"   - 使用 --no-resume 参数可以从头开始生成")
        print(f"   - 使用 --script-workers 参数调整脚本级并发数")
        print(f"   - 使用 --task-workers 参数调整任务级并发数")


if __name__ == "__main__":
    main()
