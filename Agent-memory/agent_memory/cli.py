"""Click-based CLI for agent-memory."""

import sys
from pathlib import Path

import click

from .extractor import extract_and_save
from .formatter import EXPORT_FORMATS, format_recall
from .store import MemoryStore


def _store() -> MemoryStore:
    return MemoryStore(base_path=Path.cwd())


def _bail(msg: str) -> None:
    click.echo(f"Error: {msg}", err=True)
    sys.exit(1)


@click.group()
@click.version_option(package_name="agent-memory")
def cli() -> None:
    """agent-memory — persistent memory for AI agents.

    \b
    Quick start:
      agent-memory init
      agent-memory remember "We use PostgreSQL"
      agent-memory recall

    Auto-extract from a conversation:
      agent-memory extract conversation.txt
      pbpaste | agent-memory extract -          # macOS: pipe from clipboard
    """


# ── init ──────────────────────────────────────────────────────────────────

@cli.command("init")
def cmd_init() -> None:
    """Create .agent-memory/memory.json in the current directory."""
    s = _store()
    try:
        created = s.init()
    except OSError as e:
        _bail(str(e))
        return
    click.echo("Memory initialized." if created else "Memory already initialized.")


# ── remember ──────────────────────────────────────────────────────────────

@cli.command("remember")
@click.argument("content")
@click.option("--tag", "-t", multiple=True, help="Tag(s) to attach.")
@click.option("--importance", "-i", default=5, show_default=True,
              type=click.IntRange(1, 10), help="Importance score 1-10.")
def cmd_remember(content: str, tag: tuple, importance: int) -> None:
    """Store a new memory entry manually."""
    s = _store()
    try:
        entry = s.add(content, source="manual", tags=list(tag), importance=importance)
    except (FileNotFoundError, ValueError, OSError) as e:
        _bail(str(e))
        return
    click.echo(f"Remembered: {entry['content']}")


# ── extract ───────────────────────────────────────────────────────────────

@cli.command("extract")
@click.argument("source", default="-", metavar="FILE_OR_STDIN")
@click.option("--min-importance", "-m", default=5, show_default=True,
              type=click.IntRange(1, 10),
              help="Only save entries at or above this importance score.")
@click.option("--dry-run", is_flag=True, default=False,
              help="Show what would be saved without writing anything.")
@click.option("--show-evidence", is_flag=True, default=False,
              help="Print the text snippet that triggered each extraction.")
def cmd_extract(source: str, min_importance: int, dry_run: bool, show_evidence: bool) -> None:
    """Auto-extract memories from a conversation or text file.

    \b
    Examples:
      agent-memory extract conversation.txt
      agent-memory extract chat.md --min-importance 7
      pbpaste | agent-memory extract -          # pipe from clipboard (macOS)
      agent-memory extract - --dry-run          # preview without saving

    The extractor looks for tech stack choices, decisions, preferences,
    constraints, goals, and people — anything worth remembering across
    AI conversations.
    """
    # Read input
    if source == "-":
        if sys.stdin.isatty():
            click.echo("Reading from stdin… (paste text, then Ctrl-D)")
        text = sys.stdin.read()
    else:
        path = Path(source)
        if not path.exists():
            _bail(f"File not found: {source}")
            return
        text = path.read_text(encoding="utf-8", errors="replace")

    if not text.strip():
        _bail("Input is empty.")
        return

    s = _store()
    if not s.is_initialized():
        click.echo("Memory not initialized — running `agent-memory init` first.")
        s.init()

    found = extract_and_save(text, s, min_importance=min_importance, dry_run=dry_run)

    if not found:
        click.echo("Nothing worth remembering found in the input.")
        click.echo("Try lowering --min-importance or check that the text has decisions/stack info.")
        return

    label = "Would save" if dry_run else "Saved"
    click.echo(f"\n{label} {len(found)} memor{'y' if len(found) == 1 else 'ies'}:\n")

    for m in found:
        imp_bar = "█" * m.importance + "░" * (10 - m.importance)
        click.echo(f"  [{m.category:12s}] {imp_bar}  {m.content}")
        if show_evidence:
            click.echo(f"             ↳ \"{m.evidence}\"")

    if dry_run:
        click.echo("\n(Dry run — nothing written. Remove --dry-run to save.)")


