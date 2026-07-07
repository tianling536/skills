---
name: bidding-tech-solution-writer
description: 政府采购投标文件全量编制Skill——支持公开招标/竞争性磋商/竞争性谈判/询价四种采购方式，覆盖需求提取、框架生成、逐章编写、SVG图表、附件填充、MD转DOCX、专家审查全流程
version: 3.0
author: 然之售前学堂
agent_created: true
---

# 投标文件全量编制 Skill v3.0

> v3.0 核心改进：引入并行优化——Phase 2技术章(分批2-3章/批)与商务章(全并行)同时执行，Phase 3资格/符合性审查与技术/商务审查并行执行。预计整体时间缩短~45%。保留串行模式作为回退方案。

## 〇、自动环境初始化

> ⚠️ team-lead 启动后**第一件事**就是执行初始化，不要跳过。

### 0.1 自动执行的初始化步骤

> ⚠️ 以下步骤使用 Python 脚本执行，确保跨平台兼容（Windows/Mac/Linux）。

```python
# init_workspace.py — 工作空间初始化（跨平台）
import os, shutil, sys, subprocess

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))  # Skill 根目录

# Step 1: 创建输出目录 + 输入目录骨架
for d in ['00-招标文件/附件', '01-资质材料',
          '02-需求清单', '03-框架与brief/briefs', '04-响应文件/content',
          '04-响应文件/svg', '05-评审意见']:
    os.makedirs(d, exist_ok=True)

# Step 2: 依赖检查与自动安装
required = ['docx', 'openpyxl', 'pdfplumber', 'PIL']
missing = []
for pkg in required:
    try:
        __import__(pkg)
    except ImportError:
        missing.append(pkg)
if missing:
    print(f"正在安装缺失依赖: {missing}")
    req_path = os.path.join(SKILL_DIR, '模板', 'scripts', 'requirements.txt')
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req_path])

# Step 3: 复制核心脚本到工作空间（跨平台，不用 bash cp）
scripts_src = os.path.join(SKILL_DIR, '模板', 'scripts')
for script in ['docx_to_html.py', 'md_to_docx.py', 'svg_tmpl_to_png.py',
               'state_manager.py', 'requirements.txt']:
    src = os.path.join(scripts_src, script)
    dst = os.path.join(os.getcwd(), script)
    if os.path.exists(src) and not os.path.exists(dst):
        shutil.copy2(src, dst)

# Step 4: 复制信息表模板（仅当不存在时）
xlsx_src = os.path.join(SKILL_DIR, '模板', '投标人信息表.xlsx')
xlsx_dst = os.path.join(os.getcwd(), '投标人信息表.xlsx')
if os.path.exists(xlsx_src) and not os.path.exists(xlsx_dst):
    shutil.copy2(xlsx_src, xlsx_dst)

print("初始化完成")
```

> team-lead 执行方式：用 Write 工具创建 `init_workspace.py` → Bash 执行 `PYTHONIOENCODING=utf-8 python init_workspace.py` → 删除临时脚本

| 步骤 | 操作 | 说明 |
|------|------|------|
| 1 | 创建输出目录 | Python `os.makedirs()` 跨平台 |
| 2 | 依赖检查+自动安装 | 读 `requirements.txt`，缺什么装什么 |
| 3 | 复制核心脚本 | Python `shutil.copy2()` 跨平台 |
| 4 | 复制信息表模板 | 仅当工作空间中不存在时 |
| 5 | 设置Python编码 | 所有 `python` 命令前置 `PYTHONIOENCODING=utf-8` |

### 0.2 用户操作清单
| # | 操作 | 说明 |
|---|------|------|
| 1 | 放入采购文件 → `00-招标文件/` | 招标/磋商/谈判文件（PDF或DOCX） |
| 2 | 放入资质图片 → `01-资质材料/` | 营业执照、资质证书等扫描件 |
| 3 | 填写投标人信息表 | 工作空间根目录的 `投标人信息表.xlsx` |

