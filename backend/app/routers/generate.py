from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import TestCase, UserStory
from ..schemas import TestCaseOut
from ..services.llm import generate_test_cases, render_usecase_diagram

router = APIRouter()


@router.post("/generate/story/{story_id}", response_model=list[TestCaseOut])
def generate_for_story(story_id: int, db: Session = Depends(get_db)):
    """对单条用户故事生成测试用例（无 API Key 时自动降级为 Mock，保证可运行）"""
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")

    cases = generate_test_cases(story.content)
    saved = []
    for c in cases:
        case = TestCase(story_id=story.id, source="ai", **c)
        db.add(case)
        saved.append(case)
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
    return {"story_id": story.id, "mermaid": render_usecase_diagram(story.content)}
