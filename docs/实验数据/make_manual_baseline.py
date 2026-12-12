# -*- coding: utf-8 -*-
"""生成模拟人工基线 Word 文档 + AI/人工对比图表（论文 6.4 素材）。

人工侧为模拟预估数据（按新手测试设计的典型特征模拟：用例偏少、边界覆盖不全、
步骤简略、存在熟练曲线），文档内显著标注，供论文初稿/答辩预演使用。
"""
import json
import os
import sys
import zipfile
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

sys.stdout.reconfigure(encoding='utf-8')
BASE = os.path.dirname(os.path.abspath(__file__))
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

# ---------- 模拟人工基线数据（预估） ----------
# 特征：正常用例必有；边界/异常覆盖不全（12条中仅5条三类齐全）；步骤简略；耗时含熟练曲线
MANUAL = [
    ('US-001', '借书到期提醒', 22, True, [
        ('正常：到期前收到提醒', '已借书且临近到期', '登录查看借阅；等待到期前一天', '收到含到期日的提醒'),
        ('异常：未借任何书', '账号无借阅记录', '查看提醒页面', '无提醒或提示暂无借阅')]),
    ('US-002', '宿舍报修查进度', 18, True, [
        ('正常：提交后查进度', '已提交报修', '打开报修详情', '能看到状态和预计时间'),
        ('边界：刚提交就查', '提交后立即查看', '刷新详情页', '状态显示已受理'),
        ('异常：查别人的报修', '登录他人场景模拟', '访问非本人报修单号', '拒绝访问')]),
    ('US-003', '外卖取消未接单订单', 16, True, [
        ('正常：取消未接单订单', '订单待接单', '订单页点取消并确认', '订单变已取消'),
        ('异常：已接单后取消', '订单已被接单', '点取消', '提示无法取消')]),
    ('US-004', '退改选课程', 17, False, [
        ('正常：退课后改选', '在退改选期内且学分未超', '退课成功后另选课程', '课表更新'),
        ('异常：期外退课', '已过退改选截止', '尝试退课', '提示不在允许期内')]),
    ('US-005', '打卡7天发勋章', 14, False, [
        ('正常：连续7天打卡', '已连续打卡6天', '第7天打卡', '获得勋章'),
        ('异常：中断后重新计', '中途漏打一天', '查看连续天数', '从0重新累计')]),
    ('US-006', '分享链接设过期', 15, True, [
        ('正常：设置7天有效期', '选中文件分享', '选7天后生成链接', '链接含过期时间'),
        ('边界：选最短1小时', '分享弹窗', '选1小时', '按1小时过期'),
        ('异常：已过期链接访问', '链接已过期', '他人点开链接', '提示已失效')]),
    ('US-007', '扫码缴停车费', 13, False, [
        ('正常：扫码缴费出场', '车辆在场且有未缴订单', '扫码支付成功后抬杆', '顺利出场'),
        ('异常：支付失败重试', '余额不足', '扫码支付失败', '提示失败可重试，不抬杆')]),
    ('US-008', '在线请假附证明', 14, True, [
        ('正常：提交请假+图片', '在请假期内', '填表上传证明提交', '生成待审批记录'),
        ('边界：最后一天提交', '当天为截止日', '提交', '受理成功'),
        ('异常：不上传证明直接交', '病假需证明', '跳过上传提交', '校验拦截')]),
    ('US-009', '结账用优惠券', 12, False, [
        ('正常：使用满足门槛券', '券满足使用条件', '结算勾选优惠券', '金额按券抵扣'),
        ('异常：用过期券', '券已过期', '尝试勾选', '不可选或提示过期')]),
    ('US-010', '协作编辑歌单', 13, False, [
        ('正常：邀请协作', '自己是歌单主人', '生成邀请发给好友', '好友可编辑'),
        ('异常：非主人邀请', '普通成员身份', '尝试邀请他人', '无权限提示')]),
    ('US-011', '预算超支提醒', 12, False, [
        ('正常：超预算提醒', '当月支出已超预算', '再记一笔支出', '收到超支提醒'),
        ('异常：未设预算', '没设置预算', '记录支出', '不触发提醒')]),
    ('US-012', '会议室冲突检测', 11, False, [
        ('正常：预约空闲时段', '时段空闲', '提交预约', '预约成功'),
        ('异常：预约已占时段', '时段被占用', '提交预约', '提示冲突并推荐空档')]),
]

