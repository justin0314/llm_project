"""
测试并发脚本
用于验证并发执行是否正常工作
"""

import subprocess
import sys
from pathlib import Path

def test_single_script():
    """测试单独运行一个脚本"""
    print("=" * 80)
    print("测试1: 单独运行行业语料生成器(少量数据)")
    print("=" * 80)

    cmd = [
        "python",
        str(Path(__file__).parent.parent / "data_generation" / "generate_industry_corpus.py"),
        "--num-report", "5",
        "--num-theory", "5",
        "--num-analysis", "3",
        "--max-workers", "3"
    ]

    print(f"命令: {' '.join(cmd)}")
    print()

    result = subprocess.run(cmd, capture_output=False, text=True)

    if result.returncode == 0:
        print("\n✅ 测试1通过: 单脚本执行成功")
        return True
    else:
        print(f"\n❌ 测试1失败: 返回码 {result.returncode}")
        return False


def test_concurrent_scripts():
    """测试并发运行多个脚本"""
    print("\n" + "=" * 80)
    print("测试2: 并发运行所有脚本(少量数据)")
    print("=" * 80)

    cmd = [
        "python",
        str(Path(__file__).parent / "run_all_concurrent.py"),
        "--script-workers", "2",
        "--task-workers", "3",
        "--num-report", "3",
        "--num-theory", "3",
        "--num-analysis", "2",
        "--num-standard-dialog", "3",
        "--num-deep-dialog", "2",
        "--num-platform", "3",
        "--num-practice", "3",
        "--num-case", "2"
    ]

    print(f"命令: {' '.join(cmd)}")
    print()

    result = subprocess.run(cmd, capture_output=False, text=True)

    if result.returncode == 0:
        print("\n✅ 测试2通过: 并发执行成功")
        return True
    else:
        print(f"\n❌ 测试2失败: 返回码 {result.returncode}")
        return False


def main():
    print("开始测试并发数据生成...")
    print()

    # 测试1: 单独运行
    test1_passed = test_single_script()

    # 测试2: 并发运行
    test2_passed = test_concurrent_scripts()

    # 汇总结果
    print("\n" + "=" * 80)
    print("测试汇总")
    print("=" * 80)
    print(f"测试1 (单脚本执行): {'✅ 通过' if test1_passed else '❌ 失败'}")
    print(f"测试2 (并发执行): {'✅ 通过' if test2_passed else '❌ 失败'}")

    if test1_passed and test2_passed:
        print("\n🎉 所有测试通过!")
        return 0
    else:
        print("\n⚠️  部分测试失败,请检查日志")
        return 1


if __name__ == "__main__":
    sys.exit(main())
