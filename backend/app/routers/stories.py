from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project, TestCase, UserStory
from ..schemas import StoryCreate, StoryOut, StoryUpdate

router = APIRouter()


@router.post("/stories", response_model=StoryOut)
def create_story(payload: StoryCreate, db: Session = Depends(get_db)):
    if not db.get(Project, payload.project_id):
        raise HTTPException(status_code=404, detail="project not found")
    story = UserStory(project_id=payload.project_id,
                      code=payload.code, content=payload.content)
    db.add(story)
    db.commit()
    db.refresh(story)
    return story


@router.get("/projects/{project_id}/stories", response_model=list[StoryOut])
def list_stories(project_id: int, db: Session = Depends(get_db)):
    return db.query(UserStory).filter(UserStory.project_id == project_id).all()


@router.put("/stories/{story_id}", response_model=StoryOut)
def update_story(story_id: int, payload: StoryUpdate, db: Session = Depends(get_db)):
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")
    if payload.content is not None:
        story.content = payload.content
    if payload.code is not None:
        story.code = payload.code
    db.commit()
    db.refresh(story)
    return story


@router.delete("/stories/{story_id}")
def delete_story(story_id: int, db: Session = Depends(get_db)):
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")
    db.query(TestCase).filter(TestCase.story_id == story_id).delete()
    db.delete(story)
    db.commit()
    return {"deleted": story_id}


@router.get("/stories/{story_id}/export/markdown")
def export_markdown(story_id: int, db: Session = Depends(get_db)):
    """导出单条故事及其全部测试用例为 Markdown（FR-07，Excel 导出列为非目标）"""
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")
    cases = db.query(TestCase).filter(TestCase.story_id == story_id).all()

    lines = [f"# {story.code} 测试用例表", "",
             f"**用户故事**：{story.content}", "",
             "| # | 类别 | 用例标题 | 前置条件 | 测试步骤 | 预期结果 | 状态 | 来源 |",
             "|---|---|---|---|---|---|---|---|"]
    for i, c in enumerate(cases, 1):
        steps = "<br>".join(s.strip() for s in c.steps.splitlines() if s.strip())
        lines.append(f"| {i} | {c.category} | {c.title} | {c.preconditions} "
                     f"| {steps} | {c.expected} | {c.status} | {c.source} |")
    md = "\n".join(lines) + "\n"
    return Response(content=md.encode("utf-8"), media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition":
                             f'attachment; filename="story_{story_id}_cases.md"'})
