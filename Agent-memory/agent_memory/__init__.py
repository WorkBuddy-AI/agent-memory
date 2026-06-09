"""agent-memory: Persistent memory for AI agents."""

__version__ = "0.2.0"
__author__ = "agent-memory contributors"
__license__ = "MIT"

from .store import MemoryStore
from .extractor import extract_from_text, extract_and_save, ExtractedMemory
from .formatter import EXPORT_FORMATS, format_recall, format_claude, format_chatgpt, format_langchain, format_raw
from .cli import cli

__all__ = [
    "MemoryStore",
    "ExtractedMemory",
    "extract_from_text",
    "extract_and_save",
    "EXPORT_FORMATS",
    "format_recall",
    "format_claude",
    "format_chatgpt",
    "format_langchain",
    "format_raw",
    "cli",
]