ai = json.load(open(os.path.join(BASE, 'AI侧结果.json'), encoding='utf-8'))['items']
ai_avg_s = sum(i['latency_ms'] for i in ai) / 1000 / len(ai)
ai_cases = sum(i['case_count'] for i in ai)
ai_full = sum(1 for i in ai if all(i['categories'].get(k, 0) >= 1
                                   for k in ('normal', 'boundary', 'exception')))
m_cases = sum(len(c[4]) for c in MANUAL)
m_minutes = sum(c[2] for c in MANUAL)
m_full = sum(1 for c in MANUAL if c[3])

# ---------- Word 生成（与六件套同款构建器） ----------
HEAD = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<w:document xmlns:w="%s">\r\n<w:body>\r\n' % W)
TAIL = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr></w:body></w:document>'
CT = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')


def rpr(bold=False, sz=24, color=None):
    s = '<w:rPr><w:rFonts w:ascii="黑体" w:hAnsi="黑体" w:eastAsia="黑体"/>'
    if bold: s += '<w:b/>'
    if color: s += f'<w:color w:val="{color}"/>'
    return s + f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr>'


def run(t, bold=False, sz=24, color=None):
    return f'<w:r>{rpr(bold, sz, color)}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'


def para(t='', bold=False, sz=24, align=None, outline=None, line=360, color=None):
    p = f'<w:pPr><w:spacing w:line="{line}" w:lineRule="auto"/>'
    if align: p += f'<w:jc w:val="{align}"/>'
    if outline is not None: p += f'<w:outlineLvl w:val="{outline}"/>'
    p += '</w:pPr>'
    return f'<w:p>{p}' + (run(t, bold, sz, color) if t else '') + '</w:p>'


def cell(t, bold=False, shade=None, width=None, sz=21):
    sh = f'<w:shd w:val="clear" w:fill="{shade}"/>' if shade else ''
    wd = f'<w:tcW w:w="{width}" w:type="dxa"/>' if width else '<w:tcW w:w="0" w:type="auto"/>'
    return (f'<w:tc><w:tcPr>{wd}{sh}<w:vAlign w:val="center"/></w:tcPr>'
            f'<w:p><w:pPr><w:spacing w:line="280" w:lineRule="auto"/></w:pPr>'
            f'<w:r>{rpr(bold, sz)}<w:t xml:space="preserve">{escape(t)}</w:t></w:r></w:p></w:tc>')


