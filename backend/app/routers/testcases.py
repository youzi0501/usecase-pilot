from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import TestCase, UserStory
from ..schemas import TestCaseOut, TestCaseStatusUpdate

router = APIRouter()


@router.get("/stories/{story_id}/testcases", response_model=list[TestCaseOut])
def list_testcases(story_id: int, db: Session = Depends(get_db)):
    if not db.get(UserStory, story_id):
        raise HTTPException(status_code=404, detail="story not found")
    return db.query(TestCase).filter(TestCase.story_id == story_id).all()


@router.patch("/testcases/{case_id}/status", response_model=TestCaseOut)
def update_status(case_id: int, payload: TestCaseStatusUpdate,
                  db: Session = Depends(get_db)):
    case = db.get(TestCase, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="testcase not found")
    case.status = payload.status
    db.commit()
    db.refresh(case)
    return case


@router.get("/projects/{project_id}/statistics")
def statistics(project_id: int, db: Session = Depends(get_db)):
    """用例执行统计（看板/导出用，论文测试结果图表的数据来源）"""
    rows = (db.query(UserStory, TestCase)
            .join(TestCase, TestCase.story_id == UserStory.id)
            .filter(UserStory.project_id == project_id).all())
    by_status: dict[str, int] = {}
    by_source: dict[str, int] = {}
    by_category: dict[str, int] = {}
    for _, case in rows:
        by_status[case.status] = by_status.get(case.status, 0) + 1
        by_source[case.source] = by_source.get(case.source, 0) + 1
        by_category[case.category] = by_category.get(case.category, 0) + 1
    return {"total": len(rows), "by_status": by_status,
            "by_source": by_source, "by_category": by_category}