### 输出结构
```
工作空间/
├── 02-需求清单/招标文件_100percent.html     (Phase 1产出)
├── 03-框架与brief/评分标准_结构化.json       (Phase 1产出)
├── 03-框架与brief/框架_总体.html            (Phase 1产出)
├── 03-框架与brief/briefs/                  (Phase 1产出)
├── 04-响应文件/第X章_xxx.docx               (Phase 2产出)
├── 04-响应文件/svg/                         (SVG源+PNG)
└── 05-评审意见/                             (Phase 3产出)
```

---

## 一、Skill定位

v3.0 是一次彻底重构——从"技术方案编写"升级为**投标文件全量编制**。
v3.0 是在v3.0基础上的重要修复版本，核心改进：
1. **表格合并单元格100%还原**（gridSpan + vMerge）
2. **Windows编码问题根本解决**
3. **跨平台兼容性保障**（任何Windows机器零编码错误）

### v3.0 → v3.0 核心变更

| 维度 | v3.0 | v3.0 |
|------|------|------|
| 表格合并单元格 | ❌ 不支持 | ✅ 100%还原（gridSpan + vMerge） |
| 跨平台兼容性 | ✅ 良好 | ✅ 任何Windows机器零编码错误 |
| 框架生成 | 模板+人工 | ✅ 评分标准JSON驱动，全自动 |
| 附件处理 | 未分类 | ✅ 四分类（填充/创编/条件/排除） |
| 客观/主观 | 未区分 | ✅ 差异化写法策略 |

### 适用场景
✅ **采购方式**：公开招标 / 竞争性磋商 / 竞争性谈判 / 询价
✅ **行业领域**：政法/公安/民政/卫健/应急/水利/政务云等政府IT项目
❌ **不适用**：邀请招标、单一来源（流程差异过大）

---

## 二、前置准备

### 2.1 必需文件
| 文件 | 要求 | 位置 |
|------|------|------|
| 招标/磋商/谈判文件 | PDF或DOCX格式 | `00-招标文件/` |
| 投标人基础信息表 | 按模板填写 | 工作空间根目录 |
| 资质证明材料图片 | JPG/PNG，按命名规范 | `01-资质材料/` |

### 2.2 投标人基础信息表
模板文件：`模板/投标人信息表.xlsx`。核心字段约30项。Excel 中"请填写"=数据暂缺，不得猜测。

---

## 三、执行架构：三阶段并行优化流水线（v3.0 并行优化）

> v3.0 在v3.0串行模式基础上引入并行优化——技术章与商务章并行编写，资格/符合性审查与技术/商务审查并行执行。
> v3.0 历史背景：TeamCreate 并行架构实际从未成功触发——Agent间共享上下文过长、协作失败率极高。v3.0 改回串行模式。v3.0 并行与v3.0并行的关键区别：v3.0是Agent间共享上下文+实时通信（失败率高），v3.0是独立上下文+无通信+各自输出文件（可靠性高）。

### Phase 1: 解析招标文件 → 生成框架（串行，附件分类可并行）
```
初始化环境 → 提取HTML → 🛑人工确认#1 → [框架+Brief ∥ 附件分类] → 🛑人工确认#2
```
⚠️ **只有这2个确认点**，其余环节自动推进不打断。

### Phase 2: 并行编写 + SVG渲染 + 附件填充 + MD→DOCX（v3.0 并行优化）
```
┌─ 技术线：Ch1∥Ch2∥Ch3 → Ch4∥Ch5 → ...  (分批并行，2-3章/批)
└─ 商务线：biz-qual ∥ biz-docs ∥ biz-pricing  (全并行，与技术线同时启动)
两条线都完成 → 合稿
```
🔴 v3.0 新增：合稿前还必须执行"证明材料图片注入"（关卡3）——01-资质材料/中的全部图片必须注入对应MD/DOCX（详见 phase2-pipeline.md 关卡3）。
每章完成后立即转docx，遇到错误重试1次后降级（跳过失败图用文字标注）。
🔴 Phase 2 合稿完成后 → **立即自动进入 Phase 3，不可跳过**（详见 phase2-pipeline.md 结尾指令）。

