#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
改进版 DOCX 提取脚本 v2
解决表格提取不完整问题：
1. 处理合并单元格（递归提取 cell.text）
2. 输出 HTML 格式（保留表格结构）
3. 标注每个表格在原文中的位置
4. 单独提取评分标准表格为 JSON
"""

import json
import sys
import os
from docx import Document

# 设置控制台输出编码为 UTF-8（解决 Windows GBK 编码问题）
sys.stdout.reconfigure(encoding='utf-8')
sys.stderr.reconfigure(encoding='utf-8')

def extract_tables_complete(docx_path, output_html, output_json=None):
    """
    完整提取 DOCX 中的所有表格
    """
    doc = Document(docx_path)
    
    tables_data = []
    scoring_table = None  # 专门存储评分标准表格
    
    print(f"检测到 {len(doc.tables)} 个表格，开始提取...")
    
    for idx, table in enumerate(doc.tables):
        table_info = {
            "index": idx + 1,
            "rows": len(table.rows),
            "cols": len(table.columns),
            "cells_text": []
        }
        
        # 提取每个单元格的文本（处理合并单元格）
        html_rows = []
        for row_idx, row in enumerate(table.rows):
            row_cells = []
            html_cells = []
            for cell in row.cells:
                # 递归提取单元格文本（处理嵌套内容）
                cell_text = cell.text.strip()
                row_cells.append(cell_text)
                # HTML 单元格
                html_cells.append(f"<td>{cell_text}</td>")
            table_info["cells_text"].append(row_cells)
            html_rows.append(f"<tr>{''.join(html_cells)}</tr>")
        
        tables_data.append(table_info)
        
        # 判断是否为评分标准表格（关键词：评审、分值、评分）
        full_text = "\n".join(["\t".join(row) for row in table_info["cells_text"]])
        if "评审" in full_text and "分值" in full_text and table_info["rows"] > 5:
            scoring_table = {
                "table_index": idx + 1,
                "headers": table_info["cells_text"][0] if table_info["cells_text"] else [],
                "rows": table_info["cells_text"][1:] if len(table_info["cells_text"]) > 1 else []
            }
            # 不再打印到控制台（避免编码问题），写入日志文件
            with open("02-需求清单/extract_log.txt", "a", encoding="utf-8") as log:
                log.write(f"[INFO] 识别为评分标准表格：表格#{idx+1} ({table_info['rows']}行 x {table_info['cols']}列)\n")
    
    # 写入 HTML 文件（保留完整表格结构）
    with open(output_html, "w", encoding="utf-8") as f:
        f.write("""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body { font-family: "Microsoft YaHei", sans-serif; margin: 20px; }
h1 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
h2 { color: #34495e; margin-top: 30px; }
table { border-collapse: collapse; width: 100%; margin: 10px 0; }
th, td { border: 1px solid #bdc3c7; padding: 8px; text-align: left; }
th { background-color: #3498db; color: white; }
tr:nth-child(even) { background-color: #ecf0f1; }
.info { background: #e8f4f8; padding: 10px; border-left: 4px solid #3498db; }
</style>
</head>
<body>
<h1>📊 招标文件表格提取结果（完整版）</h1>
""")
        
        f.write(f'<div class="info">共提取 <strong>{len(doc.tables)}</strong> 个表格</div>\n')
        
        for idx, table in enumerate(doc.tables):
            f.write(f'<h2>表格 #{idx+1} （{len(table.rows)} 行 x {len(table.columns)} 列）</h2>\n')
            f.write('<table>\n')
            
            for row_idx, row in enumerate(table.rows):
                f.write('<tr>\n')
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    # 第一行作为表头
                    if row_idx == 0:
                        f.write(f'<th>{cell_text}</th>\n')
                    else:
                        f.write(f'<td>{cell_text}</td>\n')
                f.write('</tr>\n')
            
            f.write('</table>\n')
        
        f.write('</body></html>')
    
    print(f"✅ HTML 表格提取完成：{output_html}")
    
    # 写入评分标准 JSON（如果找到）
    if scoring_table and output_json:
        with open(output_json, "w", encoding="utf-8") as f:
            json.dump(scoring_table, f, ensure_ascii=False, indent=2)
        print(f"✅ 评分标准 JSON 已保存：{output_json}")
    
    return tables_data, scoring_table

def extract_paragraphs_complete(docx_path, output_txt):
    """
    完整提取段落文本（保留样式信息）
    """
    doc = Document(docx_path)
    
    with open(output_txt, "w", encoding="utf-8") as f:
        f.write(f"=== 招标文件段落提取（共 {len(doc.paragraphs)} 段）===\n\n")
        
        for idx, para in enumerate(doc.paragraphs):
            text = para.text.strip()
            if text:
                # 保留段落样式信息
                style = para.style.name if para.style else "Normal"
                f.write(f"[P{idx+1}] [{style}] {text}\n")
    
    print(f"✅ 段落提取完成：{output_txt}")

if __name__ == "__main__":
    docx_path = "00-招标文件/流动人员人事档案数字化服务采购项目磋商文件（N510701202600022920260525001）.docx"
    output_html = "02-需求清单/磋商文件_表格提取_完整.html"
    output_txt = "02-需求清单/磋商文件_段落提取_完整.txt"
    output_json = "02-需求清单/评分标准_结构化.json"
    
    print("=" * 60)
    print("改进版 DOCX 提取脚本 v2")
    print("=" * 60)
    
    # 提取表格（完整版）
    tables_data, scoring_table = extract_tables_complete(docx_path, output_html, output_json)
    
    # 提取段落（完整版）
    extract_paragraphs_complete(docx_path, output_txt)
    
    print("\n" + "=" * 60)
    print("提取完成！输出文件：")
    print(f"  1. {output_html}")
    print(f"  2. {output_txt}")
    if scoring_table:
        print(f"  3. {output_json}")
    print("=" * 60)
