#!/usr/bin/env python3
"""
md_to_docx.py — 将 Markdown 文件转换为 .docx 格式。

功能：
- 解析 Markdown 标题 (#/##/###/####)、段落、管道表格、SVG 代码块
- 生成 .docx 文件，标题使用黑体，正文使用仿宋，全黑色
- Markdown 表格转换为 Word 表格，表头灰色背景 (#E8E8E8)
- SVG 代码块转为占位文字 "【SVG图片】"（SVG→PNG 请用 svg_tmpl_to_png.py 预渲染）
- 图片引用 ![alt](path) 自动嵌入（支持 --base-dir 参数解析相对路径）
- 页脚添加页码

用法：
    python md_to_docx.py [--base-dir=DIR] input.md output.docx

依赖：
    pip install python-docx
"""

import re
import sys
import os
from pathlib import Path


# ---------------------------------------------------------------------------
# 依赖检查
# ---------------------------------------------------------------------------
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
# 段落 / Run 样式工具
# ---------------------------------------------------------------------------
from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

BLACK = RGBColor(0, 0, 0)
HEADER_GRAY = "E8E8E8"


def _add_page_number(doc):
    """在页脚添加页码（居中）。"""
    for section in doc.sections:
        footer = section.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # 插入 PAGE 域代码
        run = p.add_run()
        fldChar1 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
        run._r.append(fldChar1)
        run2 = p.add_run()
        instrText = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> PAGE </w:instrText>')
        run2._r.append(instrText)
        run3 = p.add_run()
        fldChar2 = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
        run3._r.append(fldChar2)


def _set_run_font(run, font_name, size_pt, bold=False):
    """设置 run 的字体、大小、颜色、加粗。"""
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = BLACK
    # 中文字体回退
    r = run._element
    rPr = r.find(qn('w:rPr'))
    if rPr is None:
        rPr = parse_xml(f'<w:rPr {nsdecls("w")}/>')
        r.insert(0, rPr)
    rFonts = rPr.find(qn('w:rFonts'))
    if rFonts is None:
        rFonts = parse_xml(f'<w:rFonts {nsdecls("w")}/>')
        rPr.insert(0, rFonts)
    rFonts.set(qn('w:eastAsia'), font_name)


def _add_heading_paragraph(doc, text, level):
    """添加标题段落（黑体）——按 conventions.md 规范。"""
    # conventions.md: H1=16pt, H2=15pt, H3=14pt
    # markdown: #=H1(level=1), ##=H2(level=2), ###=H3(level=3)
    size_map = {1: 16, 2: 15, 3: 14}
    p = doc.add_paragraph()
    run = p.add_run(text)
    _set_run_font(run, '黑体', size_map.get(level, 14), bold=True)
    return p


def _add_body_paragraph(doc, text):
    """添加正文段落（仿宋 14pt）——按 conventions.md 规范。"""
    if not text.strip():
        p = doc.add_paragraph()
        return p
    p = doc.add_paragraph()
    run = p.add_run(text)
    _set_run_font(run, '仿宋', 14)
    return p


# ─── v3.0.1 新增：内联Markdown解析 ──────────────────────────
def _parse_inline_markdown(text):
    """解析内联Markdown标记，返回 (segments) 列表，每项为 (text, bold, italic)
    
    支持：**bold**、*italic*
    去除：Markdown标记字符本身（**和*不出现在输出中）
    """
    if not text:
        return [('', False, False)]
    
    # 使用 re.finditer 精确匹配，避免 re.split 的 nested groups 混乱
    segments = []
    pos = 0
    
    for m in re.finditer(r'\*\*(.+?)\*\*', text):
        # 匹配前的普通文本 — 再扫描 *italic*
        if m.start() > pos:
            pre = text[pos:m.start()]
            segments.extend(_scan_italic(pre))
        # 匹配内容 — bold
        segments.append((m.group(1), True, False))
        pos = m.end()
    
    # 剩余文本
    if pos < len(text):
        segments.extend(_scan_italic(text[pos:]))
    
    if not segments:
        return [(text, False, False)]
    return segments


