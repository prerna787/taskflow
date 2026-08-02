# TaskFlow

An internal task-and-project management platform built for Blinkit's
dark-store engineering pods. One FastAPI + SQLAlchemy backend serves a
plain HTML/CSS/JS dashboard, and hosts three graded pieces of
functionality on the same running service and the same three database
tables (`users`, `projects`, `tasks`):

1. **Core App** — relational schema, full CRUD, per-project stats, a
   reused DB-session dependency, request-logging middleware, CORS, and a
   dashboard wired to the real backend end-to-end.
2. **Algorithms Engine** — hand-rolled `insertion_sort` / `binary_search`
   / `linear_search`, powering `GET /tasks?sort=` and
   `GET /tasks/search`.
3. **AI Quick-Add** — a deterministic, keyless mock parser that turns a
   free-text sentence into a structured task, persisted through
   `POST /tasks/quick-add`.

---

## 1. Environment setup

```bash
git clone <this-repo-url>
cd taskflow/backend

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
```

No API keys, no paid services, and no network calls are required anywhere
in this project. SQLite (`backend/taskflow.db`) is created automatically
on first run.

---

## 2. Running the app locally (two-process run — recommended)

**Terminal 1 — backend** (from `backend/`, with the venv active):

```bash
uvicorn app.main:app --reload --port 8000
```

The API is now live at `http://127.0.0.1:8000` (interactive docs at
`http://127.0.0.1:8000/docs`).

**Terminal 2 — frontend** (from `frontend/`):

```bash
python3 -m http.server 5500
```

Then open `http://127.0.0.1:5500` in a browser. The dashboard's
`API_BASE` (in `frontend/script.js`) points at `http://127.0.0.1:8000`,
and the backend's CORS configuration (`backend/app/main.py`) explicitly
allows `http://127.0.0.1:5500` and `http://localhost:5500` — if you serve
the frontend from a different port, update both to match.

> Any static file server works in place of `python3 -m http.server`
> (VS Code Live Server, `npx serve`, etc.) — just make sure the origin it
> serves from matches the CORS origin above.

---

## 3. Database schema

Three tables, declared as SQLAlchemy ORM models in `backend/app/models.py`:

```
users
  id          INTEGER  PRIMARY KEY
  name        VARCHAR  NOT NULL
  email       VARCHAR  NOT NULL UNIQUE

projects
  id          INTEGER  PRIMARY KEY
  name        VARCHAR  NOT NULL
  owner_id    INTEGER  NOT NULL  REFERENCES users(id)

tasks
  id           INTEGER  PRIMARY KEY
  title        VARCHAR  NOT NULL
  description  TEXT     NULL
  priority     VARCHAR  NOT NULL DEFAULT 'medium'   CHECK (priority IN ('low','medium','high'))
  due_date     VARCHAR  NULL     -- plain TEXT: holds either a manually-entered
                                  -- date or an AI-parsed phrase like "next friday"
  status       VARCHAR  NOT NULL DEFAULT 'todo'
  project_id   INTEGER  NOT NULL REFERENCES projects(id)
```

Relationships are wired with `relationship(..., back_populates=...)` on
both sides: `a_user.projects`, `a_project.owner`, `a_project.tasks`,
`a_task.project` all resolve correctly.

---

## 4. Full endpoint reference

All examples below assume the backend is running at
`http://127.0.0.1:8000`.

### Create user
`POST /users`
```json
// request
{ "name": "Alice", "email": "alice@blinkit.com" }
// response — 201
{ "id": 1, "name": "Alice", "email": "alice@blinkit.com" }
```

### List users
`GET /users`
```json
// response — 200
[{ "id": 1, "name": "Alice", "email": "alice@blinkit.com" }]
```

### Create project
`POST /projects`
```json
// request
{ "name": "Dark Store Ops", "owner_id": 1 }
// response — 201
{ "id": 1, "name": "Dark Store Ops", "owner_id": 1 }
```

### List projects
`GET /projects`
```json
// response — 200
[{ "id": 1, "name": "Dark Store Ops", "owner_id": 1 }]
```

### Create task
`POST /tasks`
```json
// request
{ "title": "Fix conveyor", "priority": "high", "project_id": 1 }
// response — 201
{ "id": 1, "title": "Fix conveyor", "description": null, "priority": "high", "due_date": null, "status": "todo", "project_id": 1 }
```
Failure case — blank title → **422**:
```json
{ "title": "   ", "project_id": 1 }
// response — 422 (Pydantic validator rejects blank title)
```

