"""标准 UML 风格用例图 SVG 渲染器（论文 5.1 素材）。

输入：extract_usecase_model 得到的结构化模型 {"actors": [...], "usecases": [...]}
输出：SVG 字符串——系统边界矩形 + 小人角色 + 椭圆用例 + 关联线。
纯 Python 字符串拼装，无第三方依赖，离线可用；SVG 是矢量图，可直接存文件或由前端 <img>/内联展示。
"""

FONT = 'font-family="SimHei, Microsoft YaHei, sans-serif"'


def _actor_svg(x: int, y: int, name: str) -> str:
    """小人角色：圆头 + 躯干 + 双臂 + 双腿，名字在下方"""
    return (f'<g stroke="#333" stroke-width="1.6" fill="none">'
            f'<circle cx="{x}" cy="{y}" r="9" fill="#fff"/>'
            f'<line x1="{x}" y1="{y + 9}" x2="{x}" y2="{y + 34}"/>'
            f'<line x1="{x - 14}" y1="{y + 18}" x2="{x + 14}" y2="{y + 18}"/>'
            f'<line x1="{x}" y1="{y + 34}" x2="{x - 11}" y2="{y + 50}"/>'
            f'<line x1="{x}" y1="{y + 34}" x2="{x + 11}" y2="{y + 50}"/></g>'
            f'<text x="{x}" y="{y + 66}" text-anchor="middle" {FONT} font-size="13" fill="#111">{name}</text>')


def _esc(t: str) -> str:
    return (t.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))


def render_usecase_svg(model: dict, system_name: str = "UseCase Pilot 系统") -> str:
    actors = model.get("actors") or [{"name": "用户"}]
    usecases = model.get("usecases") or []
    n = max(len(usecases), 1)
    height = max(70 + n * 64 + 30, 240)
    box_x, box_w = 150, 520
    cx = box_x + box_w // 2

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="740" height="{height}" '
             f'viewBox="0 0 740 {height}">',
             f'<rect width="740" height="{height}" fill="#ffffff"/>',
             # 系统边界矩形
             f'<rect x="{box_x}" y="24" width="{box_w}" height="{height - 44}" '
             f'fill="none" stroke="#333" stroke-width="1.5"/>',
             f'<text x="{cx}" y="46" text-anchor="middle" {FONT} font-size="14" '
             f'font-weight="bold" fill="#111">{_esc(system_name)}</text>']

    actor_y0 = 60 + (height - 100 - n * 64) // 2
    # 用例椭圆与关联线（按 actor 分左右两侧）
    for i, uc in enumerate(usecases):
        cy = 70 + i * 64 + 20
        name = _esc(str(uc.get("name", f"用例{i + 1}"))[:14])
        parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="130" ry="26" fill="#eef5ff" '
                     f'stroke="#3a6ea5" stroke-width="1.4"/>')
        parts.append(f'<text x="{cx}" y="{cy + 5}" text-anchor="middle" {FONT} '
                     f'font-size="13" fill="#111">{name}</text>')
        actor_name = str(uc.get("actor") or actors[0]["name"])
        side = 0
        for ai, a in enumerate(actors):
            if str(a.get("name")) == actor_name:
                side = ai
                break
        if side == 0:  # 左侧角色
            ax, ex = 92, cx - 130
        else:          # 右侧角色
            ax, ex = 648, cx + 130
        ay = actor_y0 + side * (height - 130)
        parts.append(f'<line x1="{ax}" y1="{ay}" x2="{ex}" y2="{cy}" stroke="#666" stroke-width="1.2"/>')

    # 角色小人画在最后（压在线上方）
    for ai, a in enumerate(actors):
        ay = actor_y0 + ai * (height - 130)
        parts.append(_actor_svg(78 if ai == 0 else 662, ay, _esc(str(a.get("name", "角色"))[:8])))
    parts.append('</svg>')
    return ''.join(parts)
