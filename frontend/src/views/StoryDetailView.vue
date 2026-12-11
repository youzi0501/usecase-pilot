<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import mermaid from 'mermaid'
import { api, readableError } from '../api'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => Number(route.params.projectId))
const storyId = computed(() => Number(route.params.storyId))
const project = ref(null)
const story = ref(null)
const cases = ref([])
const loading = ref(false)
const generating = ref(false)
const diagramLoading = ref(false)
const diagram = ref(null)
const diagramError = ref('')
const diagramContainer = ref(null)
const editVisible = ref(false)
const savingStory = ref(false)
const statusUpdating = ref(null)
const editForm = reactive({ code: '', content: '' })

const statusOptions = [
  { value: 'todo', label: '待执行' },
  { value: 'passed', label: '通过' },
  { value: 'failed', label: '失败' },
  { value: 'blocked', label: '阻塞' },
]
const categoryMap = { normal: '正常', boundary: '边界', exception: '异常' }
const categoryType = { normal: 'success', boundary: 'warning', exception: 'danger' }

const statusCounts = computed(() => {
  const result = { todo: 0, passed: 0, failed: 0, blocked: 0 }
  cases.value.forEach((item) => { result[item.status] = (result[item.status] || 0) + 1 })
  return result
})

mermaid.initialize({ startOnLoad: false, theme: 'neutral', securityLevel: 'strict', fontFamily: 'PingFang SC, Microsoft YaHei, sans-serif' })

async function loadBase() {
  loading.value = true
  try {
    const [projectData, storyData, caseData] = await Promise.all([
      api.project(projectId.value), api.stories(projectId.value), api.testCases(storyId.value),
    ])
    project.value = projectData
    story.value = storyData.find((item) => item.id === storyId.value)
    if (!story.value) throw new Error('story not found')
    cases.value = caseData
  } catch (error) {
    ElMessage.error(readableError(error))
    if (['project not found', 'story not found'].includes(error?.message)) router.replace('/projects')
  } finally {
    loading.value = false
  }
  if (story.value) await loadDiagram()
}

async function renderDiagram() {
  if (!diagram.value?.mermaid || !diagramContainer.value) return
  try {
    const renderId = `usecase-${storyId.value}-${Date.now()}`
    const { svg } = await mermaid.render(renderId, diagram.value.mermaid)
    diagramContainer.value.innerHTML = svg
    diagramError.value = ''
  } catch {
    diagramError.value = 'Mermaid 渲染失败，已切换为后端 SVG 用例图。'
    if (diagramContainer.value) diagramContainer.value.innerHTML = diagram.value.svg || ''
  }
}

async function loadDiagram() {
  diagramLoading.value = true
  diagramError.value = ''
  try {
    diagram.value = await api.diagram(storyId.value)
    await nextTick()
    await renderDiagram()
  } catch (error) {
    diagramError.value = readableError(error)
  } finally {
    diagramLoading.value = false
  }
}

async function generateCases() {
  if (cases.value.length) {
    try {
      await ElMessageBox.confirm('再次生成会在现有用例后追加新结果，是否继续？', '确认重新生成', {
        confirmButtonText: '继续生成', cancelButtonText: '取消', type: 'warning',
      })
    } catch { return }
  }
  generating.value = true
  try {
    await api.generateCases(storyId.value)
    cases.value = await api.testCases(storyId.value)
    ElMessage.success(`生成完成，当前共 ${cases.value.length} 条用例`)
    await loadDiagram()
  } catch (error) {
    ElMessage.error(readableError(error))
  } finally {
    generating.value = false
  }
}

async function changeStatus(testCase, nextStatus) {
  const previous = testCase.status
  testCase.status = nextStatus
  statusUpdating.value = testCase.id
  try {
    const saved = await api.updateCaseStatus(testCase.id, nextStatus)
    Object.assign(testCase, saved)
    ElMessage.success('执行状态已保存')
  } catch (error) {
    testCase.status = previous
    ElMessage.error(readableError(error))
  } finally {
    statusUpdating.value = null
  }
}

function openEdit() {
  editForm.code = story.value.code
  editForm.content = story.value.content
  editVisible.value = true
}

async function saveStory() {
  if (!editForm.content.trim()) {
    ElMessage.warning('需求描述不能为空')
    return
  }
  savingStory.value = true
  try {
    story.value = await api.updateStory(storyId.value, { code: editForm.code.trim(), content: editForm.content.trim() })
    editVisible.value = false
    ElMessage.success('用户故事已更新')
    await loadDiagram()
  } catch (error) {
    ElMessage.error(readableError(error))
  } finally {
    savingStory.value = false
  }
}

