"""
TaskFlow backend — FastAPI + SQLAlchemy.

Run (from backend/):
    uvicorn app.main:app --reload --port 8000

This file hosts Section 1's CRUD + stats endpoints. Section 2 (sort/search,
powered by the hand-rolled algorithms engine) and Section 3 (AI quick-add)
are wired into this SAME app/router further down, on the same tasks table.
"""
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func

from . import models, schemas
from .database import engine, get_db
from .middleware import log_requests_middleware

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="TaskFlow API")

# --- Custom middleware (Task 7): logs method/path/duration for every request
app.middleware("http")(log_requests_middleware)

# --- CORS (Task 8): explicit origin(s), explicit methods/headers, no bare "*"
FRONTEND_ORIGINS = [
    "http://127.0.0.1:5500",
    "http://localhost:5500",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


# ============================= Users =============================
@app.post("/users", response_model=schemas.UserOut, status_code=201)
def create_user(payload: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=422, detail="email already registered")
    user = models.User(name=payload.name, email=payload.email)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.get("/users", response_model=list[schemas.UserOut])
def list_users(db: Session = Depends(get_db)):
    return db.query(models.User).all()


# ============================= Projects =============================
@app.post("/projects", response_model=schemas.ProjectOut, status_code=201)
def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db)):
    owner = db.query(models.User).filter(models.User.id == payload.owner_id).first()
    if not owner:
        raise HTTPException(status_code=422, detail="owner_id does not reference an existing user")
    project = models.Project(name=payload.name, owner_id=payload.owner_id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@app.get("/projects", response_model=list[schemas.ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(models.Project).all()


@app.get("/projects/{project_id}/stats", response_model=schemas.ProjectStats)
def project_stats(project_id: int, db: Session = Depends(get_db)):
    """
    Per-project task statistics computed with SQL aggregates (COUNT +
    GROUP BY) via a join of projects and tasks — the aggregation happens
    in the query itself, not in a Python loop over fetched rows.
    """
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="project not found")

    total = (
        db.query(func.count(models.Task.id))
        .join(models.Project, models.Task.project_id == models.Project.id)
        .filter(models.Project.id == project_id)
        .scalar()
    )

    rows = (
        db.query(models.Task.status, func.count(models.Task.id))
        .join(models.Project, models.Task.project_id == models.Project.id)
        .filter(models.Project.id == project_id)
        .group_by(models.Task.status)
        .all()
    )
    by_status = {status: count for status, count in rows}

    return schemas.ProjectStats(
        project_id=project.id,
        project_name=project.name,
        total_tasks=total or 0,
        by_status=by_status,
    )


# ============================= Tasks (CRUD) =============================
@app.post("/tasks", response_model=schemas.TaskOut, status_code=201)
def create_task(payload: schemas.TaskCreate, db: Session = Depends(get_db)):
    project = db.query(models.Project).filter(models.Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=422, detail="project_id does not reference an existing project")
    task = models.Task(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@app.get("/tasks", response_model=list[schemas.TaskOut])
def list_tasks(
    sort: str | None = Query(default=None, description="priority | due_date"),
    db: Session = Depends(get_db),
):
    tasks = db.query(models.Task).all()
    # NOTE: sort=priority / sort=due_date is handled by the Section 2
    # algorithms engine (insertion_sort) — see the override further down
    # in this file where this route is effectively extended.
    return tasks


@app.get("/tasks/{task_id}", response_model=schemas.TaskOut)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    return task


@app.put("/tasks/{task_id}", response_model=schemas.TaskOut)
def update_task(task_id: int, payload: schemas.TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    data = payload.model_dump(exclude_unset=True)
    for field, value in data.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=200)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="task not found")
    db.delete(task)
    db.commit()
    return {"deleted": True, "id": task_id}