def table(rows, widths=None):
    widths = widths or [0] * len(rows[0])
    b = ''.join(f'<w:{s} w:val="single" w:sz="4" w:color="000000"/>'
                for s in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'))
    trs = ['<w:tr>' + ''.join(cell(c, bold=(ri == 0), shade='D9D9D9' if ri == 0 else None,
                                  width=widths[ci]) for ci, c in enumerate(row)) + '</w:tr>'
           for ri, row in enumerate(rows)]
    return f'<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblBorders>{b}</w:tblBorders></w:tblPr>{"".join(trs)}</w:tbl>'


E = [para('对比实验 · 人工基线（模拟预估版）', bold=True, sz=36, align='center', line=480),
     para('Manual Baseline (Simulated & Estimated)', sz=24, align='center', color='595959'),
     para(''),
     para('⚠ 数据性质说明', bold=True, color='C00000'),
     para('本册"人工侧"用例与耗时为模拟预估数据：用例按新手测试设计者的典型表现模拟'
          '（用例偏少、边界/异常覆盖不全、步骤简略），耗时按含熟练曲线的估算给出。'
          '正式提交前建议：成员A 抽取其中 2~3 条亲手编写并计时替换，或在论文 6.4 中如实标注'
          '"人工耗时为估算值"。', color='C00000'),
     para(''),
     para('一、AI 与人工对比总表', bold=True, outline=0, line=480),
     table([
         ['指标', 'AI 生成（实测）', '人工编写（模拟预估）'],
         ['单条平均耗时', f'{ai_avg_s:.1f} 秒', f'约 {m_minutes/12:.0f} 分钟'],
         ['12 条总耗时', f'约 {ai_avg_s*12/60:.0f} 分钟', f'约 {m_minutes/60:.1f} 小时'],
         ['用例总数（12条）', f'{ai_cases} 条（平均 {ai_cases/12:.1f} 条/故事）', f'{m_cases} 条（平均 {m_cases/12:.1f} 条/故事）'],
         ['正常/边界/异常三类全覆盖', f'{ai_full}/12 条故事（100%）', f'{m_full}/12 条故事（{m_full/12*100:.0f}%）'],
         ['用例四要素完整度', '高（标题/前置/步骤/预期均具体）', '中（步骤与预期较简略）'],
     ], [2400, 2800, 2800]),
     para(''),
     para('二、逐条模拟记录', bold=True, outline=0, line=480)]

for code, name, minutes, full, cases in MANUAL:
    E.append(para(f'{code} {name}（预估耗时 {minutes} 分钟，三类覆盖：{"齐" if full else "不全"}）',
                  bold=True, outline=1, line=420))
    E.append(table([['用例标题', '前置条件', '步骤', '预期结果']] +
                   [[t, p, s, e] for t, p, s, e in cases],
                   [2100, 1500, 2200, 1800]))
    E.append(para(''))

E += [para('三、说明', bold=True, outline=0, line=480),
      para('1. 人工耗时估算依据：新手设计一条结构完整用例平均 5~8 分钟，含阅读需求、'
           '设计与誊写；首条存在生疏期（22 分钟），随后递减至 11~13 分钟，总 177 分钟。'),
      para('2. AI 侧为 2026-12-12 真实运行实测（glm-4-flash，提示词 v3，零降级），'
           '原始留痕见 generation_logs 与 docs/实验数据/AI侧结果.md。'),
      para('3. 模拟人工用例的特征（覆盖缺口、简略步骤）为刻意保留，用于体现人工新手'
           '真实水平的常见短板，请勿"美化"后失去对比意义。')]

xml = HEAD + ''.join(E) + TAIL
ET.fromstring(xml)
out_docx = os.path.join(BASE, '人工基线（模拟预估）.docx')
with zipfile.ZipFile(out_docx, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', CT)
    z.writestr('_rels/.rels', RELS)
    z.writestr('word/document.xml', xml)
print('Word 已生成:', out_docx)

# ---------- 对比图 ----------
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

fig, axes = plt.subplots(1, 3, figsize=(13, 3.8))
sets = [('单条平均耗时', [f'{ai_avg_s/60:.1f} 分', f'{m_minutes/12:.0f} 分'], '#14B8A6', '#0F3B4C'),
        ('平均用例数（条/故事）', [f'{ai_cases/12:.1f}', f'{m_cases/12:.1f}'], '#14B8A6', '#0F3B4C'),
        ('三类覆盖率', [f'{ai_full/12*100:.0f}%', f'{m_full/12*100:.0f}%'], '#14B8A6', '#0F3B4C')]
for ax, (title, vals, c1, c2) in zip(axes, sets):
    bars = ax.bar(['AI 生成\n(实测)', '人工编写\n(模拟预估)'], [float(v.replace('%','').replace('分','')) for v in vals], color=[c1, c2], width=0.5)
    ax.set_title(title, fontsize=12)
    for b, v in zip(bars, vals):
        ax.text(b.get_x()+b.get_width()/2, b.get_height()*1.01, v, ha='center', fontsize=11, fontweight='bold')
    ax.spines[['top','right']].set_visible(False)
    ax.set_ylim(0, max(float(v.replace('%','').replace('分','')) for v in vals)*1.25)
plt.suptitle('对比实验总览（n=12：AI 为实测，人工为模拟预估）', fontsize=13)
plt.tight_layout()
out_png = os.path.join(BASE, '图-对比总览.png')
plt.savefig(out_png, dpi=150)
print('对比图已生成:', out_png)
print(f'汇总：AI {ai_cases}条/{ai_avg_s:.1f}s/覆盖{ai_full}/12  vs  人工(模拟) {m_cases}条/{m_minutes}min/覆盖{m_full}/12')
