#!/usr/bin/env python3
"""
批量应用断点续传优化到 generate_knowledge_docs.py 的辅助脚本
"""

import re

def add_resume_params_to_method(content, method_name, doc_type_name):
    """为方法添加 resume 参数支持"""

    # 1. 修改方法签名
    old_sig = f"def {method_name}(self, num_docs=50) -> List[Dict]:"
    new_sig = f"def {method_name}(self, num_docs=50, output_file=None, resume=True) -> List[Dict]:"
    content = content.replace(old_sig, new_sig)

    # 2. 添加文档字符串
    old_docstring = f'"""生成{doc_type_name}文档"""'
    new_docstring = f'''"""
        生成{doc_type_name}文档

        Args:
            num_docs: 目标生成数量
            output_file: 输出文件路径（如果提供，会增量写入）
            resume: 是否从断点继续
        """'''
    content = content.replace(old_docstring, new_docstring)

    # 3. 在日志行后添加断点续传逻辑
    logger_line = f'logger.info(f"开始生成{doc_type_name}文档，目标数量：{{num_docs}}")'

    resume_logic = f'''logger.info(f"开始生成{doc_type_name}文档，目标数量：{{num_docs}}")

        # 断点续传：检查已生成的数量
        existing_count = 0
        if resume and output_file:
            existing_count = self._count_existing_data(output_file)
            if existing_count >= num_docs:
                logger.info(f"已存在 {{existing_count}} 篇文档，达到目标数量 {{num_docs}}，跳过生成")
                return []
            logger.info(f"断点续传：从第 {{existing_count + 1}} 篇开始生成")

        # 实际需要生成的数量
        actual_num = num_docs - existing_count'''

    content = content.replace(logger_line, resume_logic)

    return content

# 这个脚本展示了修改模式，实际应用需要手动完成
print("此脚本展示了如何批量应用修改")
print("由于代码结构复杂，建议手动应用到每个方法")
