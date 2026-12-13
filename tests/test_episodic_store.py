from agent_episodic_store import EpisodicStore
from agent_episodic_store.cli import main


def test_add_search_recent():
    store = EpisodicStore()
    store.add("The user likes sqlite", ["pref"], created_at=1000)
    store.add("The user asked about pasta", ["food"], created_at=2000)
    results = store.search("sqlite", now=3000)
    assert results[0]["text"] == "The user likes sqlite"
    assert store.recent(limit=1)[0]["text"] == "The user asked about pasta"


def test_recency_decay_prefers_newer():
    store = EpisodicStore()
    store.add("same text here", ["x"], created_at=1000)
    store.add("same text here", ["y"], created_at=9000)
    results = store.search("same text", now=10000, half_life_seconds=1000)
    assert results[0]["tags"] == ["y"]


def test_consolidate_duplicates():
    store = EpisodicStore()
    store.add("Duplicate   entry", importance=2, created_at=1)
    store.add("duplicate entry", importance=1, created_at=2)
    assert store.consolidate() == 1


def test_cli(tmp_path, capsys):
    db = tmp_path / "ep.db"
    assert main(["add", "hello episodic world", "--tag", "demo", "--db", str(db)]) == 0
    assert main(["search", "episodic", "--db", str(db)]) == 0
    assert "hello episodic world" in capsys.readouterr().out
