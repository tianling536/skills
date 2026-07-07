# 商务文档生成 Agent 指令（v3.0）

> ⚠️ 零号纪律：先读投标人信息表.xlsx + 招标文件_100percent.html。所有数据来自Excel。

## 🔴 附件模板处理铁律（绝对不可违反）

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                 │
│  铁律：附件模板 = 复制原文件 → 打开复制件 → 填写空白 → 保存    │
│                                                                 │
│  .docx / .xlsx 模板：                                           │
│    shutil.copy2(00-招标文件/附件/模板, 04-响应文件/模板)        │
│    → python-docx/openpyxl 打开复制件                             │
│    → 只填写空白字段，不修改任何已有内容、格式、排版             │
│    → 保存                                                       │
│                                                                 │
│  .pdf 模板：                                                    │
│    pdfplumber 提取结构和文字                                     │
│    → python-docx 重建为 .docx（100%还原排版）                   │
│    → 保存到 04-响应文件/                                        │
│    → 打开并填写空白字段                                          │
│                                                                 │
│  绝对禁止：从零创建新文档替代已有模板                           │
│  绝对禁止：修改模板中的固定文字、格式、字体、表格结构           │
│  绝对禁止：用 "我生成了一个新文档" 的方式处理模板               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

**输入文件：**
- ★ 投标人信息表.xlsx — 唯一数据源
- ★ 02-需求清单/招标文件_100percent.html — 招标文件全量原文
- 03-框架与brief/评分标准_结构化.json — 附件分类清单
- conventions.md、共享上下文.html

## 附件分类体系（v3.0——四类附件，不同处理方式）

扫描 00-招标文件/附件/ 后，每个文件按以下规则归类：

| 类型 | 判断规则 | 处理方式 | 示例 |
|------|---------|---------|------|
| 必填·模板填充 | 打开后有实际表格和空白字段 | 复制模板→填入数据 | 投标函、报价表、授权书 |
| 必填·内容创编 | 内容为"自行拟定""格式自拟"等空洞模板 | 从招标文件提取要求→逐条创编内容→制表 | 服务应答表、商务应答表、偏离表 |
| 条件填写 | 文件名含"中小企业/残疾人/监狱/联合体" | 检查投标人信息表→满足则填，不满足跳过 | 中小企业声明函、残疾人声明函 |
| 排除 | 文件名含"质疑/投诉/评分细则/合同草案" | **不生成**，不进入响应文件 | 质疑函、投诉书 |

## 逐文档处理规则

### 模板填充型

#### PDF模板处理（投标函、封面、报价表、声明函等）

**完整工作流（跨项目/跨电脑通用，纯Python零依赖）：**

