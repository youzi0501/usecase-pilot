# UseCase Pilot —— 基于大语言模型的软件需求分析与测试用例自动生成平台

> 深圳技术大学《软件工程》(IB010018) 课程大作业（项目报告模式） · 2 人协作 · 2026.12

输入用户故事 / 需求描述，平台自动生成**用例图（Mermaid）**与**结构化测试用例表**，支持在线编辑、执行状态跟踪与统计导出。目标是把 LLM 用在软件工程课程最核心的两个环节——需求分析与测试设计上。

## 功能（MVP）

| 模块 | 说明 | 状态 |
|------|------|------|
| 项目管理 | 项目分组、用户故事录入与编辑 | 🚧 骨架 |
| AI 生成引擎 | 用户故事 → 用例图（Mermaid）+ 测试用例表（JSON 校验、无 Key 降级） | 🚧 骨架 |
| 用例跟踪 | 执行状态标记（通过/失败/阻塞）、统计看板 | 🚧 骨架 |
| 导出 | Markdown / Excel | 📝 规划 |
| 对比实验 | AI 生成 vs 人工编写测试用例（数据见 docs/实验数据/） | ✅ 完成 |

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
│   │   ├── models.py       # ORM：Project / UserStory / TestCase
│   │   ├── routers/        # projects / stories / testcases / generate
│   │   └── services/llm.py # LLM 调用与降级 Mock
│   └── tests/              # pytest 接口测试（CI 自动运行）
├── frontend/           # Vue3 + Vite + Element Plus
├── docs/               # 报告（六件套）、需求、分工、实验设计、AI 使用声明
└── .github/workflows/  # CI：后端测试 + 前端构建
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
export LLM_BASE_URL=https://open.bigmodel.cn/api/paas/v4   # 可选，OpenAI 兼容接口
```

### 前端（Node 18+）

```bash
cd frontend
npm install       # 或 pnpm install
npm run dev       # http://127.0.0.1:5173，已代理 /api 到 8000
```

### 测试

```bash
cd backend && pytest -v
```

## 协作规范

- **分支**：`main` 受保护语义，开发用 `feat/xxx`、`fix/xxx`、`docs/xxx` 分支，合并前互相 review
- **提交信息**：中文或英文均可，带类型前缀：`feat: 用户故事列表页`、`fix: 生成接口空指针`
- **任务认领**：见 [docs/任务分解.md](docs/任务分解.md)，按里程碑（M1~M4）推进
- **提交报告（项目报告模式）**：按老师敏捷报告模板提交系列文件，见 `docs/六件套/`（含市场调研与同类方案对比）；汇报 PPT 见 `docs/PPT/`

## 文档导航

| 文档 | 内容 |
|------|------|
| [docs/00-给队友的项目说明.md](docs/00-给队友的项目说明.md) | **队友先看这个**：项目是什么、看什么、商量什么 |
| [docs/成员B的任务清单.md](docs/成员B的任务清单.md) | **成员 B 任务清单**：需求→前端→建模→测试→论文，含验收标准 |
| [docs/01-需求分析.md](docs/01-需求分析.md) | 用例、功能/非功能需求（草稿，队友主笔） |
| [docs/02-分工与里程碑.md](docs/02-分工与里程碑.md) | 零依赖并行分工（各 50%）：两条独立纵线，仅论文合稿与 Pre 汇合 |
| [docs/03-实验设计.md](docs/03-实验设计.md) | 对比实验方案 |
| [docs/04-AI使用声明.md](docs/04-AI使用声明.md) | AI 辅助开发声明（课程要求） |
| [docs/05-生成效果演示.md](docs/05-生成效果演示.md) | GLM 真实生成效果记录（用例表 + Mermaid 图） |
| [docs/06-部署手册.md](docs/06-部署手册.md) | 从零跑起整个项目 |
| [docs/07-架构与接口设计.md](docs/07-架构与接口设计.md) | 架构图 + API 清单 |
| [docs/08-UML与数据库设计.md](docs/08-UML与数据库设计.md) | UML 类图/时序图/活动图 + ER 图 |
| [docs/09-前端黑盒测试记录.md](docs/09-前端黑盒测试记录.md) | 13 项页面黑盒测试和执行证据 |
| [docs/10-用户手册.md](docs/10-用户手册.md) | 安装、启动和完整使用步骤 |
| [docs/任务分解.md](docs/任务分解.md) | Issue 清单（含完成状态），按里程碑分组 |
| **docs/六件套/** | **提交报告（按敏捷报告模板）**：用户故事/产品功能设计（含市场调研对比）/数据库/接口/白盒黑盒测试/使用说明 |
| [docs/PPT/UseCasePilot-汇报PPT（终版）.pptx](docs/PPT/) | 团队汇报 PPT（成员/组长、分工 50:50、AI 声明）+ 演示视频 |

## 课程信息

- 课程：软件工程（IB010018）· 任课教师：王鑫
- 小组：李佳琪（202400202066，计科2班）+ 队友（待补充学号姓名）
- 截止：2026-12-31，提交 PDF（≤20M）+ 本仓库链接
