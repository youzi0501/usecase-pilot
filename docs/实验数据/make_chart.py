# -*- coding: utf-8 -*-
"""AI 侧实验图表（论文 6.4 素材）：耗时柱状图 + 类别分布图。"""
import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

BASE = os.path.dirname(os.path.abspath(__file__))
data = json.load(open(os.path.join(BASE, 'AI侧结果.json'), encoding='utf-8'))
items = data['items']
codes = [i['code'] for i in items]
lat = [i['latency_ms'] / 1000 for i in items]

fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))

ax = axes[0]
bars = ax.bar(codes, lat, color='#14B8A6', width=0.62)
ax.axhline(sum(lat) / len(lat), color='#F59E0B', ls='--', lw=1.4,
           label=f'平均 {sum(lat)/len(lat):.1f}s')
ax.set_title('AI 生成耗时（glm-4-flash，n=12）', fontsize=12)
ax.set_ylabel('秒')
ax.legend()
ax.spines[['top', 'right']].set_visible(False)
for b, v in zip(bars, lat):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.2, f'{v:.0f}', ha='center', fontsize=8)

ax = axes[1]
n = [b - a + 1 for a, b in zip([0] * 3, [2] * 3)]  # 占位
norm = [i['categories'].get('normal', 0) for i in items]
bound = [i['categories'].get('boundary', 0) for i in items]
excep = [i['categories'].get('exception', 0) for i in items]
ax.bar(codes, norm, label='正常', color='#0F3B4C')
ax.bar(codes, bound, bottom=norm, label='边界', color='#14B8A6')
ax.bar(codes, excep, bottom=[a + b for a, b in zip(norm, bound)], label='异常', color='#F59E0B')
ax.set_title('生成用例类别分布（每条故事）', fontsize=12)
ax.legend()
ax.spines[['top', 'right']].set_visible(False)
ax.tick_params(axis='x', rotation=45)

plt.tight_layout()
out = os.path.join(BASE, '图-AI侧统计.png')
plt.savefig(out, dpi=150)
print('已保存:', out)
print(f"汇总：12 条样本 | 平均耗时 {sum(lat)/len(lat):.1f}s | "
      f"用例总数 {sum(norm)+sum(bound)+sum(excep)} | "
      f"正常 {sum(norm)} / 边界 {sum(bound)} / 异常 {sum(excep)}")
