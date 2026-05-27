from __future__ import annotations

import json
import sqlite3
import threading
from pathlib import Path
from typing import Any

from app.core.config import BASE_DIR, settings
from app.schemas.media import MediaArtifact, MediaType, TaskRecord, TaskState


def _sqlite_path(url: str) -> Path:
    if not url.startswith("sqlite:///"):
        raise ValueError("Only sqlite:/// database URLs are supported")
    raw = url.replace("sqlite:///", "", 1)
    path = Path(raw)
    if not path.is_absolute():
        path = BASE_DIR / path
    return path


class TaskStore:
    def __init__(self, database_url: str = settings.database.url):
        self.path = _sqlite_path(database_url)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    model TEXT,
                    media_type TEXT,
                    prompt_id TEXT,
                    progress REAL NOT NULL DEFAULT 0,
                    request_json TEXT NOT NULL DEFAULT '{}',
                    artifacts_json TEXT NOT NULL DEFAULT '[]',
                    error TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def create(self, task_id: str, model: str, media_type: MediaType, request: dict[str, Any]) -> TaskRecord:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tasks (id, status, model, media_type, request_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (task_id, TaskState.queued.value, model, media_type.value, json.dumps(request, ensure_ascii=False)),
            )
        return self.get(task_id)  # type: ignore[return-value]

    def get(self, task_id: str) -> TaskRecord | None:
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if not row:
            return None
        artifacts = [
            MediaArtifact.model_validate(item)
            for item in json.loads(row["artifacts_json"] or "[]")
        ]
        return TaskRecord(
            id=row["id"],
            status=TaskState(row["status"]),
            model=row["model"],
            media_type=MediaType(row["media_type"]) if row["media_type"] else None,
            prompt_id=row["prompt_id"],
            progress=float(row["progress"] or 0),
            artifacts=artifacts,
            error=row["error"],
            request=json.loads(row["request_json"] or "{}"),
        )

    def update(self, task_id: str, **fields: Any) -> TaskRecord:
        allowed = {"status", "prompt_id", "progress", "error", "artifacts"}
        updates = []
        values = []
        for key, value in fields.items():
            if key not in allowed:
                continue
            column = "artifacts_json" if key == "artifacts" else key
            if key == "status" and isinstance(value, TaskState):
                value = value.value
            if key == "artifacts":
                value = json.dumps(
                    [artifact.model_dump(by_alias=True) for artifact in value],
                    ensure_ascii=False,
                )
            updates.append(f"{column} = ?")
            values.append(value)
        if not updates:
            return self.get(task_id)  # type: ignore[return-value]
        updates.append("updated_at = CURRENT_TIMESTAMP")
        values.append(task_id)
        with self._lock, self._connect() as conn:
            conn.execute(f"UPDATE tasks SET {', '.join(updates)} WHERE id = ?", values)
        return self.get(task_id)  # type: ignore[return-value]
