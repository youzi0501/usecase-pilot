# -*- coding: utf-8 -*-
"""对比实验 AI 侧数据采集（论文 6.4，成员A执行）。

通过真实平台 API 走完整流程：创建实验项目 → 逐条录入样本故事 → 调用生成接口（真实 GLM）。
生成耗时、条数、是否降级由 generation_logs 自动留痕；本脚本另存一份汇总 JSON 便于出图表。
用法：py run_experiment.py
"""
import json
import os
import re
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import httpx  # noqa: E402

BASE = 'http://127.0.0.1:8000/api'

# 12 条真实需求样本（来源：常见课程/校园系统需求，自拟整理）
SAMPLES = [
    ('US-001', '作为读者，我希望借书到期前收到提醒，以免逾期罚款。', '图书馆系统（自拟）'),
    ('US-002', '作为学生，我希望提交宿舍报修后能随时查看维修进度，以便知道何时修好。', '宿舍报修系统（自拟）'),
    ('US-003', '作为外卖用户，我希望取消尚未被骑手接单的订单，以便改点其他店铺。', '外卖平台（自拟）'),
    ('US-004', '作为学生，我希望在退改选开放期内更换已选课程，以便调整学期计划。', '选课系统（自拟）'),
    ('US-005', '作为健身App用户，我希望连续打卡7天后获得勋章，以便坚持锻炼。', '健身App（自拟）'),
    ('US-006', '作为网盘用户，我希望分享链接可设置过期时间，以便控制文件访问。', '网盘（自拟）'),
    ('US-007', '作为车主，我希望出场前扫码缴纳临时停车费，以便快速离场。', '停车场（自拟）'),
    ('US-008', '作为学生，我希望在线提交请假申请并附证明材料，以便不用找辅导员。', '请假系统（自拟）'),
    ('US-009', '作为买家，我希望结账时选择使用购物车中的优惠券，以便省钱。', '电商（自拟）'),
    ('US-010', '作为音乐用户，我希望邀请好友协作编辑歌单，以便共同维护。', '音乐App（自拟）'),
    ('US-011', '作为记账用户，我希望月度支出超过预算时收到提醒，以便控制开销。', '记账App（自拟）'),
    ('US-012', '作为员工，我希望预约会议室时系统检测时间冲突，以免撞会。', '会议室预约（自拟）'),
]

client = httpx.Client(base_url=BASE, timeout=120, trust_env=False)

# 1) 创建实验项目（同名则复用最新的）
pid = None
for p in reversed(client.get('/projects').json()):
    if p['name'] == '对比实验2026':
        pid = p['id']
        break
if pid is None:
    pid = client.post('/projects', json={
        'name': '对比实验2026',
        'description': '论文6.4对比实验：12条样本，AI侧通过平台真实生成'}).json()['id']
print('实验项目 id =', pid)

results = []
for code, story, source in SAMPLES:
    # 清掉旧故事避免重复（复跑安全）
    for old in client.get(f'/projects/{pid}/stories').json():
        if old['code'] == code:
            client.delete(f"/stories/{old['id']}")
    sid = client.post('/stories', json={'project_id': pid, 'code': code,
                                         'content': story}).json()['id']
    t0 = time.time()
    r = client.post(f'/generate/story/{sid}')
    wall = round(time.time() - t0, 1)
    cases = r.json() if r.status_code == 200 else []
    logs = client.get(f'/stories/{sid}/generation-logs').json()
    log = next((g for g in logs if g['kind'] == 'cases'), {})
    cats = {}
    for c in cases:
        cats[c['category']] = cats.get(c['category'], 0) + 1
    row = {'code': code, 'story': story, 'source': source,
           'case_count': len(cases), 'categories': cats,
           'latency_ms': log.get('latency_ms'), 'wall_s': wall,
           'degraded': log.get('degraded'), 'model': log.get('model'),
           'titles': [c['title'] for c in cases]}
    results.append(row)
    print(f"{code}: {len(cases)}条 {cats} 耗时{log.get('latency_ms')}ms 降级={log.get('degraded')}")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   'AI侧结果.json')
with open(out, 'w', encoding='utf-8') as f:
    json.dump({'project_id': pid, 'model': results[0]['model'] if results else '',
               'prompt_version': 'v2', 'items': results}, f, ensure_ascii=False, indent=2)
print('\n已写入', out)
ok = sum(1 for r in results if not r['degraded'])
print(f'汇总：{len(results)}条样本，真实生成 {ok} 条，降级 {len(results)-ok} 条')