def _scan_italic(text):
    """在文本中扫描 *italic* 标记，返回 segments 列表"""
    if not text:
        return []
    segs = []
    # 匹配 *text* 但不匹配 ** (即单独的*)
    pattern = re.compile(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)')
    last_end = 0
    for m in pattern.finditer(text):
        if m.start() > last_end:
            segs.append((text[last_end:m.start()], False, False))
        segs.append((m.group(1), False, True))
        last_end = m.end()
    if last_end < len(text):
        segs.append((text[last_end:], False, False))
    return segs


def _add_rich_paragraph(doc, text):
    """添加正文段落，支持内联Markdown格式（**粗体**、*斜体*）。
    
    所有Run统一使用仿宋14pt黑色，通过bold和italic标志区分格式。
    """
    if not text.strip():
        return doc.add_paragraph()
    
    p = doc.add_paragraph()
    segments = _parse_inline_markdown(text)
    
    for seg_text, is_bold, is_italic in segments:
        if not seg_text:
            continue
        run = p.add_run(seg_text)
        _set_run_font(run, '仿宋', 14, bold=is_bold)
        if is_italic:
            run.font.italic = True
    
    return p


# ---------------------------------------------------------------------------
# Markdown 解析
# ---------------------------------------------------------------------------
def _parse_markdown_table(lines, start_idx):
    """解析管道表格，返回 (headers, rows, next_idx) 或 None。

    使用索引方式遍历，避免迭代器消费表格后第一行正文导致内容丢失。
    next_idx 指向表格结束后第一条待处理的非表格行索引。
    """
    header_line = lines[start_idx]
    headers = [h.strip() for h in header_line.strip().strip('|').split('|')]

    # 下一行必须是分隔行
    if start_idx + 1 >= len(lines):
        return None
    sep_line = lines[start_idx + 1]
    if not re.match(r'^[\|\s\-:]+$', sep_line.strip()):
        return None

    rows = []
    idx = start_idx + 2
    while idx < len(lines):
        line = lines[idx].strip()
        if not line or not line.startswith('|'):
            break
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == len(headers):
            rows.append(cells)
        idx += 1
    return headers, rows, idx  # idx = 第一条非表格行


def _add_table_to_docx(doc, headers, rows):
    """在 docx 中插入带样式的表格。"""
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Table Grid'

    # 表头
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ''
        p = cell.paragraphs[0]
        run = p.add_run(h)
        _set_run_font(run, '黑体', 10.5, bold=True)
        # 灰色背景
        shading_elm = parse_xml(
            f'<w:shd {nsdecls("w")} w:fill="{HEADER_GRAY}" w:val="clear"/>'
        )
        cell._tc.get_or_add_tcPr().append(shading_elm)

    # 数据行
    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx + 1].cells[c_idx]
            cell.text = ''
            p = cell.paragraphs[0]
            run = p.add_run(val)
            _set_run_font(run, '仿宋', 10.5)
    doc.add_paragraph()  # 表后空行
    return table


