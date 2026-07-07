# -*- coding: utf-8 -*-
"""
SVG模板 → PNG 渲染器（Pillow 后端，跨平台兼容）
==============================================
读取模板/svg/ 中的 SVG 模板设计，在 Pillow/ImageDraw 上精确重建布局并渲染 PNG。
不依赖 cairo/cairosvg/svglib——纯 Python+Pillow 实现。

用法：
  python svg_tmpl_to_png.py <模板名> <params.json路径> [输出路径]

模板名（不含后缀和_模板）：
  组织架构树, 流程图, 架构图, 甘特图, 对比矩阵图, 树形分解图, 节点关系图, 节点拓扑部署,
  时间轴图, 雷达图, 环形分布图, 鱼骨分析图
"""

import json, os, sys, math
from PIL import Image, ImageDraw, ImageFont

# ─── 字体加载 ─────────────────────────────────────────────
def _find_cjk_font():
    """跨平台查找中文字体，返回字体文件路径"""
    import platform
    system = platform.system()

    # 按优先级排列的候选字体路径
    candidates = []

    if system == "Windows":
        win_fonts = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
        candidates = [
            os.path.join(win_fonts, "msyh.ttc"),    # 微软雅黑
            os.path.join(win_fonts, "simhei.ttf"),   # 黑体
            os.path.join(win_fonts, "simsun.ttc"),   # 宋体
        ]
    elif system == "Darwin":  # macOS
        candidates = [
            "/System/Library/Fonts/PingFang.ttc",       # 苹方
            "/System/Library/Fonts/STHeiti Light.ttc",  # 华文黑体
            "/Library/Fonts/Songti.ttc",                 # 宋体
        ]
    else:  # Linux
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        ]

    # 依次检查候选路径
    for p in candidates:
        if os.path.exists(p):
            return p

    # 最后尝试：用 matplotlib 的字体管理器搜索（如果安装了 matplotlib）
    try:
        from matplotlib.font_manager import FontManager
        fm = FontManager()
        for font in fm.ttflist:
            if any(kw in font.name.lower() for kw in ['cjk', 'heiti', 'song', 'yahei', 'pingfang', 'noto']):
                return font.fname
    except Exception:
        pass

    return None

def _load_fonts():
    """加载中文字体，返回 (FONT_XL, FONT_LG, FONT_MD, FONT_SM, FONT_XS)"""
    font_path = _find_cjk_font()
    if not font_path:
        print("⚠️ 未找到中文字体，使用默认字体（中文可能显示为方框）")
        # 回退到 Pillow 默认字体
        default = ImageFont.load_default()
        return (default, default, default, default, default)

    return (
        ImageFont.truetype(font_path, 18),  # XL - 标题
        ImageFont.truetype(font_path, 15),  # LG - 大标题
        ImageFont.truetype(font_path, 13),  # MD - 正文
        ImageFont.truetype(font_path, 11),  # SM - 小字
        ImageFont.truetype(font_path, 9),   # XS - 超小
    )

FONT_XL, FONT_LG, FONT_MD, FONT_SM, FONT_XS = _load_fonts()

# ─── 通用绘图工具 ──────────────────────────────────────────
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY  = (102, 102, 102)
LGRAY = (200, 200, 200)

