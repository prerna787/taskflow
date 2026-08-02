// TaskFlow dashboard — talks to the real FastAPI backend (Section 1).
// No mock/disconnected data layer: localStorage is only a cache of what
// the backend returned, rendered first so the page never shows blank.

const API_BASE = "http://127.0.0.1:8000";
const CACHE_KEY = "taskflow_cached_tasks";

const taskListEl = document.getElementById("taskList");
const taskForm = document.getElementById("taskForm");
const titleInput = document.getElementById("titleInput");
const dueDateInput = document.getElementById("dueDateInput");
const priorityInput = document.getElementById("priorityInput");
const projectInput = document.getElementById("projectInput");
const titleError = document.getElementById("titleError");

const quickAddInput = document.getElementById("quickAddInput");
const quickAddBtn = document.getElementById("quickAddBtn");

const searchInput = document.getElementById("searchInput");
const searchAlgo = document.getElementById("searchAlgo");
const searchBtn = document.getElementById("searchBtn");
const sortSelect = document.getElementById("sortSelect");

const connectionDot = document.getElementById("connectionDot");
const connectionLabel = document.getElementById("connectionLabel");

// ---------------------------------------------------------------
// Rendering — built with createElement/appendChild, never innerHTML
// for user-provided values (uses textContent instead).
// ---------------------------------------------------------------
function renderTasks(tasks) {
  taskListEl.textContent = ""; // clear safely

  if (!tasks || tasks.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No tickets yet — add one on the left.";
    taskListEl.appendChild(empty);
    return;
  }

  tasks.forEach((task) => {
    const item = document.createElement("div");
    item.className = "task-item";
    item.dataset.priority = task.priority;
    item.dataset.id = task.id;

    const idEl = document.createElement("span");
    idEl.className = "task-item__id";
    idEl.textContent = `#${task.id}`;

    const body = document.createElement("div");
    body.className = "task-item__body";

    const titleEl = document.createElement("p");
    titleEl.className = "task-item__title";
    titleEl.textContent = task.title; // safe: textContent, not innerHTML

    const meta = document.createElement("div");
    meta.className = "task-item__meta";

    const badge = document.createElement("span");
    badge.className = `badge badge--${task.priority}`;
    badge.textContent = task.priority;
    meta.appendChild(badge);

    const status = document.createElement("span");
    status.textContent = `status: ${task.status}`;
    meta.appendChild(status);

    if (task.due_date) {
      const due = document.createElement("span");
      due.textContent = `due: ${task.due_date}`;
      meta.appendChild(due);
    }

    const proj = document.createElement("span");
    proj.textContent = `project #${task.project_id}`;
    meta.appendChild(proj);

    body.appendChild(titleEl);
    body.appendChild(meta);

    const actions = document.createElement("div");
    actions.className = "task-item__actions";

    const editBtn = document.createElement("button");
    editBtn.type = "button";
    editBtn.textContent = "Edit";
    editBtn.addEventListener("click", () => handleEdit(task));

    const deleteBtn = document.createElement("button");
    deleteBtn.type = "button";
    deleteBtn.textContent = "Delete";
    deleteBtn.addEventListener("click", () => handleDelete(task.id));

    actions.appendChild(editBtn);
    actions.appendChild(deleteBtn);

    item.appendChild(idEl);
    item.appendChild(body);
    item.appendChild(actions);
    taskListEl.appendChild(item);
  });
}

function cacheTasks(tasks) {
  try {
    localStorage.setItem(CACHE_KEY, JSON.stringify(tasks));
  } catch (e) {
    console.warn("Could not cache tasks:", e);
  }
}

