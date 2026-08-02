"""
SQLAlchemy ORM models for TaskFlow's three core tables:

    users (1) ----< projects (1) ----< tasks

- users.email is UNIQUE + NOT NULL
- projects.owner_id is a FOREIGN KEY -> users.id
- tasks.project_id is a FOREIGN KEY -> projects.id
- tasks.priority is restricted to the closed set low/medium/high via a
  SQLAlchemy CheckConstraint (enforced at the DB layer) AND a Pydantic
  Literal/Field constraint (enforced at the API layer, see schemas.py).
- tasks.due_date is stored as plain TEXT (nullable) because it must hold
  either a manually entered date OR a raw AI-parsed phrase like
  "next friday" (see Section 3's quick-add parser).
"""
from sqlalchemy import (
    Column, Integer, String, Text, ForeignKey, CheckConstraint
)
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)

    projects = relationship(
        "Project", back_populates="owner", cascade="all, delete-orphan"
    )


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", back_populates="projects")
    tasks = relationship(
        "Task", back_populates="project", cascade="all, delete-orphan"
    )


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        CheckConstraint(
            "priority in ('low', 'medium', 'high')", name="ck_tasks_priority"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=True)
    priority = Column(String(10), nullable=False, default="medium")
    # Nullable, plain TEXT on purpose: holds either a real date string
    # ("2026-08-10") or a raw AI-parsed phrase ("next friday").
    due_date = Column(String(100), nullable=True)
    status = Column(String(20), nullable=False, default="todo")
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)

    project = relationship("Project", back_populates="tasks")
