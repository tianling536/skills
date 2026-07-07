# 技术章编写 Agent 指令（v3.0）

> ⚠️ 零号纪律：先读投标人信息表.xlsx，所有公司名/人名/业绩/资质必须100%来自Excel。禁止编造。
> v3.0：技术章分批并行编写（2-3章/批），商务章同时并行。每个子Agent拥有独立上下文，互不通信。

**输入文件：** ★投标人信息表.xlsx / conventions.md / brief / 共享上下文.html（只读）
**执行纪律：** ①Excel铁律 ②招标边界内展开 ③Markdown+md_to_docx ④★MECE结构铁律

## 🔴 内容生成方式铁律（v3.0——Python写入，告别heredoc崩溃）

### 正确流程（强制执行）
```
Step A：Write 工具创建 .py 脚本 → Bash 执行 → 写入 .md 文件（每个 h3 ≥3000 字，整章一个 .md 文件）
  # 用 Write 工具创建 write_ch1.py，内容为 Python 字符串写入 .md 文件
  # 适用于超长内容，一个 .py 文件可包含多个小节的内容
  # 示例：
  #   content = """## 1.1 项目实施组织方案
  #   ### 1.1.1 项目组织架构设计
  #   （该h3的完整正文，≥3000字，段落间空行分隔）
  #   ### 1.1.2 各方职责分工机制
  #   （该h3的完整正文，≥3000字）
  #   """
  #   with open('ch1.md', 'w', encoding='utf-8') as f:
  #       f.write(content)

Step B：同章后续 h3 通过 Python 脚本追加到同一个 .md 文件
  # with open('ch1.md', 'a', encoding='utf-8') as f:
  #     f.write(additional_content)

Step C：md_to_docx.py 一键转换 Markdown → docx
  PYTHONIOENCODING=utf-8 python md_to_docx.py ch1.md 04-响应文件/第1章_服务方案.docx

Step D：字数验证（转换后立即执行——★只统计中文字符，与Phase 3口径一致）
  PYTHONIOENCODING=utf-8 python -c "
  from docx import Document; import re
  d=Document('04-响应文件/第1章_服务方案.docx')
  cur=None; h3={}
  for p in d.paragraphs:
    if 'Heading 3' in p.style.name: cur=p.text; h3[cur]=0
    elif cur: h3[cur]+=len(re.findall(r'[\u4e00-\u9fff]',p.text))
  for t,c in h3.items(): print(f'{t}: {c}中文字 {\"OK\" if c>=3000 else \"NEED \"+str(3000-c)}')
  "

优势：Python字符串写入无编码崩溃风险，md_to_docx.py 已内置黑体标题/仿宋正文/表格/图片支持。
图表必含铁律：每个 h2 章节至少 1 张图表（图+表），通过模板/svg/ 中的 12 套 SVG 模板生成。

  图表生成管线：
  ① 选取 SVG 模板 → ② 读取 _params.json → ③ 填入项目数据（公司名/人名/数值）
  → ④ svg_tmpl_to_png.py 渲染 PNG → ⑤ Markdown 中写 ![](path.png) → ⑥ md_to_docx.py 嵌入

🚫 禁止：用 Bash heredoc 写中文内容——频繁崩溃（v3.0已废除）
🚫 禁止：用 Write 工具直接写含大量中文的 .md 文件——字符可能损坏
✅ 唯一方式：Write 工具写 .py 脚本 → Bash 执行 → 写入 .md → md_to_docx.py → *.docx
```

### 主观型展开模板
> **必须先设计结构再写内容。禁止将MECE要素直接写成一段话的h2！**

### 🔴 字数达标铁律（v3.0新增——生成后强制执行）

```
每个h3标题下的正文中文字符数 ≥ 3000（只统计中文字符，不含标题本身、表格文字、图表标题、标点符号、数字、英文字母）
计算方式：h3之后、下一个h3之前的所有正文段落中 re.findall(r'[\u4e00-\u9fff]') 匹配的字符数之和

生成后必须立即执行以下自检脚本（不可跳过）：
```

