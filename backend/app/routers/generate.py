from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import GenerationLog, TestCase, UserStory
from ..schemas import TestCaseOut
from ..services.llm import generate_test_cases, render_usecase_diagram

router = APIRouter()


@router.post("/generate/story/{story_id}", response_model=list[TestCaseOut])
def generate_for_story(story_id: int, db: Session = Depends(get_db)):
    """对单条用户故事生成测试用例（无 API Key 时自动降级为 Mock，保证可运行）。

    每次生成写入 generation_logs：模型、提示词版本、耗时、条数、是否降级，
    作为论文 6.4 实验（AI vs 人工）的留痕数据。
    """
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")

    cases_data, meta = generate_test_cases(story.content)
    saved = []
    for c in cases_data:
        case = TestCase(story_id=story.id, source="ai", **c)
        db.add(case)
        saved.append(case)
    db.add(GenerationLog(story_id=story.id, kind="cases", model=meta["model"],
                         prompt_version=meta["prompt_version"],
                         latency_ms=meta["latency_ms"], case_count=len(saved),
                         degraded=int(meta["degraded"])))
    db.commit()
    for case in saved:
        db.refresh(case)
    return saved


@router.get("/generate/story/{story_id}/usecase-diagram")
def usecase_diagram(story_id: int, db: Session = Depends(get_db)):
    """返回 Mermaid 用例图代码，前端直接渲染"""
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")
    mermaid, meta = render_usecase_diagram(story.content)
    db.add(GenerationLog(story_id=story.id, kind="diagram", model=meta["model"],
                         prompt_version=meta["prompt_version"],
                         latency_ms=meta["latency_ms"],
                         degraded=int(meta["degraded"])))
    db.commit()
    return {"story_id": story.id, "mermaid": mermaid, "degraded": meta["degraded"]}


@router.get("/stories/{story_id}/generation-logs")
def generation_logs(story_id: int, db: Session = Depends(get_db)):
    """查看某故事的生成留痕（论文 6.4 实验数据来源，可直接截图）"""
    logs = (db.query(GenerationLog)
            .filter(GenerationLog.story_id == story_id)
            .order_by(GenerationLog.id.desc()).all())
    return [{"id": g.id, "kind": g.kind, "model": g.model,
             "prompt_version": g.prompt_version, "latency_ms": g.latency_ms,
             "case_count": g.case_count, "degraded": bool(g.degraded),
             "created_at": g.created_at} for g in logs]