### Get task by id / update / delete
`GET /tasks/{id}`
```json
// response — 200
{ "id": 1, "title": "Fix conveyor", "description": null, "priority": "high", "due_date": null, "status": "todo", "project_id": 1 }
```
Failure case — non-existent id → **404**.

`PUT /tasks/{id}`
```json
// request
{ "status": "in_progress" }
// response — 200
{ "id": 1, "title": "Fix conveyor", "description": null, "priority": "high", "due_date": null, "status": "in_progress", "project_id": 1 }
```

`DELETE /tasks/{id}`
```json
// response — 200
{ "deleted": true, "id": 1 }
```

### Statistics
`GET /projects/{project_id}/stats`
```json
// response — 200
{ "project_id": 1, "project_name": "Dark Store Ops", "total_tasks": 3, "by_status": { "todo": 2, "in_progress": 1 } }
```
Computed via a SQL `COUNT` + `GROUP BY` over a join of `projects` and
`tasks` (see `project_stats()` in `backend/app/main.py`) — not a Python
loop over fetched rows.

### Sorted list (Section 2)
`GET /tasks?sort=priority`
```json
// response — 200, ordered low -> medium -> high by insertion_sort(records, "_priority_rank")
[
  { "id": 3, "title": "Zebra crossing fix", "priority": "low" },
  { "id": 2, "title": "Middle task", "priority": "medium" },
  { "id": 1, "title": "Alpha bug", "priority": "high" }
]
```
`GET /tasks?sort=due_date` sorts the same way by the raw `due_date` text.

### Search (Section 2)
`GET /tasks/search?title=Alpha%20bug&algo=binary`
```json
// response — 200
{ "id": 1, "title": "Alpha bug", "description": null, "priority": "high", "due_date": null, "status": "todo", "project_id": 1 }
```
`algo=linear` returns the same result via `linear_search`. No exact match
→ **404**: `{ "detail": "no task with that exact title" }`.

### Quick-add (Section 3)
`POST /tasks/quick-add`
```json
// request
{ "description": "Fix the freezer sensor ASAP, next friday latest", "project_id": 1 }
// response — 201
{ "id": 9, "title": "Fix the freezer sensor , latest", "description": null, "priority": "high", "due_date": "next friday", "status": "todo", "project_id": 1 }
```
Failure case — unknown `project_id` → **422**, no row written:
```json
{ "description": "Some task", "project_id": 99999 }
// response — 422
{ "detail": "project_id does not reference an existing project" }
```

---

## 5. Section 2 — Algorithms Engine

### Complexity

| function | best case | worst case |
|---|---|---|
| `insertion_sort(records, key)` | O(n) — already sorted | O(n²) |
| `binary_search(sorted_records, target, key)` | O(1) — mid hit immediately | O(log n) |
| `linear_search(records, target, key)` | O(1) — first element matches | O(n) |

### Benchmark results (comparison counts)

Run with: `python3 benchmark.py` (also saved to `benchmark_results.md`).
Synthetic in-memory task dicts (`title`, `priority`, `due_date` — the same
fields the endpoints operate on) at three sizes, seeded with a fixed
random seed for reproducibility:

| size | `insertion_sort_count` (comparisons) | `binary_search_count` (found) | `linear_search_count` (not found) |
|---|---|---|---|
| 10 | 20 | 3 | 10 |
| 500 | 42,012 | 8 | 500 |
| 3,000 | 1,503,220 | 11 | 3,000 |

### Is sorting-first worth it?

The counted numbers show the two algorithms scaling in opposite
directions: insertion sort's comparisons grow roughly with n² (20 → 42k →
1.5M as n goes 10 → 500 → 3,000), while binary search barely moves (3 → 8
→ 11 comparisons for the same three sizes — consistent with O(log n)). A
team using TaskFlow lists and re-sorts its task view many times a day but
only adds or renames tasks occasionally, so `GET /tasks?sort=priority`
re-sorts the *entire* list from scratch on every request — at 3,000 tasks
that's 1.5M comparisons paid again and again just to view the board. For a
dark-store pod's realistic task counts (tens to low hundreds), that cost
is small enough to be invisible (20–42k comparisons is sub-millisecond in
practice), so paying it on every `GET` is a reasonable trade for the
simplicity of "always fetch fresh, sort fresh." If task volume grew into
the thousands-per-project range, the better move would be to cache the
sorted order and only re-run `insertion_sort` on writes (adds/renames),
since search stays cheap regardless (`binary_search` is ~11 comparisons
even at 3,000 rows) but repeatedly re-sorting on every read is where the
cost actually lives.

### Running the checks

