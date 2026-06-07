from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any


class Memory:
    def __init__(self, memory_file: str = "data/memory.json", max_history_entries: int = 200) -> None:
        self._memory_path = Path(memory_file)
        self._max_history_entries = max(1, max_history_entries)
        self._lock = RLock()

        self._memory_path.parent.mkdir(parents=True, exist_ok=True)
        if not self._memory_path.exists():
            self._atomic_write(self._default_memory())
        else:
            self._ensure_schema()

    def _default_memory(self) -> dict[str, Any]:
        return {
            "history": [],
            "preferences": {},
            "context": {},
        }

    def _ensure_schema(self) -> None:
        data = self.load()
        data.setdefault("history", [])
        data.setdefault("preferences", {})
        data.setdefault("context", {})
        self.save(data)

    def _atomic_write(self, data: dict[str, Any]) -> None:
        target_dir = self._memory_path.parent
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target_dir,
            delete=False,
        ) as temp_file:
            json.dump(data, temp_file, ensure_ascii=False, indent=2)
            temp_path = Path(temp_file.name)
        os.replace(temp_path, self._memory_path)

    def load(self) -> dict[str, Any]:
        with self._lock:
            try:
                with self._memory_path.open("r", encoding="utf-8") as file:
                    data = json.load(file)
                    if isinstance(data, dict):
                        return data
            except (json.JSONDecodeError, OSError, ValueError):
                pass
            return self._default_memory()

    def save(self, data: dict[str, Any]) -> None:
        with self._lock:
            normalized = self._default_memory()
            normalized.update(data if isinstance(data, dict) else {})
            if not isinstance(normalized.get("history"), list):
                normalized["history"] = []
            if not isinstance(normalized.get("preferences"), dict):
                normalized["preferences"] = {}
            if not isinstance(normalized.get("context"), dict):
                normalized["context"] = {}
            self._atomic_write(normalized)

    def add_history(self, user_input: str, tasks: list[dict[str, Any]]) -> None:
        data = self.load()
        history = data.get("history", [])
        if not isinstance(history, list):
            history = []

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "input": str(user_input).strip(),
            "tasks": tasks if isinstance(tasks, list) else [],
        }

        history.append(entry)
        data["history"] = history[-self._max_history_entries :]
        self.save(data)

    def get_last_command(self) -> dict[str, Any] | None:
        data = self.load()
        history = data.get("history", [])
        if isinstance(history, list) and history:
            last = history[-1]
            if isinstance(last, dict):
                return last
        return None

    def search_history(self, query: str, limit: int = 10) -> list[dict[str, Any]]:
        if not query or not query.strip():
            return []

        data = self.load()
        history = data.get("history", [])
        if not isinstance(history, list):
            return []

        normalized_query = query.strip().lower()
        max_results = max(1, limit)
        matches: list[dict[str, Any]] = []

        for entry in reversed(history):
            if not isinstance(entry, dict):
                continue

            input_text = str(entry.get("input", "")).lower()
            tasks_blob = json.dumps(entry.get("tasks", []), ensure_ascii=False).lower()

            if normalized_query in input_text or normalized_query in tasks_blob:
                matches.append(entry)
                if len(matches) >= max_results:
                    break

        return matches

    def set_history_limit(self, max_history_entries: int) -> None:
        self._max_history_entries = max(1, max_history_entries)
        data = self.load()
        history = data.get("history", [])
        if isinstance(history, list):
            data["history"] = history[-self._max_history_entries :]
            self.save(data)

    def set_preference(self, key: str, value: Any) -> None:
        if not key:
            return
        data = self.load()
        preferences = data.get("preferences", {})
        if not isinstance(preferences, dict):
            preferences = {}
        preferences[key] = value
        data["preferences"] = preferences
        self.save(data)

    def get_preference(self, key: str, default: Any = None) -> Any:
        data = self.load()
        preferences = data.get("preferences", {})
        if not isinstance(preferences, dict):
            return default
        return preferences.get(key, default)

    def set_context(self, key: str, value: Any) -> None:
        if not key:
            return
        data = self.load()
        context = data.get("context", {})
        if not isinstance(context, dict):
            context = {}
        context[key] = value
        data["context"] = context
        self.save(data)

    def get_context(self, key: str, default: Any = None) -> Any:
        data = self.load()
        context = data.get("context", {})
        if not isinstance(context, dict):
            return default
        return context.get(key, default)

    def clear_context(self) -> None:
        data = self.load()
        data["context"] = {}
        self.save(data)