### Phase 3: 并行审查（v3.0 并行优化）
```
┌─ 线1：资格性审查 → 符合性审查  (依据=招标需求，二元判断)
└─ 线2：技术审查 ∥ 商务审查      (依据=评分标准JSON，量化打分)
两条线都完成 → 评分汇总
```

---

## 四、Phase 1 详细指令入口

### ⚠️ 零号纪律：数据来源铁律（所有 Agent 强制执行）

```
1. 公司/人员/资质/业绩/报价等所有数据，唯一来源 = 投标人信息表.xlsx。
   禁止任何 Agent 自行编造、推测、补全公司名称、人名、业绩、资质。
2. Excel 中"请填写" = 数据不存在，不得猜测。
3. 编写前必须执行的读取顺序：
   conventions.md → 投标人信息表.xlsx → 本Agent的指令文件 → brief → 共享上下文
```

### ⚠️ 壹号纪律：附件模板处理铁律（所有 Agent 强制执行）

```
附件模板处理 = 复制原文件 → 打开复制件 → 填写空白 → 保存

.docx / .xlsx 模板：
  shutil.copy2(00-招标文件/附件/模板, 04-响应文件/模板)
  → 用 python-docx / openpyxl 打开复制件
  → 只填写空白字段，不修改任何已有内容、格式、排版
  → 保存

.pdf 模板：
  pdfplumber 提取文字和结构
  → python-docx 100%还原排版重建为 .docx
  → 保存到 04-响应文件/
  → 打开并填写空白字段

绝对禁止：从零创建新文档替代已有模板
绝对禁止：修改模板中的固定文字、格式、字体、表格结构
绝对禁止：模板中任何字段留空——所有占位符/空白处必须填写实质性内容

🔴 空白字段填写指引（模板无内容时据实判断）：
  中小企业声明函 → 从业人员/营业收入/资产总额从投标人信息表.xlsx读取
  报价表 → 所有响应报价字段按投标人信息表实际报价填写
  服务应答表 → 逐条对照招标文件技术要求，不能只写"响应"二字
  证明材料清单 → 逐项列出后附证明材料与对应文件名

🔴 附件处理完成后必须执行自检：
  for each 附件模板 in 04-响应文件/:
      check: PDF模板 → 必须 pdfplumber.open() 可读 → python-docx重建 ✅
      check: DOCX模板 → 必须 shutil.copy2() 复制 → 打开填写 ✅
      FAIL if: docx文件由 Document() 从零创建（非pdfplumber重建） ❌
      check: 无空字段——所有{{占位符}}和空白格均已填写 ❌
```

### Phase 1 执行步骤（v3.0 简化）

```
① 自动初始化环境（创建目录+复制脚本+设置PYTHONIOENCODING）
② 解析招标文件 → 详见 phase/phase1-extract.md
③ 🛑 人工确认点 #1（需求提取结果确认）
④ 评分标准提取 + 生成框架 + 生成brief + 附件分类 → 详见 phase/phase1-framework.md
⑤ 🛑 人工确认点 #2（框架+brief+附件清单确认）
⑥ 进入 Phase 2 逐章编写
```
```

### 5.3b 🛑 人工确认点 #1

展示需求提取结果，等待用户回复 `y` 继续 / `n + 问题` 修正。循环直到确认。

### 5.9 第⑦步：🛑 人工确认点 #2

展示：三级目录结构 + 各章节brief概要 + 附件清单。等待用户回复 `y` 继续。

---

## 五、Phase 2 执行入口（默认并行，可切换串行回退）+ 质量铁律

### 5.1 质量铁律（v3.0 层级化硬性标准）

| 标题层级 | 标签 | 字数 | 图表 |
|----------|------|------|------|
| **小节**（三级） | `### X.Y.Z` | ≥3000字中文正文 | 无硬性要求 |
| **节**（二级） | `## X.Y` | 无硬性要求 | ≥1 SVG图 + ≥1表格 |

