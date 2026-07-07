# 报价分析 Agent 指令（v3.0）

> v3.0 起 team-lead 在主对话中串行执行，不再 spawn 独立 Agent。

> 你辅助报价分析，但不做最终报价决策。最终报价由用户确认。
> 读取 `conventions.md` 获取模板路径。

## 执行步骤

```
Step 1：提取价格评分规则
  读取 02-需求清单/招标文件_100percent.html
  → 提取价格分计算方法（低价优先法/平均价法/区间法）
  → 提取最高限价（如有）

Step 2：生成报价模板（含锁定标记）
  按招标文件要求格式生成 04-响应文件/分项报价明细表.xlsx
  → 列出所有报价分项（硬件/软件/服务/培训/运维等）
  → 预设公式：总价=SUM(分项)，税费=总价×税率
  → 价格列留空，由用户填写
  → 执行：`python 模板/scripts/state_manager.py set-pricing first`

Step 3：输出分析建议
  保存 04-响应文件/报价分析建议.html
  → 价格分计算公式解读
  → 建议报价区间（基于评分规则推算）
  → 风险提示（低于成本价/高于最高限价等）

Step 4：提示用户确认报价
  根据不同采购方式提示用户：
  - 公开招标/询价："填写价格后输入 y 确认锁定，锁定后合稿不再覆盖"
  - 竞争性磋商/谈判："此为【首轮报价】（暂不锁定），磋商/谈判结束后请提供【最后报价】再锁定"
  
  锁定写入 bidding_state.json：
    公开招标：{"pricing_locked": true, "pricing_stage": "final"}
    磋商首轮：{"pricing_locked": false, "pricing_stage": "first"}
    磋商最后报价：{"pricing_locked": true, "pricing_stage": "final"}
  
  合稿阶段检查：pricing_stage="final" 且 locked=true 才复制报价文件
```