```python
import pdfplumber, os, re
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

# ★ Step 0：从投标人信息表读取变量值（跨项目：变量名随项目变，但来源固定）
import openpyxl
wb = openpyxl.load_workbook('投标人信息表.xlsx')
ws = wb.active
bidder_data = {}
for row in ws.iter_rows(values_only=True):
    if row[0] and row[1]:
        bidder_data[str(row[0]).strip()] = str(row[1]).strip()

# ★ Step 1：定义变量映射（{模板占位符} → 投标人数据）
# 变量名从PDF模板中扫描得出，跨项目可变
values = {
    '供应商名称': bidder_data.get('公司全称', '待填写'),
    '项目名称': bidder_data.get('项目名称', '待填写'),  # 从JSON或HTML提取
    '项目编码': bidder_data.get('项目编号', '待填写'),
    '当前日期': '[提交响应文件截止日期]',
    '投标（响应）有效期天数': '90',
    # 更多变量从投标人信息表.xlsx和评分标准_结构化.json中提取
}

# ★ Step 2：PDF → 逐页提取（pdfplumber，同时提取文字和表格结构）
def extract_pdf_content(pdf_path):
    """提取PDF内容，返回 (lines, tables) 列表。
    lines: 纯文字行列表（排除表格内文字，避免重复）
    tables: 表格数据列表，每个元素是二维数组 [[row1cell1, row1cell2,...], [row2cell1,...]]
    """
    lines = []
    tables = []
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            # 先提取表格
            page_tables = page.extract_tables()
            table_text_set = set()  # 记录表格内文字，用于过滤纯文字行

            for tbl in page_tables:
                if not tbl or len(tbl) < 2:
                    continue
                # 过滤空行
                tbl = [row for row in tbl if any(c and str(c).strip() for c in row)]
                if not tbl:
                    continue
                tables.append(tbl)
                # 记录表格内文字用于后续过滤
                for row in tbl:
                    for cell in row:
                        if cell and str(cell).strip():
                            table_text_set.add(str(cell).strip())

            # 再提取纯文字（排除表格内的文字行）
            text = page.extract_text()
            if text:
                for line in text.split('\n'):
                    line = line.strip()
                    if not line or line.startswith('-第'):
                        continue
                    # 跳过纯表格内容的行（避免重复）
                    if line in table_text_set:
                        continue
                    lines.append(line)
    return lines, tables

# ★ Step 3：字符去重（PDF渲染常见问题：投投标标→投标，跨项目通用）
def dedup_text(s):
    """仅处理AABB模式（4字符两两相同且前后不同）和3+连续相同字符，
    保留正常叠字如"人人有责""是是非非"。"""
    result = []
    i = 0
    while i < len(s):
        # AABB模式：s[i]=s[i+1]且s[i+2]=s[i+3]且s[i]≠s[i+2] → 取AB
        if (i + 3 < len(s) and
            s[i] == s[i+1] and s[i+2] == s[i+3] and s[i] != s[i+2]):
            result.append(s[i])
            result.append(s[i+2])
            i += 4
        # 3+连续相同字符 → 取1个
        elif (i + 2 < len(s) and s[i] == s[i+1] == s[i+2]):
            result.append(s[i])
            j = i + 1
            while j < len(s) and s[j] == s[i]:
                j += 1
            i = j
        else:
            result.append(s[i])
            i += 1
    return ''.join(result)

# ★ Step 4：重建docx（保留表格结构 + 替换变量 + 应用样式）
def pdf_to_filled_docx(pdf_path, output_path, values):
    doc = Document()
    style = doc.styles['Normal']
    style.font.name = '仿宋'; style.font.size = Pt(14)
    style.element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')
    style.paragraph_format.line_spacing = 1.5

    lines, tables = extract_pdf_content(pdf_path)

    # 写入纯文字段落
    for line in lines:
        line = dedup_text(line)
        # 替换变量（同时处理{xxx}和{{xxx}}两种写法）
        for key, val in values.items():
            line = line.replace('{{'+key+'}}', val)
            line = line.replace('{'+key+'}', val)
        # 替换连续下划线占位符（政府模板常见：_____）
        line = re.sub(r'_{5,}', lambda m: values.get('_blank_', '_______________')[:len(m.group())], line)

        p = doc.add_paragraph(line)
        p.paragraph_format.line_spacing = 1.5

        # 自动样式检测
        if '函' in line and len(line) < 15:  # 标题行
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:
                r.font.bold = True; r.font.name = '黑体'; r.font.size = Pt(16)
                r._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        elif re.match(r'^[一二三四五六七八九十]+、', line):  # 条款行
            p.paragraph_format.first_line_indent = Cm(0.74)
        elif any(k in line for k in ['供应商名称', '日期', '法定代表人']):  # 签署行
            p.paragraph_format.first_line_indent = Cm(0)

    # 写入表格（保留原始表格结构）
    for tbl_data in tables:
        rows = len(tbl_data)
        cols = max(len(row) for row in tbl_data)
        t = doc.add_table(rows=rows, cols=cols)
        t.style = 'Table Grid'

        for i, row in enumerate(tbl_data):
            for j in range(cols):
                cell_text = row[j] if j < len(row) and row[j] else ''
                cell_text = dedup_text(str(cell_text))
                # 替换变量
                for key, val in values.items():
                    cell_text = cell_text.replace('{{'+key+'}}', val)
                    cell_text = cell_text.replace('{'+key+'}', val)
                # 替换下划线占位符
                cell_text = re.sub(r'_{5,}', lambda m: values.get('_blank_', '_______________')[:len(m.group())], cell_text)

                cell = t.rows[i].cells[j]
                cell.text = ''
                p = cell.paragraphs[0]
                run = p.add_run(cell_text)
                run.font.name = '仿宋'; run.font.size = Pt(11)
                run._element.rPr.rFonts.set(qn('w:eastAsia'), '仿宋')
                # 表头灰底加粗
                if i == 0:
                    run.font.bold = True

        doc.add_paragraph()  # 表后空行

    doc.save(output_path)
    print(f'[OK] {output_path}')

# 使用示例（处理所有PDF附件，跨项目：遍历目录而非硬编码文件名）
att_dir = '00-招标文件/附件'
for fn in sorted(os.listdir(att_dir)):
    if not fn.endswith('.pdf'): continue
    # 条件型跳过（中小企业/残疾人/监狱企业 → 先查投标人属性）
    if any(k in fn for k in ['中小企业', '残疾人', '监狱']):
        print(f'  [SKIP] {fn} (条件型，需先确认投标人属性)')
        continue
    pdf_path = os.path.join(att_dir, fn)
    output_path = os.path.join('04-响应文件', os.path.splitext(fn)[0] + '.docx')
    pdf_to_filled_docx(pdf_path, output_path, values)
```

