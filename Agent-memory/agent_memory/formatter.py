"""Export memories to different prompt formats."""

import json
from datetime import datetime


def _date(iso_ts: str) -> str:
    try:
        return datetime.fromisoformat(iso_ts).strftime("%Y-%m-%d")
    except Exception:
        return "unknown"


def _lines(memories: list[dict], project: str = "") -> list[str]:
    lines = []
    if project:
        lines.append(f"Project: {project}")
    for m in memories:
        tag = f" [{m['tags'][0]}]" if m.get("tags") else ""
        src = " (auto)" if m.get("source") == "auto-extracted" else ""
        lines.append(f"[{_date(m['created_at'])}]{tag}{src} {m['content']}")
    return lines


def format_recall(memories: list[dict], project: str = "") -> str:
    if not memories:
        return (
            "=== Project Memory ===\n"
            "(No memories yet. Use `agent-memory remember` or `agent-memory extract`.)\n"
            "======================\n"
        )
    body = "\n".join(_lines(memories, project))
    auto_count = sum(1 for m in memories if m.get("source") == "auto-extracted")
    note = f"\n{auto_count} auto-extracted  |  {len(memories) - auto_count} manual" if auto_count else ""
    return f"=== Project Memory ==={note}\n{body}\n======================\nCopy into your AI conversation to restore context."


def format_claude(memories: list[dict], project: str = "") -> str:
    if not memories:
        return "<context>\n(No memories stored yet.)\n</context>"
    inner = "\n".join(_lines(memories, project))
    return f"<context>\n{inner}\n</context>"


def format_chatgpt(memories: list[dict], project: str = "") -> str:
    content = "\n".join(_lines(memories, project)) if memories else "No project memories stored yet."
    return json.dumps({"role": "system", "content": content}, indent=2, ensure_ascii=False)


def format_langchain(memories: list[dict], project: str = "") -> str:
    content = "\n".join(_lines(memories, project)) if memories else "No project memories stored yet."
    return json.dumps({"type": "system", "data": {"content": content}}, indent=2, ensure_ascii=False)


def format_raw(memories: list[dict], project: str = "") -> str:
    return "\n".join(_lines(memories, project)) if memories else "No project memories stored yet."


EXPORT_FORMATS = {
    "claude": format_claude,
    "chatgpt": format_chatgpt,
    "langchain": format_langchain,
    "raw": format_raw,
}