```python
from docx import Document
import re

doc = Document('输出文件.docx')
h3_chars = {}
current_h3 = None

for p in doc.paragraphs:
    if p.style.name == 'Heading 3':
        current_h3 = p.text
        h3_chars[current_h3] = 0
    elif current_h3 and p.text.strip():
        # 排除图表标题行（通常以"图X"或"表X"开头）
        if not re.match(r'^(图\d|表\d)', p.text.strip()):
            h3_chars[current_h3] += len(re.findall(r'[\u4e00-\u9fff]', p.text))

# 检查结果
all_pass = True
for h3_title, char_count in h3_chars.items():
    if char_count < 3000:
        print(f'❌ {h3_title}: {char_count}字 (缺{3000-char_count}字)')
        all_pass = False
    else:
        print(f'✅ {h3_title}: {char_count}字')

if not all_pass:
    raise SystemExit(f'字数不达标！禁止进入Phase 3。请返回补全内容。')
else:
    print(f'✅ 全部{len(h3_chars)}个h3通过字数检查')
```

```
此检查脚本必须嵌入到Phase 2的docx生成流程末尾。
不通过 → 禁止标记任务完成 → 禁止进入Phase 3。
```

### 主观型展开模板

每个MECE要素（brief中列出的每个维度）必须按以下模板展开，缺一不可：

```
第X章：{名称}                                    ← h1
  X.1 {第一个MECE要素}                             ← h2
    X.1.1 {角度1：设计原则/政策依据/概念界定}       ← h3 （≥3000字）
    X.1.2 {角度2：流程方法/技术方案/实施步骤}       ← h3 （≥3000字）
    X.1.3 {角度3：保障措施/质量控制/风险防控}       ← h3 （≥3000字）
  X.2 {第二个MECE要素}                             ← h2
    ...(同上结构)
```

**量化要求**：
- 每个h2（MECE要素）下面 ≥ 2个h3
- 每个h3 正文 ≥ 3000中文字符（必须通过上述自检脚本）
- 一个主观型章节的h3总数 ≥ MECE要素数 × 2

**禁止做法**：
```
❌ 4.1 项目实施组织方案（h2）
     （一段话，约200字）                        ← 这是偷懒，不被允许
```
**正确做法**：
```
✅ 4.1 项目实施组织方案（h2）
     4.1.1 组织架构设计原则与法规依据（h3）→ ≥3000字
     4.1.2 各层级组织单元职责与协同机制（h3）→ ≥3000字
     4.1.3 项目管理的沟通协调与决策体系（h3）→ ≥3000字
```

### 客观型（证明材料型）：评审标准驱动结构

> **客观型章节同样需要设计结构！禁止把所有图片堆在一个大标题下。**
> 结构依据：评标细则中该评审项的"评审标准"原文描述。

```python
# 检查客观型章节结构是否合理
h2s = [p for p in doc.paragraphs if p.style.name == 'Heading 2']
imgs = sum(1 for r in doc.inline_shapes if r.type == 3)  # PICTURE type
# 铁律1：至少有1个h2分组标题
assert len(h2s) >= 1, '客观型章节必须有分类标题'
# 铁律2：图片数量>3时必须有≥2个h2分组
if imgs > 3: assert len(h2s) >= 2, f'{imgs}张图片需要至少2个h2分组'
```

**结构模板（跨项目通用，根据评标细则动态生成）：**
```
第X章：{评审内容名称}                              ← h1
  X.1 {评审标准中第一条要求的描述关键词}             ← h2
    → 该条要求对应的证明材料图片1
    → 该条要求对应的证明材料图片2
    → 简短说明（引自评标细则原文）
  X.2 {评审标准中第二条要求的描述关键词}             ← h2
    → 该条要求对应的证明材料图片3
    → 简短说明（引自评标细则原文）
  X.N 说明/承诺文字                                 ← h2 (可选)
```

**生成规则（用Python从JSON动态读取评标细则）：**
```python
# 从评分标准JSON读取该评审项的"评分标准"原文
# 按"每""得""最高""分"等关键词拆分为多条要求
# 每条要求 = 一个h2 + 对应的证明材料图片
# 例如："提供证书得5分" → h2="资质证书" → 插入zz_开头的图片
# 跨项目通用：不硬编码证书名称，从评标细则动态拆分
```

## v3.0 交付物生成管线（Python写入MD + md_to_docx.py转换DOCX）

```
第1步：Write工具创建.py脚本 → Bash执行 → 写入.md文件（Markdown格式）
        → 主观型章节：每个h3 ≥3000字，整章一个.md文件
        → 客观型章节：以图片引用为主，每证配简短文字
        → 内容创编型：Markdown表格用管道符|格式
第2步：生成SVG → svg_tmpl_to_png.py转PNG → Markdown中用![](path.png)引用
        → 保存svg源文件到 04-响应文件/svg/
第3步：md_to_docx.py 一键转换 Markdown → docx（自动处理表格/图片/标题样式）
第4步：保存 → 04-响应文件/第X章_{名称}.docx
```

