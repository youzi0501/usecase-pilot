<script setup>
import { ref, onMounted } from 'vue'

const backendOk = ref('检测中…')

onMounted(async () => {
  try {
    const r = await fetch('/api/health')
    backendOk.value = r.ok ? '已连接（/api/health 正常）' : `异常状态码 ${r.status}`
  } catch {
    backendOk.value = '未连接：请先启动后端 uvicorn app.main:app --reload'
  }
})
</script>

<template>
  <div>
    <h1>基于大语言模型的软件需求分析与测试用例自动生成平台</h1>
    <p>输入用户故事，自动生成用例图（Mermaid）与结构化测试用例表，支持执行跟踪与统计。</p>

    <el-row :gutter="16">
      <el-col :span="8">
        <el-card><template #header>项目管理</template>项目分组与用户故事录入、编辑。</el-card>
      </el-col>
      <el-col :span="8">
        <el-card><template #header>AI 生成</template>用户故事 → 用例图 + 测试用例表（JSON 校验、无 Key 降级）。</el-card>
      </el-col>
      <el-col :span="8">
        <el-card><template #header>用例跟踪</template>执行状态标记、统计看板、导出。</el-card>
      </el-col>
    </el-row>

    <el-alert :title="`后端状态：${backendOk}`" type="info" style="margin-top: 24px" :closable="false" />
  </div>
</template>
