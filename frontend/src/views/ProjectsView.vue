<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, readableError } from '../api'

const router = useRouter()
const projects = ref([])
const loading = ref(false)
const submitting = ref(false)
const dialogVisible = ref(false)
const form = reactive({ name: '', description: '' })

async function loadProjects() {
  loading.value = true
  try {
    projects.value = await api.projects()
  } catch (error) {
    ElMessage.error(readableError(error))
  } finally {
    loading.value = false
  }
}

function openCreate() {
  form.name = ''
  form.description = ''
  dialogVisible.value = true
}

async function createProject() {
  if (!form.name.trim()) {
    ElMessage.warning('请输入项目名称')
    return
  }
  submitting.value = true
  try {
    const project = await api.createProject({ name: form.name.trim(), description: form.description.trim() })
    dialogVisible.value = false
    ElMessage.success('项目已创建')
    await loadProjects()
    router.push(`/projects/${project.id}/stories`)
  } catch (error) {
    ElMessage.error(readableError(error))
  } finally {
    submitting.value = false
  }
}

async function removeProject(project) {
  try {
    await ElMessageBox.confirm(
      `删除“${project.name}”后，其用户故事和测试用例也会被删除。`,
      '确认删除项目',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' },
    )
    await api.deleteProject(project.id)
    ElMessage.success('项目已删除')
    await loadProjects()
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(readableError(error))
  }
}

function formatDate(value) {
  return value ? new Date(value).toLocaleString('zh-CN', { hour12: false }) : '—'
}

onMounted(loadProjects)
</script>

<template>
  <section>
    <div class="page-heading">
      <div>
        <h1>项目管理</h1>
        <p>按项目组织用户故事、AI 生成用例和执行记录。</p>
      </div>
      <el-button type="primary" size="large" @click="openCreate">+  新建项目</el-button>
    </div>

    <div class="panel project-panel" v-loading="loading">
      <el-table v-if="projects.length" :data="projects" style="width: 100%" @row-click="(row) => router.push(`/projects/${row.id}/stories`)" row-class-name="clickable-row">
        <el-table-column label="项目名称" min-width="210">
          <template #default="{ row }">
            <div class="project-name">{{ row.name }}</div>
            <div class="description">{{ row.description || '暂无描述' }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="190">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="190" align="right">
          <template #default="{ row }">
            <el-button type="primary" link @click.stop="router.push(`/projects/${row.id}/stories`)">进入项目</el-button>
            <el-button type="danger" link @click.stop="removeProject(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <div v-else-if="!loading" class="empty-state">
        <el-empty description="还没有项目">
          <el-button type="primary" @click="openCreate">创建第一个项目</el-button>
        </el-empty>
      </div>
    </div>

    <el-dialog v-model="dialogVisible" title="新建项目" width="min(520px, 92vw)" destroy-on-close>
      <el-form label-position="top" @submit.prevent="createProject">
        <el-form-item label="项目名称" required>
          <el-input v-model="form.name" maxlength="100" show-word-limit placeholder="例如：校园报修系统" autofocus />
        </el-form-item>
        <el-form-item label="项目描述">
          <el-input v-model="form.description" type="textarea" :rows="3" placeholder="简要说明项目的业务背景" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="createProject">创建并进入</el-button>
      </template>
    </el-dialog>
  </section>
</template>

<style scoped>
.project-panel { overflow: hidden; min-height: 160px; }
.project-name { color: #17233d; font-size: 15px; font-weight: 650; }
.description { margin-top: 5px; overflow: hidden; color: #7a8699; font-size: 13px; text-overflow: ellipsis; white-space: nowrap; }
:deep(.clickable-row) { cursor: pointer; }
:deep(.clickable-row:hover > td.el-table__cell) { background: #f7f9ff !important; }
</style>
