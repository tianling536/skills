# 工作空间初始化

## Python 依赖安装

Skill 运行需要以下 Python 包：

| 包名 | 用途 | 必需 |
|------|------|------|
| python-docx | DOCX 读写 | ✅ |
| openpyxl | XLSX 读写 | ✅ |
| pdfplumber | PDF 文本提取 | ✅ |
| Pillow | 图片处理 + PNG 渲染 | ✅ |
| resvg_py | SVG→PNG 渲染（fill_svg.py 后端） | 可选 |

**安装方式（任选其一）：**

```bash
# 方式1：用 requirements.txt
pip install -r 模板/scripts/requirements.txt

# 方式2：WorkBuddy managed venv
C:\Users\<user>\.workbuddy\binaries\python\envs\default\Scripts\pip install -r 模板/scripts/requirements.txt

# 方式3：逐个安装
pip install python-docx openpyxl pdfplumber Pillow
```

> Skill 初始化脚本（0.1 步骤）会自动检测并安装缺失依赖，通常无需手动操作。

## 目录结构

Skill 执行前需要在用户工作空间中创建以下目录结构：

```
工作空间/
├── 投标人信息表.xlsx      ← 用户填写（模板见 模板/投标人信息表.xlsx）
├── 00-招标文件/          ← 放入采购文件（PDF/DOCX）
├── 01-资质材料/          ← 放入资质图片（按命名规范）
├── 02-需求清单/          ← Skill 自动生成
├── 03-框架与brief/       ← Skill 自动生成
├── 04-响应文件/          ← Skill 自动生成
│   ├── content/          ← 章节HTML中间文件
│   └── svg/              ← SVG源文件+PNG渲染
├── 05-评审意见/          ← Skill 自动生成（Phase 3）
└── .workbuddy/
    └── bidding_state.json ← 断点续传状态
```

## 用户操作清单

1. **创建 00-招标文件/** → 放入招标/磋商/谈判/询价文件
2. **创建 01-资质材料/** → 放入资质图片（自然描述性文件名即可，无需前缀）
3. **填写投标人信息表** → 模板见 `模板/投标人信息表.xlsx`

> Skill 启动后会自动创建其余目录。用户只需准备以上 3 项。