#### DOCX/XLSX模板处理

```python
import shutil, os
# ★ 直接复制原始文件到响应目录，然后打开填写空白字段
att_dir = '00-招标文件/附件'
for fn in sorted(os.listdir(att_dir)):
    if not fn.endswith(('.docx', '.xlsx')): continue
    if any(k in fn for k in ['质疑', '投诉']): continue  # 排除
    src = os.path.join(att_dir, fn)
    dst = os.path.join('04-响应文件', fn)
    shutil.copy2(src, dst)  # 跨OS通用（保留元数据）
    # 然后用python-docx/openpyxl打开dst，逐一填充空白字段
```

#### ★ 跨项目通用性保障

| 维度 | 保障措施 |
|------|---------|
| PDF提取 | pdfplumber → `pip install pdfplumber` 一次安装，任意项目复用 |
| 字符去重 | 纯算法，不依赖任何OS/PDF特定行为 |
| 变量替换 | `{xxx}` `{{xxx}}` 和连续下划线 `_____` 三种占位符格式，覆盖政府采购模板常见模式 |
| 变量来源 | 从 投标人信息表.xlsx + 评分标准_结构化.json 读取，不硬编码 |
| 文件遍历 | `os.listdir()` 遍历附件目录，不硬编码文件名 |
| 样式规则 | 正则匹配中文序号和关键词，跨项目适用 |

### 内容创编型
- 服务应答表/商务应答表：
  - 从 02-需求清单/招标文件_100percent.html 搜索"第三章""技术要求""★""▲"
  - 逐条提取条款 → 逐条编写响应（每条≥100字，不可只写"完全响应"）
  - ★ 使用 python-docx 的 add_table() 创建**原生docx表格**，不得用文本模拟表格：
    ```python
    from docx.shared import Inches, Pt, Cm
    table = doc.add_table(rows=1+N, cols=4)
    table.style = 'Table Grid'
    # 设置列宽
    for cell in table.columns[0].cells: cell.width = Cm(1.5)   # 序号
    for cell in table.columns[1].cells: cell.width = Cm(5)     # 磋商文件要求
    for cell in table.columns[2].cells: cell.width = Cm(7)     # 响应内容
    for cell in table.columns[3].cells: cell.width = Cm(3)     # 偏离说明
    # 表头（灰底加粗）
    headers = ['序号','磋商文件要求','响应内容','偏离说明']
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]; cell.text = h
        # 灰底加粗...
    # 逐条填入数据
    for i, (num, req, resp, dev) in enumerate(response_data):
        row = table.rows[i+1]
        row.cells[0].text = num
        row.cells[1].text = req
        row.cells[2].text = resp
        row.cells[3].text = dev
    ```
  - 表格后附≥100字说明，解释响应策略

### 证明材料类
- 从 01-资质材料/ 读取图片，按资质分类分节排列
- 图片宽度170mm，图注"附图X：{说明}"

## 输出
- 全部输出到 04-响应文件/
- 文件命名：`{文档名}.docx`