function loadCachedTasks() {
  try {
    const raw = localStorage.getItem(CACHE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch (e) {
    return [];
  }
}

function setConnectionState(state) {
  connectionDot.className = `dot dot--${state}`;
  connectionLabel.textContent =
    state === "online" ? "live" : state === "offline" ? "offline (cached)" : "connecting…";
}

// ---------------------------------------------------------------
// Backend calls (Fetch API)
// ---------------------------------------------------------------
async function fetchTasks(sort) {
  const url = sort ? `${API_BASE}/tasks?sort=${sort}` : `${API_BASE}/tasks`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`GET /tasks failed: ${res.status}`);
  return res.json();
}

async function createTask(payload) {
  const res = await fetch(`${API_BASE}/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail ? JSON.stringify(detail.detail) : `POST /tasks failed: ${res.status}`);
  }
  return res.json();
}

async function updateTaskRequest(id, payload) {
  const res = await fetch(`${API_BASE}/tasks/${id}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`PUT /tasks/${id} failed: ${res.status}`);
  return res.json();
}

async function deleteTaskRequest(id) {
  const res = await fetch(`${API_BASE}/tasks/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`DELETE /tasks/${id} failed: ${res.status}`);
  return res.json();
}

async function quickAddRequest(description, projectId) {
  const res = await fetch(`${API_BASE}/tasks/quick-add`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ description, project_id: projectId }),
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new Error(detail.detail ? JSON.stringify(detail.detail) : `quick-add failed: ${res.status}`);
  }
  return res.json();
}

async function searchTaskRequest(title, algo) {
  const url = `${API_BASE}/tasks/search?title=${encodeURIComponent(title)}&algo=${algo}`;
  const res = await fetch(url);
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`search failed: ${res.status}`);
  return res.json();
}

// ---------------------------------------------------------------
// Load flow: render cache immediately, then refresh from backend.
// ---------------------------------------------------------------
async function refreshFromBackend(sort) {
  try {
    const tasks = await fetchTasks(sort);
    renderTasks(tasks);
    cacheTasks(tasks);
    setConnectionState("online");
  } catch (err) {
    console.error(err);
    setConnectionState("offline");
  }
}

function init() {
  renderTasks(loadCachedTasks()); // never show a blank list while loading
  refreshFromBackend(sortSelect.value || undefined);
}

// ---------------------------------------------------------------
// Add-task form: preventDefault + client-side validation
// ---------------------------------------------------------------
function validateTitle() {
  const value = titleInput.value.trim();
  if (!value) {
    titleError.hidden = false;
    return false;
  }
  titleError.hidden = true;
  return true;
}

titleInput.addEventListener("input", () => {
  if (titleInput.value.trim()) titleError.hidden = true;
});

taskForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (!validateTitle()) return;

  const payload = {
    title: titleInput.value.trim(),
    due_date: dueDateInput.value.trim() || null,
    priority: priorityInput.value,
    project_id: Number(projectInput.value),
  };

  try {
    await createTask(payload);
    taskForm.reset();
    priorityInput.value = "medium";
    projectInput.value = payload.project_id;
    await refreshFromBackend(sortSelect.value || undefined);
  } catch (err) {
    alert(`Could not create ticket: ${err.message}`);
  }
});

// ---------------------------------------------------------------
// Quick-add (Section 3 AI parser)
// ---------------------------------------------------------------
quickAddBtn.addEventListener("click", async () => {
  const description = quickAddInput.value.trim();
  if (!description) return;
  try {
    await quickAddRequest(description, Number(projectInput.value));
    quickAddInput.value = "";
    await refreshFromBackend(sortSelect.value || undefined);
  } catch (err) {
    alert(`Quick-add failed: ${err.message}`);
  }
});

// ---------------------------------------------------------------
// Edit / delete
// ---------------------------------------------------------------
async function handleEdit(task) {
  const newTitle = prompt("Edit title:", task.title);
  if (newTitle === null) return;
  const trimmed = newTitle.trim();
  if (!trimmed) {
    alert("Title can't be empty.");
    return;
  }
  try {
    await updateTaskRequest(task.id, { title: trimmed });
    await refreshFromBackend(sortSelect.value || undefined);
  } catch (err) {
    alert(`Could not update ticket: ${err.message}`);
  }
}

async function handleDelete(id) {
  if (!confirm("Delete this ticket?")) return;
  try {
    await deleteTaskRequest(id);
    await refreshFromBackend(sortSelect.value || undefined);
  } catch (err) {
    alert(`Could not delete ticket: ${err.message}`);
  }
}

// ---------------------------------------------------------------
// Sort + search controls
// ---------------------------------------------------------------
sortSelect.addEventListener("change", () => {
  refreshFromBackend(sortSelect.value || undefined);
});

searchBtn.addEventListener("click", async () => {
  const title = searchInput.value.trim();
  if (!title) {
    await refreshFromBackend(sortSelect.value || undefined);
    return;
  }
  try {
    const result = await searchTaskRequest(title, searchAlgo.value);
    renderTasks(result ? [result] : []);
  } catch (err) {
    alert(`Search failed: ${err.message}`);
  }
});

init();