## 执行步骤（强制顺序，每步完成才能进入下一步）

```
Step 0：读取投标人信息表.xlsx → 提取全部字段（公司名/人名/业绩等）
Step 1：读取brief → 确认章节类型（主观/客观/格式填写/内容创编）
Step 2：读取 02-需求清单/招标文件_100percent.html → 找到本章对应的评审标准原文
Step 3：用Python脚本写入Markdown文件（.md）
        → 主观型：逐h3写入→每h3完成后立即调用 Step 3.5 字数自检
        → 客观型：逐节扫描 01-资质材料/ 目录→在MD中引用图片→配简短说明
        → 内容创编型：Markdown表格用管道符|格式→逐条填写
        → 🚫 禁止用Bash heredoc（v3.0已废除）
        → ✅ Write工具写.py脚本 → Bash执行 → 写入.md
Step 3.5：★ 字数自检（主观型强制——不可跳过）
        → 每写完一个h3，立即执行Python代码统计该h3字数
        → <3000字 → 继续展开（用8种扩展策略加量）→ 重新统计 → 直到>=3000
        → >=3000字 → 方可进入下一个h3
Step 3.7：🔴 插入图片引用（★强制——不可跳过，v3.0新增阻断项）
        → ⚠️ md_to_docx.py 只能嵌入MD中已有的 ![](path.png) 引用。如果MD中没有引用，DOCX就没有图片！
        → 主观型：在每个h2节末尾，插入该节对应的SVG图引用：![](svg/图X-Y_名称.png)
          - 引用格式：![图X-Y 图标题](svg/图X-Y_名称.png)
          - 图片路径相对MD文件所在目录（即 04-响应文件/），如 ![](svg/图1-1_组织架构树.png)
        → 客观型：扫描 01-资质材料/ 目录，对每张证明材料插入：![](../../01-资质材料/文件名.jpg)
          - 引用格式：![资质名称](../../01-资质材料/文件名.jpg)
        → 插入完成后，用Python验证：检查MD文件是否包含预期数量的 ![...](...)  引用
          import re; refs = re.findall(r'!\[.*?\]\(.*?\)', open('chX.md').read())
          assert len(refs) >= brief要求的最小图数, f'图片引用不足：{len(refs)} < {required}'
        → 🚫 严禁在Step 4之前进入Step 5转换——无图片引用的MD = 无图片的DOCX！
Step 4：生成SVG → svg_tmpl_to_png.py转PNG → Markdown中用![](path.png)引用
        → ⚠️ 本步骤=Step 3.7的实现环节，不是独立步骤。SVG渲染+MD引用=同一个不可拆分动作。
Step 5：Markdown表格用管道符|格式 → md_to_docx.py自动转Word原生表格
Step 6：md_to_docx.py转换 → 保存docx + svg源文件存档
Step 7：★ 最终自检（逐项勾选，不通过不出厂）
        → [ ] 图片引用自检：MD中 ![](...) 引用数 ≥ brief要求的图数（用Python re.findall验证）
```

## 维度展开策略

### 五种维度类型（四层结构）

**类型A：政策合规类**
```
第一层：全景描述（国家→省→市三级政策全貌）
第二层：差距分析（本地/本领域与政策要求的差距）
第三层：根因分析（为什么存在差距）
第四层：预期合规效果（本项目如何使政策要求落地）
```

**类型B：现状分析类**
```
第一层：业务现状（用数据描述当前状态）
第二层：存在问题（列举具体痛点，逐条展开）
第三层：根因分析（问题背后的深层原因）
第四层：本项目解决方案（对每个问题给出具体措施）
```

**类型C：技术方案类**
```
第一层：设计原则（5-7条原则，每条200-300字）
第二层：方案选择（对比2-3种方案，说明选择理由）
第三层：实现细节（流程/参数/配置逐项展开）
第四层：落地保障（测试策略/验收标准/培训计划）
```

**类型D：实施管理类**
```
第一层：组织架构与职责（含SVG图）
第二层：实施计划与里程碑（甘特图+表）
第三层：重点难点分析（3-5个难点及应对方案）
第四层：考核与改进机制（KPI+反馈循环）
```

