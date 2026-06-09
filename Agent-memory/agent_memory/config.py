"""Default paths and settings for agent-memory."""

from pathlib import Path

MEMORY_DIR_NAME = ".agent-memory"
MEMORY_FILE_NAME = "memory.json"
SCHEMA_VERSION = "2.0"


def get_memory_dir(base_path: Path | None = None) -> Path:
    if base_path is None:
        base_path = Path.cwd()
    return base_path / MEMORY_DIR_NAME


def get_memory_file(base_path: Path | None = None) -> Path:
    return get_memory_dir(base_path) / MEMORY_FILE_NAME
