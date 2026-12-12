"""LLM 服务单元测试：解析健壮性与提示词回归保护（不联网，全部离线可跑）"""
from app.services.llm import (MOCK_CASES, PROMPT_TEMPLATE, UC_MODEL_PROMPT,
                              FALLBACK_MODEL, _parse_cases, _parse_model,
                              extract_usecase_model, generate_test_cases,
                              model_to_mermaid)
from app.services.uml_svg import render_usecase_svg

VALID = """[
  {"title": "【正常】提交订单", "category": "normal", "preconditions": "已登录",
   "steps": "1. 加购\\n2. 提交", "expected": "下单成功"}
]"""

MODEL_JSON = ('{"actors": [{"name": "学生"}, {"name": "辅导员"}], '
              '"usecases": [{"name": "提交请假", "actor": "学生"}, '
              '{"name": "审批请假", "actor": "辅导员"}, '
              '{"name": "查看进度", "actor": "学生"}]}')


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
    assert meta["degraded"] is True and meta["prompt_version"] == "v3"


def test_parse_repairs_bare_quoted_values():
    # v3 实测缺陷：模型把含【】的 title 裸输出（无引号、全角逗号结尾），修复后应可解析
    bad = '[\n  {\n    "title": 【正常】借书到期提醒功能测试，\n    "category": "normal",\n' \
          '    "preconditions": "已借阅",\n    "steps": "1. 登录",\n    "expected": "收到提醒"\n  }\n]'
    cases = _parse_cases(bad)
    assert len(cases) == 1 and cases[0]["title"].startswith("【正常】")


def test_prompts_guard_against_regressions():
    # v2 修复点回归保护：边界定义必须存在；用例图改走结构化抽取
    assert "边界条件" in PROMPT_TEMPLATE and "空值" in PROMPT_TEMPLATE
    assert '"actors"' in UC_MODEL_PROMPT and '"usecases"' in UC_MODEL_PROMPT


def test_parse_model_valid_and_fixup():
    m = _parse_model("好的：\n" + MODEL_JSON)
    assert m and len(m["usecases"]) == 3
    assert m["usecases"][1]["actor"] == "辅导员"


def test_parse_model_rejects_bad():
    assert _parse_model("无JSON") is None
    assert _parse_model('{"actors": [], "usecases": []}') is None  # 无角色
    # 用例数量不足 3 拒绝（触发回退）
    assert _parse_model('{"actors":[{"name":"a"}],"usecases":[{"name":"x","actor":"a"}]}') is None
    # actor 名不在列表 → 回填第一个角色
    m = _parse_model('{"actors":[{"name":"学生"}],"usecases":['
                     '{"name":"a","actor":"学生"},{"name":"b","actor":"学生"},'
                     '{"name":"c","actor":"陌生人"}]}')
    assert m["usecases"][2]["actor"] == "学生"


def test_fallback_model_and_rendering():
    model, meta = extract_usecase_model("作为用户我希望测试回退")
    assert meta["degraded"] is True
    assert model["actors"][0]["name"] == FALLBACK_MODEL["actors"][0]["name"]
    mermaid = model_to_mermaid(model)
    assert mermaid.startswith("flowchart") and "([" in mermaid
    assert "subgraph" not in mermaid and "participant" not in mermaid


def test_svg_renderer_draws_standard_uml_shapes():
    svg = render_usecase_svg(_parse_model(MODEL_JSON))
    assert svg.startswith("<svg")
    for expect in ("<ellipse", "<circle", "系统", ">提交请假</text>", "</svg>"):
        assert expect in svg  # 椭圆用例 + 小人头部 + 系统边界标题