```bash
python3 check_algorithms.py
```
Prints one `PASS`/`FAIL` line per case (empty-list sort, single-element
sort, binary search at first/last/middle/absent, counting-wrapper
correctness and shape). All cases currently print `PASS`.

### Seeding realistic data

```bash
python3 seed.py 10
python3 seed.py 500
python3 seed.py 3000
```
Reuses the real `Task`/`Project`/`User` SQLAlchemy models and session to
insert realistic rows (title/priority/due_date) directly into
`backend/taskflow.db`.

---

## 6. Section 3 — AI Quick-Add

### Prompting technique rationale (≤300 words)

The system message in `backend/app/quick_add.py` (`SYSTEM_INSTRUCTION`) is
modeled on **zero-shot prompting**: it states the extraction task and the
exact decision rules directly (which keywords map to which priority,
which phrases count as a date hint, how to derive the title) rather than
showing worked input/output pairs. This fits the task well because the
parsing logic is a small, closed, rule-based decision procedure — once
the rules are stated precisely, a capable model (or, in our required
keyless path, the equivalent rule-based mock) doesn't need examples to
generalize a pattern, since there's no pattern to infer, only rules to
apply. A few-shot version would cost more tokens per call (every request
pays for the example transcripts) for no reliability gain here, since the
rules are already fully specified and unambiguous; few-shot tends to help
most when the desired output format or reasoning style is hard to state
in words but easy to demonstrate, which isn't the case for this fixed
keyword-matching task. Chain-of-thought is similarly unnecessary — there's
no multi-step reasoning to show work for, and asking for visible
reasoning would only add latency and tokens. The trade-off is that
zero-shot instructions must be unusually precise (exact keyword lists,
exact tie-breaking order, exact placeholder string) since there are no
examples to implicitly disambiguate edge cases — which is exactly why the
mock parser in this repo is a literal, deterministic implementation of
those rules rather than a call to a real model: it guarantees the same
reliability a well-specified zero-shot prompt would aim for, with zero
variance and zero cost.

### Five worked examples

Produced by `python3 verify_quick_add_examples.py` against the live
`mock_parse_task()`:

| # | Input | Parsed output |
|---|---|---|
| 1 | `This is urgent, mark it ASAP please` | `{"title": "This is , mark it please", "priority": "high", "due_date_hint": null}` |
| 2 | `   ` (whitespace only) | `{"title": "Untitled task", "priority": "medium", "due_date_hint": null}` |
| 3 | `Finish the report next Friday, it's urgent` | `{"title": "Finish the report , it's", "priority": "high", "due_date_hint": "next friday"}` |
| 4 | `tomorrow review tomorrow` | `{"title": "review", "priority": "medium", "due_date_hint": "tomorrow"}` |
| 5 | `Restock the shelves whenever you get a chance` | `{"title": "Restock the shelves you get a chance", "priority": "low", "due_date_hint": null}` |

A grader can verify any additional input against the same algorithm by
running `python3 verify_quick_add_examples.py` (edit the `EXAMPLES` list)
or by calling `POST /tasks/quick-add` directly.

### Optional real-LLM path

`backend/app/quick_add.py` includes an optional `call_real_llm()` path,
gated behind the `USE_REAL_LLM` environment variable (defaults unset/off)
and an `ANTHROPIC_API_KEY`. If either is missing — which is the case in a
clean checkout with no `.env` configured — `parse_task_description()`
falls back to `mock_parse_task()` automatically. Grading is performed
with the flag off; no paid service is ever required to exercise
quick-add.

---

## 7. Git workflow

This repository's history includes three feature branches, each created
from `main`, committed to at least twice, and merged back with `--no-ff`:

- `feature/core-app` → Section 1 (backend CRUD/stats + dashboard frontend)
- `feature/algorithms-engine` → Section 2 (sort/search endpoints + checks + benchmark)
- `feature/ai-quick-add` → Section 3 (mock parser + quick-add endpoint)

View it with:
```bash
git log --oneline --graph --all
```

---

## Repository structure

```
taskflow/
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI app: all endpoints, middleware, CORS
│   │   ├── models.py       # SQLAlchemy ORM models (User, Project, Task)
│   │   ├── schemas.py      # Pydantic request/response models
│   │   ├── database.py     # engine, session, get_db dependency
│   │   ├── middleware.py   # request logging middleware
│   │   ├── algorithms.py   # Section 2 sort/search engine
│   │   └── quick_add.py    # Section 3 mock parser + prompt builder
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── styles.css
│   └── script.js
├── seed.py
├── check_algorithms.py
├── benchmark.py
├── benchmark_results.md
├── verify_quick_add_examples.py
└── README.md
```
