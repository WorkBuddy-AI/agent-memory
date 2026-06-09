"""JSON read/write logic for agent-memory store."""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import SCHEMA_VERSION, get_memory_dir, get_memory_file


class MemoryStore:
    def __init__(self, base_path: Path | None = None):
        self.base_path = base_path or Path.cwd()
        self.memory_dir = get_memory_dir(self.base_path)
        self.memory_file = get_memory_file(self.base_path)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _validate_schema(data: Any) -> None:
        required = {"version", "project", "created_at", "memories"}
        if not isinstance(data, dict):
            raise ValueError("Memory store must be a JSON object.")
        missing = required - data.keys()
        if missing:
            raise ValueError(f"Memory store missing fields: {missing}")
        if not isinstance(data["memories"], list):
            raise ValueError("'memories' must be a list.")

    def _read_raw(self) -> dict:
        if not self.memory_file.exists():
            raise FileNotFoundError(
                f"No memory store found. Run `agent-memory init` first."
            )
        text = self.memory_file.read_text(encoding="utf-8")
        if not text.strip():
            raise ValueError("Memory file is empty or corrupted.")
        data = json.loads(text)
        self._validate_schema(data)
        return data

    def _write_raw(self, data: dict) -> None:
        self._validate_schema(data)
        tmp = self.memory_file.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.memory_file)

    def is_initialized(self) -> bool:
        try:
            self._read_raw()
            return True
        except Exception:
            return False

    def init(self) -> bool:
        if self.memory_file.exists():
            try:
                self._read_raw()
                return False
            except Exception:
                pass
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        data = {
            "version": SCHEMA_VERSION,
            "project": self.base_path.name,
            "created_at": self._now_iso(),
            "memories": [],
        }
        self._write_raw(data)
        return True

    def add(self, content: str, source: str = "manual", tags: list[str] | None = None, importance: int = 5) -> dict:
        content = content.strip()
        if not content:
            raise ValueError("Memory content cannot be empty.")
        data = self._read_raw()
        entry = {
            "id": str(uuid.uuid4()),
            "content": content,
            "source": source,          # "manual" | "auto-extracted" | "conversation"
            "importance": importance,  # 1-10, used for pruning
            "created_at": self._now_iso(),
            "tags": tags or [],
        }
        data["memories"].append(entry)
        self._write_raw(data)
        return entry

    def list_all(self, source: str | None = None) -> list[dict]:
        data = self._read_raw()
        memories = data["memories"]
        if source:
            memories = [m for m in memories if m.get("source") == source]
        return memories

    def forget(self, keyword: str) -> int:
        data = self._read_raw()
        before = len(data["memories"])
        data["memories"] = [
            m for m in data["memories"]
            if keyword.lower() not in m["content"].lower()
        ]
        removed = before - len(data["memories"])
        self._write_raw(data)
        return removed

    def clear(self, source: str | None = None) -> int:
        data = self._read_raw()
        if source:
            before = len(data["memories"])
            data["memories"] = [m for m in data["memories"] if m.get("source") != source]
            count = before - len(data["memories"])
        else:
            count = len(data["memories"])
            data["memories"] = []
        self._write_raw(data)
        return count

    def get_project_name(self) -> str:
        return self._read_raw().get("project", self.base_path.name)
