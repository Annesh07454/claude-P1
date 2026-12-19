import json
from datetime import datetime, timezone, timedelta

from src.orchestration.state_store import TieredStateStore


def test_add_and_filter_defects(tmp_path):
    store = TieredStateStore(tmp_path / "state.db")

    store.add_defect("run-1", {
        "id": "D1",
        "status": "open",
        "severity": "critical",
        "description": "Authentication failure",
    })

    store.add_defect("run-1", {
        "id": "D2",
        "status": "closed",
        "severity": "low",
        "description": "Minor formatting issue",
    })

    results = store.get_defects("run-1", status="open")

    assert len(results) == 1
    assert results[0]["id"] == "D1"


def test_state_survives_reopening_database(tmp_path):
    database = tmp_path / "state.db"

    store = TieredStateStore(database)
    store.add_defect("run-2", {
        "id": "D3",
        "status": "open",
        "severity": "high",
        "description": "API timeout",
    })

    recovered = TieredStateStore(database).recover("run-2")

    assert len(recovered) == 1
    assert recovered[0]["description"] == "API timeout"


def test_exports_hot_warm_and_cold_state(tmp_path):
    store = TieredStateStore(tmp_path / "state.db")

    defects = [
        ("D1", "critical"),
        ("D2", "high"),
        ("D3", "low"),
    ]

    for defect_id, severity in defects:
        store.add_defect("run-3", {
            "id": defect_id,
            "status": "open",
            "severity": severity,
            "description": f"Defect {defect_id}",
        })

    output = tmp_path / "state"
    store.export_state("run-3", output)

    assert len(json.loads((output / "hot_state.json").read_text())) == 1
    assert len(json.loads((output / "warm_state.json").read_text())) == 1
    assert len((output / "cold_state.jsonl").read_text().splitlines()) == 1


def test_forked_runs_are_isolated(tmp_path):
    store = TieredStateStore(tmp_path / "state.db")

    store.add_defect("parent", {
        "id": "D1",
        "status": "open",
        "severity": "high",
        "description": "Parent defect",
    })

    store.add_defect("fork", {
        "id": "D2",
        "status": "open",
        "severity": "low",
        "description": "Fork defect",
    })

    assert [d["id"] for d in store.get_defects("parent")] == ["D1"]
    assert [d["id"] for d in store.get_defects("fork")] == ["D2"]


def test_no_previous_run_starts_fresh(tmp_path):
    store = TieredStateStore(tmp_path / "state.db")

    result = store.choose_run()

    assert result["decision"] == "fresh"
    assert result["run_id"] is None


def test_recent_run_is_resumed(tmp_path):
    store = TieredStateStore(tmp_path / "state.db")
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)

    store.register_run("recent-run", now - timedelta(minutes=30))

    result = store.choose_run(now=now)

    assert result["decision"] == "resume"
    assert result["run_id"] == "recent-run"


def test_stale_run_starts_fresh(tmp_path):
    store = TieredStateStore(tmp_path / "state.db")
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)

    store.register_run("stale-run", now - timedelta(hours=2))

    result = store.choose_run(now=now)

    assert result["decision"] == "fresh"
    assert result["run_id"] is None


def test_run_at_staleness_boundary_is_resumed(tmp_path):
    store = TieredStateStore(tmp_path / "state.db")
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)

    store.register_run("boundary-run", now - timedelta(hours=1))

    result = store.choose_run(now=now)

    assert result["decision"] == "resume"
    assert result["run_id"] == "boundary-run"
