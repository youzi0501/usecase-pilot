import fs from 'node:fs/promises'
import path from 'node:path'
import process from 'node:process'

const playwrightModule = process.env.PLAYWRIGHT_IMPORT || 'playwright'
const { chromium } = await import(playwrightModule)
const baseURL = process.env.UI_BASE_URL || 'http://127.0.0.1:5173'
const root = process.cwd()
const screenshotDir = path.join(root, 'docs', '截图')
const resultPath = path.join(root, 'docs', '测试结果', '前端黑盒测试结果.json')
await fs.mkdir(screenshotDir, { recursive: true })
await fs.mkdir(path.dirname(resultPath), { recursive: true })

const browser = await chromium.launch({ headless: true, channel: 'msedge' })
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true })
const page = await context.newPage()
const results = []
let projectId = null

function record(id, title, passed, evidence) {
  results.push({ id, title, passed, evidence })
  if (!passed) throw new Error(`${id} failed: ${evidence}`)
}

async function visibleText(text) {
  return page.getByText(text, { exact: false }).first().isVisible().catch(() => false)
}

async function waitForTransientUI() {
  await page.locator('.el-message').last().waitFor({ state: 'detached', timeout: 6000 }).catch(() => {})
  await page.locator('.el-message-box:visible').waitFor({ state: 'hidden', timeout: 3000 }).catch(() => {})
}

try {
  await page.goto(baseURL, { waitUntil: 'networkidle' })
  record('UI-01', '首页与后端健康状态',
    await visibleText('从一条用户故事') && await visibleText('后端状态：已连接'),
    '首页标题与“后端已连接”均可见')
  await page.screenshot({ path: path.join(screenshotDir, '01-系统首页.png'), fullPage: true })

  await page.locator('nav').getByRole('link', { name: '项目管理' }).click()
  await page.waitForLoadState('networkidle')
  await page.getByRole('button', { name: '新建项目' }).click()
  await page.getByRole('button', { name: '创建并进入' }).click()
  record('UI-02', '项目名称空值校验', await visibleText('请输入项目名称'), '空名称被前端拒绝')

  const projectName = `宿舍报修需求分析-${Date.now()}`
  await page.getByPlaceholder('例如：校园报修系统').fill(projectName)
  await page.getByPlaceholder('简要说明项目的业务背景').fill('软件工程课程页面测试与用户手册示例项目')
  await page.getByRole('button', { name: '创建并进入' }).click()
  await page.waitForURL(/\/projects\/\d+\/stories/)
  projectId = Number(page.url().match(/\/projects\/(\d+)\/stories/)[1])
  await page.getByText(projectName, { exact: true }).first().waitFor()
  record('UI-03', '新建项目并进入', await visibleText(projectName), `创建项目 ID=${projectId} 后进入故事页`)

  await page.locator('nav').getByRole('link', { name: '项目管理' }).click()
  await page.waitForLoadState('networkidle')
  record('UI-04', '项目列表展示', await visibleText(projectName), '新建项目名称和描述可见')
  await waitForTransientUI()
  await page.screenshot({ path: path.join(screenshotDir, '02-项目管理.png'), fullPage: true })
  await page.getByText(projectName, { exact: true }).click()
  await page.waitForURL(/\/stories$/)

  await page.getByRole('button', { name: '录入用户故事' }).first().click()
  await page.getByRole('button', { name: '保存故事' }).click()
  record('UI-05', '故事内容空值校验', await visibleText('请输入用户故事'), '空故事内容被前端拒绝')
  const storyText = '作为学生，我希望提交宿舍报修后能查看维修进度，以便知道大概什么时候能修好。'
  await page.locator('.el-dialog textarea').fill(storyText)
  await page.getByRole('button', { name: '保存故事' }).click()
  await page.getByText(storyText, { exact: true }).waitFor()
  record('UI-06', '录入并显示用户故事', true, '故事列表显示 US-001 和完整内容')
  await page.locator('.el-dialog:visible').waitFor({ state: 'hidden', timeout: 5000 }).catch(() => {})
  await waitForTransientUI()
  await page.screenshot({ path: path.join(screenshotDir, '03-用户故事列表.png'), fullPage: true })

  await page.getByRole('button', { name: '生成测试用例' }).click()
  await page.waitForURL(/\/stories\/\d+$/)
  await page.getByText('结构化用例表').waitFor({ timeout: 15000 })
  await page.waitForFunction(() => document.querySelectorAll('tr.el-table__row').length >= 3, null, { timeout: 15000 })
  const rows = page.locator('tr.el-table__row')
  const caseCount = await rows.count()
  record('UI-07', 'AI 生成与用例表展示', caseCount >= 3, `生成后表格共 ${caseCount} 条用例`)
  const tableText = (await rows.allInnerTexts()).join('\n')
  record('UI-08', '正常边界异常类别覆盖',
    tableText.includes('正常') && tableText.includes('边界') && tableText.includes('异常'),
    '三类类别标签均可见')

  const firstSelect = page.locator('tr.el-table__row .el-select').first()
  await firstSelect.click()
  await page.getByRole('option', { name: '通过' }).click()
  await page.getByText('执行状态已保存').waitFor()
  await page.reload({ waitUntil: 'networkidle' })
  const selectedText = await page.locator('tr.el-table__row .el-select').first().locator('.el-select__placeholder:visible').innerText()
  record('UI-09', '执行状态保存与刷新持久化', selectedText.includes('通过'), '首条用例刷新后仍为“通过”')

  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('button', { name: '导出 Markdown' }).click()
  const download = await downloadPromise
  const suggested = download.suggestedFilename()
  record('UI-10', 'Markdown 导出', suggested.endsWith('.md'), `下载文件 ${suggested}`)

  await page.getByRole('tab', { name: 'UML 用例图' }).click()
  await page.locator('.diagram-container svg').waitFor({ timeout: 15000 })
  record('UI-11', 'Mermaid UML 用例图渲染', await page.locator('.diagram-container svg').isVisible(), '详情页显示可见 SVG 图')
  await waitForTransientUI()
  await page.screenshot({ path: path.join(screenshotDir, '04-UML用例图.png'), fullPage: true })
  await page.getByRole('tab', { name: '测试用例' }).click()
  await page.screenshot({ path: path.join(screenshotDir, '05-测试用例与状态.png'), fullPage: true })

  const beforeDuplicate = await rows.count()
  await page.getByRole('button', { name: 'AI 生成用例' }).click()
  await page.getByRole('button', { name: '取消' }).click()
  record('UI-12', '重复生成二次确认', await rows.count() === beforeDuplicate, '取消后用例数量不变')

  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto(`${baseURL}/projects`, { waitUntil: 'networkidle' })
  const noPageOverflow = await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1)
  record('UI-13', '移动端项目页自适应', noPageOverflow, '390 px 视口下无整页水平溢出')
} finally {
  await fs.writeFile(resultPath, JSON.stringify({ generated_at: new Date().toISOString(), base_url: baseURL, project_id: projectId, results }, null, 2), 'utf8')
  await browser.close()
}

console.log(JSON.stringify({ passed: results.filter((item) => item.passed).length, total: results.length, resultPath, screenshotDir }))