图从46张→14张，与现有12种SVG模板覆盖能力匹配。

### 5.2 SVG选图规则

| 内容类型 | 选用模板 | 示例 |
|----------|---------|------|
| 组织架构/人员配置/安全体系 | 组织架构树 / 分层架构图 | 项目组织架构、安全管理体系 |
| 进度计划/工期/巡检 | 甘特图 / 时间轴图 | 里程碑甘特图、安装工序、巡检日历 |
| 业务流程/审核/应急 | 纵向流程图 | 质量管控流程、应急响应流程 |
| 架构设计/体系层次/验收 | 分层架构图 | 技术架构、验收体系、服务架构 |
| 能力评估/供应商评分/竞争力 | 雷达图 | 技术能力评估、供应商综合评分 |
| 资源分配/预算构成/投入比例 | 环形分布图 | 项目预算分配、人力资源分布 |
| 因果分析/质量管控/问题溯源 | 鱼骨分析图 | 质量缺陷原因分析、项目风险溯源 |
| 对比分析/方案选型 | 对比矩阵图 | 技术方案对比、设备选型比较 |
| 任务分解/目标拆解 | 树形分解图 | WBS分解、服务内容拆解 |
| 系统关系/接口交互 | 节点关系图 / 拓扑部署图 | 系统间关系、网络拓扑 |
| 系统关系/接口交互 | 节点关系图 / 拓扑部署图 | 系统间关系、网络拓扑 |

每张图：编号(图X-Y) → 标题 → 嵌入 → 2-3句解读。
每张表：编号(表X-Y) → 标题 → 嵌入 → 2-3句解读。

### 5.3 逐章流程

```
Step 1: 按brief顺序逐章编写 MD（用Python脚本写入，不用heredoc）
Step 2: 每章写完后：svg_tmpl_to_png.py 渲染SVG→PNG（所有SVG图必须在此步完成）
Step 3: 【🔴图片语法关卡】检查MD中的图片引用——必须是 `![图X-Y：标题](svg/图X-Y_xxx.png)` 标准语法。
        绝对禁止使用 `**图X-Y：xxx**` 文字占位符代替图片！
Step 4: 执行MD→DOCX转换（见5.3a base_dir规则）
Step 5: 附件模板：PDF用pdfplumber提取→python-docx重建，DOCX直接复制填写空白
Step 6: 【🔴资质图片注入关卡】全部章节完成后，读取01-资质材料/下所有图片，注入第4章MD，
        用工作空间根目录作为base_dir转换为DOCX（详见5.3c）
Step 7: 全部章节完成后汇总交付物清单
```

#### 5.3a MD→DOCX base_dir规则（🔴关键：路径解析）

```
md_to_docx.py 的 --base-dir 参数决定图片路径从哪个目录解析：

第1-3章、第5章（SVG图引用 svg/xxx.png）：
  --base-dir=工作空间/04-响应文件/
  → 解析为 04-响应文件/svg/xxx.png ✅

第4章（资质图片引用 01-资质材料/xxx.jpg）：
  --base-dir=工作空间/
  → 解析为 工作空间/01-资质材料/xxx.jpg ✅

⚠️ 第4章不能与其他章共用base_dir——资质图片在workspace根目录！
```

#### 5.3b 图嵌入验证（🔴强制关卡，不可跳过）

```
每章MD→DOCX转换后立即验证：
  ① 检查DOCX文件大小是否显著大于纯文本（含图应>100KB）
  ② md_to_docx.py输出中不应出现"图片未找到...已用占位符替代"警告
  ③ 如有警告 → 检查MD中图片路径 → 修正后重新转换
```

#### 5.3c 资质材料图片注入流程（🔴强制关卡，不可跳过）

