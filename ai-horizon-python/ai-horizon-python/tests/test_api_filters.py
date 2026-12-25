"""Entries can have empty fields (no classification, a task without an id). Filters and search must still answer."""
import importlib

import pytest
from fastapi.testclient import TestClient

ENTRIES = [
    {"artifact_id": "a1", "title": "Triage with AI", "classification": "Replace", "confidence": 0.9, "work_role": "Analyst",
     "work_roles": ["Analyst"], "dcwf_tasks": [{"task_id": "T0123", "task_name": "Triage"}], "key_findings": ["faster"],
     "rationale": "AI sorts alerts", "submission_type": "evidence", "stored_at": "2026-01-02"},
    {"artifact_id": "a2", "title": "A course", "classification": None, "confidence": 0.7, "work_role": None,
     "work_roles": ["Analyst"], "dcwf_tasks": [{"task_id": None, "task_name": None}], "key_findings": [],
     "rationale": "", "submission_type": "resource", "stored_at": "2026-01-01"},
    {"artifact_id": "a3", "title": None, "classification": None, "confidence": None, "work_role": None, "work_roles": None,
     "dcwf_tasks": None, "key_findings": None, "rationale": None, "submission_type": None, "stored_at": None},
]


@pytest.fixture
def main(monkeypatch):
    # Stub the database before the app is imported, as in test_api_import.py.
    import src.api.db as db

    monkeypatch.setattr(db, "init_db", lambda: None)
    monkeypatch.setattr(db, "load_artifacts", lambda: [])
    module = importlib.import_module("src.api.main")
    monkeypatch.setattr(module, "evidence_store", [dict(entry) for entry in ENTRIES])
    return module


@pytest.fixture
def client(main):
    return TestClient(main.app, raise_server_exceptions=False)


def ids(response):
    assert response.status_code == 200, response.text
    return [entry["artifact_id"] for entry in response.json()["resources"]]


@pytest.mark.parametrize("params, expected", [
    ({}, ["a1", "a2", "a3"]),
    ({"classification": "replace"}, ["a1"]),
    ({"classification": "Remain Human"}, []),
    ({"classification": ["Remain Human", "Replace"]}, ["a1"]),
    ({"classification": ""}, ["a1", "a2", "a3"]),
    ({"dcwf_task": "t0123"}, ["a1"]),
    ({"role": "analyst"}, ["a1", "a2"]),
    ({"role": ["Pilot", "Analyst"]}, ["a1", "a2"]),
    ({"role": "Pilot"}, []),
    ({"submission_type": "resource"}, ["a2"]),
    ({"submission_type": "evidence"}, ["a1", "a3"]),
    ({"query": "alerts"}, ["a1"]),
])
def test_resource_filters_survive_empty_fields(client, params, expected):
    assert ids(client.get("/api/resources", params=params)) == expected


def test_local_search_survives_empty_fields(main):
    assert main.count_evidence_for_task("T0123") == 1
    found = main.search_local_evidence("triage", {"classification": "Replace"})
    assert [task["task_id"] for task in found] == ["T0123"]
    assert main.search_local_evidence("nothing like this", {}) == []
    assert [entry["artifact_id"] for entry in main.search_evidence_store("alerts")] == ["a1"]


def test_assistant_context_never_says_none(main):
    context = main.build_context_from_evidence(main.evidence_store)
    assert "None" not in context
    assert "**Classification**: Replace" in context and "**Confidence**: 90%" in context
    assert context.count("**Classification**") == 1  # learning resources have no classification
    assert "T0123: Triage" in context and "Untitled" in context
