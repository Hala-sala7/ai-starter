import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("LLM_MODE", "mock")
    from app.main import app

    with TestClient(app) as c:
        yield c


def test_create_list_get_delete(client):
    r = client.post("/api/notes", json={"title": "A", "content": "Hello world."})
    assert r.status_code == 201
    note_id = r.json()["id"]
    assert [n["id"] for n in client.get("/api/notes").json()] == [note_id]
    assert client.get(f"/api/notes/{note_id}").json()["content"] == "Hello world."
    assert client.delete(f"/api/notes/{note_id}").status_code == 204
    assert client.get(f"/api/notes/{note_id}").status_code == 404


def test_data_persists_across_restart(client, tmp_path):
    client.post("/api/notes", json={"title": "Keep", "content": "Persist me."})
    from app.main import app

    with TestClient(app) as fresh:  # new app lifespan, same DB file
        assert fresh.get("/api/notes").json()[0]["title"] == "Keep"


def test_upload_txt_ok(client):
    r = client.post("/api/notes/upload", files={"file": ("p.txt", b"Policy text.", "text/plain")})
    assert r.status_code == 201
    assert r.json()["title"] == "p.txt"


@pytest.mark.parametrize(
    "name,body,status",
    [
        ("p.pdf", b"x", 400),  # wrong type
        ("p.txt", b"   ", 400),  # empty
        ("p.txt", b"a" * 1_000_001, 413),  # too large
        ("p.txt", b"\xff\xfe\xfa", 400),  # not utf-8
    ],
        ids=["wrong_type", "empty", "too_large", "not_utf8"],
)
def test_upload_rejects_bad_files(client, name, body, status):
    r = client.post("/api/notes/upload", files={"file": (name, body, "text/plain")})
    assert r.status_code == status


def test_validation_rejects_empty_title(client):
    assert client.post("/api/notes", json={"title": "", "content": "x"}).status_code == 422


def test_summarize_mock_is_labelled(client):
    note_id = client.post("/api/notes", json={"title": "A", "content": "One. Two. Three."}).json()["id"]
    body = client.post(f"/api/notes/{note_id}/summarize").json()
    assert body["mode"] == "mock"
    assert body["result"]["summary"].startswith("[MOCK]")


def test_summarize_missing_note_404(client):
    assert client.post("/api/notes/999/summarize").status_code == 404


def test_provider_failure_returns_502(client, monkeypatch):
    from app import llm

    def boom(*a, **k):
        raise llm.LLMError("LLM provider timed out")

    monkeypatch.setenv("LLM_MODE", "real")
    monkeypatch.setattr(llm, "_call_provider", boom)
    note_id = client.post("/api/notes", json={"title": "A", "content": "x."}).json()["id"]
    r = client.post(f"/api/notes/{note_id}/summarize")
    assert r.status_code == 502
    assert "timed out" in r.json()["detail"]


def test_invalid_model_json_is_rejected():
    from app import llm

    with pytest.raises(llm.LLMError):
        llm.parse_summary("Sure! Here is your summary without JSON")
    with pytest.raises(llm.LLMError):
        llm.parse_summary('{"key_points": ["missing summary"]}')
    ok = llm.parse_summary('Here: {"summary": "Fine", "key_points": ["a"]}')
    assert ok.summary == "Fine"


# --- Ask a question about a document ---

DOC = "Employees get 20 days of annual leave. Remote work is allowed on Fridays."


def _new_note(client, content=DOC):
    return client.post("/api/notes", json={"title": "Policy", "content": content}).json()["id"]


def test_ask_mock_found_answer(client):
    note_id = _new_note(client)
    r = client.post(f"/api/notes/{note_id}/ask", json={"question": "How many days of annual leave?"})
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "mock"
    assert body["result"]["found"] is True
    assert body["result"]["answer"].startswith("[MOCK]")
    assert "20 days" in body["result"]["answer"]


def test_ask_mock_not_in_document(client):
    note_id = _new_note(client)
    r = client.post(f"/api/notes/{note_id}/ask", json={"question": "What is the parking policy?"})
    assert r.status_code == 200
    result = r.json()["result"]
    assert result["found"] is False
    assert result["answer"].startswith("[MOCK]")
    assert "does not contain" in result["answer"]


def test_ask_missing_note_404(client):
    assert client.post("/api/notes/999/ask", json={"question": "Anything?"}).status_code == 404


@pytest.mark.parametrize("question", ["", "q" * 501], ids=["empty", "too_long"])
def test_ask_rejects_bad_question(client, question):
    note_id = _new_note(client)
    assert client.post(f"/api/notes/{note_id}/ask", json={"question": question}).status_code == 422


def test_ask_provider_failure_returns_502(client, monkeypatch):
    from app import llm

    def boom(*a, **k):
        raise llm.LLMError("LLM provider timed out")

    monkeypatch.setenv("LLM_MODE", "real")
    monkeypatch.setattr(llm, "_call_provider", boom)
    note_id = _new_note(client)
    r = client.post(f"/api/notes/{note_id}/ask", json={"question": "Leave days?"})
    assert r.status_code == 502
    assert "timed out" in r.json()["detail"]


def test_invalid_answer_json_is_rejected():
    from app import llm

    with pytest.raises(llm.LLMError):
        llm.parse_answer("The answer is 20 days.")
    with pytest.raises(llm.LLMError):
        llm.parse_answer('{"answer": "20 days"}')  # missing "found"
    ok = llm.parse_answer('Result: {"answer": "20 days", "found": true}')
    assert ok.answer == "20 days" and ok.found is True
