# agent-episodic-store

Local SQLite FTS5 episodic memory store with recency decay, tags, and duplicate consolidation.
Written in Python for agentic AI systems and MCP servers, it runs locally and its test suite is fully testable offline.

## Problem

Agents need searchable long-term memory without a vector service. SQLite FTS5 gives full-text ranking locally; recency decay keeps fresh facts ahead of stale ones.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Add and search episodes:

```bash
agent-episodic-store add "User prefers concise answers" --tag pref --db episodes.db
agent-episodic-store search concise --db episodes.db
```

3. Python API:

```python
from agent_episodic_store import EpisodicStore

store = EpisodicStore("episodes.db")
print(store.search("sqlite"))
```

## Architecture

Episodes live in a table mirrored into an FTS5 index by trigger. Search combines BM25 rank with exponential recency decay and importance. Consolidation removes normalized exact duplicates, keeping the most important row.

## Usage

CLI commands: `add TEXT [--tag TAG] [--importance N] [--db PATH]` and `search QUERY [--db PATH] [--top-k N]`.

## License

Apache-2.0. See [LICENSE](LICENSE).