def _hex_to_rgb(hex_str):
    h = hex_str.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def _draw_centered_text(draw, cx, y, text, font, fill):
    """在 (cx, y) 水平居中绘制文字"""
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((cx - tw // 2, y), text, font=font, fill=fill)

def _draw_text(draw, x, y, text, font, fill):
    draw.text((x, y), text, font=font, fill=fill)

def _rounded_rect(draw, x1, y1, x2, y2, r, fill=None, outline=None, width=1):
    """Pillow 的 rounded_rectangle 兼容封装"""
    try:
        draw.rounded_rectangle([x1, y1, x2, y2], radius=r, fill=fill, outline=outline, width=width)
    except AttributeError:
        # 旧版 Pillow 回退
        draw.rectangle([x1, y1, x2, y2], fill=fill, outline=outline, width=width)

# ─── 渲染器：组织架构树 ────────────────────────────────────
def render_org_tree(params, output_path):
    """
    params = {
        "title": "项目团队组织架构图",
        "root_label": "项目经理：张三",
        "groups": [
            {"name": "档案整理组", "color": "#0F6E56", "members": ["组长：李四", "整理员A", "整理员B"]},
            {"name": "扫描组",     "color": "#854F0B", "members": ["组长：王五", "操作员A", "操作员B"]},
            {"name": "质检组",     "color": "#3B6D11", "members": ["组长：赵六", "质检员A"]},
        ],
        "summary": "人员总计：12人"
    }
    """
    groups = params.get("groups", [])
    n_groups = len(groups)
    if n_groups < 1 or n_groups > 5:
        raise ValueError("groups 数量需在 1-5 之间")

    img = Image.new('RGB', (680, 420), WHITE)
    d = ImageDraw.Draw(img)

    # 标题
    _draw_centered_text(d, 340, 10, params.get("title", "项目团队组织架构"), FONT_LG, _hex_to_rgb("#0C447C"))

    # 根节点
    root_cx, root_y, root_w, root_h = 340, 50, 140, 40
    _rounded_rect(d, root_cx - root_w//2, root_y, root_cx + root_w//2, root_y + root_h, 8,
                  fill=_hex_to_rgb("#185FA5"))
    _draw_centered_text(d, root_cx, root_y + 12, params.get("root_label", "项目经理"), FONT_MD, WHITE)

    # 连接线：根 → 横线
    top_y = root_y + root_h + 20  # 横线 y
    d.line([root_cx, root_y + root_h, root_cx, top_y], fill=_hex_to_rgb("#444441"), width=1)

    # 小组节点 & 成员
    spacing = 680 // (n_groups + 1)
    group_cxs = [spacing * (i + 1) for i in range(n_groups)]
    group_y = top_y + 20  # 小组矩形 y

    # 横线跨所有组
    d.line([group_cxs[0], top_y, group_cxs[-1], top_y], fill=_hex_to_rgb("#444441"), width=1)

    member_y = group_y + 60
    l2_color_rules = {
        "#0F6E56": {"bg": (225, 245, 238), "border": (159, 225, 203), "text": (4, 52, 44)},
        "#854F0B": {"bg": (250, 238, 218), "border": (250, 199, 117), "text": (65, 36, 2)},
        "#3B6D11": {"bg": (234, 243, 222), "border": (192, 221, 151), "text": (23, 52, 4)},
        "#993C1D": {"bg": (250, 236, 231), "border": (245, 196, 179), "text": (100, 20, 5)},
        "#185FA5": {"bg": (230, 241, 251), "border": (181, 212, 244), "text": (7, 49, 90)},
    }

    for i, (cx, g) in enumerate(zip(group_cxs, groups)):
        color = g.get("color", "#185FA5")
        # 垂直线到小组
        d.line([cx, top_y, cx, group_y], fill=_hex_to_rgb("#444441"), width=1)
        # 小组矩形
        _rounded_rect(d, cx - 55, group_y, cx + 55, group_y + 38, 6, fill=_hex_to_rgb(color))
        _draw_centered_text(d, cx, group_y + 10, g["name"], FONT_MD, WHITE)

        # 成员
        members = g.get("members", [])
        m_space = 100
        m_start_x = cx - (len(members) - 1) * m_space // 2
        rules = l2_color_rules.get(color, l2_color_rules["#185FA5"])
        for j, member in enumerate(members):
            mx = m_start_x + j * m_space
            d.line([cx, group_y + 38, cx, member_y - 20], fill=_hex_to_rgb("#444441"), width=1)
            if j == 0:
                pass
            d.line([m_start_x, member_y - 20, m_start_x + (len(members)-1)*m_space, member_y - 20],
                   fill=_hex_to_rgb("#444441"), width=1)
            d.line([mx, member_y - 20, mx, member_y], fill=_hex_to_rgb("#444441"), width=1)
            _rounded_rect(d, mx - 40, member_y, mx + 40, member_y + 32, 6,
                          fill=rules["bg"], outline=rules["border"], width=1)
            _draw_centered_text(d, mx, member_y + 8, member, FONT_SM, rules["text"])

    # 底部汇总
    if params.get("summary"):
        sum_y = member_y + 55
        _rounded_rect(d, 100, sum_y, 580, sum_y + 40, 6, fill=(255, 242, 204), outline=(212, 160, 23), width=1)
        _draw_centered_text(d, 340, sum_y + 12, params["summary"], FONT_MD, _hex_to_rgb("#8B6914"))

    img.save(output_path)
    return output_path


# ─── 渲染器：流程图（纵向） ──────────────────────────────────
def render_flow_chart(params, output_path):
    """
    params = {
        "title": "档案数字化加工流程图",
        "nodes": [
            {"label": "档案领取", "sub": "双方清点", "x": 50, "y": 60},
            {"label": "档案整理", "sub": "四步工艺", "x": 50, "y": 140},
            ...
        ],
        "arrows": [("档案领取", "档案整理"), ...],
        "height": 400
    }
    """
    nodes = params.get("nodes", [])
    arrows = params.get("arrows", [])
    h = params.get("height", max(300, len(nodes) * 80 + 100))

    img = Image.new('RGB', (680, h), WHITE)
    d = ImageDraw.Draw(img)

    _draw_centered_text(d, 340, 15, params.get("title", "流程图"), FONT_LG, _hex_to_rgb("#0C447C"))

    # 构建节点名→坐标映射
    node_map = {}
    for node in nodes:
        name = node["label"]
        nx, ny = node.get("x", 50), node.get("y", 60)
        nw, nh = node.get("w", 120), node.get("h", 50)
        _rounded_rect(d, nx, ny, nx + nw, ny + nh, 8, fill=_hex_to_rgb("#4472C4"))
        _draw_centered_text(d, nx + nw // 2, ny + 10, name, FONT_MD, WHITE)
        sub = node.get("sub", "")
        if sub:
            _draw_centered_text(d, nx + nw // 2, ny + 30, sub, FONT_XS, (208, 216, 232))
        node_map[name] = (nx, ny, nw, nh)

    # 箭头
    for a, b in arrows:
        if a in node_map and b in node_map:
            ax, ay, aw, ah = node_map[a]
            bx, by, bw, bh = node_map[b]
            a_cx, a_bottom = ax + aw // 2, ay + ah
            b_cx, b_top = bx + bw // 2, by
            mid_y = (a_bottom + b_top) // 2
            d.line([a_cx, a_bottom, a_cx, mid_y, b_cx, mid_y, b_cx, b_top],
                   fill=_hex_to_rgb("#4472C4"), width=2)
            # arrow head
            d.polygon([(b_cx-5, b_top-8), (b_cx+5, b_top-8), (b_cx, b_top)],
                      fill=_hex_to_rgb("#4472C4"))

    # 分支/决策节点（菱形）
    for node in nodes:
        if node.get("shape") == "diamond":
            nx, ny = node["x"], node["y"]
            nw, nh = 100, 60
            cx, cy = nx + nw//2, ny + nh//2
            d.polygon([(cx, ny), (nx + nw, cy), (cx, ny + nh), (nx, cy)],
                      fill=_hex_to_rgb("#BF8F00"))
            _draw_centered_text(d, cx, cy - 8, node["label"], FONT_SM, WHITE)

    img.save(output_path)
    return output_path


# ─── 渲染器：架构图（分层堆叠） ──────────────────────────────
def render_arch_layers(params, output_path):
    """
    params = {
        "title": "系统总体架构图",
        "layers": [
            {"label": "展现层", "color": "#185FA5", "items": ["Web前端", "移动端"]},
            {"label": "应用层", "color": "#0F6E56", "items": ["档案管理", "数据处理"]},
            ...
        ]
    }
    """
    layers = params.get("layers", [])
    h = len(layers) * 110 + 80
    img = Image.new('RGB', (680, h), WHITE)
    d = ImageDraw.Draw(img)

    _draw_centered_text(d, 340, 15, params.get("title", "系统架构图"), FONT_LG, _hex_to_rgb("#0C447C"))

    for i, layer in enumerate(layers):
        ly = 50 + i * 110
        color = _hex_to_rgb(layer.get("color", "#185FA5"))
        light_color = tuple(min(255, c + 180) if c < 128 else c for c in color)

        # 层背景
        _rounded_rect(d, 40, ly, 640, ly + 70, 8, fill=light_color, outline=color, width=1)
        # 标签柱
        _rounded_rect(d, 40, ly, 160, ly + 70, 8, fill=color)
        _draw_centered_text(d, 100, ly + 25, layer["label"], FONT_MD, WHITE)

        # 项目
        items = layer.get("items", [])
        for j, item in enumerate(items):
            ix = 180 + j * 140
            _rounded_rect(d, ix, ly + 15, ix + 120, ly + 55, 4,
                          fill=WHITE, outline=color, width=1)
            _draw_centered_text(d, ix + 60, ly + 30, item, FONT_SM, _hex_to_rgb("#333333"))

        # 箭头（除了最后一层）
        if i < len(layers) - 1:
            d.line([340, ly + 70, 340, ly + 90], fill=color, width=2)
            d.polygon([(335, ly + 85), (345, ly + 85), (340, ly + 93)], fill=color)

    img.save(output_path)
    return output_path


# ─── 渲染器：甘特图 ─────────────────────────────────────────
def render_gantt(params, output_path):
    """
    params = {
        "title": "项目实施甘特图",
        "tasks": [
            {"name": "项目启动", "start": 0, "duration": 1, "color": "#4472C4"},
            {"name": "试运行", "start": 1, "duration": 2, "color": "#548235"},
            ...
        ],
        "total_weeks": 20,
        "milestones": [{"name": "M1", "week": 2}, ...]
    }
    """
    tasks = params.get("tasks", [])
    total_weeks = params.get("total_weeks", 20)
    milestones = params.get("milestones", [])

    left_margin = 120
    bar_area = 680 - left_margin - 40
    weeks_per_px = bar_area / total_weeks
    row_h = 36
    header_h = 60
    h = header_h + len(tasks) * row_h + 60

    img = Image.new('RGB', (680, h), WHITE)
    d = ImageDraw.Draw(img)

    _draw_centered_text(d, 340, 10, params.get("title", "项目甘特图"), FONT_LG, _hex_to_rgb("#0C447C"))

    # 周刻度
    for w in range(total_weeks):
        wx = left_margin + int(w * weeks_per_px)
        d.line([wx, 45, wx, 55], fill=LGRAY, width=1)
        if w % 2 == 0:
            _draw_text(d, wx, 30, f"W{w+1}", FONT_XS, GRAY)

    # 任务
    for i, task in enumerate(tasks):
        ty = header_h + i * row_h
        name = task["name"]
        _draw_text(d, 5, ty + 8, name, FONT_SM, BLACK)
        x1 = left_margin + int(task["start"] * weeks_per_px)
        x2 = left_margin + int((task["start"] + task["duration"]) * weeks_per_px)
        _rounded_rect(d, x1, ty + 6, max(x1 + 10, x2), ty + row_h - 6, 5,
                      fill=_hex_to_rgb(task.get("color", "#4472C4")))
        _draw_text(d, x2 + 5, ty + 8, f'{task["duration"]}周', FONT_XS, GRAY)
        d.line([left_margin, ty + row_h, 660, ty + row_h], fill=LGRAY, width=1)

    # 里程碑
    for ms in milestones:
        mx = left_margin + int(ms["week"] * weeks_per_px)
        d.polygon([(mx-6, h-40), (mx+6, h-40), (mx, h-25)], fill=_hex_to_rgb("#BF8F00"))
        _draw_centered_text(d, mx, h-20, ms["name"], FONT_XS, _hex_to_rgb("#BF8F00"))

    img.save(output_path)
    return output_path


# ─── 渲染器：对比矩阵 ───────────────────────────────────────
def render_comparison_matrix(params, output_path):
    """
    params = {
        "title": "技术方案对比",
        "rows": ["方案A", "方案B", "方案C"],
        "cols": ["指标1", "指标2", "指标3"],
        "data": [["✓", "优", "是"], ["✗", "良", "否"], ["✓", "优", "是"]],
        "color_scheme": "blue"
    }
    """
    rows = params.get("rows", [])
    cols = params.get("cols", [])
    data = params.get("data", [])
    col_w, row_h = 140, 40
    w = len(cols) * col_w + 150
    h = len(rows) * row_h + 80

    img = Image.new('RGB', (680, h), WHITE)
    d = ImageDraw.Draw(img)

    _draw_centered_text(d, 340, 10, params.get("title", "对比矩阵"), FONT_LG, _hex_to_rgb("#0C447C"))

    # 表头
    for j, col in enumerate(cols):
        rx = 130 + j * col_w
        _rounded_rect(d, rx, 45, rx + col_w, 45 + row_h, 3, fill=_hex_to_rgb("#4472C4"))
        _draw_centered_text(d, rx + col_w//2, 53, col, FONT_SM, WHITE)

    # 数据行
    for i, row in enumerate(rows):
        ry = 45 + (i + 1) * row_h
        _rounded_rect(d, 20, ry, 120, ry + row_h, 3, fill=_hex_to_rgb("#EDF2FA"), outline=_hex_to_rgb("#4472C4"))
        _draw_centered_text(d, 70, ry + 10, row, FONT_SM, _hex_to_rgb("#2F5496"))
        for j, val in enumerate(data[i]):
            rx = 130 + j * col_w
            bg = WHITE if (i + j) % 2 == 0 else (245, 248, 252)
            _rounded_rect(d, rx, ry, rx + col_w, ry + row_h, 3, fill=bg, outline=LGRAY)
            _draw_centered_text(d, rx + col_w//2, ry + 10, val, FONT_SM, BLACK)

    img.save(output_path)
    return output_path


# ─── 渲染器：树形分解图 ─────────────────────────────────────
def render_tree_decomp(params, output_path):
    """简单树形分解：标题 → N 个子项 → 每个子项的叶子"""
    root = params.get("root", "总目标")
    branches = params.get("branches", [])
    h = 80 + len(branches) * 90 + 40
    img = Image.new('RGB', (680, h), WHITE)
    d = ImageDraw.Draw(img)

    _draw_centered_text(d, 340, 10, params.get("title", "分解结构"), FONT_LG, _hex_to_rgb("#0C447C"))

    # 根
    _rounded_rect(d, 270, 45, 410, 75, 6, fill=_hex_to_rgb("#4472C4"))
    _draw_centered_text(d, 340, 52, root, FONT_MD, WHITE)
    d.line([340, 75, 340, 95], fill=_hex_to_rgb("#4472C4"), width=2)

    # 分支
    for i, branch in enumerate(branches):
        by = 95 + i * 90
        bx = 100 + i * 240 if len(branches) <= 3 else 50 + i * (580 // len(branches))
        d.line([340, 95, bx + 60, by + 10], fill=_hex_to_rgb("#4472C4"), width=1)
        _rounded_rect(d, bx, by, bx + 180, by + 35, 6, fill=_hex_to_rgb("#548235"))
        _draw_centered_text(d, bx + 90, by + 8, branch.get("name", ""), FONT_SM, WHITE)
        for j, leaf in enumerate(branch.get("leaves", [])):
            _rounded_rect(d, bx + 5, by + 45 + j*28, bx + 175, by + 68 + j*28, 4,
                          fill=_hex_to_rgb("#EDF2FA"), outline=_hex_to_rgb("#4472C4"))
            _draw_centered_text(d, bx + 90, by + 52 + j*28, leaf, FONT_XS, _hex_to_rgb("#2F5496"))

    img.save(output_path)
    return output_path


# ─── 渲染器：节点关系图 ─────────────────────────────────────
def render_node_relation(params, output_path):
    """节点+连线关系图"""
    nodes = params.get("nodes", [])
    edges = params.get("edges", [])
    img = Image.new('RGB', (680, 400), WHITE)
    d = ImageDraw.Draw(img)
    _draw_centered_text(d, 340, 10, params.get("title", "节点关系图"), FONT_LG, _hex_to_rgb("#0C447C"))

    node_pos = {}
    for node in nodes:
        nx, ny = node.get("x", 340), node.get("y", 200)
        label = node.get("label", "")
        color = node.get("color", "#4472C4")
        _rounded_rect(d, nx-60, ny-20, nx+60, ny+20, 8, fill=_hex_to_rgb(color))
        _draw_centered_text(d, nx, ny-5, label, FONT_SM, WHITE)
        node_pos[label] = (nx, ny)

    for edge in edges:
        a, b = edge.get("from"), edge.get("to")
        if a in node_pos and b in node_pos:
            ax, ay = node_pos[a]
            bx, by = node_pos[b]
            d.line([ax, ay + 20, bx, by - 20], fill=_hex_to_rgb("#4472C4"), width=1)

    img.save(output_path)
    return output_path


# ─── 渲染器：节点拓扑部署图 ─────────────────────────────────
def render_topology(params, output_path):
    """网络/服务器拓扑部署图"""
    nodes = params.get("nodes", [])
    img = Image.new('RGB', (680, 400), WHITE)
    d = ImageDraw.Draw(img)
    _draw_centered_text(d, 340, 10, params.get("title", "部署拓扑图"), FONT_LG, _hex_to_rgb("#0C447C"))

    for node in nodes:
        nx, ny = node.get("x", 340), node.get("y", 200)
        shape = node.get("shape", "rect")  # rect, cylinder, cloud
        label = node.get("label", "")
        sub = node.get("sub", "")
        color = _hex_to_rgb(node.get("color", "#4472C4"))

        if shape == "cylinder":
            d.ellipse([nx-40, ny-10, nx+40, ny+5], fill=color)
            d.rectangle([nx-40, ny-3, nx+40, ny+20], fill=color)
            d.ellipse([nx-40, ny+13, nx+40, ny+28], fill=color)
            d.ellipse([nx-40, ny-10, nx+40, ny+5], outline=color, width=1)
        else:
            _rounded_rect(d, nx-45, ny-15, nx+45, ny+25, 6, fill=color)
        _draw_centered_text(d, nx, ny-2, label, FONT_SM, WHITE)
        if sub:
            _draw_centered_text(d, nx, ny+30, sub, FONT_XS, GRAY)

    img.save(output_path)
    return output_path


# ─── 渲染器：时间轴图 ─────────────────────────────────────
def render_timeline(params, output_path):
    """横向时间轴，里程碑节点"""
    milestones = params.get("milestones", [])
    n = len(milestones)
    h = 320
    img = Image.new('RGB', (680, h), WHITE)
    d = ImageDraw.Draw(img)
    _draw_centered_text(d, 340, 15, params.get("title", "项目时间轴"), FONT_LG, _hex_to_rgb("#0C447C"))

    axis_y = 100
    spacing = 600 // max(n, 1)
    start_x = 60 + (680 - 60 - spacing * (n - 1)) // 2

    d.line([40, axis_y, 640, axis_y], fill=_hex_to_rgb("#4472C4"), width=3)

    for i, ms in enumerate(milestones):
        cx = start_x + i * spacing
        color = _hex_to_rgb(ms.get("color", "#4472C4"))
        # 节点圆
        d.ellipse([cx - 10, axis_y - 10, cx + 10, axis_y + 10], fill=color)
        # 上方标签
        _draw_centered_text(d, cx, axis_y - 45, ms.get("label", ""), FONT_SM, color)
        _draw_centered_text(d, cx, axis_y - 28, ms.get("date", ""), FONT_XS, GRAY)
        # 下方详情
        detail = ms.get("detail", "")
        if detail:
            _rounded_rect(d, cx - 50, axis_y + 25, cx + 50, axis_y + 55, 5,
                          fill=(240, 245, 252), outline=color, width=1)
            _draw_centered_text(d, cx, axis_y + 34, detail, FONT_XS, _hex_to_rgb("#333333"))

    img.save(output_path)
    return output_path


# ─── 渲染器：雷达图 ─────────────────────────────────────
def render_radar(params, output_path):
    """雷达图/蜘蛛网图，能力评估"""
    title = params.get("title", "能力评估雷达图")
    categories = params.get("categories", ["维度1", "维度2", "维度3", "维度4", "维度5"])
    values = params.get("values", [80, 70, 90, 60, 75])
    max_val = params.get("max_value", 100)

    n = len(categories)
    img = Image.new('RGB', (680, 480), WHITE)
    d = ImageDraw.Draw(img)
    _draw_centered_text(d, 340, 10, title, FONT_LG, _hex_to_rgb("#0C447C"))

    cx, cy = 340, 260
    r = 180
    angle_step = 2 * 3.14159 / n
    levels = 5

    # 背景网格环
    for lvl in range(1, levels + 1):
        lr = r * lvl / levels
        pts = [(cx + lr * math.sin(i * angle_step - 3.14159 / 2),
                cy + lr * math.cos(i * angle_step - 3.14159 / 2))
               for i in range(n)]
        pts.append(pts[0])
        d.line(pts, fill=LGRAY, width=1)

    # 轴线
    for i in range(n):
        angle = i * angle_step - 3.14159 / 2
        ex, ey = cx + r * math.sin(angle), cy + r * math.cos(angle)
        d.line([cx, cy, ex, ey], fill=LGRAY, width=1)
        label_x = cx + (r + 25) * math.sin(angle)
        label_y = cy + (r + 25) * math.cos(angle)
        _draw_centered_text(d, label_x, label_y - 6, categories[i], FONT_SM, _hex_to_rgb("#333333"))

    # 数据区（v3.0修复：RGB模式下不支持RGBA半透明，改用预计算的浅色填充）
    data_pts = []
    for i, v in enumerate(values):
        angle = i * angle_step - 3.14159 / 2
        vr = r * v / max_val
        data_pts.append((cx + vr * math.sin(angle), cy + vr * math.cos(angle)))
    data_pts.append(data_pts[0])
    # 预计算半透明效果：原色(68,114,196) alpha=60/255 混合白色背景
    fill_color = (211, 222, 241)  # 模拟 rgba(68,114,196,0.235) on white
    d.polygon(data_pts, fill=fill_color, outline=_hex_to_rgb("#4472C4"))
    for pt in data_pts[:-1]:
        d.ellipse([pt[0] - 4, pt[1] - 4, pt[0] + 4, pt[1] + 4], fill=_hex_to_rgb("#4472C4"))

    img.save(output_path)
    return output_path


# ─── 渲染器：环形分布图 ─────────────────────────────────────
def render_ring(params, output_path):
    """环形/甜甜圈图，资源分配比例"""
    title = params.get("title", "资源分布图")
    items = params.get("items", [
        {"label": "硬件设备", "value": 35, "color": "#4472C4"},
        {"label": "软件开发", "value": 25, "color": "#548235"},
        {"label": "展陈设计", "value": 20, "color": "#BF8F00"},
        {"label": "安装调试", "value": 15, "color": "#C55A11"},
        {"label": "运维服务", "value": 5, "color": "#7030A0"},
    ])

    img = Image.new('RGB', (680, 420), WHITE)
    d = ImageDraw.Draw(img)
    _draw_centered_text(d, 340, 15, title, FONT_LG, _hex_to_rgb("#0C447C"))

    cx, cy = 250, 240
    outer_r, inner_r = 140, 70

    total = sum(item["value"] for item in items)
    start_angle = -90

    for item in items:
        pct = item["value"] / total
        sweep = pct * 360
        color = _hex_to_rgb(item.get("color", "#4472C4"))
        # 扇形区域
        for angle in range(int(sweep)):
            a = (start_angle + angle) * 3.14159 / 180
            a_next = (start_angle + angle + 1) * 3.14159 / 180
            pts = [
                (cx + inner_r * math.cos(a), cy + inner_r * math.sin(a)),
                (cx + outer_r * math.cos(a), cy + outer_r * math.sin(a)),
                (cx + outer_r * math.cos(a_next), cy + outer_r * math.sin(a_next)),
                (cx + inner_r * math.cos(a_next), cy + inner_r * math.sin(a_next)),
            ]
            d.polygon(pts, fill=color)
        start_angle += sweep

    # 中心文字
    _draw_centered_text(d, cx, cy - 8, "总计", FONT_SM, _hex_to_rgb("#666666"))
    _draw_centered_text(d, cx, cy + 12, f"{total}%", FONT_LG, _hex_to_rgb("#333333"))

    # 图例
    ly = 80
    for item in items:
        _rounded_rect(d, 440, ly, 455, ly + 10, 2, fill=_hex_to_rgb(item["color"]))
        _draw_text(d, 462, ly - 1, f"{item['label']} ({item['value']}%)", FONT_SM, _hex_to_rgb("#333333"))
        ly += 28

    img.save(output_path)
    return output_path


# ─── 渲染器：鱼骨分析图 ─────────────────────────────────────
def render_fishbone(params, output_path):
    """鱼骨图，因果分析"""
    title = params.get("title", "鱼骨分析图")
    problem = params.get("problem", "核心问题")
    categories = params.get("categories", [
        {"name": "人员", "color": "#4472C4", "factors": ["因素1", "因素2", "因素3"]},
        {"name": "设备", "color": "#548235", "factors": ["因素1", "因素2"]},
        {"name": "方法", "color": "#BF8F00", "factors": ["因素1", "因素2", "因素3"]},
        {"name": "材料", "color": "#C55A11", "factors": ["因素1", "因素2"]},
        {"name": "环境", "color": "#7030A0", "factors": ["因素1", "因素2", "因素3"]},
        {"name": "测量", "color": "#2F5496", "factors": ["因素1", "因素2"]},
    ])

    n = len(categories)
    h = 140 + n * 70
    img = Image.new('RGB', (680, h), WHITE)
    d = ImageDraw.Draw(img)
    _draw_centered_text(d, 340, 10, title, FONT_LG, _hex_to_rgb("#0C447C"))

    # 主骨
    main_y = 60
    spine_r = 560
    d.line([60, main_y, spine_r, main_y], fill=_hex_to_rgb("#C55A11"), width=4)

    # 鱼头
    _rounded_rect(d, 570, main_y - 30, 660, main_y + 30, 10, fill=_hex_to_rgb("#C55A11"))
    _draw_centered_text(d, 615, main_y - 6, problem, FONT_MD, WHITE)

    # 分支
    for i, cat in enumerate(categories):
        by = 85 + i * 60
        color = _hex_to_rgb(cat.get("color", "#4472C4"))
        direction = 1 if i % 2 == 0 else -1  # 上下交替
        branch_y = main_y + direction * (20 + i % 3 * 10)

        d.line([200, main_y, 160, branch_y], fill=color, width=2)
        _rounded_rect(d, 140, branch_y - 14, 200, branch_y + 14, 4, fill=color)
        _draw_centered_text(d, 170, branch_y - 5, cat["name"], FONT_XS, WHITE)

        for j, factor in enumerate(cat.get("factors", [])):
            fx = 230 + j * 100
            d.line([200, branch_y, fx, branch_y], fill=color, width=1)
            _draw_text(d, fx + 2, branch_y - 8, f"·{factor}", FONT_XS, _hex_to_rgb("#333333"))

    img.save(output_path)
    return output_path


# ─── 调度器 ─────────────────────────────────────────────────
RENDERERS = {
    "组织架构树": render_org_tree,
    "流程图": render_flow_chart,
    "架构图": render_arch_layers,
    "甘特图": render_gantt,
    "对比矩阵图": render_comparison_matrix,
    "树形分解图": render_tree_decomp,
    "节点关系图": render_node_relation,
    "节点拓扑部署": render_topology,
    "时间轴图": render_timeline,
    "雷达图": render_radar,
    "环形分布图": render_ring,
    "鱼骨分析图": render_fishbone,
}

# 别名映射（agent 按选图规则名称调用时自动纠正）
ALIASES = {
    "纵向流程图": "流程图",
    "分层架构图": "架构图",
    "组织架构": "组织架构树",
    "甘特": "甘特图",
    "架构": "架构图",
    "拓扑图": "节点拓扑部署",
    "关系图": "节点关系图",
    "时间轴": "时间轴图",
    "蜘蛛图": "雷达图",
    "能力评估图": "雷达图",
    "环形图": "环形分布图",
    "鱼骨图": "鱼骨分析图",
}


def render(template_name, params, output_path):
    """主入口：按模板名选择渲染器，生成 PNG"""
    # 先查别名映射
    resolved = ALIASES.get(template_name, template_name)
    if resolved not in RENDERERS:
        raise ValueError(f"未知模板: {template_name}。可用: {list(RENDERERS.keys())}")
    renderer = RENDERERS[resolved]
    return renderer(params, output_path)


def main():
    # v3.0: 修复 Windows GBK 控制台下 emoji 打印崩溃问题
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    if len(sys.argv) < 3:
        print("用法: python svg_tmpl_to_png.py <模板名> <params.json路径> [输出路径]")
        print(f"可用模板: {list(RENDERERS.keys())}")
        sys.exit(1)

    tmpl = sys.argv[1]
    params_path = sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else params_path.replace('.json', '.png')

    with open(params_path, 'r', encoding='utf-8') as f:
        params = json.load(f)

    result = render(tmpl, params, out)
    print(f"✅ {result}")


if __name__ == "__main__":
    main()
