"""LLM 服务：测试用例生成与用例图渲染（提示词 v2）。

设计要点（论文 5.1 节素材）：
1. OpenAI 兼容协议（GLM / DeepSeek / OpenAI 均可），通过环境变量切换；
2. v2 提示词修复了 v1 演示中发现的两类问题（docs/05-生成效果演示.md）：
   - 边界用例"换汤不换药"：显式给出边界条件的定义；
   - Mermaid 图形式不稳定：固定模板 + 两步约束，禁止 subgraph/participant；
3. JSON 结构校验 + 失败降级（无 Key / 调用失败 / 解析失败均返回 Mock），
   接口永不 5xx，保证演示与实验可进行；
4. 每次生成返回元信息（耗时、是否降级），由路由层写入 generation_logs 表，
   作为论文 6.4 实验的数据来源（模型、提示词版本、耗时、条数全程留痕）。
"""
import json
import os
import re

API_KEY = os.getenv("GLM_API_KEY", "")
BASE_URL = os.getenv("LLM_BASE_URL", "https://open.bigmodel.cn/api/paas/v4")
MODEL = os.getenv("LLM_MODEL", "glm-4-flash")
PROMPT_VERSION = "v2"

PROMPT_TEMPLATE = """你是资深测试工程师。根据下面的用户故事，设计 {n} 条测试用例，必须同时覆盖三类：
1. 正常流程：主成功场景；
2. 边界条件：输入取值范围的端点、空值、极值、临界组合（注意：边界不是把正常流程重写一遍，要改变输入的取值本身）；
3. 异常输入：非法类型、缺失必填项、越权操作等。
只输出 JSON 数组，不要任何解释文字。每个元素包含字段：
title（以【正常】【边界】或【异常】开头的用例标题）、category（normal/boundary/exception）、preconditions（前置条件）、steps（步骤，用换行分隔）、expected（预期结果）。

用户故事：{story}
"""

MERMAID_PROMPT = """根据用户故事生成 UML 用例图的 Mermaid 代码。严格遵循下面的模板形式，禁止使用 subgraph、participant、note：
flowchart LR
    用户[用户]
    用户 --> UC1([用例名1])
    用户 --> UC2([用例名2])
要求：角色 1~2 个（方框 [ ]），用例 3~6 个（体育场形 ([ ])），箭头一律从角色指向用例；只输出 mermaid 代码本身，不要代码块标记和解释。

用户故事：{story}
"""

MOCK_CASES = [
    {
        "title": "【正常】基础功能验证",
        "category": "normal",
        "preconditions": "系统正常运行，用户已登录",
        "steps": "1. 进入对应功能页面\n2. 按用户故事描述执行主要操作\n3. 观察系统响应",
        "expected": "操作成功完成，页面反馈正确，数据保存成功",
    },
    {
        "title": "【边界】极值输入",
        "category": "boundary",
        "preconditions": "系统正常运行，用户已登录",
        "steps": "1. 进入对应功能页面\n2. 输入允许范围内的边界值（最大值/最小值/空值）\n3. 提交并观察",
        "expected": "边界值被正确处理，无崩溃，提示信息准确",
    },
    {
        "title": "【异常】非法数据提交",
        "category": "exception",
        "preconditions": "系统正常运行，用户已登录",
        "steps": "1. 进入对应功能页面\n2. 输入非法内容（超长文本/特殊字符/错误类型/漏填必填项）\n3. 提交并观察",
        "expected": "系统校验并给出明确错误提示，不写入脏数据",
    },
]


def generate_test_cases(story_text: str, n: int = 4) -> tuple[list[dict], dict]:
    """生成测试用例。返回 (用例列表, 元信息)。

    元信息：latency_ms（耗时毫秒）、degraded（是否降级）、prompt_version、model。
    无 Key 或调用/解析失败时降级为 Mock，保证接口始终可用（论文 5.1 讨论点）。
    """
    import time

    t0 = time.time()
    meta = {"model": MODEL, "prompt_version": PROMPT_VERSION}
    if not API_KEY:
        meta["degraded"] = True
        meta["latency_ms"] = 0
        return [dict(c) for c in MOCK_CASES[:n]], meta
    try:
        cases = _call_llm(PROMPT_TEMPLATE.format(n=n, story=story_text))
        meta["degraded"] = not cases
        if not cases:
            cases = [dict(c) for c in MOCK_CASES[:n]]
    except Exception:
        cases = [dict(c) for c in MOCK_CASES[:n]]
        meta["degraded"] = True
    meta["latency_ms"] = int((time.time() - t0) * 1000)
    return cases, meta


def _call_llm(prompt: str) -> list[dict]:
    import httpx

    resp = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={"model": MODEL,
              "messages": [{"role": "user", "content": prompt}],
              "temperature": 0.2},
        timeout=60,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return _parse_cases(content)


def _parse_cases(content: str) -> list[dict]:
    """从模型输出中提取 JSON 数组并校验必填字段，容忍前后缀解释文字与代码块标记"""
    m = re.search(r"\[.*\]", content, re.S)
    if not m:
        return []
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    valid = []
    for c in data:
        if not isinstance(c, dict):
            continue
        if all(k in c for k in ("title", "preconditions", "steps", "expected")):
            valid.append({
                "title": str(c["title"]),
                "category": str(c.get("category", "normal")),
                "preconditions": str(c["preconditions"]),
                "steps": str(c["steps"]),
                "expected": str(c["expected"]),
            })
    return valid


def render_usecase_diagram(story_text: str) -> tuple[str, dict]:
    """由用户故事生成 Mermaid 用例图，返回 (mermaid 代码, 元信息)。

    LLM 输出需以 flowchart 开头且不含 subgraph/participant，否则回退固定模板。
    """
    import time

    meta = {"model": MODEL, "prompt_version": PROMPT_VERSION, "degraded": True,
            "latency_ms": 0}
    if API_KEY:
        t0 = time.time()
        try:
            content = _chat(MERMAID_PROMPT.format(story=story_text))
            m = re.search(r"(flowchart[\s\S]*?)(?:```|$)", content)
            code = m.group(1).strip() if m else ""
            meta["latency_ms"] = int((time.time() - t0) * 1000)
            if code.startswith("flowchart") and "subgraph" not in code \
                    and "participant" not in code:
                meta["degraded"] = False
                return code, meta
        except Exception:
            pass
    return _fallback_diagram(story_text), meta


def _chat(prompt: str) -> str:
    import httpx

    resp = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={"model": MODEL,
              "messages": [{"role": "user", "content": prompt}],
              "temperature": 0.2},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def _fallback_diagram(story_text: str) -> str:
    title = story_text.strip().splitlines()[0][:20] if story_text.strip() else "用户故事"
    return (
        "flowchart LR\n"
        "    用户[用户]\n"
        f"    用户 --> UC1([录入需求: {title}])\n"
        "    用户 --> UC2([AI生成测试用例])\n"
        "    用户 --> UC3([标记执行状态])\n"
        "    用户 --> UC4([查看统计与导出])\n"
    )