async function exportMarkdown() {
  try {
    const response = await fetch(`/api/stories/${storyId.value}/export/markdown`)
    if (!response.ok) throw new Error(`导出失败（${response.status}）`)
    const blob = await response.blob()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${story.value.code}-测试用例.md`
    link.click()
    URL.revokeObjectURL(url)
    ElMessage.success('Markdown 文件已导出')
  } catch (error) {
    ElMessage.error(readableError(error))
  }
}

onMounted(loadBase)
</script>

<template>
  <section v-loading="loading">
    <el-breadcrumb separator="/" class="breadcrumb">
      <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
      <el-breadcrumb-item :to="{ path: `/projects/${projectId}/stories` }">{{ project?.name || '项目' }}</el-breadcrumb-item>
      <el-breadcrumb-item>{{ story?.code || '故事详情' }}</el-breadcrumb-item>
    </el-breadcrumb>

    <div v-if="story" class="page-heading">
      <div>
        <div class="title-row"><el-tag effect="plain">{{ story.code }}</el-tag><h1>用户故事详情</h1></div>
        <p class="story-content">{{ story.content }}</p>
      </div>
      <div class="heading-actions">
        <el-button @click="openEdit">编辑故事</el-button>
        <el-button type="primary" :loading="generating" @click="generateCases">{{ generating ? 'AI 生成中…' : 'AI 生成用例' }}</el-button>
      </div>
    </div>

    <div class="stat-grid compact-stats">
      <div class="stat-card"><div class="value">{{ cases.length }}</div><div class="label">全部用例</div></div>
      <div class="stat-card"><div class="value todo">{{ statusCounts.todo }}</div><div class="label">待执行</div></div>
      <div class="stat-card"><div class="value passed">{{ statusCounts.passed }}</div><div class="label">通过</div></div>
      <div class="stat-card"><div class="value failed">{{ statusCounts.failed }}</div><div class="label">失败</div></div>
      <div class="stat-card"><div class="value blocked">{{ statusCounts.blocked }}</div><div class="label">阻塞</div></div>
    </div>

    <el-tabs type="border-card" class="result-tabs">
      <el-tab-pane label="测试用例">
        <div class="tab-toolbar">
          <div><strong>结构化用例表</strong><span class="muted"> ·  修改状态后自动保存</span></div>
          <el-button :disabled="!cases.length" @click="exportMarkdown">导出 Markdown</el-button>
        </div>
        <div v-if="cases.length" class="case-table-wrap">
          <el-table :data="cases" border style="width: 100%">
            <el-table-column label="#" type="index" width="52" align="center" />
            <el-table-column label="类别" width="88">
              <template #default="{ row }"><el-tag :type="categoryType[row.category] || 'info'" effect="light">{{ categoryMap[row.category] || row.category }}</el-tag></template>
            </el-table-column>
            <el-table-column prop="title" label="用例标题" min-width="190" />
            <el-table-column prop="preconditions" label="前置条件" min-width="190" />
            <el-table-column label="测试步骤" min-width="250">
              <template #default="{ row }"><div class="multiline">{{ row.steps }}</div></template>
            </el-table-column>
            <el-table-column prop="expected" label="预期结果" min-width="210" />
            <el-table-column label="执行状态" width="132" fixed="right">
              <template #default="{ row }">
                <el-select :model-value="row.status" :loading="statusUpdating === row.id" @change="(value) => changeStatus(row, value)">
                  <el-option v-for="item in statusOptions" :key="item.value" :label="item.label" :value="item.value" />
                </el-select>
              </template>
            </el-table-column>
          </el-table>
        </div>
        <el-empty v-else description="暂无测试用例">
          <el-button type="primary" :loading="generating" @click="generateCases">立即生成</el-button>
        </el-empty>
      </el-tab-pane>

      <el-tab-pane label="UML 用例图">
        <div class="tab-toolbar">
          <div><strong>AI 抽取的参与者与用例</strong><span v-if="diagram?.degraded" class="muted"> ·  当前使用离线降级结果</span></div>
          <el-button :loading="diagramLoading" @click="loadDiagram">重新生成图</el-button>
        </div>
        <el-alert v-if="diagramError" :title="diagramError" type="warning" :closable="false" class="diagram-alert" />
        <div v-loading="diagramLoading" class="diagram-stage">
          <div ref="diagramContainer" class="diagram-container" />
        </div>
        <el-collapse v-if="diagram?.mermaid" class="source-collapse">
          <el-collapse-item title="查看 Mermaid 源码">
            <pre>{{ diagram.mermaid }}</pre>
          </el-collapse-item>
        </el-collapse>
      </el-tab-pane>
    </el-tabs>

    <el-dialog v-model="editVisible" title="编辑用户故事" width="min(620px, 94vw)">
      <el-form label-position="top">
        <el-form-item label="故事编号"><el-input v-model="editForm.code" maxlength="20" /></el-form-item>
        <el-form-item label="需求描述" required><el-input v-model="editForm.content" type="textarea" :rows="5" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="editVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingStory" @click="saveStory">保存修改</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<style scoped>
.breadcrumb { margin-bottom: 18px; }
.title-row { display: flex; align-items: center; gap: 10px; }
.title-row h1 { margin: 0; }
.story-content { max-width: 800px; }
.heading-actions { display: flex; flex-shrink: 0; gap: 8px; }
.compact-stats { margin-top: 4px; }
.todo { color: #667085 !important; }
.passed { color: #039855 !important; }
.failed { color: #d92d20 !important; }
.blocked { color: #dc6803 !important; }
.result-tabs { border-radius: 14px; overflow: hidden; box-shadow: 0 8px 24px rgba(16, 24, 40, .04); }
.tab-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin: 4px 0 18px; }
.case-table-wrap { overflow-x: auto; }
.multiline { white-space: pre-line; line-height: 1.65; }
.diagram-stage { display: grid; min-height: 360px; place-items: center; overflow: auto; border: 1px dashed #d8dee9; border-radius: 12px; background: #fbfcfe; }
.diagram-container { display: flex; min-width: 680px; padding: 24px; justify-content: center; }
.diagram-container :deep(svg) { max-width: 100%; height: auto; }
.diagram-alert { margin-bottom: 14px; }
.source-collapse { margin-top: 14px; }
pre { margin: 0; padding: 14px; overflow: auto; border-radius: 8px; color: #d0d5dd; background: #172033; line-height: 1.6; }
@media (max-width: 720px) {
  .heading-actions, .tab-toolbar { width: 100%; flex-wrap: wrap; }
  .diagram-container { min-width: 620px; }
}
</style>
