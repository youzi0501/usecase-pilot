<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, readableError } from '../api'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => Number(route.params.projectId))
const project = ref(null)
const stories = ref([])
const statistics = ref({ total: 0, by_status: {}, by_source: {}, by_category: {} })
const loading = ref(false)
const dialogVisible = ref(false)
const submitting = ref(false)
const generatingId = ref(null)
const form = reactive({ code: 'US-001', content: '' })

async function loadAll() {
  loading.value = true
  try {
    const [projectData, storyData, statData] = await Promise.all([
      api.project(projectId.value), api.stories(projectId.value), api.statistics(projectId.value),
    ])
    project.value = projectData
    stories.value = storyData
    statistics.value = statData
  } catch (error) {
    ElMessage.error(readableError(error))
    if (error?.message === 'project not found') router.replace('/projects')
  } finally {
    loading.value = false
  }
}

function openCreate() {
  form.code = `US-${String(stories.value.length + 1).padStart(3, '0')}`
  form.content = ''
  dialogVisible.value = true
}

async function createStory() {
  if (!form.content.trim()) {
    ElMessage.warning('请输入用户故事')
    return
  }
  submitting.value = true
  try {
    await api.createStory({ project_id: projectId.value, code: form.code.trim() || 'US-001', content: form.content.trim() })
    dialogVisible.value = false
    ElMessage.success('用户故事已录入')
    await loadAll()
  } catch (error) {
    ElMessage.error(readableError(error))
  } finally {
    submitting.value = false
  }
}

async function generate(story) {
  generatingId.value = story.id
  try {
    await api.generateCases(story.id)
    ElMessage.success('测试用例已生成')
    router.push(`/projects/${projectId.value}/stories/${story.id}`)
  } catch (error) {
    ElMessage.error(readableError(error))
  } finally {
    generatingId.value = null
  }
}

async function removeStory(story) {
  try {
    await ElMessageBox.confirm(`确定删除 ${story.code} 及其全部测试用例吗？`, '确认删除', {
      confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning',
    })
    await api.deleteStory(story.id)
    ElMessage.success('用户故事已删除')
    await loadAll()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(readableError(error))
  }
}

onMounted(loadAll)
</script>

<template>
  <section v-loading="loading">
    <el-breadcrumb separator="/" class="breadcrumb">
      <el-breadcrumb-item :to="{ path: '/projects' }">项目管理</el-breadcrumb-item>
      <el-breadcrumb-item>{{ project?.name || '项目' }}</el-breadcrumb-item>
    </el-breadcrumb>

    <div class="page-heading">
      <div>
        <h1>{{ project?.name || '用户故事' }}</h1>
        <p>{{ project?.description || '录入需求，让 AI 生成结构化测试用例和用例图。' }}</p>
      </div>
      <el-button type="primary" size="large" @click="openCreate">+  录入用户故事</el-button>
    </div>

    <div class="stat-grid">
      <div class="stat-card"><div class="value">{{ stories.length }}</div><div class="label">用户故事</div></div>
      <div class="stat-card"><div class="value">{{ statistics.total || 0 }}</div><div class="label">全部用例</div></div>
      <div class="stat-card success"><div class="value">{{ statistics.by_status?.passed || 0 }}</div><div class="label">已通过</div></div>
      <div class="stat-card danger"><div class="value">{{ statistics.by_status?.failed || 0 }}</div><div class="label">失败</div></div>
      <div class="stat-card warning"><div class="value">{{ statistics.by_status?.blocked || 0 }}</div><div class="label">阻塞</div></div>
    </div>

    <div class="panel story-panel">
      <el-table v-if="stories.length" :data="stories" style="width: 100%" @row-click="(row) => router.push(`/projects/${projectId}/stories/${row.id}`)" row-class-name="clickable-row">
        <el-table-column prop="code" label="编号" width="110">
          <template #default="{ row }"><el-tag effect="plain">{{ row.code }}</el-tag></template>
        </el-table-column>
        <el-table-column prop="content" label="用户故事" min-width="370" show-overflow-tooltip />
        <el-table-column label="操作" width="260" align="right">
          <template #default="{ row }">
            <el-button type="primary" :loading="generatingId === row.id" @click.stop="generate(row)">
              {{ generatingId === row.id ? 'AI 生成中' : '生成测试用例' }}
            </el-button>
            <el-button type="primary" link @click.stop="router.push(`/projects/${projectId}/stories/${row.id}`)">详情</el-button>
            <el-button type="danger" link @click.stop="removeStory(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-else-if="!loading" class="empty-state">
        <el-empty description="录入第一条需求，开始生成测试用例">
          <el-button type="primary" @click="openCreate">录入用户故事</el-button>
        </el-empty>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" title="录入用户故事" width="min(620px, 94vw)" destroy-on-close>
      <el-alert title="推荐格式：作为……，我希望……，以便……" type="info" :closable="false" class="form-tip" />
      <el-form label-position="top" @submit.prevent="createStory">
        <el-form-item label="故事编号"><el-input v-model="form.code" maxlength="20" /></el-form-item>
        <el-form-item label="需求描述" required>
          <el-input v-model="form.content" type="textarea" :rows="5" maxlength="1000" show-word-limit placeholder="例如：作为学生，我希望提交宿舍报修后查看进度，以便知道何时修好。" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="createStory">保存故事</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<style scoped>
.breadcrumb { margin-bottom: 18px; }
.story-panel { overflow: hidden; min-height: 180px; }
.form-tip { margin-bottom: 18px; }
.success .value { color: #039855; }
.danger .value { color: #d92d20; }
.warning .value { color: #dc6803; }
:deep(.clickable-row) { cursor: pointer; }
:deep(.clickable-row:hover > td.el-table__cell) { background: #f7f9ff !important; }
@media (max-width: 760px) { .story-panel { overflow-x: auto; } }
</style>
