from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_project_story_generate_flow():
    # 建项目 → 建故事 → 生成用例（Mock 降级）→ 标记状态 → 统计
    pid = client.post("/api/projects",
                      json={"name": "demo", "description": "测试项目"}).json()["id"]

    r = client.post("/api/stories", json={
        "project_id": pid, "code": "US-001",
        "content": "作为学生，我希望录入用户故事，以便生成测试用例"})
    assert r.status_code == 200
    sid = r.json()["id"]

    r = client.post(f"/api/generate/story/{sid}")
    assert r.status_code == 200
    cases = r.json()
    assert len(cases) >= 1 and cases[0]["source"] == "ai"

    r = client.patch(f"/api/testcases/{cases[0]['id']}/status",
                     json={"status": "passed"})
    assert r.json()["status"] == "passed"

    stat = client.get(f"/api/projects/{pid}/statistics").json()
    assert stat["total"] == len(cases)
    assert stat["by_status"].get("passed") == 1


def test_usecase_diagram_returns_mermaid():
    pid = client.post("/api/projects", json={"name": "p2"}).json()["id"]
    sid = client.post("/api/stories", json={
        "project_id": pid, "content": "作为用户我希望导出用例表"}).json()["id"]
    r = client.get(f"/api/generate/story/{sid}/usecase-diagram")
    assert r.status_code == 200
    assert r.json()["mermaid"].startswith("flowchart")


def test_story_requires_project():
    r = client.post("/api/stories", json={"project_id": 99999, "content": "x"})
    assert r.status_code == 404
