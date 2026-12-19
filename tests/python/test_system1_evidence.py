import json
from collections import defaultdict
from pathlib import Path


FOLDER = Path("submission/system1_agentic_loop")


def load_jsonl(filename):
    path = FOLDER / filename
    return [
        json.loads(line)
        for line in path.read_text().splitlines()
        if line.strip()
    ]


def test_agentic_loop_evidence_files_exist():
    assert (FOLDER / "run_artifact.jsonl").is_file()
    assert (FOLDER / "trace_stop_reason.jsonl").is_file()
    assert (FOLDER / "reflection.md").is_file()


def test_run_artifact_contains_valid_json():
    rows = load_jsonl("run_artifact.jsonl")

    assert len(rows) == 3
    assert all(isinstance(row, dict) for row in rows)


def test_stop_reason_trace_contains_valid_json():
    rows = load_jsonl("trace_stop_reason.jsonl")

    assert len(rows) == 6
    assert all(isinstance(row, dict) for row in rows)


def test_every_claim_has_tool_use_then_end_turn():
    traces = load_jsonl("trace_stop_reason.jsonl")
    grouped = defaultdict(list)

    for row in traces:
        grouped[row["claimId"]].append(row)

    assert set(grouped) == {"C1", "C2", "C3"}

    for claim_id, turns in grouped.items():
        turns.sort(key=lambda row: row["turn"])

        assert [row["stop_reason"] for row in turns] == [
            "tool_use",
            "end_turn",
        ], f"Unexpected stop-reason sequence for {claim_id}"

        assert [row["turn"] for row in turns] == [1, 2]


def test_tool_use_records_execution():
    traces = load_jsonl("trace_stop_reason.jsonl")
    tool_events = [
        row for row in traces
        if row["stop_reason"] == "tool_use"
    ]

    assert len(tool_events) == 3

    for event in tool_events:
        assert event["action"] == "execute_tool"
        assert event["tool_name"] == "verify_claim"


def test_final_routing_matches_trace():
    artifacts = load_jsonl("run_artifact.jsonl")
    traces = load_jsonl("trace_stop_reason.jsonl")

    final_events = {
        row["claimId"]: row
        for row in traces
        if row["stop_reason"] == "end_turn"
    }

    assert len(artifacts) == 3
    assert len(final_events) == 3

    for artifact in artifacts:
        claim_id = artifact["claim_id"]
        assert claim_id in final_events
        assert artifact["routing_decision"] == final_events[claim_id]["action"]


def test_all_evidence_uses_same_run_id():
    artifacts = load_jsonl("run_artifact.jsonl")
    traces = load_jsonl("trace_stop_reason.jsonl")

    run_ids = {
        row["run_id"]
        for row in artifacts + traces
    }

    assert len(run_ids) == 1