# ---------------------------------------------------------------------------
# 主转换
# ---------------------------------------------------------------------------
def convert_md_to_docx(input_path, output_path, base_dir=None):
    """将 Markdown 文件转换为 docx。base_dir 用于解析图片相对路径"""
    # v3.0: 如果未指定base_dir，默认为MD文件所在目录
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(input_path))
    if not os.path.exists(input_path):
        print(f"错误：输入文件不存在 — {input_path}")
        sys.exit(1)

    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()

    doc = Document()

    # 设置默认字体样式
    style = doc.styles['Normal']
    style.font.name = '仿宋'
    style.font.size = Pt(14)
    style.font.color.rgb = BLACK
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')

    # 按行解析（索引方式，避免迭代器消费表格后第一行正文）
    lines = content.split('\n')
    idx = 0

    in_svg_block = False
    prev_was_empty = False  # v3.0.1: 合并连续空行

    while idx < len(lines):
        line = lines[idx]
        idx += 1

        # SVG 代码块 - skip gracefully (cairosvg unavailable)
        if line.strip().startswith('```svg'):
            in_svg_block = True
            print("⚠️ 检测到SVG代码块——请先用 svg_tmpl_to_png.py 预渲染为PNG，再用![](path.png)引用")
            continue
        if in_svg_block:
            if line.strip() == '```':
                in_svg_block = False
                # Skip SVG - use placeholder
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run('【SVG图片——请用svg_tmpl_to_png.py预渲染后以![](path.png)引用】')
                _set_run_font(run, '仿宋', 14)
                run.font.color.rgb = BLACK
                continue
            continue

        # Image reference ![alt](path) - can be inline or standalone (v3.0: base_dir支持)
        img_match = re.search(r'!\[([^\]]*)\]\(([^)]+)\)', line)
        if img_match:
            img_path = img_match.group(2)
            # v3.0: 用base_dir解析相对路径
            if not os.path.isabs(img_path) and base_dir:
                resolved = os.path.join(base_dir, img_path)
            else:
                resolved = img_path
            if os.path.exists(resolved):
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run()
                run.add_picture(resolved, width=Inches(5.5))
            else:
                p = doc.add_paragraph()
                # v3.0: 打印警告而非静默忽略
                print(f"⚠ 图片未找到: '{img_path}' (解析为'{resolved}')，已用占位符替代")
                run = p.add_run(f'【{img_match.group(1)}】')
                _set_run_font(run, '仿宋', 14)
            continue

        # 忽略其他代码块
        if line.strip().startswith('```'):
            # 跳过整个代码块
            while idx < len(lines):
                if lines[idx].strip() == '```':
                    idx += 1
                    break
                idx += 1
            continue

        stripped = line.strip()

        # v3.0.1: 连续空行合并（最多保留一个空段落）
        if not stripped:
            if not prev_was_empty:
                doc.add_paragraph()
            prev_was_empty = True
            continue
        prev_was_empty = False

        # v3.0.1: --- 水平分隔线
        if re.match(r'^-{3,}$|^\*{3,}$', stripped):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run('—' * 40)
            _set_run_font(run, '仿宋', 10.5)
            continue

        # 标题
        heading_match = re.match(r'^(#{1,4})\s+(.+)$', stripped)
        if heading_match:
            level = len(heading_match.group(1))
            _add_heading_paragraph(doc, heading_match.group(2), level)
            continue

        # v3.0.1: > 引用块 → 缩进段落
        if stripped.startswith('> '):
            quote_text = stripped[2:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1.5)
            p.paragraph_format.right_indent = Cm(1.0)
            segments = _parse_inline_markdown(quote_text)
            for seg_text, is_bold, is_italic in segments:
                if not seg_text:
                    continue
                run = p.add_run(seg_text)
                _set_run_font(run, '仿宋', 13, bold=is_bold)
                if is_italic:
                    run.font.italic = True
                run.font.color.rgb = RGBColor(80, 80, 80)
            continue

        # 管道表格
        if stripped.startswith('|') and stripped.endswith('|'):
            result = _parse_markdown_table(lines, idx - 1)
            if result:
                headers, rows, next_idx = result
                _add_table_to_docx(doc, headers, rows)
                idx = next_idx  # 跳到表格后第一条未处理行
                continue
            else:
                # 单行 | 内容按普通段落处理
                _add_rich_paragraph(doc, stripped)
                continue

        # 普通段落（使用内联格式解析）
        _add_rich_paragraph(doc, stripped)

    # 页脚页码
    _add_page_number(doc)

    doc.save(output_path)
    print(f"转换完成：{output_path}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    # v3.0: 支持 --base-dir 参数解决图片路径 cwd 依赖问题
    base_dir = None
    args = [a for a in sys.argv[1:] if not a.startswith('--base-dir')]
    for a in sys.argv[1:]:
        if a.startswith('--base-dir='):
            base_dir = a.split('=', 1)[1]
    if len(args) != 2:
        print("用法：python md_to_docx.py [--base-dir=DIR] input.md output.docx")
        sys.exit(1)

    missing = _check_dependencies()
    if missing:
        _print_install_hint(missing)

    input_path = args[0]
    output_path = args[1]
    convert_md_to_docx(input_path, output_path, base_dir)



if __name__ == '__main__':
    main()
