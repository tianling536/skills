# -*- coding: utf-8 -*-
"""
gen_png_diagrams.py — 项目专用图表生成脚本

⚠️ 注意：本脚本包含项目硬编码内容（如"绵阳人力资源中心"等），不可跨项目直接复用！
    跨项目通用图表生成请使用 svg_tmpl_to_png.py（参数化模板渲染器）。
    本脚本仅作为项目快速生成参考图示的辅助工具，使用前需修改硬编码内容。

用法：
    python gen_png_diagrams.py
    （直接在项目工作空间根目录执行，输出到 04-响应文件/svg/）
"""
from PIL import Image, ImageDraw, ImageFont
import os, platform

OUT = "04-响应文件/svg"
os.makedirs(OUT, exist_ok=True)

# ── 跨平台中文字体查找 ──
def _find_cjk_font():
    """跨平台查找中文字体路径"""
    system = platform.system()
    candidates = []
    if system == "Windows":
        win_fonts = os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts")
        candidates = [
            os.path.join(win_fonts, "msyh.ttc"),
            os.path.join(win_fonts, "simhei.ttf"),
            os.path.join(win_fonts, "simsun.ttc"),
        ]
    elif system == "Darwin":
        candidates = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None

_FONT_PATH = _find_cjk_font()

def _font(size):
    """获取指定大小的中文字体，找不到则回退默认字体"""
    if _FONT_PATH:
        return ImageFont.truetype(_FONT_PATH, size)
    return ImageFont.load_default()

# Try to load CJK fonts, fall back to default
FONT = _font(13)
FONT_SM = _font(10)
FONT_LG = _font(15)
FONT_XL = _font(18)
FONT_TINY = _font(9)
FONT_ARROW = _font(20)

