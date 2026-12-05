"""LLM 服务单元测试：解析健壮性与提示词回归保护（不联网，全部离线可跑）"""
from app.services.llm import (MERMAID_PROMPT, MOCK_CASES, PROMPT_TEMPLATE,
                              _parse_cases, generate_test_cases,
                              render_usecase_diagram)

VALID = """[
  {"title": "【正常】提交订单", "category": "normal", "preconditions": "已登录",
   "steps": "1. 加购\\n2. 提交", "expected": "下单成功"}
]"""


def test_parse_clean_json():
    cases = _parse_cases(VALID)
    assert len(cases) == 1 and cases[0]["category"] == "normal"


def test_parse_tolerates_prose_and_code_fence():
    content = "好的，以下是测试用例：\n```json\n" + VALID + "\n```\n希望有帮助"
    assert len(_parse_cases(content)) == 1


def test_parse_rejects_garbage():
    assert _parse_cases("抱歉，我无法处理该请求") == []
    assert _parse_cases('{"title": "不是数组"}') == []
    assert _parse_cases("[{\"foo\": 1}]") == []  # 缺必填字段


def test_parse_fills_missing_category():
    cases = _parse_cases('[{"title":"t","preconditions":"p","steps":"s","expected":"e"}]')
    assert cases[0]["category"] == "normal"


def test_mock_generation_meta():
    cases, meta = generate_test_cases("作为用户我希望……")
    assert len(cases) == len(MOCK_CASES)
    assert meta["degraded"] is True and meta["prompt_version"] == "v2"


def test_prompts_guard_against_regressions():
    # v2 修复点回归保护：边界定义必须存在；mermaid 模板必须禁止 subgraph/participant
    assert "边界条件" in PROMPT_TEMPLATE and "空值" in PROMPT_TEMPLATE
    assert "subgraph" in MERMAID_PROMPT and "participant" in MERMAID_PROMPT


def test_fallback_diagram_is_valid_usecase_shape():
    code, meta = render_usecase_diagram("作为用户我希望测试回退")
    assert code.startswith("flowchart") and "([" in code
    assert meta["degraded"] is True
