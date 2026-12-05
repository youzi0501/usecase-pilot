from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(max_length=100)
    description: str = ""


class ProjectOut(BaseModel):
    id: int
    name: str
    description: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class StoryCreate(BaseModel):
    project_id: int
    code: str = "US-001"
    content: str = Field(min_length=1)


class StoryUpdate(BaseModel):
    content: Optional[str] = Field(default=None, min_length=1)
    code: Optional[str] = None


class StoryOut(BaseModel):
    id: int
    project_id: int
    code: str
    content: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TestCaseOut(BaseModel):
    id: int
    story_id: int
    title: str
    category: str
    preconditions: str
    steps: str
    expected: str
    status: str
    source: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class TestCaseStatusUpdate(BaseModel):
    status: Literal["todo", "passed", "failed", "blocked"]
