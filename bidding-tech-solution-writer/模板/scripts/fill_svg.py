# -*- coding: utf-8 -*-
"""fill_svg.py — v3.0：读SVG模板→填占位符→resvg_py渲染PNG（无需cairo，纯Rust二进制）

可选渲染器：仅支持 组织架构树/甘特图/架构图/流程图 4种模板。
主力渲染器请用 svg_tmpl_to_png.py（Pillow后端，8模板全覆盖，无需额外依赖）。
"""
import os, sys, json, re, math
from resvg_py import svg_to_bytes

TMPL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'svg')

def _load_tmpl(name):
    with open(os.path.join(TMPL_DIR, name), 'r', encoding='utf-8') as f:
        return f.read()

def _render(svg_string, out_png):
    """resvg_py 渲染完整SVG字符串到PNG"""
    png = svg_to_bytes(svg_string=svg_string, background="white", dpi=96.0)
    with open(out_png, 'wb') as f:
        f.write(png)
    return out_png

# ═══════════ 组织架构树 ═══════════
def fill_org_tree(data, out_png):
    svg = _load_tmpl('组织架构树_模板.svg')
    groups = data.get('groups', [])
    n = len(groups)
    svg = svg.replace('{{TITLE}}', data.get('title', '组织架构'))

    # 根节点
    root_w = 160
    svg = svg.replace('{{ROOT_X}}', str(340 - root_w // 2))
    svg = svg.replace('{{ROOT_Y}}', '50')
    svg = svg.replace('{{ROOT_W}}', str(root_w))
    svg = svg.replace('{{ROOT_CX}}', '340')
    svg = svg.replace('{{ROOT_TEXT_Y}}', '74')
    svg = svg.replace('{{ROOT_LABEL}}', data.get('root_label', ''))

    # L1
    top_y, cross_y, group_y = 90, 105, 125
    spacing = 680 // (n + 1)
    cxs = [spacing * (i + 1) for i in range(n)]
    l1c = [f'<line x1="340" y1="{top_y}" x2="340" y2="{cross_y}" stroke="#444441" stroke-width="1"/>',
           f'<line x1="{cxs[0]}" y1="{cross_y}" x2="{cxs[-1]}" y2="{cross_y}" stroke="#444441" stroke-width="1"/>']
    l1n, l2c, l2n = [], [], []
    palette = ['#185FA5','#0F6E56','#854F0B','#3B6D11','#993C1D']
    light = ['#E6F1FB','#E4F4F0','#FCF6E8','#EEF5E0','#FDF0EC']
    border = ['#B5D4F4','#B7E0D3','#FAD9A0','#D0EEB0','#F7D0C0']
    txtc = ['#184E7A','#14573D','#6E350A','#2B4E0D','#7E2510']

    member_y = group_y + 60
    for i, (cx, g) in enumerate(zip(cxs, groups)):
        c = g.get('color', palette[i])
        l1c.append(f'<line x1="{cx}" y1="{cross_y}" x2="{cx}" y2="{group_y}" stroke="#444441" stroke-width="1"/>')
        l1n.append(f'<rect x="{cx-70}" y="{group_y}" width="140" height="38" rx="6" fill="{c}"/>')
        l1n.append(f'<text x="{cx}" y="{group_y+24}" text-anchor="middle" font-size="13" fill="#FFF" font-weight="500">{g["name"]}</text>')

        members = g.get('members', [])
        ms = 110
        msx = cx - (len(members) - 1) * ms // 2
        l2c.append(f'<line x1="{cx}" y1="{group_y+38}" x2="{cx}" y2="{member_y-10}" stroke="#444441" stroke-width="1"/>')
        for j, m in enumerate(members):
            mx = msx + j * ms
            l2c.append(f'<line x1="{mx}" y1="{member_y-10}" x2="{mx}" y2="{member_y}" stroke="#444441" stroke-width="1"/>')
            ci = i % len(light)
            l2n.append(f'<rect x="{mx-42}" y="{member_y}" width="84" height="32" rx="6" fill="{light[ci]}" stroke="{border[ci]}" stroke-width="1"/>')
            l2n.append(f'<text x="{mx}" y="{member_y+20}" text-anchor="middle" font-size="11" fill="{txtc[ci]}">{m}</text>')

    svg = svg.replace('{{L1_CONNECTORS}}', '\n  '.join(l1c))
    svg = svg.replace('{{L1_NODES}}', '\n  '.join(l1n))
    svg = svg.replace('{{L2_CONNECTORS}}', '\n  '.join(l2c))
    svg = svg.replace('{{L2_NODES}}', '\n  '.join(l2n))

    sm = data.get('summary', '')
    sy = member_y + 50
    svg = svg.replace('{{SUMMARY_BAR}}',
        f'<rect x="100" y="{sy}" width="480" height="36" rx="6" fill="#FFF2CC" stroke="#D4A017" stroke-width="1"/>\n  <text x="340" y="{sy+24}" text-anchor="middle" font-size="13" fill="#8B6914">{sm}</text>' if sm else '')
    return _render(svg, out_png)

# ═══════════ 甘特图 ═══════════
def fill_gantt(data, out_png):
    svg = _load_tmpl('甘特图_模板.svg')
    tasks, total = data.get('tasks', []), data.get('total_weeks', 60)
    uls = data.get('unit_label', '日')
    milestones = data.get('milestones', [])
    svg = svg.replace('{{TITLE}}', data.get('title', '甘特图'))

    lm, ba = 210, 680 - 210 - 30
    cw = ba / total
    rh, hh = 38, 80
    gb = hh + len(tasks) * rh

    # Headers
    hdrs = []
    for i in range(total):
        x = lm + int(i * cw)
        hdrs.append(f'<line x1="{x}" y1="60" x2="{x}" y2="{gb}" stroke="#F1EFE8" stroke-width="0.5"/>')
        if total <= 30 or i % (max(1, total // 15)) == 0:
            hdrs.append(f'<text x="{x}" y="50" text-anchor="middle" font-size="10" fill="#5F5E5A">{i+1}{uls}</text>')
    svg = svg.replace('{{MONTH_HEADERS}}', '\n  '.join(hdrs))

    # Grid
    gls = [f'<line x1="40" y1="{hh + i * rh + rh//2}" x2="640" y2="{hh + i * rh + rh//2}" stroke="#F1EFE8" stroke-width="0.5"/>' for i in range(len(tasks))]
    svg = svg.replace('{{GRID_LINES}}', '\n  '.join(gls))

    # Bars
    bars = []
    for i, t in enumerate(tasks):
        yc = hh + i * rh + rh // 2
        bars.append(f'<text x="{lm-10}" y="{yc+4}" text-anchor="end" font-size="12" fill="#2C2C2A">{t["name"]}</text>')
        bx = lm + int(t['start'] * cw)
        bw = max(8, int(t['duration'] * cw))
        bars.append(f'<rect x="{bx}" y="{yc-14}" width="{bw}" height="28" rx="6" fill="{t.get("color","#4472C4")}"/>')
    svg = svg.replace('{{TASK_BARS}}', '\n  '.join(bars))

    # Milestones
    ms = ''
    for m in milestones:
        mx = lm + int(m['week'] * cw)
        ms += f'<polygon points="{mx},{hh+len(tasks)*rh-20} {mx+6},{hh+len(tasks)*rh-14} {mx},{hh+len(tasks)*rh-8} {mx-6},{hh+len(tasks)*rh-14}" fill="#D85A30"/>\n'
        ms += f'  <text x="{mx}" y="{hh+len(tasks)*rh+2}" text-anchor="middle" font-size="10" fill="#D85A30">{m["name"]}</text>\n'
    svg = svg.replace('{{MILESTONES}}', ms)
    svg = svg.replace('{{TODAY_LINE}}', '')
    return _render(svg, out_png)

# ═══════════ 架构图（分层堆叠） ═══════════
def fill_arch_layers(data, out_png):
    svg = _load_tmpl('架构图_分层堆叠.svg')
    layers = data.get('layers', [])
    svg = svg.replace('{{TITLE}}', data.get('title', '架构'))
    svg = svg.replace('{{DESCRIPTION}}', data.get('description', ''))

    ls = []
    for i, ly in enumerate(layers):
        y = 50 + i * 110
        c = ly.get('color', '#185FA5')
        lb = ly.get('label', '')
        items = ly.get('items', [])
        s = f'  <g><rect x="40" y="{y}" width="600" height="70" rx="8" fill="#{c[1:]}22" stroke="{c}" stroke-width="1"/>\n'
        s += f'    <rect x="40" y="{y}" width="140" height="70" rx="8" fill="{c}"/>\n'
        s += f'    <text x="110" y="{y+40}" text-anchor="middle" font-size="14" fill="#FFF" font-weight="500">{lb}</text>\n'
        for j, it in enumerate(items):
            ix = 200 + j * 145
            s += f'    <rect x="{ix}" y="{y+15}" width="130" height="40" rx="4" fill="#FFF" stroke="{c}" stroke-width="1"/>\n'
            s += f'    <text x="{ix+65}" y="{y+39}" text-anchor="middle" font-size="12" fill="#333">{it[:10]}</text>\n'
        if i < len(layers) - 1:
            s += f'    <line x1="340" y1="{y+70}" x2="340" y2="{y+90}" stroke="{c}" stroke-width="2"/>\n'
            s += f'    <polygon points="335,{y+85} 345,{y+85} 340,{y+93}" fill="{c}"/>\n'
        s += '  </g>'
        ls.append(s)
    svg = svg.replace('{{LAYERS}}', '\n'.join(ls))
    return _render(svg, out_png)

# ═══════════ 流程图 ═══════════
def fill_flow_chart(data, out_png):
    svg = _load_tmpl('流程图_纵向.svg')
    nodes = data.get('nodes', [])
    arrows = data.get('arrows', [])
    h = data.get('height', 500)
    svg = svg.replace('{{TITLE}}', data.get('title', '流程'))
    svg = svg.replace('{{HEIGHT}}', str(h))

    nm = {}
    ns = []
    for nd in nodes:
        nx, ny = nd.get('x', 50), nd.get('y', 60)
        lb, sub = nd.get('label', ''), nd.get('sub', '')
        nw, nh = nd.get('w', 120), nd.get('h', 50)
        nm[lb] = (nx, ny, nw, nh)
        s = f'  <rect x="{nx}" y="{ny}" width="{nw}" height="{nh}" rx="8" fill="#4472C4"/>\n'
        s += f'    <text x="{nx+nw//2}" y="{ny+22}" text-anchor="middle" font-size="13" fill="#FFF" font-weight="500">{lb}</text>'
        if sub:
            s += f'\n    <text x="{nx+nw//2}" y="{ny+40}" text-anchor="middle" font-size="10" fill="#D0D8E8">{sub}</text>'
        ns.append(s)
    svg = svg.replace('{{NODES}}', '\n'.join(ns))

    ars = []
    for a, b in arrows:
        if a in nm and b in nm:
            ax, ay, aw, ah = nm[a]; bx, by, bw, bh = nm[b]
            acx, ab = ax + aw // 2, ay + ah
            bcx, bt = bx + bw // 2, by
            my = (ab + bt) / 2
            ars.append(f'  <line x1="{acx}" y1="{ab}" x2="{acx}" y2="{my}" stroke="#4472C4" stroke-width="2"/>\n'
                       f'  <line x1="{acx}" y1="{my}" x2="{bcx}" y2="{my}" stroke="#4472C4" stroke-width="2"/>\n'
                       f'  <line x1="{bcx}" y1="{my}" x2="{bcx}" y2="{bt}" stroke="#4472C4" stroke-width="2"/>\n'
                       f'  <polygon points="{bcx-5},{bt-8} {bcx+5},{bt-8} {bcx},{bt}" fill="#4472C4"/>')
    svg = svg.replace('{{ARROWS}}', '\n'.join(ars))
    return _render(svg, out_png)

# ═══════════ 入口 ═══════════
FILLERS = {'组织架构树': fill_org_tree, '甘特图': fill_gantt, '架构图': fill_arch_layers, '流程图': fill_flow_chart}

def render(tmpl, data, out):
    if tmpl not in FILLERS:
        raise ValueError(f"未知模板: {tmpl}。可用: {list(FILLERS.keys())}")
    return FILLERS[tmpl](data, out)

def main():
    if len(sys.argv) < 4:
        print(f"用法: python fill_svg.py <模板名> <data.json> <output.png>")
        print(f"可用模板: {list(FILLERS.keys())}")
        sys.exit(1)
    with open(sys.argv[2], 'r', encoding='utf-8') as f:
        data = json.load(f)
    print(render(sys.argv[1], data, sys.argv[3]))

if __name__ == '__main__':
    main()
