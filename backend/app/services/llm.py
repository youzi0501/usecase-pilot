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
PROMPT_VERSION = "v3"

PROMPT_TEMPLATE = """你是资深测试工程师。根据下面的用户故事，设计 {n} 条测试用例，必须同时覆盖三类：
1. 正常流程：主成功场景；
2. 边界条件：输入取值范围的端点、空值、极值、临界组合（注意：边界不是把正常流程重写一遍，要改变输入的取值本身）；
3. 异常输入：非法类型、缺失必填项、越权操作等。
只输出 JSON 数组，不要任何解释文字。所有字符串值必须用英文双引号包裹（包括含【】的标题）。
输出格式示例（严格遵守此结构）：
[{{"title": "【正常】提交订单成功", "category": "normal", "preconditions": "用户已登录且购物车非空", "steps": "1. 进入购物车\\n2. 点击结算\\n3. 确认支付", "expected": "下单成功，跳转订单页"}}]
每个元素字段：title、category（normal/boundary/exception）、preconditions、steps、expected。

用户故事：{story}
"""

UC_MODEL_PROMPT = """你是软件工程助教。从用户故事中抽取 UML 用例图要素。只输出 JSON，不要解释，格式：
{{"actors": [{{"name": "角色名"}}], "usecases": [{{"name": "用例名", "actor": "角色名"}}]}}
要求：角色 1~2 个；用例 3~6 个，每个用例名不超过 8 个字，actor 必须是 actors 里出现过的角色名。

用户故事：{story}
"""

FALLBACK_MODEL = {
    "actors": [{"name": "用户"}],
    "usecases": [
        {"name": "录入需求", "actor": "用户"},
        {"name": "AI生成用例", "actor": "用户"},
        {"name": "标记状态", "actor": "用户"},
        {"name": "统计导出", "actor": "用户"},
    ],
}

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


def _http_kwargs() -> dict:
    """LLM 请求的网络配置（论文 5.1 素材：可移植性设计）。

    - 默认直连（trust_env=False）：不读系统/环境代理，避免系统代理 MITM 证书导致
      CERTIFICATE_VERIFY_FAILED；国内端点（GLM 等）无需代理。
    - 证书用 certifi（显式指定，便携版 Python 可能没有系统根证书）。
    - 需要走代理的网络（如访问 OpenAI）：设环境变量 LLM_PROXY=http://127.0.0.1:7890。
    """
    kw = {'timeout': 60, 'trust_env': False}
    try:
        import certifi
        kw['verify'] = certifi.where()
    except ImportError:
        pass
    if os.getenv('LLM_PROXY'):
        kw['proxy'] = os.getenv('LLM_PROXY')
    return kw


def _call_llm(prompt: str) -> list[dict]:
    import httpx

    resp = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={"model": MODEL,
              "messages": [{"role": "user", "content": prompt}],
              "temperature": 0.2},
        **_http_kwargs(),
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    return _parse_cases(content)


def _repair_json(text: str) -> str:
    """给未加引号的字符串值补引号（模型常见缺陷：含【】的 title 值裸输出，分隔符甚至是全角逗号）。
    仅在 json.loads 失败后兜底调用。"""
    def fix(m):
        val = m.group(2).strip().rstrip('，,')
        term = m.group(3)
        sep = term if (',' in term or '}' in term) else ','
        return m.group(1) + '"' + val + '"' + sep
    return re.sub(
        r'("[^"]+"\s*:\s*)([^\s"\[\]{}\n,][^",}\n]*?)(\s*[,\}]|\s*\n)',
        fix, text)


def _parse_cases(content: str) -> list[dict]:
    """从模型输出中提取 JSON 数组并校验必填字段，容忍前后缀解释文字与代码块标记与裸字符串值"""
    m = re.search(r"\[.*\]", content, re.S)
    if not m:
        return []
    raw = m.group(0)
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        try:
            data = json.loads(_repair_json(raw))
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
    """由用户故事生成用例图。返回 (mermaid 代码, 元信息)。

    v2 设计：LLM 只负责抽取结构化模型（actors/usecases JSON），
    mermaid 与 SVG 由代码确定性渲染——根治 v1 演示中"图形式不稳定"问题（docs/05）。
    """
    model, meta = extract_usecase_model(story_text)
    return model_to_mermaid(model), meta


def extract_usecase_model(story_text: str) -> tuple[dict, dict]:
    """抽取用例图结构化模型。无 Key / 调用失败 / 解析失败回退固定模型。"""
    import time

    meta = {"model": MODEL, "prompt_version": PROMPT_VERSION, "degraded": True,
            "latency_ms": 0}
    if API_KEY:
        t0 = time.time()
        try:
            content = _chat(UC_MODEL_PROMPT.format(story=story_text))
            model = _parse_model(content)
            meta["latency_ms"] = int((time.time() - t0) * 1000)
            if model:
                meta["degraded"] = False
                return model, meta
        except Exception:
            pass
    return json.loads(json.dumps(FALLBACK_MODEL)), meta


def _parse_model(content: str) -> dict | None:
    """解析 {"actors":[...], "usecases":[...]}，校验字段与 actor 引用"""
    m = re.search(r"\{.*\}", content, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    actors = [str(a["name"])[:8] for a in data.get("actors", []) if isinstance(a, dict) and a.get("name")]
    if not actors:
        return None
    names = set(actors)
    usecases = []
    for u in data.get("usecases", []):
        if not isinstance(u, dict) or not u.get("name"):
            continue
        actor = str(u.get("actor", actors[0]))[:8]
        if actor not in names:
            actor = actors[0]
        usecases.append({"name": str(u["name"])[:14], "actor": actor})
    if not 3 <= len(usecases) <= 8:
        return None
    return {"actors": [{"name": a} for a in actors[:2]],
            "usecases": usecases[:6]}


def model_to_mermaid(model: dict) -> str:
    """结构化模型 → mermaid 代码（前端 mermaid.js 渲染用）"""
    lines = ["flowchart LR"]
    ids = {}
    for a in model["actors"]:
        aid = f"A{len(ids)}"
        ids[a["name"]] = aid
        lines.append(f"    {aid}[{a['name']}]")
    for i, uc in enumerate(model["usecases"], 1):
        aid = ids.get(uc["actor"], "A0")
        lines.append(f"    {aid} --> UC{i}([{uc['name']}])")
    return "\n".join(lines) + "\n"


def _chat(prompt: str) -> str:
    import httpx

    resp = httpx.post(
        f"{BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {API_KEY}"},
        json={"model": MODEL,
              "messages": [{"role": "user", "content": prompt}],
              "temperature": 0.2},
        **_http_kwargs(),
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]