# ── recall ────────────────────────────────────────────────────────────────

@cli.command("recall")
@click.option("--source", type=click.Choice(["manual", "auto-extracted", "all"]),
              default="all", show_default=True, help="Filter by how the memory was created.")
def cmd_recall(source: str) -> None:
    """Print all memories as a clean prompt prefix."""
    s = _store()
    try:
        src_filter = None if source == "all" else source
        memories = s.list_all(source=src_filter)
        project = s.get_project_name()
    except (FileNotFoundError, ValueError, OSError) as e:
        _bail(str(e))
        return
    click.echo(format_recall(memories, project))


# ── forget ────────────────────────────────────────────────────────────────

@cli.command("forget")
@click.argument("keyword")
def cmd_forget(keyword: str) -> None:
    """Remove all entries whose content contains KEYWORD."""
    s = _store()
    try:
        removed = s.forget(keyword)
    except (FileNotFoundError, ValueError, OSError) as e:
        _bail(str(e))
        return
    if removed == 0:
        click.echo(f"No entries found containing: {keyword}")
    else:
        click.echo(f"Forgot {removed} entr{'y' if removed == 1 else 'ies'} containing: {keyword}")


# ── list ──────────────────────────────────────────────────────────────────

@cli.command("list")
@click.option("--source", type=click.Choice(["manual", "auto-extracted", "all"]),
              default="all", show_default=True)
def cmd_list(source: str) -> None:
    """Show all memories with timestamps and source."""
    s = _store()
    try:
        src_filter = None if source == "all" else source
        memories = s.list_all(source=src_filter)
    except (FileNotFoundError, ValueError, OSError) as e:
        _bail(str(e))
        return

    if not memories:
        click.echo("No memories stored yet.")
        return

    for i, m in enumerate(memories, 1):
        ts = m["created_at"]
        src = "auto" if m.get("source") == "auto-extracted" else "manual"
        imp = m.get("importance", 5)
        tags = f"  [{', '.join(m['tags'])}]" if m.get("tags") else ""
        click.echo(f"{i:>3}. [{ts}] (src:{src} imp:{imp}){tags}")
        click.echo(f"       {m['content']}")


# ── export ────────────────────────────────────────────────────────────────

@cli.command("export")
@click.option("--format", "fmt",
              type=click.Choice(list(EXPORT_FORMATS.keys()), case_sensitive=False),
              default="raw", show_default=True)
def cmd_export(fmt: str) -> None:
    """Export memories formatted for a specific AI tool."""
    s = _store()
    try:
        memories = s.list_all()
        project = s.get_project_name()
    except (FileNotFoundError, ValueError, OSError) as e:
        _bail(str(e))
        return
    click.echo(EXPORT_FORMATS[fmt.lower()](memories, project))


# ── clear ─────────────────────────────────────────────────────────────────

@cli.command("clear")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation.")
@click.option("--source", type=click.Choice(["manual", "auto-extracted"]),
              default=None, help="Only clear memories from this source.")
def cmd_clear(yes: bool, source: str | None) -> None:
    """Delete memories (all, or filtered by source)."""
    s = _store()
    try:
        memories = s.list_all(source=source)
    except (FileNotFoundError, ValueError, OSError) as e:
        _bail(str(e))
        return

    if not memories:
        click.echo("No memories to clear.")
        return

    scope = f" ({source} only)" if source else ""
    if not yes:
        confirmed = click.confirm(
            f"Delete {len(memories)} entr{'y' if len(memories) == 1 else 'ies'}{scope}?",
            default=False,
        )
        if not confirmed:
            click.echo("Aborted.")
            return

    count = s.clear(source=source)
    click.echo(f"Cleared {count} entr{'y' if count == 1 else 'ies'}.")
