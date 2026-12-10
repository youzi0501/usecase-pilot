from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _mk_project(name="demo"):
    return client.post("/api/projects", json={"name": name}).json()["id"]


def _mk_story(pid, content="作为学生，我希望录入用户故事，以便生成测试用例", code="US-001"):
    r = client.post("/api/stories", json={"project_id": pid, "code": code, "content": content})
    assert r.status_code == 200
    return r.json()["id"]


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_project_story_generate_flow():
    # 建项目 → 建故事 → 生成用例（Mock 降级）→ 标记状态 → 统计
    pid = _mk_project()
    sid = _mk_story(pid)

    r = client.post(f"/api/generate/story/{sid}")
    assert r.status_code == 200
    cases = r.json()
    assert len(cases) >= 1 and cases[0]["source"] == "ai"
    assert cases[0]["category"] in ("normal", "boundary", "exception")

    r = client.patch(f"/api/testcases/{cases[0]['id']}/status",
                     json={"status": "passed"})
    assert r.json()["status"] == "passed"

    stat = client.get(f"/api/projects/{pid}/statistics").json()
    assert stat["total"] == len(cases)
    assert stat["by_status"].get("passed") == 1
    assert "by_category" in stat


def test_generation_logs_recorded():
    pid = _mk_project("log-check")
    sid = _mk_story(pid, content="作为用户我希望导出用例表")
    client.post(f"/api/generate/story/{sid}")
    client.get(f"/api/generate/story/{sid}/usecase-diagram")
    logs = client.get(f"/api/stories/{sid}/generation-logs").json()
    kinds = {g["kind"] for g in logs}
    assert kinds == {"cases", "diagram"}
    cases_log = next(g for g in logs if g["kind"] == "cases")
    assert cases_log["case_count"] >= 1
    assert cases_log["prompt_version"]  # 留痕字段非空


def test_usecase_diagram_shape():
    pid = _mk_project("p2")
    sid = _mk_story(pid, content="作为用户我希望查看统计")
    r = client.get(f"/api/generate/story/{sid}/usecase-diagram")
    assert r.status_code == 200
    body = r.json()
    assert body["mermaid"].startswith("flowchart")
    assert "subgraph" not in body["mermaid"] and "participant" not in body["mermaid"]
    assert "([" in body["mermaid"]
    # 标准 UML 风格 SVG：小人 + 椭圆 + 系统边界
    assert body["svg"].startswith("<svg") and "<ellipse" in body["svg"]


def test_export_markdown():
    pid = _mk_project("export")
    sid = _mk_story(pid, content="作为读者我希望借书到期收到提醒，以免逾期罚款")
    client.post(f"/api/generate/story/{sid}")
    r = client.get(f"/api/stories/{sid}/export/markdown")
    assert r.status_code == 200
    body = r.text
    assert "用户故事" in body and "测试用例表" in body
    assert "【" in body  # v2 标题带类别前缀


def test_story_update_and_delete():
    pid = _mk_project("upd")
    sid = _mk_story(pid)
    r = client.put(f"/api/stories/{sid}", json={"content": "更新后的故事内容"})
    assert r.status_code == 200 and r.json()["content"] == "更新后的故事内容"
    assert client.delete(f"/api/stories/{sid}").status_code == 200
    assert client.get(f"/api/projects/{pid}/stories").json() == []


def test_delete_project_cascade():
    pid = _mk_project("cascade")
    sid = _mk_story(pid)
    client.post(f"/api/generate/story/{sid}")
    assert client.delete(f"/api/projects/{pid}").status_code == 200
    assert client.get(f"/api/projects/{pid}").status_code == 404
    assert client.get(f"/api/stories/{sid}/testcases").status_code == 404


def test_story_requires_project():
    r = client.post("/api/stories", json={"project_id": 99999, "content": "x"})
    assert r.status_code == 404