```
① readdir(01-资质材料/) → 获取全部图片文件名列表
② 按图片命名前缀分类：营业执照/资质证书/身份证/业绩合同/审计报告/纳税/社保/信用报告等
③ 将分类后的图片引用写入 ch4.md：![文件名](01-资质材料/文件名)
④ md_to_docx.py --base-dir=工作空间根目录 ch4.md 第4章_综合实力.docx
⑤ 验证：第4章DOCX文件应明显增大（含全部资质图片）
```

---

## 六、Phase 3 执行入口

> **详见 phase/phase3-review.md**（资格审查→符合性审查→技术打分→商务打分→评分汇总）

---

## 七、支持机制

### 7.1 断点续传

> ⚠️ **bidding_state.json 安全规则**：所有读写必须使用 `state_manager.py` 的 `set_*()` 方法（内部使用read-merge-write模式），**严禁直接Write/覆写整个JSON文件**。

### 7.2 执行模式

v3.0 起使用并行优化执行模式——Phase 2 技术线与商务线并行编写，Phase 3 资格/符合性与技术/商务审查并行执行。
v3.0 串行模式保留为回退方案（如并行遇到问题可切回逐章串行）。
与v3.0 TeamCreate并行的区别：v3.0子Agent独立上下文、无Agent间通信、各自输出文件，可靠性远高于v3.0的共享上下文模式。

### 7.3 采购方式自适应

| 方式 | 关键词 | 流程调整 |
|------|--------|---------|
| 公开招标 | "招标公告""招标文件" | 标准流程 |
| 竞争性磋商 | "磋商文件""磋商公告" | 增加首轮/最后报价两版 |
| 竞争性谈判 | "谈判文件""谈判公告" | 增加响应/最后报价两版 |
| 询价 | "询价通知书" | 精简流程 |

---

## 附：模板文件索引

| 类别 | 路径 | 说明 |
|------|------|------|
| Agent指令 | agents/tech-writer.md, biz-qual.md, biz-docs.md, biz-pricing.md | Phase 2各Agent |
| 审查指令 | agents/reviewer-compliance.md, reviewer-tech.md, reviewer-biz.md | Phase 3 team-lead兼任 |
| 共享规范 | conventions.md | 格式/字体/模板路径 |
| 脚本 | 模板/scripts/ 目录下：docx_to_html.py, md_to_docx.py, svg_tmpl_to_png.py, state_manager.py, requirements.txt 等 | 初始化时复制到工作空间根目录 |
| 模板 | 模板/格式规范.html, 目录结构示例.html | 样式+框架参考 |
| 结构模板 | 模板/结构_*.html (5个) | MECE展开模板 |

---

**版本记录：**
- v3.0 (2026-07-06)：全量投标文件编制Skill。支持公开招标/竞争性磋商/竞争性谈判/询价四种采购方式。核心能力：①三阶段流水线(Phase 1需求提取→Phase 2逐章编写→Phase 3多维度审查)，默认并行执行(spawn独立上下文子Agent)，串行模式保留为回退方案；②评分标准JSON驱动框架+brief生成，跨项目通用不硬编码；③12套SVG模板(Pillow渲染)+md_to_docx.py Markdown→DOCX一键转换；④三关卡强制阻断(字数达标/图片引用注入/证明材料注入)；⑤五维度MECE展开策略+八种扩展策略；⑥附件四分类(必填/条件/排除/创编)智能处理，PDF模板pdfplumber→DOCX重建100%遵从，壹号纪律严禁模板留空；⑦DOCX→HTML 100%原文还原(表格合并单元格完整保留)；⑧md_to_docx.py内联Markdown解析(粗体/斜体/引用/分隔线)；⑨base_dir路径规则(各章独立目录)；⑩资质材料图片自动注入第4章；⑪Python环境自动初始化+依赖管理+断点续传；⑫评审阶段严格按招标文件6种缺陷定义打分，资格/符合性仅判通过/不通过。
