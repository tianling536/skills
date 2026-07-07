#!/usr/bin/env python3
"""
template_fill.py — 将变量填充到 docx 模板中。

功能：
- 读取 JSON 映射文件 { "变量名": "值", ... }
- 读取 docx 模板，查找 {{VARIABLE_NAME}} 占位符
- 替换段落和表格单元格中的占位符
- 支持 {{VAR}} 和 {{ VAR }} 两种格式（自动去除前后空格）
- 输出填充后的 docx 文件

用法：
    python template_fill.py template.docx variables.json output.docx

JSON 文件示例 (variables.json)：
    {
        "项目名称": "XX市智慧政务平台",
        "投标人": "XX科技有限公司",
        "报价": "5,800,000.00"
    }

依赖：
    pip install python-docx
"""

import sys
import os
import re
import json


def _check_dependencies():
    missing = []
    try:
        import docx  # noqa: F401
    except ImportError:
        missing.append("python-docx")
    return missing


def _print_install_hint(packages):
    print(f"缺少依赖包：{' '.join(packages)}")
    print(f"请运行：pip install {' '.join(packages)}")
    sys.exit(1)


# ---------------------------------------------------------------------------
# 核心替换逻辑
# ---------------------------------------------------------------------------
PLACEHOLDER_PATTERN = re.compile(r'\{\{\s*(\S+?)\s*\}\}')


def _replace_in_paragraph(paragraph, variables):
    """替换段落中的占位符。"""
    full_text = paragraph.text
    if not full_text:
        return 0

    matches = list(PLACEHOLDER_PATTERN.finditer(full_text))
    if not matches:
        return 0

    count = 0
    # 重组 runs: 清空段落后重新构建
    # 为保持格式，在原 runs 上进行文本替换
    for run in paragraph.runs:
        text = run.text
        if not text:
            continue
        new_text, n = PLACEHOLDER_PATTERN.subn(
            lambda m: variables.get(m.group(1), m.group(0)),
            text
        )
        if n > 0:
            run.text = new_text
            count += n
    return count


def _replace_in_table(table, variables):
    """替换表格中所有单元格的占位符。"""
    count = 0
    for row in table.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                count += _replace_in_paragraph(paragraph, variables)
    return count


# ---------------------------------------------------------------------------
# 主函数
# ---------------------------------------------------------------------------
def fill_template(template_path, variables_path, output_path):
    """将 JSON 变量填充到 docx 模板。"""
    from docx import Document

    # 验证输入
    if not os.path.exists(template_path):
        print(f"错误：模板文件不存在 — {template_path}")
        sys.exit(1)
    if not os.path.exists(variables_path):
        print(f"错误：变量文件不存在 — {variables_path}")
        sys.exit(1)

    # 读取变量映射
    with open(variables_path, 'r', encoding='utf-8') as f:
        variables = json.load(f)

    if not isinstance(variables, dict):
        print("错误：JSON 文件应为对象格式 { \"VAR\": \"值\", ... }")
        sys.exit(1)

    print(f"已加载 {len(variables)} 个变量")

    # 读取模板
    doc = Document(template_path)

    total_replacements = 0

    # 替换段落
    for paragraph in doc.paragraphs:
        total_replacements += _replace_in_paragraph(paragraph, variables)

    # 替换表格
    for table in doc.tables:
        total_replacements += _replace_in_table(table, variables)

    # 保存
    doc.save(output_path)
    print(f"模板填充完成：共替换 {total_replacements} 处 → {output_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    if len(sys.argv) != 4:
        print("用法：python template_fill.py template.docx variables.json output.docx")
        print()
        print("示例：")
        print("  python template_fill.py 技术方案模板.docx vars.json 技术方案_已填充.docx")
        sys.exit(1)

    missing = _check_dependencies()
    if missing:
        _print_install_hint(missing)

    fill_template(sys.argv[1], sys.argv[2], sys.argv[3])


if __name__ == '__main__':
    main()
