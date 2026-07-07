#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF → HTML 原样转换脚本 v1.0
目标：100%还原招标文件内容，不做任何修改或重新组织
依赖：pdfplumber（PDF读取）+ reportlab（可选，用于PDF转DOCX）

使用方法：
  python pdf_to_html.py
  → 若控制台编码错误，使用：
     python pdf_to_html.py > 02-需求清单/convert_log.txt 2>&1

输出：02-需求清单/招标文件_100percent.html
"""

import sys
import os
import re
from datetime import datetime

# 强制设置标准输出为 UTF-8，解决 Windows 控制台 GBK 编码问题
if sys.stdout.encoding != 'utf-8':
    sys.stdout = open(sys.stdout.fileno(), mode='w', encoding='utf-8', buffering=1)
if sys.stderr.encoding != 'utf-8':
    sys.stderr = open(sys.stderr.fileno(), mode='w', encoding='utf-8', buffering=1)

def find_pdf_file():
    """自动查找00-招标文件目录下的PDF文件"""
    pdf_dir = "00-招标文件"
    if not os.path.exists(pdf_dir):
        print(f"❌ 错误：{pdf_dir}/ 目录不存在")
        return None
    
    pdf_files = []
    for f in os.listdir(pdf_dir):
        if f.lower().endswith('.pdf'):
            pdf_files.append(os.path.join(pdf_dir, f))
    
    if not pdf_files:
        print(f"❌ 错误：{pdf_dir}/ 目录下未找到PDF文件")
        return None
    
    if len(pdf_files) > 1:
        print(f"⚠️  检测到多个PDF文件，使用第一个：{pdf_files[0]}")
    
    return pdf_files[0]

def is_heading(text):
    """判断文本是否为标题（用于添加<h>标签）"""
    if not text or len(text.strip()) == 0:
        return False, None
    
    text = text.strip()
    
    # 匹配规则（政府采购文件常见标题格式）
    patterns = [
        (r'^第[一二三四五六七八九十]+章[、\s]', 1),  # 第一章、第二章
        (r'^第[一二三四五六七八九十]+章$', 1),
        (r'^第一章\b', 1),
        (r'^第二章\b', 1),
        (r'^第三章\b', 1),
        (r'^第四章\b', 1),
        (r'^第五章\b', 1),
        (r'^第六章\b', 1),
        (r'^第七章\b', 1),
        (r'^第八章\b', 1),
        (r'^第九章\b', 1),
        (r'^第十章\b', 1),
        (r'^附录[一二三四五六七八九十]', 2),
        (r'^附件[一二三四五六七八九十]', 2),
        (r'^[一二三四五六七八九十]、[\u4e00-\u9fff]', 2),  # 一、二、
        (r'^[0-9]+[.、][\u4e00-\u9fff]', 3),  # 1. 2. 3.
        (r'^（[一二三四五六七八九十]+）', 3),  # （一）（二）
        (r'^[（(][0-9]+[）)]', 4),  # （1）（2）或(1)(2)
    ]
    
    for pattern, level in patterns:
        if re.match(pattern, text):
            return True, level
    
    return False, None

def extract_pdf_content(pdf_path):
    """提取PDF所有内容（按页面顺序，100%还原）"""
    try:
        import pdfplumber
    except ImportError:
        print("❌ 错误：未安装 pdfplumber 库")
        print("   请运行：pip install pdfplumber")
        return []
    
    print(f"📖 读取PDF文件：{pdf_path}")
    
    all_content = []  # 列表项：(类型, 内容, 页码)
    
    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        print(f"   总页数：{total_pages}")
        
        for page_num, page in enumerate(pdf.pages, 1):
            # 提取文本
            text = page.extract_text()
            if text:
                # 按行分割
                lines = text.split('\n')
                for line in lines:
                    line = line.strip()
                    if line:  # 忽略空行
                        all_content.append(('text', line, page_num))
            
            # 提取表格（如果有）
            tables = page.extract_tables()
            for table_idx, table in enumerate(tables):
                if table and len(table) > 0:
                    all_content.append(('table', table, page_num))
    
    print(f"✓ 提取完成：{len(all_content)} 个内容块")
    return all_content

def convert_table_to_html(table):
    """将pdfplumber提取的表格转换为HTML表格"""
    if not table or len(table) == 0:
        return ""
    
    html = ['<table border="1" style="border-collapse: collapse; width: 100%; margin: 10px 0;">']
    
    for row_idx, row in enumerate(table):
        html.append('  <tr>')
        for cell in row:
            cell_text = str(cell).strip() if cell else ""
            # 第一行作为表头
            if row_idx == 0:
                html.append(f'    <th style="background-color: #f0f0f0; padding: 8px;">{cell_text}</th>')
            else:
                html.append(f'    <td style="padding: 8px;">{cell_text}</td>')
        html.append('  </tr>')
    
    html.append('</table>')
    return '\n'.join(html)

def generate_html(pdf_path, output_html):
    """生成100%原文还原的HTML文件"""
    print(f"\n{'=' * 60}")
    print(f"PDF → HTML 原样转换 v1.0")
    print(f"{'=' * 60}")
    
    # 1. 提取PDF内容
    all_content = extract_pdf_content(pdf_path)
    if not all_content:
        print("❌ 错误：PDF内容提取失败")
        return False
    
    # 2. 生成HTML
    print(f"\n📝 生成HTML文件：{output_html}")
    
    html_parts = []
    html_parts.append('<!DOCTYPE html>')
    html_parts.append('<html lang="zh-CN">')
    html_parts.append('<head>')
    html_parts.append('  <meta charset="UTF-8">')
    html_parts.append('  <title>招标文件_100%原文还原</title>')
    html_parts.append('  <style>')
    html_parts.append('    body { font-family: "Microsoft YaHei", sans-serif; margin: 20px; line-height: 1.6; }')
    html_parts.append('    h1 { color: #d32f2f; border-bottom: 2px solid #d32f2f; padding-bottom: 5px; }')
    html_parts.append('    h2 { color: #1976d2; border-bottom: 1px solid #1976d2; padding-bottom: 3px; }')
    html_parts.append('    h3 { color: #388e3c; }')
    html_parts.append('    h4 { color: #f57c00; }')
    html_parts.append('    p { margin: 8px 0; text-align: justify; }')
    html_parts.append('    table { border-collapse: collapse; width: 100%; margin: 10px 0; }')
    html_parts.append('    th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }')
    html_parts.append('    th { background-color: #f0f0f0; font-weight: bold; }')
    html_parts.append('    .page-break { page-break-before: always; margin-top: 30px; }')
    html_parts.append('    .page-num { color: #999; font-size: 12px; float: right; }')
    html_parts.append('  </style>')
    html_parts.append('</head>')
    html_parts.append('<body>')
    
    current_page = 0
    
    for content_type, content, page_num in all_content:
        # 页面分隔符
        if page_num != current_page:
            if current_page > 0:
                html_parts.append(f'<div class="page-break"></div>')
            current_page = page_num
        
        if content_type == 'text':
            # 判断是否为标题
            is_title, level = is_heading(content)
            if is_title:
                html_parts.append(f'<h{level}>{content}</h{level}>')
            else:
                html_parts.append(f'<p>{content}</p>')
        elif content_type == 'table':
            table_html = convert_table_to_html(content)
            html_parts.append(table_html)
    
    html_parts.append('</body>')
    html_parts.append('</html>')
    
    # 写入文件
    with open(output_html, 'w', encoding='utf-8') as f:
        f.write('\n'.join(html_parts))
    
    file_size = os.path.getsize(output_html)
    print(f"✅ HTML文件已生成：{output_html} ({file_size//1024}KB)")
    
    return True

def main():
    # 查找PDF文件
    pdf_path = find_pdf_file()
    if not pdf_path:
        return
    
    # 确保输出目录存在
    output_dir = "02-需求清单"
    os.makedirs(output_dir, exist_ok=True)
    
    output_html = os.path.join(output_dir, "招标文件_100percent.html")
    
    # 生成HTML
    success = generate_html(pdf_path, output_html)
    
    if success:
        print(f"\n{'=' * 60}")
        print(f"✅ 转换完成！")
        print(f"{'=' * 60}")
        print(f"请打开以下文件查看：")
        print(f"  {output_html}")
    else:
        print(f"\n{'=' * 60}")
        print(f"❌ 转换失败")
        print(f"{'=' * 60}")

if __name__ == "__main__":
    main()
