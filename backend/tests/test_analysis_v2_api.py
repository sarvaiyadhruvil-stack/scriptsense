from datetime import datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api import analysis_v2
from app.core import security
from app.core.config import settings
from app.core.database import MockDatabase, get_database

PROSE = "The river flooded the valley twice that spring, and the farmers rebuilt the levees together. " * 30


@pytest.fixture()
def env(tmp_path, monkeypatch):
    db = MockDatabase(str(tmp_path / "db.json"))
    monkeypatch.setattr(analysis_v2, "TMP_DIR", tmp_path / "tmp")
    monkeypatch.setattr(settings, "SCRIPTSENSE_MODEL_DIR", "")
    analysis_v2.get_analyzer.cache_clear()
    app = FastAPI()
    app.include_router(analysis_v2.router, prefix="/api/v2")
    state = {"user": {"id": "alice", "role": "student"}}

    async def _db():
        return db

    app.dependency_overrides[get_database] = _db
    app.dependency_overrides[security.get_current_user] = lambda: state["user"]
    return TestClient(app), state, db, tmp_path


def _upload(client, name="essay.txt", data=PROSE.encode()):
    return client.post("/api/v2/documents", files={"file": (name, data)})


def test_upload_txt_parses_and_deletes_temp_file(env):
    client, _, _, tmp = env
    r = _upload(client)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["word_count"] == len(PROSE.split()) and "text" not in body
    assert list((tmp / "tmp").iterdir()) == []


def test_path_traversal_filename_is_not_used_as_path(env):
    client, _, _, tmp = env
    r = _upload(client, name="../../evil.txt")
    assert r.status_code == 200
    assert r.json()["filename"] == "evil.txt"
    assert not (tmp.parent / "evil.txt").exists()


def test_rejects_bad_type_and_mismatched_magic(env):
    client, *_ = env
    assert _upload(client, name="x.exe").status_code == 400
    assert _upload(client, name="x.pdf", data=b"not a pdf").status_code == 400
    assert _upload(client, name="x.txt", data=b"abc\x00def").status_code == 400


def test_rejects_oversize(env, monkeypatch):
    client, _, _, tmp = env
    monkeypatch.setattr(settings, "MAX_FILE_SIZE_MB", 0)
    assert _upload(client).status_code == 413
    assert list((tmp / "tmp").iterdir()) == []


def test_other_users_cannot_see_or_delete(env):
    client, state, *_ = env
    doc_id = _upload(client).json()["document_id"]
    state["user"] = {"id": "mallory", "role": "teacher"}
    assert client.get(f"/api/v2/documents/{doc_id}").status_code == 404
    assert client.delete(f"/api/v2/documents/{doc_id}").status_code == 404
    assert client.get("/api/v2/documents").json() == []
    state["user"] = {"id": "alice", "role": "student"}
    assert client.get(f"/api/v2/documents/{doc_id}").json()["text"] == PROSE


def test_ai_analysis_without_model_is_503_not_a_fake_score(env):
    client, *_ = env
    doc_id = _upload(client).json()["document_id"]
    r = client.post(f"/api/v2/documents/{doc_id}/ai-analysis")
    assert r.status_code == 503
    assert "MODEL_NOT_AVAILABLE" in r.text


def test_delete_and_retention_purge(env):
    import asyncio

    client, _, db, _ = env
    doc_id = _upload(client).json()["document_id"]
    assert client.delete(f"/api/v2/documents/{doc_id}").status_code == 200
    assert client.get(f"/api/v2/documents/{doc_id}").status_code == 404
    old_id = _upload(client).json()["document_id"]
    asyncio.run(db.documents_v2.update_one(
        {"_id": old_id}, {"$set": {"expires_at": datetime.now(timezone.utc) - timedelta(days=1)}}))
    assert asyncio.run(analysis_v2.purge_expired(db)) == 1
    assert client.get(f"/api/v2/documents/{old_id}").status_code == 404
