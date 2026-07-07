#!/usr/bin/env python3
"""
cross_check.py — 技术方案与商务卷交叉比对，检测不一致项。

功能：
- 读取技术卷 Markdown 文件和商务卷 docx 文件
- 提取数值和命名实体（版本号、人员数量、时间周期、配置规格）
- 逐类别比对并标记不一致项
- 输出 JSON 格式的冲突报告（含严重等级）

用例：
    python cross_check.py tech.md biz.docx --output report.json

依赖：
    pip install python-docx
"""

import sys
import os
import re
import json
import argparse
from collections import defaultdict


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
# 提取器
# ---------------------------------------------------------------------------
EXTRACTORS = {
    "version_numbers": {
        "pattern": re.compile(r'(\d+\.\d+(?:\.\d+)?)'),
        "label": "版本号",
    },
    "personnel_counts": {
        "pattern": re.compile(r'(\d+)[人名个位]*?(?:高级)?工程师'),
        "label": "人员数量",
    },
    "time_periods": {
        "pattern": re.compile(r'(\d+)[个]?[月周天年]'),
        "label": "时间周期",
    },
    "config_specs": {
        "pattern": re.compile(r'(\d+)(GB|TB|MB|核|G)'),
        "label": "配置规格",
    },
}


def _extract_from_markdown(file_path):
    """从 Markdown 提取结构化数据。"""
    if not os.path.exists(file_path):
        print(f"警告：文件不存在 — {file_path}")
        return defaultdict(set)

    with open(file_path, 'r', encoding='utf-8') as f:
        text = f.read()

    results = defaultdict(set)
    for cat, cfg in EXTRACTORS.items():
        for m in cfg["pattern"].finditer(text):
            results[cat].add(m.group(0))
    return results


def _extract_from_docx(file_path):
    """从 docx 提取结构化数据。"""
    if not os.path.exists(file_path):
        print(f"警告：文件不存在 — {file_path}")
        return defaultdict(set)

    from docx import Document
    doc = Document(file_path)
    full_text = '\n'.join(p.text for p in doc.paragraphs)

    # 同时读取表格
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                full_text += '\n' + cell.text

    results = defaultdict(set)
    for cat, cfg in EXTRACTORS.items():
        for m in cfg["pattern"].finditer(full_text):
            results[cat].add(m.group(0))
    return results


# ---------------------------------------------------------------------------
# 比对 & 报告
# ---------------------------------------------------------------------------
def _compare(tech_data, biz_data):
    """逐类别比对并生成冲突列表。"""
    conflicts = []

    for cat, cfg in EXTRACTORS.items():
        tech_vals = tech_data.get(cat, set())
        biz_vals = biz_data.get(cat, set())

        only_tech = tech_vals - biz_vals
        only_biz = biz_vals - tech_vals
        common = tech_vals & biz_vals

        # 完全一致
        if not only_tech and not only_biz:
            if common:
                conflicts.append({
                    "category": cat,
                    "label": cfg["label"],
                    "severity": "none",
                    "status": "一致",
                    "common_values": sorted(common),
                })
            continue

        # 存在仅一方有的值 → 潜在不一致
        if only_tech and not only_biz:
            conflicts.append({
                "category": cat,
                "label": cfg["label"],
                "severity": "high",
                "status": "仅技术卷存在",
                "tech_only": sorted(only_tech),
                "biz_only": [],
            })
        elif only_biz and not only_tech:
            conflicts.append({
                "category": cat,
                "label": cfg["label"],
                "severity": "high",
                "status": "仅商务卷存在",
                "tech_only": [],
                "biz_only": sorted(only_biz),
            })
        else:
            # 两边都有但部分不一致
            conflicts.append({
                "category": cat,
                "label": cfg["label"],
                "severity": "medium",
                "status": "部分不一致",
                "common_values": sorted(common),
                "tech_only": sorted(only_tech),
                "biz_only": sorted(only_biz),
            })

    return conflicts


def _severity_score(severity):
    return {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}.get(severity, 0)


# ---------------------------------------------------------------------------
# 主入口
# ---------------------------------------------------------------------------
def cross_check(tech_path, biz_path, output_path=None):
    """执行交叉比对，返回 JSON 报告。"""
    tech_data = _extract_from_markdown(tech_path)
    biz_data = _extract_from_docx(biz_path)
    conflicts = _compare(tech_data, biz_data)

    # 汇总
    total_issues = sum(1 for c in conflicts if c["severity"] != "none")
    max_severity = "none"
    for c in conflicts:
        if _severity_score(c["severity"]) > _severity_score(max_severity):
            max_severity = c["severity"]

    report = {
        "title": "技术方案 / 商务卷交叉比对报告",
        "tech_file": os.path.abspath(tech_path),
        "biz_file": os.path.abspath(biz_path),
        "summary": {
            "total_categories_checked": len(EXTRACTORS),
            "inconsistencies_found": total_issues,
            "max_severity": max_severity,
        },
        "details": conflicts,
    }

    # 打印摘要
    print(f"\n=== 交叉比对报告 ===")
    print(f"技术方案: {tech_path}")
    print(f"商务卷:   {biz_path}")
    print(f"检查类别: {len(EXTRACTORS)}  |  不一致: {total_issues}  |  最高严重级别: {max_severity}")
    print()

    for c in conflicts:
        tag = "[OK]" if c["severity"] == "none" else "[!!]"
        print(f"  {tag} [{c['severity']}] {c['label']}: {c['status']}")
        if c["severity"] != "none":
            if "tech_only" in c and c["tech_only"]:
                print(f"       仅技术卷: {c['tech_only']}")
            if "biz_only" in c and c["biz_only"]:
                print(f"       仅商务卷: {c['biz_only']}")

    # 输出 JSON
    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"\n报告已保存: {output_path}")

    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="交叉比对技术方案与商务卷，检测不一致项"
    )
    parser.add_argument('tech_path', help='技术方案 Markdown 文件路径')
    parser.add_argument('biz_path', help='商务卷 docx 文件路径')
    parser.add_argument('--output', '-o', default=None,
                        help='JSON 报告输出路径（默认直接打印）')

    if len(sys.argv) < 3:
        parser.print_help()
        sys.exit(1)

    args = parser.parse_args()

    missing = _check_dependencies()
    if missing:
        _print_install_hint(missing)

    cross_check(args.tech_path, args.biz_path, args.output)


if __name__ == '__main__':
    main()
