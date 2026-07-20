import os
import sqlite3

from env import load_env

load_env()

DB_FILE = os.environ.get("DB_FILE", "todo.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  description TEXT,
  is_done INTEGER NOT NULL DEFAULT 0,
  due_date TEXT,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS tags (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS task_tags (
  task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  tag_id INTEGER NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
  PRIMARY KEY (task_id, tag_id)
);
"""


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


def _row_to_task(conn, row):
    tags = [
        r["name"]
        for r in conn.execute(
            "SELECT t.name FROM tags t JOIN task_tags tt ON tt.tag_id = t.id "
            "WHERE tt.task_id = ? ORDER BY t.name",
            (row["id"],),
        )
    ]
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "is_done": bool(row["is_done"]),
        "due_date": row["due_date"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "tags": tags,
    }


def list_tasks(conn):
    rows = conn.execute(
        "SELECT * FROM tasks ORDER BY is_done ASC, "
        "(due_date IS NULL) ASC, due_date ASC, id ASC"
    ).fetchall()
    return [_row_to_task(conn, r) for r in rows]


def get_task(conn, task_id):
    row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    return _row_to_task(conn, row) if row else None


def _get_or_create_tag_id(conn, name):
    name = name.strip()
    row = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
    if row:
        return row["id"]
    cur = conn.execute("INSERT INTO tags (name) VALUES (?)", (name,))
    return cur.lastrowid


def _set_task_tags(conn, task_id, tag_names):
    conn.execute("DELETE FROM task_tags WHERE task_id = ?", (task_id,))
    seen = set()
    for name in tag_names or []:
        name = name.strip()
        if not name or name in seen:
            continue
        seen.add(name)
        tag_id = _get_or_create_tag_id(conn, name)
        conn.execute(
            "INSERT OR IGNORE INTO task_tags (task_id, tag_id) VALUES (?, ?)",
            (task_id, tag_id),
        )


def create_task(conn, title, description=None, due_date=None, tags=None):
    cur = conn.execute(
        "INSERT INTO tasks (title, description, due_date) VALUES (?, ?, ?)",
        (title, description, due_date),
    )
    task_id = cur.lastrowid
    _set_task_tags(conn, task_id, tags)
    conn.commit()
    return get_task(conn, task_id)


def update_task(conn, task_id, fields):
    if get_task(conn, task_id) is None:
        return None
    columns = []
    values = []
    for key in ("title", "description", "due_date"):
        if key in fields:
            columns.append(f"{key} = ?")
            values.append(fields[key])
    if "is_done" in fields:
        columns.append("is_done = ?")
        values.append(1 if fields["is_done"] else 0)
    if columns:
        columns.append("updated_at = datetime('now')")
        values.append(task_id)
        conn.execute(f"UPDATE tasks SET {', '.join(columns)} WHERE id = ?", values)
    if "tags" in fields:
        _set_task_tags(conn, task_id, fields["tags"])
    conn.commit()
    return get_task(conn, task_id)


def delete_task(conn, task_id):
    cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    conn.commit()
    return cur.rowcount > 0
