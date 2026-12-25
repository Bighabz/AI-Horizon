"""Entries can have empty fields (no classification, a task without an id). Filters and search must still answer."""
import importlib
from types import SimpleNamespace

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
    assert [entry["artifact_id"] for entry in main.search_evidence_store("triage")] == ["a1"]


def test_assistant_context_never_says_none(main):
    context = main.build_context_from_evidence(main.evidence_store)
    assert "None" not in context
    assert "**Classification**: Replace" in context and "**Confidence**: 90%" in context
    assert context.count("**Classification**") == 1  # learning resources have no classification
    assert "T0123: Triage" in context and "Untitled" in context


@pytest.mark.parametrize("question, expected", [
    ("Show me the evidence for alert triage", ["a1"]),
    ("What about t0123?", ["a1"]),
    ("Which tasks will AI replace?", ["a1"]),
    ("Courses for an analyst", ["a2", "a1"]),
    ("Show me evidence for alerts", []),  # one word in the summary is not enough for a source
    ("What is the weather in Paris?", []),
    ("hello", []),
    ("", []),
])
def test_assistant_finds_entries_by_words(main, question, expected):
    assert [entry["artifact_id"] for entry in main.search_evidence_store(question)] == expected


@pytest.fixture
def ask(main, client, monkeypatch):
    def send(question, gemini):
        main.evidence_store[1]["source_url"] = "https://example.org/course"
        monkeypatch.setattr(main, "client", object())
        monkeypatch.setattr(main, "call_with_retry", gemini)
        response = client.post("/api/chat", json={"message": question})
        assert response.status_code == 200, response.text
        return response.json()

    return send


def test_answer_names_its_sources(ask):
    answer = ask("Is there a course for an analyst?", lambda request: SimpleNamespace(text="Yes, one."))
    assert answer["output"] == "Yes, one."
    assert answer["sources"] == ["https://example.org/course"]


@pytest.mark.parametrize("problem", ["empty", "limit", "error"])
def test_entries_are_listed_when_the_ai_does_not_answer(main, ask, problem):
    def gemini(request):
        if problem == "empty":
            return SimpleNamespace(text="")
        raise main.RateLimitError("limit") if problem == "limit" else RuntimeError("broken")

    answer = ask("Is there a course for an analyst?", gemini)
    assert "A course" in answer["output"] and "Learning resource" in answer["output"]
    assert "None" not in answer["output"]
    assert answer["sources"] == ["https://example.org/course"]


def test_a_huge_message_never_reaches_the_ai(main, client, monkeypatch):
    asked = []
    monkeypatch.setattr(main, "client", object())
    monkeypatch.setattr(main, "call_with_retry", lambda request: asked.append(1) or SimpleNamespace(text="ok"))
    assert client.post("/api/chat", json={"message": "a" * 4001}).status_code == 422
    assert client.post("/api/chat", json={"message": "a" * 4000}).status_code == 200
    assert len(asked) == 1


@pytest.mark.parametrize("question, expected", [
    ("What about T0123?", True),
    ("PR-VAM-001", True),
    ("tell me about pr-vam", True),
    ("Is 5020 safe?", True),
    ("What changes in 2026?", False),
    ("AI-led work", False),
])
def test_task_numbers_in_a_question(main, monkeypatch, question, expected):
    tasks = [{"task_id": "PR-VAM-001-T0123"}, {"task_id": "5020"}]
    monkeypatch.setattr(main, "evidence_store", [{"artifact_id": "b1", "title": "x", "dcwf_tasks": tasks}])
    assert bool(main.search_evidence_store(question)) is expected


def test_one_odd_entry_breaks_nothing(main, client, ask, monkeypatch):
    """The AI fills these fields, so they can hold anything."""
    odd = {"artifact_id": "odd", "title": "word " * 100, "classification": 1, "confidence": "high", "work_role": {"name": "x"},
           "work_roles": [None, {"name": "x"}, "Analyst"], "dcwf_tasks": ["T0001", None, {"task_id": 7}], "key_findings": [{"finding": "x"}],
           "ai_tools_mentioned": "ChatGPT", "rationale": ["a", "b"], "submission_type": "evidence", "stored_at": "2026-01-03"}
    monkeypatch.setattr(main, "load_artifacts", lambda: [dict(odd), *map(dict, ENTRIES)])
    main.load_evidence_store()
    assert "word " * 41 not in main.build_context_from_evidence(main.evidence_store)  # a long title is cut for the AI
    for path in ("resources", "skills", "stats", "roles", "search", "evidence/artifact/odd"):
        assert client.get(f"/api/{path}").status_code == 200, path
    assert ask("What about T0001 for an analyst?", lambda request: SimpleNamespace(text="ok"))["output"] == "ok"
