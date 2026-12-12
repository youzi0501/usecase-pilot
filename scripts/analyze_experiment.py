# -*- coding: utf-8 -*-
"""对比实验统计脚本（论文 6.4 节数据工具，成员A负责）。

用法：
    py scripts/analyze_experiment.py                     # 默认读 backend/usecase.db
    py scripts/analyze_experiment.py --db 路径 --out 结果.csv

产出：
    1. 按 source（ai/manual）汇总：用例总数、平均每故事用例数、各类别分布、执行通过率
    2. AI 生成耗时统计（来自 generation_logs：均值/P95、降级次数）
    3. 控制台输出 Markdown 表（可直接贴进论文），可选导出 CSV
"""
import argparse
import csv
import os
import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pct(x, total):
    return f"{x / total * 100:.1f}%" if total else "-"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', default=os.path.join(BASE, 'backend', 'usecase.db'))
    ap.add_argument('--out', default=None, help='可选：导出 CSV 路径')
    ap.add_argument('--project', type=int, default=None,
                    help='可选：只统计指定项目（对比实验用，隔离历史测试数据）')
    args = ap.parse_args()

    if not os.path.exists(args.db):
        print(f'数据库不存在：{args.db}\n先启动后端并录入实验数据，或用 --db 指定路径。')
        sys.exit(1)

    conn = sqlite3.connect(args.db)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    stories = {r['id']: r for r in cur.execute('SELECT * FROM user_stories')}
    cases = list(cur.execute('SELECT * FROM test_cases'))
    logs = list(cur.execute("SELECT * FROM generation_logs WHERE kind='cases'"))
    if args.project is not None:
        sids = {sid for sid, r in stories.items() if r['project_id'] == args.project}
        stories = {sid: r for sid, r in stories.items() if sid in sids}
        cases = [c for c in cases if c['story_id'] in sids]
        logs = [g for g in logs if g['story_id'] in sids]

    print(f'# 对比实验统计（{len(stories)} 条故事 / {len(cases)} 条用例 / {len(logs)} 次AI生成）\n')

    # --- 按 source 汇总（AI vs 人工） ---
    rows = []
    for src, label in (('ai', 'AI 生成'), ('manual', '人工编写')):
        sc = [c for c in cases if c['source'] == src]
        n_stories = len({c['story_id'] for c in sc}) or 1
        passed = sum(1 for c in sc if c['status'] == 'passed')
        cat = {k: sum(1 for c in sc if c['category'] == k)
               for k in ('normal', 'boundary', 'exception')}
        rows.append({
            '来源': label,
            '用例总数': len(sc),
            '覆盖故事数': len({c['story_id'] for c in sc}),
            '平均每故事': f"{len(sc) / n_stories:.1f}",
            '正常/边界/异常': f"{cat['normal']}/{cat['boundary']}/{cat['exception']}",
            '已执行通过率': pct(passed, len(sc)),
        })

    hdr = list(rows[0].keys())
    print('| ' + ' | '.join(hdr) + ' |')
    print('|' + '---|' * len(hdr))
    for r in rows:
        print('| ' + ' | '.join(str(r[k]) for k in hdr) + ' |')

    # --- AI 生成耗时 ---
    if logs:
        lat = sorted(g['latency_ms'] for g in logs if not g['degraded'])
        if lat:
            p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))]
            print(f"\nAI 生成耗时（非降级，n={len(lat)}）：平均 {sum(lat)//len(lat)}ms，"
                  f"P95 {p95}ms")
        degraded = sum(1 for g in logs if g['degraded'])
        print(f"降级次数：{degraded}/{len(logs)}")

    if args.out:
        with open(args.out, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=hdr)
            w.writeheader()
            w.writerows(rows)
        print(f'\n已导出 CSV：{args.out}')
    conn.close()


if __name__ == '__main__':
    main()
