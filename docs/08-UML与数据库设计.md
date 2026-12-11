# UML 建模与数据库设计

> 负责人：成员 B。本文档对应论文 4.2 和 4.3 节。

## 1. UML 类图

![UML 类图](图/02-UML类图.png)

系统以 `Project`、`UserStory`、`TestCase` 和 `GenerationLog` 为核心实体。`Project` 对 `UserStory` 为一对多，以项目作为需求管理的边界。`UserStory` 对 `TestCase` 为一对多，支持同一需求的多个测试场景。`UserStory` 对 `GenerationLog` 也为一对多，保留用例和图的每次生成过程。

`TestCase.category` 保存正常、边界或异常分类，`status` 保存用例执行状态，`source` 区分 AI 与人工来源，这三个字段同时支撑统计看板和论文对比实验。

## 2. AI 生成时序图

![AI 生成时序图](图/03-AI生成时序图.png)

用户在 Vue 前端触发生成后，前端调用 FastAPI 接口。后端从 SQLite 读取故事，根据提示词版本调用 LLM，解析和校验 JSON 结果，再将用例和生成日志一并保存。最终，前端在详情页显示结构化用例表。

## 3. 核心流程活动图

![核心流程活动图](图/04-核心流程活动图.png)

活动图展示了前端输入校验、LLM 调用、JSON 解析、降级策略、数据入库、结果展示和状态跟踪。当故事为空时，流程在前端终止；当外部 LLM 不可用时，后端通过 Mock 用例继续完成主流程。

## 4. 数据库 ER 图

![数据库 ER 图](图/05-数据库ER图.png)

| 数据表 | 主要用途 | 主键/外键 |
|---|---|---|
| `projects` | 保存项目名称、描述与创建时间 | `id` 为主键 |
| `user_stories` | 保存归属项目、故事编号与需求内容 | `id` 为主键，`project_id` 关联项目 |
| `test_cases` | 保存用例类别、步骤、预期结果、状态与来源 | `id` 为主键，`story_id` 关联故事 |
| `generation_logs` | 记录模型、提示词版本、耗时、条数和降级状态 | `id` 为主键，`story_id` 关联故事 |

三组关系均为 1:N：`projects.id` 对 `user_stories.project_id`，`user_stories.id` 对 `test_cases.story_id`，以及 `user_stories.id` 对 `generation_logs.story_id`。API 层在删除项目或故事时清理关联数据，防止孤立记录。
