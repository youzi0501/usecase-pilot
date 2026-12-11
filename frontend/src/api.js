async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) }
  if (options.body && !(options.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
  }

  let response
  try {
    response = await fetch(path, { ...options, headers })
  } catch {
    throw new Error('无法连接后端，请确认 FastAPI 服务已启动')
  }

  if (!response.ok) {
    let detail = `请求失败（${response.status}）`
    try {
      const data = await response.json()
      detail = data.detail || detail
    } catch {
      // 非 JSON 错误保留默认提示。
    }
    throw new Error(detail)
  }

  if (response.status === 204) return null
  return response.json()
}

export const api = {
  health: () => request('/api/health'),
  projects: () => request('/api/projects'),
  project: (id) => request(`/api/projects/${id}`),
  createProject: (payload) => request('/api/projects', { method: 'POST', body: JSON.stringify(payload) }),
  deleteProject: (id) => request(`/api/projects/${id}`, { method: 'DELETE' }),
  stories: (projectId) => request(`/api/projects/${projectId}/stories`),
  createStory: (payload) => request('/api/stories', { method: 'POST', body: JSON.stringify(payload) }),
  updateStory: (id, payload) => request(`/api/stories/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteStory: (id) => request(`/api/stories/${id}`, { method: 'DELETE' }),
  testCases: (storyId) => request(`/api/stories/${storyId}/testcases`),
  generateCases: (storyId) => request(`/api/generate/story/${storyId}`, { method: 'POST' }),
  diagram: (storyId) => request(`/api/generate/story/${storyId}/usecase-diagram`),
  updateCaseStatus: (id, status) => request(`/api/testcases/${id}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status }),
  }),
  statistics: (projectId) => request(`/api/projects/${projectId}/statistics`),
}

export function readableError(error) {
  const messages = {
    'project not found': '项目不存在或已被删除',
    'story not found': '用户故事不存在或已被删除',
    'testcase not found': '测试用例不存在或已被删除',
  }
  return messages[error?.message] || error?.message || '操作失败，请稍后重试'
}