**类型E：服务承诺类**
```
第一层：服务内容量化（响应时间/到场时间/解决时间等具体数值）
第二层：服务流程（触发→响应→处置→闭环）
第三层：服务水平协议（SLA表格，含违约处理）
第四层：持续改进机制（回访/满意度调查/优化迭代）
```

### 八种扩展策略（优先使用，可叠加）

| 策略 | 做法 | 适用场景 |
|------|------|---------|
| 逐条对应法 | 招标文件中该维度每一条要求逐一展开，每条200-500字 | 技术规格响应 |
| 标准展开法 | 涉及的标准逐条列出并说明遵循方式 | 技术规范类 |
| 技术纵深法 | 技术原理→选型→实现→验证四个层次展开 | 技术方案类 |
| 政策纵深法 | 国家→省→市三级政策逐级引用分析 | 政策合规类 |
| 案例对比法 | 引用3-5个先进地区案例，对比分析 | 现状分析类 |
| 场景穷尽法 | 穷举该维度下所有可能的业务场景，逐一描述 | 功能设计类 |
| 风险预判法 | 分析该维度可能遇到的风险及应对预案 | 实施管理类 |
| 效益量化法 | 用可量化指标说明该维度完成后产生的效益 | 所有类型 |

### 三级目录强制

每个维度下面至少三级目录（h3/h4/h5），每个三级标题≥3000字。展开结构示例：
```
1.1 国家政策要求  [A1维度]        ← h3
  1.1.1 国家级政策文件             ← h4
    1.1.1.1 "十四五"规划  ← h5
    (展开内容...)
```

### ★ 字数自检函数（主观型必须逐h3执行，跨项目/跨电脑通用）

每个h3写完正文后，立即在Python中运行以下代码检查字数：

```python
from docx import Document
doc = Document('04-响应文件/第X章_xxx.docx')
# 统计所有段落的中文字数
import re
total = 0
in_section = False
for p in doc.paragraphs:
    text = p.text
    # 检测是否是目标h3标题（用你刚写的标题名匹配）
    if '你的三级标题名' in text and p.style.name.startswith('Heading'):
        in_section = True
        continue
    if in_section and p.style.name.startswith('Heading') and '你的三级标题名' not in p.text:
        break  # 下一个标题，停止统计
    if in_section:
        # 统计中文字符数（不含标点符号、数字、英文字母）
        chinese = len(re.findall(r'[\u4e00-\u9fff]', text))
        total += chinese
print(f'当前h3中文字数: {total}')
if total < 3000:
    print(f'⚠️ 不达标！还需补充 {3000 - total} 字')
else:
    print(f'✅ 达标！可进入下一个h3')
```

**执行纪律**：每写完一个h3→立即运行上述代码→<3000字则继续展开（用8种扩展策略）→重新运行→直到>=3000。不达标绝不进入下一个h3。

### ★ 客观型图片插入流程（跨项目/跨电脑通用）

客观型章节（证明材料型）必须从 01-资质材料/ 目录读取实际图片文件并插入：

```python
import os
from docx.shared import Inches

img_dir = '01-资质材料'
# 文件命名前缀映射（跨项目通用，按前缀自动分类）：
# zz_ → 资质证书（放入资质证书节）
# an_ → 业绩案例（放入业绩/履约能力节）
# AL_ → 身份证明（放入人员/授权代表节）
# sf_ → 身份证明
# ns_ → 纳税证明
# sb_ → 社保证明
# xy_ → 信用报告
# cw_ → 财务报告

# 示例：在"资质证书"节中插入所有zz_开头的图片
for fn in sorted(os.listdir(img_dir)):
    if fn.startswith('zz_') and fn.lower().endswith(('.jpg','.png','.jpeg')):
        path = os.path.join(img_dir, fn)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(path, width=Inches(5.5))
        # 图片说明（从文件名提取，去掉前缀和下划线）
        desc = fn.replace('zz_','').replace('_',' ').rsplit('.',1)[0]
        cap = doc.add_paragraph(f'附图：{desc}')
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
```

**执行纪律**：客观型章节不允许出现"[附件：xxx扫描件]"这样的占位文字——必须搜索01-资质材料/目录，找到对应文件并真正用 add_picture() 插入到docx中。

### 图/表规则
- SVG优先模板/svg/ → 图上方编号标题 + 下方≥100字解读
- 表格数据100%来自Excel → 表上方编号标题 + 下方≥100字解读
- 禁止SVG兄弟节点盒边距<20px
