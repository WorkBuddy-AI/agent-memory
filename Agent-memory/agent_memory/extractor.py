"""
Auto-extract memories from conversation text.

This is the core differentiator vs a plain notepad:
given a raw conversation (copy-pasted chat, markdown, plain text),
the extractor identifies facts worth remembering and writes them
to the store automatically — no manual input required.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Data types
# ---------------------------------------------------------------------------

@dataclass
class ExtractedMemory:
    content: str
    category: str      # tech_stack | decision | preference | constraint | person | goal
    importance: int    # 1-10
    evidence: str      # the snippet that triggered this extraction


# ---------------------------------------------------------------------------
# Category patterns
# (heuristic pass — catches ~80% of common cases without an LLM)
# ---------------------------------------------------------------------------

_PATTERNS: list[tuple[str, str, int]] = [
    # (regex, category, base_importance)

    # Tech stack
    (r"(?:we use|using|our stack is|built with|runs on)\s+([\w\s,+/]+?)(?:\.|,|$)", "tech_stack", 8),
    (r"(?:never use|don't use|avoid)\s+([\w\s]+?)(?:\.|,|$)", "tech_stack", 7),
    (r"(?:python|typescript|javascript|rust|go|java|kotlin|swift)\s+(?:version\s+)?([\d.]+)", "tech_stack", 6),

    # Decisions
    (r"(?:we decided|i decided|decided to|we're going with|going with)\s+(.+?)(?:\.|$)", "decision", 9),
    (r"(?:switched from|migrated from|replaced)\s+(.+?)\s+(?:to|with)\s+(.+?)(?:\.|$)", "decision", 9),
    (r"(?:the plan is|our approach is|we will)\s+(.+?)(?:\.|$)", "decision", 7),

    # Preferences / style
    (r"(?:code style|formatting|style guide|lint|formatter)[:\s]+(.+?)(?:\.|$)", "preference", 7),
    (r"(?:line.?length|max.?line|line.?limit)\s*[=:]\s*(\d+)", "preference", 6),
    (r"(?:always|never)\s+(?:use|add|include|write)\s+(.+?)(?:\.|$)", "preference", 7),

    # Constraints
    (r"(?:must not|cannot|should not|do not)\s+(.+?)(?:\.|$)", "constraint", 8),
    (r"(?:budget|limit|cap|max(?:imum)?)\s+(?:is|of)\s+(.+?)(?:\.|$)", "constraint", 7),
    (r"(?:deadline|due|by)\s+([\w\s,]+?)(?:\.|$)", "constraint", 8),

    # Goals
    (r"(?:goal is|objective is|we want to|trying to|aim(?:ing)? to)\s+(.+?)(?:\.|$)", "goal", 8),
    (r"(?:the project is|this project)\s+(.+?)(?:\.|$)", "goal", 6),

    # People
    (r"(?:my name is|i'm|i am)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", "person", 7),
    (r"([A-Z][a-z]+)\s+(?:is|handles|owns|leads|manages)\s+(.+?)(?:\.|$)", "person", 6),
]

_COMPILED = [
    (re.compile(pat, re.IGNORECASE | re.MULTILINE), cat, imp)
    for pat, cat, imp in _PATTERNS
]


def extract_from_text(text: str) -> list[ExtractedMemory]:
    """
    Run heuristic extraction on raw text.
    Returns deduplicated list of ExtractedMemory objects.
    """
    results: list[ExtractedMemory] = []
    seen: set[str] = set()

    for pattern, category, importance in _COMPILED:
        for match in pattern.finditer(text):
            # Build content string from captured groups
            groups = [g.strip() for g in match.groups() if g and g.strip()]
            if not groups:
                continue

            # Reconstruct a natural sentence from the match
            full_match = match.group(0).strip().rstrip(".,;")
            content = _normalise(full_match)

            if not content or len(content) < 8:
                continue

            # Deduplicate by lowercased content
            key = content.lower()
            if key in seen:
                continue
            seen.add(key)

            results.append(ExtractedMemory(
                content=content,
                category=category,
                importance=importance,
                evidence=text[max(0, match.start() - 40): match.end() + 40].strip(),
            ))

    # Sort by importance descending
    results.sort(key=lambda m: m.importance, reverse=True)
    return results


def _normalise(text: str) -> str:
    """Clean up extracted text."""
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    # Capitalise first letter
    if text:
        text = text[0].upper() + text[1:]
    return text


# ---------------------------------------------------------------------------
# Public helper: extract + write to store
# ---------------------------------------------------------------------------

def extract_and_save(
    text: str,
    store,                    # MemoryStore instance
    min_importance: int = 5,
    dry_run: bool = False,
) -> list[ExtractedMemory]:
    """
    Extract memories from *text* and save them to *store*.

    Args:
        text:           Raw conversation or notes to parse.
        store:          MemoryStore instance (must be initialised).
        min_importance: Only save entries with importance >= this value.
        dry_run:        If True, return results without writing to disk.

    Returns:
        List of ExtractedMemory objects that were (or would be) saved.
    """
    memories = extract_from_text(text)
    to_save = [m for m in memories if m.importance >= min_importance]

    if not dry_run:
        for m in to_save:
            store.add(
                content=m.content,
                source="auto-extracted",
                importance=m.importance,
                tags=[m.category],
            )

    return to_save
