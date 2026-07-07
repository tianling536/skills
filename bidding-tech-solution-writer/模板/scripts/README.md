# 模板/scripts/ — 脚本说明（v3.0）

| 脚本 | 功能 | 状态 |
|------|------|------|
| docx_to_html.py | DOCX→HTML 100%原文转换（支持合并单元格） | ✅ 可用 |
| extract_docx_v2.py | DOCX内容提取（备用） | ⚠️ 备用 |
| pdf_to_html.py | PDF→HTML转换 | ⚠️ 建议先用WPS/Adobe转DOCX |
| md_to_docx.py | Markdown→DOCX转换（备用） | ⚠️ 备用 |
| image_resize.py | 图片尺寸标准化 | ✅ 可用 |
| state_manager.py | 投标状态管理（bidding_state.json） | ✅ 可用 |
| template_fill.py | DOCX模板变量替换 | ⚠️ 需python-docx≥0.8.11 |
| cross_check.py | 多Agent产出物交叉一致性检测 | ⚠️ 基础版可用（正则匹配），语义检测待完善 |
