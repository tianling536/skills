#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
state_manager.py — 投标流程状态管理，支持断点恢复。

功能：
- 读写 JSON 状态文件（.workbuddy/bidding_state.json）
- 初始化项目状态
- 更新 / 标记完成阶段
- 查看当前状态

用法：
    python state_manager.py init "项目名" "公开招标"
    python state_manager.py phase Phase2
    python state_manager.py complete Phase1
    python state_manager.py status
    python state_manager.py lock-pricing           # 锁定报价
    python state_manager.py unlock-pricing         # 解锁报价
    python state_manager.py set-pricing first      # 设置报价轮次 (first/final)
"""

import sys
import os
import json
from datetime import datetime
from pathlib import Path


# ---------------------------------------------------------------------------
# 状态文件路径
# ---------------------------------------------------------------------------
def _get_state_path():
    """返回状态文件路径: <workspace_root>/.workbuddy/bidding_state.json
    
    查找逻辑：从当前目录开始向上查找含 .workbuddy/ 的目录，
    如果找不到则在当前目录创建。
    """
    cwd = os.getcwd()
    # 向上查找已有 .workbuddy 目录
    check_dir = cwd
    for _ in range(5):  # 最多向上查5层
        candidate = os.path.join(check_dir, '.workbuddy', 'bidding_state.json')
        if os.path.exists(candidate):
            return candidate
        parent = os.path.dirname(check_dir)
        if parent == check_dir:  # 到达根目录
            break
        check_dir = parent
    # 默认：当前目录下创建
    return os.path.join(cwd, '.workbuddy', 'bidding_state.json')


def _ensure_dir():
    state_path = _get_state_path()
    os.makedirs(os.path.dirname(state_path), exist_ok=True)


# ---------------------------------------------------------------------------
# 默认状态
# ---------------------------------------------------------------------------
DEFAULT_STATE = {
    "project": "",
    "procurement_method": "",
    "current_phase": "",
    "phases_completed": [],
    "pricing_locked": False,
    "pricing_stage": "first",
    "files_generated": {},
    "last_updated": "",
}


# ---------------------------------------------------------------------------
# 核心函数
# ---------------------------------------------------------------------------
def save_state(state_dict):
    """将状态字典写入 JSON 文件。"""
    state_dict["last_updated"] = datetime.now().isoformat(timespec='seconds')
    _ensure_dir()
    with open(_get_state_path(), 'w', encoding='utf-8') as f:
        json.dump(state_dict, f, ensure_ascii=False, indent=2)


def load_state():
    """加载状态字典；文件不存在时返回默认值。"""
    path = _get_state_path()
    if not os.path.exists(path):
        return dict(DEFAULT_STATE)
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def update_phase(phase_name):
    """更新当前阶段。"""
    state = load_state()
    state["current_phase"] = phase_name
    save_state(state)
    print(f"阶段已更新 → {phase_name}")


def mark_complete(phase_name):
    """标记某阶段为已完成。"""
    state = load_state()
    if phase_name not in state["phases_completed"]:
        state["phases_completed"].append(phase_name)
    # 如果完成的是当前阶段，自动推进到下一阶段
    if state["current_phase"] == phase_name:
        state["current_phase"] = ""
    save_state(state)
    print(f"阶段已标记完成 → {phase_name}")


def is_phase_done(phase_name):
    """检查某阶段是否已完成。"""
    state = load_state()
    return phase_name in state["phases_completed"]


def init_project(project_name, procurement_method="公开招标"):
    """初始化项目状态。"""
    state = dict(DEFAULT_STATE)
    state["project"] = project_name
    state["procurement_method"] = procurement_method
    state["current_phase"] = "Phase1"
    save_state(state)
    print(f"项目已初始化: {project_name} ({procurement_method})")
    print(f"当前阶段: Phase1")


def set_pricing_lock(locked):
    """设置报价锁定状态。"""
    state = load_state()
    state["pricing_locked"] = locked
    save_state(state)
    status = "已锁定" if locked else "已解锁"
    print(f"报价状态: {status}")


def set_pricing_stage(stage):
    """设置报价轮次 (first/final)。"""
    valid = {"first", "final"}
    if stage not in valid:
        print(f"错误：无效的报价轮次 '{stage}'，可选：{', '.join(sorted(valid))}")
        sys.exit(1)
    state = load_state()
    state["pricing_stage"] = stage
    save_state(state)
    print(f"报价轮次已设置 → {stage}")


def print_status():
    """打印当前状态。"""
    state = load_state()
    print()
    print("=" * 50)
    print("  投标项目状态")
    print("=" * 50)
    print(f"  项目名称:     {state['project'] or '(未初始化)'}")
    print(f"  采购方式:     {state['procurement_method'] or '-'}")
    print(f"  当前阶段:     {state['current_phase'] or '-'}")
    print(f"  已完成阶段:   {', '.join(state['phases_completed']) or '(无)'}")
    print(f"  报价锁定:     {'是' if state['pricing_locked'] else '否'}")
    print(f"  报价轮次:     {state['pricing_stage']}")
    print(f"  已生成文件:   {len(state['files_generated'])} 个")
    if state['files_generated']:
        for name, path in state['files_generated'].items():
            print(f"    - {name}: {path}")
    print(f"  最后更新:     {state['last_updated'] or '-'}")
    print("=" * 50)
    print()


# ---------------------------------------------------------------------------
# CLI 路由
# ---------------------------------------------------------------------------
COMMANDS = {
    "init": {
        "help": "初始化项目状态",
        "usage": "init <项目名> [采购方式]",
    },
    "phase": {
        "help": "更新当前阶段",
        "usage": "phase <阶段名>",
    },
    "complete": {
        "help": "标记阶段完成",
        "usage": "complete <阶段名>",
    },
    "status": {
        "help": "查看当前状态",
        "usage": "status",
    },
    "lock-pricing": {
        "help": "锁定报价",
        "usage": "lock-pricing",
    },
    "unlock-pricing": {
        "help": "解锁报价",
        "usage": "unlock-pricing",
    },
    "set-pricing": {
        "help": "设置报价轮次",
        "usage": "set-pricing <first|final>",
    },
    "done": {
        "help": "检查某阶段是否完成",
        "usage": "done <阶段名>",
    },
}


def print_usage():
    print("用法：python state_manager.py <命令> [参数...]")
    print()
    print("可用命令：")
    for cmd, info in COMMANDS.items():
        print(f"  {cmd:<18} {info['help']}")
        print(f"  {'':18} {info['usage']}")
        print()


def main():
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    command = sys.argv[1]

    if command not in COMMANDS:
        print(f"未知命令: {command}")
        print_usage()
        sys.exit(1)

    # 路由
    if command == "init":
        if len(sys.argv) < 3:
            print("用法：state_manager.py init <项目名> [采购方式]")
            sys.exit(1)
        project = sys.argv[2]
        method = sys.argv[3] if len(sys.argv) > 3 else "公开招标"
        init_project(project, method)

    elif command == "phase":
        if len(sys.argv) < 3:
            print("用法：state_manager.py phase <阶段名>")
            sys.exit(1)
        update_phase(sys.argv[2])

    elif command == "complete":
        if len(sys.argv) < 3:
            print("用法：state_manager.py complete <阶段名>")
            sys.exit(1)
        mark_complete(sys.argv[2])

    elif command == "status":
        print_status()

    elif command == "lock-pricing":
        set_pricing_lock(True)

    elif command == "unlock-pricing":
        set_pricing_lock(False)

    elif command == "set-pricing":
        if len(sys.argv) < 3:
            print("用法：state_manager.py set-pricing <first|final>")
            sys.exit(1)
        set_pricing_stage(sys.argv[2])

    elif command == "done":
        if len(sys.argv) < 3:
            print("用法：state_manager.py done <阶段名>")
            sys.exit(1)
        result = is_phase_done(sys.argv[2])
        print(f"阶段 '{sys.argv[2]}' 完成状态: {'是' if result else '否'}")

    else:
        print(f"未知命令: {command}")
        print_usage()


if __name__ == '__main__':
    main()
