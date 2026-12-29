"""Tiny JSON store for personal tasks. Lives on the Sprite's disk,
which persists — that is what makes Jaga *personal* instead of a
stateless dashboard."""

from __future__ import annotations

import json
import os
import threading
import uuid
from pathlib import Path

_LOCK = threading.Lock()
_PATH = Path(os.environ.get("JAGA_DATA", "data/tasks.json"))


def _load() -> list[dict]:
    try:
        return json.loads(_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []


def _save(tasks: list[dict]) -> None:
    _PATH.parent.mkdir(parents=True, exist_ok=True)
    _PATH.write_text(json.dumps(tasks, indent=2), encoding="utf-8")


def list_tasks() -> list[dict]:
    with _LOCK:
        return _load()


def add_task(title: str) -> dict:
    title = title.strip()[:200]
    if not title:
        raise ValueError("title is required")
    with _LOCK:
        tasks = _load()
        task = {"id": uuid.uuid4().hex[:8], "title": title, "done": False}
        tasks.append(task)
        _save(tasks)
        return task


def toggle_task(task_id: str) -> dict | None:
    with _LOCK:
        tasks = _load()
        for task in tasks:
            if task["id"] == task_id:
                task["done"] = not task["done"]
                _save(tasks)
                return task
    return None
