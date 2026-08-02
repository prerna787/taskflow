"""
Pydantic request/response models.

Task schemas include:
  - a Field constraint: `priority` restricted to the closed literal set
    "low" / "medium" / "high" (matches the DB CheckConstraint).
  - a custom validator: rejects a blank/whitespace-only `title`.
"""
from typing import Optional, Literal
from pydantic import BaseModel, Field, field_validator, ConfigDict

Priority = Literal["low", "medium", "high"]


# ---------- Users ----------
class UserCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str


# ---------- Projects ----------
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1)
    owner_id: int


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    owner_id: int


# ---------- Tasks ----------
class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = None
    priority: Priority = "medium"
    due_date: Optional[str] = None
    status: Optional[str] = "todo"
    project_id: int

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("title must not be blank")
        return stripped


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=300)
    description: Optional[str] = None
    priority: Optional[Priority] = None
    due_date: Optional[str] = None
    status: Optional[str] = None
    project_id: Optional[int] = None

    @field_validator("title")
    @classmethod
    def title_must_not_be_blank(cls, v):
        if v is None:
            return v
        stripped = v.strip()
        if not stripped:
            raise ValueError("title must not be blank")
        return stripped


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    description: Optional[str] = None
    priority: Priority
    due_date: Optional[str] = None
    status: str
    project_id: int


# ---------- Stats ----------
class ProjectStats(BaseModel):
    project_id: int
    project_name: str
    total_tasks: int
    by_status: dict


# ---------- Quick-add (Section 3) ----------
class QuickAddRequest(BaseModel):
    description: str = Field(..., min_length=1)
    project_id: int
