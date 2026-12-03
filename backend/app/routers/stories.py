from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project, UserStory
from ..schemas import StoryCreate, StoryOut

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


@router.delete("/stories/{story_id}")
def delete_story(story_id: int, db: Session = Depends(get_db)):
    story = db.get(UserStory, story_id)
    if not story:
        raise HTTPException(status_code=404, detail="story not found")
    db.delete(story)
    db.commit()
    return {"deleted": story_id}
