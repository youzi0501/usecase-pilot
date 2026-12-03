"""LLM 服务：测试用例生成与用例图渲染。

设计要点（论文 5.1 节素材）：
1. OpenAI 兼容协议（GLM / DeepSeek / OpenAI 均可），通过环境变量切换；
2. 提示词要求模型只输出 JSON，代码侧再做结构校验，解析失败返回空列表而不是崩溃；
3. 未配置 GLM_API_KEY 时降级为确定性 Mock，保证本地开发与 CI 无网关也能跑通。
"""
import json
import os
import re

API_KEY = os.getenv("GLM_API_KEY", "")
BASE_URL = os.getenv("LLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
MODEL = os.getenv("LLM_MODEL", "glm-4-flash")

PROMPT_TEMPLATE = """你是一名资深测试工程师。根据下面的用户故事，设计 {n} 条测试用例。
要求覆盖：正常流程、边界条件、异常输入各至少一条。只输出 JSON 数组，不要任何解释文字，
每个元素包含字段：title（用例标题）、preconditions（前置条件）、steps（步骤，用换行分隔的多行文本）、expected（预期结果）。

用户故事：{story}
"""

MOCK_CASES = [
    {
        "title": "正常流程-基础功能验证",
        "preconditions": "系统正常运行，用户已登录",
        "steps": "1. 进入对应功能页面\n2. 按用户故事描述执行主要操作\n3. 观察系统响应",
        "expected": "操作成功完成，页面反馈正确，数据保存成功",
    },
    {
        "title": "边界条件-极值输入",
        "preconditions": "系统正常运行，用户已登录",
        "steps": "1. 进入对应功能页面\n2. 输入允许范围内的边界值（最大/最小/空）\n3. 提交并观察",
        "expected": "边界值被正确处理，无崩溃，提示信息准确",
    },
    {
        "title": "异常输入-非法数据",
        "preconditions": "系统正常运行，用户已登录",
        "steps": "1. 进入对应功能页面\n2. 输入非法内容（超长文本/特殊字符/错误类型）\n3. 提交并观察",
        "expected": "系统校验并给出明确错误提示，不写入脏数据",
    },
]


def generate_test_cases(story_text: str, n: int = 3) -> list[dict]:
    """生成测试用例。无 Key 或调用/解析失败时返回 Mock，保证接口始终可用。"""
    if not API_KEY:
        return [dict(c) for c in MOCK_CASES[:n]]
    try:
        return _call_llm(story_text, n)
    except Exception:
        # 真实环境下的兜底策略：失败降级，接口不 500（论文 5.1 讨论点）
        return [dict(c) for c in MOCK_CASES[:n]]


def _call_llm(story_text: str, n: int) -> list[dict]:
    import httpx

    resp = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={
            "model": MODEL,
            "messages": [{"role": "user",
                          "content": PROMPT_TEMPLATE.format(n=n, story=story_text)}],
            "temperature": 0.2,
        },
        timeout=60,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return _parse_cases(content)


def _parse_cases(content: str) -> list[dict]:
    """从模型输出中提取 JSON 数组并校验必填字段"""
    m = re.search(r"\[.*\]", content, re.S)
    if not m:
        return []
    cases = json.loads(m.group(0))
    valid = []
    for c in cases:
        if all(k in c for k in ("title", "preconditions", "steps", "expected")):
            valid.append({k: str(c[k]) for k in
                          ("title", "preconditions", "steps", "expected")})
    return valid


def render_usecase_diagram(story_text: str) -> str:
    """由用户故事生成 Mermaid 用例图（flowchart 形式，前端 mermaid.js 渲染）。

    TODO: 接入 LLM 抽取参与者/用例名；当前给出固定骨架示例。
    """
    title = story_text.strip().splitlines()[0][:20] if story_text.strip() else "用户故事"
    return (
        "flowchart LR\n"
        "    U[用户] --> A[录入用户故事]\n"
        "    U --> B[查看测试用例]\n"
        f"    A --> C[AI生成: {title}...]\n"
        "    C --> B\n"
        "    B --> D[标记执行状态]\n"
    )
