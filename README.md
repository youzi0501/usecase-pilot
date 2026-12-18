# UseCase Pilot —— 基于大语言模型的软件需求分析与测试用例自动生成平台

> 深圳技术大学《软件工程》(IB010018) 课程大作业（项目报告模式）· 2 人协作 · 2026.12

输入用户故事 / 需求描述，平台自动生成**用例图（Mermaid + SVG）**与**结构化测试用例表**，支持在线编辑、执行状态跟踪与统计导出。目标是把 LLM 用在软件工程课程最核心的两个环节——需求分析与测试设计上。

## 功能

| 模块 | 说明 | 状态 |
|------|------|------|
| 项目管理 | 项目分组、用户故事录入与编辑、级联删除 | ✅ 已实现 |
| AI 生成引擎 | 用户故事 → 测试用例（正常/边界/异常三类，v3 提示词 + JSON 校验修复） | ✅ 已实现 |
| UML 用例图 | LLM 结构化抽取 + 确定性 SVG 渲染器，Mermaid/SVG 双输出 | ✅ 已实现 |
| 用例跟踪 | 执行状态标记（通过/失败/阻塞/待执行）、统计看板、Markdown 导出 | ✅ 已实现 |
| 可靠性设计 | 无 Key / 调用失败 / 解析失败三级降级，接口永不 5xx；生成全程留痕可审计 | ✅ 已实现 |
| 对比实验 | AI 生成 48 条 vs 人工编写 27 条（同口径统计，数据见 `docs/实验数据/`） | ✅ 完成 |

## 架构

```
┌─────────────┐    /api    ┌──────────────┐   SQL    ┌────────┐
│  Vue3 前端   │ ────────→ │ FastAPI 后端  │ ──────→ │ SQLite │
│ ElementPlus │            │  routers     │          └────────┘
└─────────────┘            │  services/llm│ ── HTTPS ──→ LLM API (GLM/OpenAI 兼容)
                           └──────────────┘
```

## 目录结构

```
usecase-pilot/
├── backend/            # FastAPI 后端（SQLAlchemy + SQLite）
│   ├── app/
│   │   ├── main.py         # 入口，路由注册
│   │   ├── models.py       # ORM：Project / UserStory / TestCase / GenerationLog
│   │   ├── routers/        # projects / stories / testcases / generate
│   │   └── services/llm.py # LLM 调用、v3 提示词、JSON 修复、三级降级
│   └── tests/              # pytest：19 项（11 项 LLM 链路 + 8 项接口场景）
├── frontend/           # Vue3 + Vite + Element Plus
├── docs/
│   ├── 六件套/          # ★ 提交报告（按敏捷报告模板，6 个系列文档）
│   ├── PPT/            # ★ 汇报 PPT（终版）+ 演示视频
│   ├── 实验数据/        # ★ 对比实验原始数据、图表与统计脚本
│   ├── 图/  截图/       # UML/ER 设计图与页面截图
│   ├── 04-AI使用声明.md  # AI 辅助开发声明（课程要求）
│   └── 05-生成效果演示.md # GLM 真实生成效果与提示词迭代记录
└── .github/workflows/  # CI：后端测试 + 前端构建（当前全绿）
```

## 快速开始

### 后端（Python 3.10+）

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload     # http://127.0.0.1:8000/docs 有交互式 API 文档
```

不配置 `GLM_API_KEY` 时，生成接口自动降级为 Mock 返回（方便本地与 CI 运行）。配置后走真实 LLM：

```bash
export GLM_API_KEY=sk-xxx
export LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4   # 可选，任何 OpenAI 兼容接口
export LLM_MODEL=glm-4-flash                               # 可选，模型可替换
```

### 前端（Node 18+）

```bash
cd frontend
npm install
npm run dev       # http://127.0.0.1:5173，已代理 /api 到 8000
```

### 测试

```bash
cd backend && pytest -v    # 19 项全部通过
```

## 提交材料（项目报告模式）

| 材料 | 位置 |
|------|------|
| 课程报告 | `docs/六件套/`：1 用户故事 / 2 产品功能设计（**含市场调研与同类方案对比**）/ 3 数据库设计 / 4 接口设计 / 5 白盒黑盒测试 / 6 软件使用说明 |
| 汇报 PPT | `docs/PPT/UseCasePilot-汇报PPT（终版）.pptx`（标明成员与组长、分工 50%:50%、AI 声明） |
| 演示视频 | `docs/PPT/演示视频.mp4` |
| 代码 | 本仓库（public，CI 全绿）；部署与使用步骤见《六件套·6 软件使用说明》 |

## 团队分工与 AI 使用声明

| 成员 | 职责 | 占比 |
|------|------|------|
| 成员A · 李佳琪（组长，202400202066） | 后端接口与 LLM 引擎、CI 与自动化测试、对比实验、部署 | 50% |
| 成员B · 马心怡（202400202084） | 需求分析、前端三页面、UML/ER 图、页面黑盒测试、文档汇总 | 50% |

- 平台运行时调用大模型 **GLM-4-Flash** 生成测试用例；
- 开发辅助工具（Harness）：**ZCode、Codex**，全部生成结果经人工核对后采用；
- 详见 `docs/04-AI使用声明.md` 与《六件套·2 产品功能设计》5.5 节。

## 课程信息

- 课程：软件工程（IB010018）· 任课教师：王鑫 · 深圳技术大学
- 小组：李佳琪（组长）、马心怡 · 计算机科学与技术 2024 级 2 班
- 截止：2026-12-31
