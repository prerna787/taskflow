"""
seed.py — populate TaskFlow's real database with one user, one project,
and N tasks (title/priority/due_date), reusing the actual SQLAlchemy
models/session from backend/app.

Usage (from repo root, with the backend's venv active):
    python3 seed.py 10
    python3 seed.py 500
    python3 seed.py 3000
"""
import random
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from app.database import SessionLocal, engine  # noqa: E402
from app import models  # noqa: E402

models.Base.metadata.create_all(bind=engine)

PRIORITIES = ["low", "medium", "high"]
DUE_DATE_HINTS = [None, "today", "tomorrow", "next week", "next friday", "2026-09-01"]
VERBS = ["Fix", "Restock", "Inspect", "Calibrate", "Replace", "Audit", "Reboot", "Repair", "Clean", "Update"]
NOUNS = [
    "conveyor belt", "freezer sensor", "barcode scanner", "picking bin",
    "delivery bike", "handheld scanner", "cold storage unit", "POS terminal",
    "packing station", "inventory feed",
]


def make_title(i: int) -> str:
    return f"{random.choice(VERBS)} {random.choice(NOUNS)} #{i}"


def seed(n: int):
    db = SessionLocal()
    try:
        user = models.User(name="Seed Bot", email=f"seedbot+{n}@blinkit.local")
        db.add(user)
        db.commit()
        db.refresh(user)

        project = models.Project(name=f"Seed Project ({n} tasks)", owner_id=user.id)
        db.add(project)
        db.commit()
        db.refresh(project)

        batch = []
        for i in range(n):
            batch.append(
                models.Task(
                    title=make_title(i),
                    priority=random.choice(PRIORITIES),
                    due_date=random.choice(DUE_DATE_HINTS),
                    status=random.choice(["todo", "in_progress", "done"]),
                    project_id=project.id,
                )
            )
        db.add_all(batch)
        db.commit()
        print(f"Seeded {n} tasks into project_id={project.id} (owner user_id={user.id})")
    finally:
        db.close()


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    seed(n)
