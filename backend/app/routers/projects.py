from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import GenerationLog, Project, TestCase, UserStory
from ..schemas import ProjectCreate, ProjectOut

router = APIRouter()


@router.post("/projects", response_model=ProjectOut)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    project = Project(name=payload.name, description=payload.description)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.id.desc()).all()


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="project not found")
    return project


@router.delete("/projects/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    """删除项目并级联删除其故事、用例与生成日志"""
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="project not found")
    story_ids = [s.id for s in db.query(UserStory.id)
                 .filter(UserStory.project_id == project_id).all()]
    if story_ids:
        db.query(TestCase).filter(TestCase.story_id.in_(story_ids)).delete(synchronize_session=False)
        db.query(GenerationLog).filter(GenerationLog.story_id.in_(story_ids)).delete(synchronize_session=False)
        db.query(UserStory).filter(UserStory.id.in_(story_ids)).delete(synchronize_session=False)
    db.delete(project)
    db.commit()
    return {"deleted": project_id}
