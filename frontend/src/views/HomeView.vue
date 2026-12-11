<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'

const backendOk = ref('检测中…')
const backendType = ref('info')
const router = useRouter()

onMounted(async () => {
  try {
    const r = await fetch('/api/health')
    backendOk.value = r.ok ? '已连接（/api/health 正常）' : `异常状态码 ${r.status}`
    backendType.value = r.ok ? 'success' : 'error'
  } catch {
    backendOk.value = '未连接：请先启动后端 uvicorn app.main:app --reload'
    backendType.value = 'warning'
  }
})
</script>

<template>
  <section>
    <div class="hero">
      <div class="hero-copy">
        <el-tag effect="plain" round>软件需求分析 · AI 测试设计</el-tag>
        <h1>从一条用户故事，<br><span>到可执行的测试用例</span></h1>
        <p>自动生成 UML 用例图与正常、边界、异常三类测试用例，统一跟踪执行状态并导出。</p>
        <div class="hero-actions">
          <el-button type="primary" size="large" @click="router.push('/projects')">开始创建项目</el-button>
          <span class="three-steps">三步完成：录入需求 → AI 生成 → 执行跟踪</span>
        </div>
      </div>
      <div class="preview-card">
        <div class="preview-head"><span></span><span></span><span></span><b>US-001</b></div>
        <div class="story-line">作为学生，我希望查看报修进度……</div>
        <div class="ai-line"><span>AI</span> 已生成 3 条测试用例</div>
        <div class="case-line"><i class="normal"></i><b>正常</b><span>查看已提交报修进度</span></div>
        <div class="case-line"><i class="boundary"></i><b>边界</b><span>首次提交后立即查看</span></div>
        <div class="case-line"><i class="exception"></i><b>异常</b><span>查看不存在的报修单</span></div>
      </div>
    </div>

    <div class="feature-grid">
      <div class="feature-card"><div class="feature-icon blue">01</div><h3>项目与需求管理</h3><p>用用户故事表达角色、功能与业务价值。</p></div>
      <div class="feature-card"><div class="feature-icon purple">02</div><h3>AI 生成与 UML 建模</h3><p>结构化生成测试用例，同时抽取参与者和系统用例。</p></div>
      <div class="feature-card"><div class="feature-icon green">03</div><h3>执行跟踪与导出</h3><p>实时保存通过、失败、阻塞状态，一键导出用例表。</p></div>
    </div>

    <el-alert :title="`后端状态：${backendOk}`" :type="backendType" class="health" :closable="false" show-icon />
  </section>
</template>

<style scoped>
.hero { display: grid; grid-template-columns: 1.15fr .85fr; align-items: center; gap: 60px; min-height: 430px; padding: 48px 28px; border-radius: 24px; background: radial-gradient(circle at 85% 10%, #e8e1ff 0, transparent 32%), linear-gradient(135deg, #f8faff, #eef3ff); }
.hero h1 { margin: 18px 0; color: #101828; font-size: clamp(36px, 5vw, 59px); letter-spacing: -2px; line-height: 1.14; }
.hero h1 span { color: #4c63df; }
.hero-copy > p { max-width: 680px; color: #5d6b82; font-size: 17px; line-height: 1.9; }
.hero-actions { display: flex; align-items: center; gap: 18px; margin-top: 28px; }
.three-steps { color: #7a8699; font-size: 13px; }
.preview-card { padding: 21px; transform: rotate(1.5deg); border: 1px solid rgba(255,255,255,.9); border-radius: 18px; background: rgba(255,255,255,.92); box-shadow: 0 24px 60px rgba(50,67,120,.16); }
.preview-head { display: flex; align-items: center; gap: 6px; padding-bottom: 15px; border-bottom: 1px solid #edf0f5; }
.preview-head span { width: 9px; height: 9px; border-radius: 50%; background: #d0d5dd; }
.preview-head b { margin-left: auto; color: #52606d; font-size: 12px; }
.story-line { margin: 18px 0 12px; padding: 13px; border-radius: 9px; color: #344054; background: #f2f4f7; }
.ai-line { margin-bottom: 13px; color: #475467; font-size: 13px; }
.ai-line span { margin-right: 6px; padding: 3px 6px; border-radius: 5px; color: white; background: #5e62d8; font-size: 10px; }
.case-line { display: grid; grid-template-columns: 8px 42px 1fr; align-items: center; gap: 8px; padding: 10px 4px; color: #667085; border-top: 1px solid #f0f2f5; font-size: 12px; }
.case-line i { width: 7px; height: 7px; border-radius: 50%; }.normal { background: #12b76a; }.boundary { background: #f79009; }.exception { background: #f04438; }
.case-line b { color: #344054; }
.feature-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin: 24px 0; }
.feature-card { padding: 24px; border: 1px solid #e7ebf2; border-radius: 16px; background: white; }
.feature-icon { display: grid; width: 38px; height: 38px; place-items: center; border-radius: 10px; font-size: 12px; font-weight: 700; }.blue { color: #315efb; background: #edf2ff; }.purple { color: #6941c6; background: #f4ebff; }.green { color: #027a48; background: #ecfdf3; }
.feature-card h3 { margin: 17px 0 8px; color: #182230; }.feature-card p { margin: 0; color: #667085; line-height: 1.7; }
.health { margin-top: 16px; }
@media (max-width: 900px) { .hero { grid-template-columns: 1fr; gap: 30px; }.preview-card { transform: none; }.feature-grid { grid-template-columns: 1fr; } }
@media (max-width: 560px) { .hero { padding: 32px 20px; }.hero-actions { align-items: flex-start; flex-direction: column; }.hero h1 { letter-spacing: -1px; } }
</style>
