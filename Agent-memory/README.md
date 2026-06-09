# agent-memory

**Persistent memory for AI agents — with auto-extraction.**

Store project context locally as structured JSON and recall it instantly at the start of any AI conversation. Unlike a plain notepad, `agent-memory` can **read a conversation and extract what's worth remembering automatically**.

---

## The Problem

Every time you start a new AI conversation, you lose everything — the tech stack decisions, the naming conventions, the bugs you already solved, the context that took 20 messages to establish.

Most tools make you write it down yourself. `agent-memory extract` reads your conversation and does it for you.

---

## Installation

```bash
pip install git+https://github.com/camillezhu29-cyber/agent-memory.git
```

---

## Quick Start

```bash
# 1. Initialize in your project
cd my-project
agent-memory init

# 2. Paste a conversation and let it extract what matters
agent-memory extract conversation.txt

# Or pipe directly from clipboard (macOS)
pbpaste | agent-memory extract -

# 3. Preview what was found
agent-memory recall

# 4. Paste into your next AI conversation
agent-memory export --format claude
```

---

## The Key Feature: `extract`

This is what makes `agent-memory` different from a notepad.

Paste in a conversation — raw text, markdown, copy-pasted chat — and the extractor automatically identifies:

- **Tech stack** choices ("we use PostgreSQL", "built with FastAPI")
- **Decisions** ("we decided to use GraphQL", "switched from REST")
- **Preferences** ("Black formatter, 88 char limit", "always use async")
- **Constraints** ("must not store PII", "deadline is June 30")
- **Goals** ("trying to reduce p99 latency below 100ms")
- **People** ("Sarah owns the auth service")

```bash
$ agent-memory extract chat.md

Saved 5 memories:

  [decision    ] ██████████  We decided to use GraphQL instead of REST
  [tech_stack  ] ████████░░  Using PostgreSQL, never MySQL
  [preference  ] ███████░░░  Code style: Black formatter, 88 char limit
  [constraint  ] ████████░░  Must not store PII in logs
  [goal        ] ███████░░░  Goal is to reduce p99 latency below 100ms
```

Use `--dry-run` to preview without saving:

```bash
agent-memory extract conversation.txt --dry-run --show-evidence
```

---

## All Commands

| Command | What it does |
|---------|-------------|
| `agent-memory init` | Create `.agent-memory/memory.json` |
| `agent-memory remember "text"` | Manually store one memory |
| `agent-memory extract FILE` | Auto-extract memories from a file |
| `agent-memory extract -` | Auto-extract from stdin / clipboard |
| `agent-memory recall` | Print all memories as a prompt prefix |
| `agent-memory export --format claude` | Export for Claude (`<context>` tags) |
| `agent-memory export --format chatgpt` | Export as ChatGPT system message JSON |
| `agent-memory export --format langchain` | Export as LangChain SystemMessage |
| `agent-memory list` | List all memories with source and importance |
| `agent-memory forget "keyword"` | Delete entries containing keyword |
| `agent-memory clear` | Delete all memories |
| `agent-memory clear --source auto-extracted` | Delete only auto-extracted memories |

---

## Export Formats

### `--format claude`

```xml
<context>
Project: my-project
[2026-06-09] [decision] (auto) We decided to use GraphQL instead of REST
[2026-06-09] [tech_stack] (auto) Using PostgreSQL, never MySQL
[2026-06-09] Code style: Black formatter, 88 char limit
</context>
```

### `--format chatgpt`

```json
{
  "role": "system",
  "content": "Project: my-project\n[2026-06-09] [decision] ..."
}
```

### `--format langchain`

```json
{
  "type": "system",
  "data": { "content": "..." }
}
```

---

## Recall Output

```
=== Project Memory ===
3 auto-extracted  |  2 manual
[2026-06-09] [decision] (auto) We decided to use GraphQL
[2026-06-09] [tech_stack] (auto) Using PostgreSQL, never MySQL
[2026-06-09] Code style: Black formatter, 88 char limit
======================
Copy into your AI conversation to restore context.
```

---

## Why not a vector database?

Your project context is small (under 50 entries), you know what it contains, and you want to paste it verbatim — not retrieve fuzzy semantic matches. A plain JSON file is human-readable, diffable in git, works offline, and requires zero infrastructure. When you have hundreds of entries with complex semantic relationships, embeddings make sense. Until then, a file you can `cat` in a terminal is strictly better.

---

## JSON Schema

Stored in `.agent-memory/memory.json`. Safe to commit to version control.

```json
{
  "version": "2.0",
  "project": "my-project",
  "created_at": "2026-06-09T10:00:00+00:00",
  "memories": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "content": "We use PostgreSQL, never MySQL",
      "source": "auto-extracted",
      "importance": 8,
      "created_at": "2026-06-09T10:00:00+00:00",
      "tags": ["tech_stack"]
    }
  ]
}
```

---

## Contributing

```bash
git clone https://github.com/camillezhu29-cyber/agent-memory.git
cd agent-memory
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

Open issues at [github.com/camillezhu29-cyber/agent-memory/issues](https://github.com/camillezhu29-cyber/agent-memory/issues).

---

## License

MIT © agent-memory contributors