def draw_text_centered(draw, x, y, text, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((x - tw//2, y), text, font=font, fill=fill)

def draw_text(draw, x, y, text, font, fill):
    draw.text((x, y), text, font=font, fill=fill)

# ===== 1. Org Chart =====
img = Image.new('RGB', (680, 420), '#FAFBFC')
d = ImageDraw.Draw(img)
C1 = '#4472C4'; C2 = '#2F5496'; WHITE = '#FFFFFF'; GRAY = '#666666'
LIGHT_BLUE = '#EDF2FA'; GREEN_BG = '#E2EFDA'; YELLOW_BG = '#FFF2CC'
GREEN_TXT = '#375623'; YELLOW_TXT = '#8B6914'; GREEN_BORDER = '#548235'; YELLOW_BORDER = '#D4A017'

# Top: Project Director
d.rounded_rectangle([265, 15, 415, 55], radius=5, fill=C1)
draw_text_centered(d, 340, 22, "项目总监", FONT, WHITE)
d.line([340, 55, 340, 85], fill=C1, width=2)
# PM
d.rounded_rectangle([265, 85, 415, 125], radius=5, fill=C1)
draw_text_centered(d, 340, 92, "项目经理", FONT, WHITE)
d.line([340, 125, 340, 155], fill=C1, width=2)
# Horizontal line
d.line([100, 155, 580, 155], fill=C1, width=2)
# Drop lines
for x in [100, 260, 420, 580]:
    d.line([x, 155, x, 175], fill=C1, width=2)

# 4 groups
groups = [
    (25, 175, 175, 230, "档案整理组", "组长1人+整理员4-6人"),
    (185, 175, 335, 230, "扫描组", "组长1人+操作员4人"),
    (345, 175, 495, 230, "质检组", "组长1人+质检员2-3人"),
    (505, 175, 655, 230, "技术保障组", "组长1人+运维1人"),
]
for x1, y1, x2, y2, name, detail in groups:
    d.rounded_rectangle([x1, y1, x2, y2], radius=5, fill=LIGHT_BLUE, outline=C1, width=2)
    draw_text_centered(d, (x1+x2)//2, y1+8, name, FONT, C2)
    draw_text_centered(d, (x1+x2)//2, y1+30, detail, FONT_SM, GRAY)

# Principles box
d.rounded_rectangle([230, 260, 450, 295], radius=5, fill=YELLOW_BG, outline=YELLOW_BORDER, width=1)
draw_text_centered(d, 340, 268, "统一指挥 | 权责对等 | 专业分工 | 柔性调整", FONT_SM, YELLOW_TXT)

# Communication box
d.rounded_rectangle([180, 330, 500, 380], radius=5, fill=GREEN_BG, outline=GREEN_BORDER, width=2)
draw_text_centered(d, 340, 338, "五级沟通机制", FONT, GREEN_TXT)
draw_text_centered(d, 340, 358, "站会→周例会→月汇报→专题会→突发事件报告", FONT_SM, GREEN_BORDER)
img.save(os.path.join(OUT, "fig1-1_组织架构.png"))
print("fig1-1 done")

# ===== 2. Process Flow =====
img = Image.new('RGB', (680, 340), '#FAFBFC')
d = ImageDraw.Draw(img)
nodes = [
    (10, 20, "档案领取", "双方清点签字"),
    (105, 20, "档案整理", "四步标准工艺"),
    (200, 20, "目录著录", "DA/T 18-2022"),
    (295, 20, "数字扫描", "300DPI/24位"),
]
for i, (x, y, name, sub) in enumerate(nodes):
    d.rounded_rectangle([x, y, x+75, y+60], radius=8, fill=C1)
    draw_text_centered(d, x+37, y+8, name, FONT_SM, WHITE)
    draw_text_centered(d, x+37, y+30, sub, FONT_TINY, '#d0d8e8')
    if i < 3:
        draw_text(d, x+83, y+20, "→", FONT_XL, C1)

row2 = [
    (10, 115, "图像处理", "纠偏/裁边/拼接"),
    (105, 115, "数据质检", "三级质控体系"),
    (200, 115, "数据挂接", "系统对接"),
    (295, 115, "档案归还", "双方清点签字"),
]
for i, (x, y, name, sub) in enumerate(row2):
    d.rounded_rectangle([x, y, x+75, y+60], radius=8, fill=C1)
    draw_text_centered(d, x+37, y+8, name, FONT_SM, WHITE)
    draw_text_centered(d, x+37, y+30, sub, FONT_TINY, '#d0d8e8')
    if i < 3:
        draw_text(d, x+83, y+20, "→", FONT_XL, C1)

d.rounded_rectangle([120, 205, 560, 250], radius=5, fill=GREEN_BG, outline=GREEN_BORDER, width=1)
draw_text_centered(d, 340, 213, "全过程质量控制", FONT, GREEN_TXT)
draw_text_centered(d, 340, 233, "工序流转单制度 | 在制品缓冲区管理 | 双批次并行调度", FONT_SM, GREEN_BORDER)

d.rounded_rectangle([200, 270, 480, 305], radius=5, fill=YELLOW_BG, outline=YELLOW_BORDER, width=1)
draw_text_centered(d, 340, 278, "M1启动→M2试运行→M3(30%)→M4(60%)→M5(100%)→M6终验", FONT_SM, YELLOW_TXT)
img.save(os.path.join(OUT, "fig1-2_实施流程.png"))
print("fig1-2 done")

# ===== 3. Quality System =====
img = Image.new('RGB', (680, 300), '#FAFBFC')
d = ImageDraw.Draw(img)
levels = [
    (30, 30, "#4472C4", "第一级：自检", "操作员 100% 完成", "对照检查清单逐项勾选", "不合格立即修正重检"),
    (250, 30, "#548235", "第二级：互检", "同组交叉 抽检30%以上", "系统随机分配确保独立性", "评估自检执行质量"),
    (470, 30, "#BF8F00", "第三级：专检", "质检组长 抽检20%以上", "关键工序 100% 全检", "系统性根因分析"),
]
for x, y, color, title, *lines in levels:
    alpha = (int(color[1:3],16), int(color[3:5],16), int(color[5:7],16), 230)
    d.rounded_rectangle([x, y, x+180, y+120], radius=8, fill=alpha)
    draw_text_centered(d, x+90, y+10, title, FONT_LG, WHITE)
    for j, line in enumerate(lines):
        draw_text_centered(d, x+90, y+38+j*20, line, FONT_SM, '#d0d8e8' if '4472C4' in color else '#d0e8d0' if '548235' in color else '#f0e8d0')

# Arrows
draw_text(d, 225, 85, "→", FONT_ARROW, C1)
draw_text(d, 445, 85, "→", FONT_ARROW, C1)

# 5 dimensions
d.rounded_rectangle([70, 185, 610, 280], radius=5, fill=LIGHT_BLUE, outline=C1, width=2)
draw_text_centered(d, 340, 195, "五大检查维度", FONT, C2)
for i, dim in enumerate(["整理质量", "扫描质量", "图像处理质量", "著录质量", "挂接质量"]):
    draw_text(d, 95 + i*105, 230, dim, FONT_SM, C2)
img.save(os.path.join(OUT, "fig1-3_质控体系.png"))
print("fig1-3 done")

# ===== 4. Security System =====
img = Image.new('RGB', (680, 320), '#FAFBFC')
d = ImageDraw.Draw(img)
sec_items = [
    (15, 15, "#4472C4", "物理安全", ["全封闭管理 | 门禁+24h保安", "7x24h监控 | 手机信号屏蔽", "双人保管钥匙 | 金属探测门", "七氟丙烷灭火 | UPS+发电机"]),
    (350, 15, "#548235", "网络安全", ["物理隔离 | MAC白名单", "VLAN隔离 | 入侵检测", "禁用无线+蓝牙", "SIEM日志审计"]),
    (15, 155, "#BF8F00", "数据安全", ["AES-256全盘加密", "双人分段保管密钥", "TLS1.3加密传输", "RBAC权限+操作审计"]),
    (350, 155, "#8B0000", "人员安全", ["入职审查+背景调查", "岗前保密培训8学时以上", "全员签署保密承诺书", "离岗脱密期6个月以上"]),
]
for x, y, color, title, items in sec_items:
    alpha = (int(color[1:3],16), int(color[3:5],16), int(color[5:7],16), 40)
    d.rounded_rectangle([x, y, x+315, y+125], radius=8, fill=alpha, outline=color, width=2)
    title_color = color.replace('#', '#')
    draw_text_centered(d, x+157, y+10, title, FONT_LG, color)
    for j, item in enumerate(items):
        draw_text_centered(d, x+157, y+40+j*22, item, FONT_SM, GRAY)
img.save(os.path.join(OUT, "fig1-4_安全体系.png"))
print("fig1-4 done")

# ===== 5. Service Flow =====
img = Image.new('RGB', (680, 300), '#FAFBFC')
d = ImageDraw.Draw(img)
# Customer
d.rounded_rectangle([20, 40, 120, 90], radius=25, fill=C1)
draw_text_centered(d, 70, 48, "客户", FONT, WHITE)
draw_text_centered(d, 70, 68, "绵阳人力资源中心", FONT_SM, '#d0d8e8')
draw_text(d, 130, 55, "→", FONT_XL, C1)

# 3 service levels
svc = [(170, 40, "#548235", "一级：电话支持", "7x24h热线 约70%问题"),
       (350, 40, "#BF8F00", "二级：远程协助", "2h响应 约25%问题"),
       (530, 40, "#8B0000", "三级：现场服务", "24h到场 约5%问题")]
for x, y, color, name, sub in svc:
    alpha = (int(color[1:3],16), int(color[3:5],16), int(color[5:7],16), 220)
    d.rounded_rectangle([x, y, x+130, y+50], radius=5, fill=alpha)
    draw_text_centered(d, x+65, y+8, name, FONT_SM, WHITE)
    draw_text_centered(d, x+65, y+28, sub, FONT_TINY, '#d0e8d0' if '548235' in color else '#f0e8d0' if 'BF8F00' in color else '#f0d0d0')
    if x < 530:
        draw_text(d, x+140, y+15, "→", FONT_XL, C1)

# Promise box
d.rounded_rectangle([60, 120, 620, 180], radius=5, fill=YELLOW_BG, outline=YELLOW_BORDER, width=2)
draw_text_centered(d, 340, 128, "5年（60个月）免费质保承诺", FONT, YELLOW_TXT)
draw_text_centered(d, 340, 152, "电话即时响应 | 24h到场 | 4h一般问题 | 24h严重问题 | ��度巡检", FONT_SM, GRAY)

# Training boxes
train = [(100, 210, "系统操作培训", "管理/操作/维护三级"),
         (270, 210, "档案管理培训", "法规/标准/安全/保密"),
         (440, 210, "柯氏四级评估", "反应/学习/行为/结果")]
for x, y, name, sub in train:
    d.rounded_rectangle([x, y, x+140, y+60], radius=5, fill=LIGHT_BLUE, outline=C1, width=1)
    draw_text_centered(d, x+70, y+12, name, FONT_SM, C2)
    draw_text_centered(d, x+70, y+35, sub, FONT_SM, GRAY)
img.save(os.path.join(OUT, "fig1-5_售后体系.png"))
print("fig1-5 done")

# ===== 6. Storage Architecture =====
img = Image.new('RGB', (680, 260), '#FAFBFC')
d = ImageDraw.Draw(img)
stores = [
    (40, 30, "#4472C4", "在线存储", "NAS 8盘位 RAID6", "12TB | 每日快照"),
    (250, 30, "#548235", "近线备份", "USB HDD 2套x4TB", "每日增量+每周全量"),
    (460, 30, "#BF8F00", "离线归档", "蓝光光盘 WORM", "每批次刻录 异地存放"),
]
for x, y, color, name, *lines in stores:
    alpha = (int(color[1:3],16), int(color[3:5],16), int(color[5:7],16), 220)
    d.rounded_rectangle([x, y, x+190, y+80], radius=8, fill=alpha)
    draw_text_centered(d, x+95, y+10, name, FONT_LG, WHITE)
    for j, line in enumerate(lines):
        draw_text_centered(d, x+95, y+38+j*18, line, FONT_SM, '#d0d8e8' if '4472C4' in color else '#d0e8d0' if '548235' in color else '#f0e8d0')

# 3-2-1 rule
d.rounded_rectangle([80, 135, 610, 180], radius=5, fill=GREEN_BG, outline=GREEN_BORDER, width=2)
draw_text_centered(d, 345, 143, "3-2-1 备份黄金法则", FONT, GREEN_TXT)
draw_text_centered(d, 345, 165, "3份副本 x 2种介质 x 1份异地  -->  RPO小于等于24h  RTO小于等于4h", FONT_SM, GREEN_BORDER)

# Recovery drill
d.rounded_rectangle([120, 200, 570, 235], radius=5, fill=YELLOW_BG, outline=YELLOW_BORDER, width=1)
draw_text_centered(d, 345, 210, "每月最后一个周五备份恢复演练 | 随机选取一卷数据恢复至测试工作站验证", FONT_SM, YELLOW_TXT)
img.save(os.path.join(OUT, "fig1-6_存储架构.png"))
print("fig1-6 done")

print("\nAll 6 PNG diagrams generated!")
