"""Unit and FastAPI route tests for PromptAI backend flows (no external DB/LLM required)."""

from types import SimpleNamespace
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

import server
from services.feedback import PromptFeedbackBody, emit_prompt_aii_learning_signal


class _FakeCollection:
    def __init__(self):
        self.find_one_result = None
        self.find_docs = []
        self.last_find_filter = None
        self.inserted = []
        self.updated = []
        self.deleted = []
        self.matched_count = 1

    async def find_one(self, query, projection=None):
        self.last_find_filter = query
        return self.find_one_result

    def find(self, query, projection=None):
        self.last_find_filter = query
        docs = list(self.find_docs)

        class _Cursor:
            async def to_list(self, _limit):
                return docs

        return _Cursor()

    async def insert_one(self, doc):
        self.inserted.append(doc)
        return SimpleNamespace(inserted_id="fake_id")

    async def update_one(self, query, update, upsert=False):
        self.updated.append((query, update, upsert))
        return SimpleNamespace(matched_count=self.matched_count, modified_count=self.matched_count)

    async def delete_one(self, query):
        self.deleted.append(query)
        return SimpleNamespace(deleted_count=1)


class _FakeDB:
    def __init__(self):
        self.users = _FakeCollection()
        self.promptlets = _FakeCollection()
        self.favorites = _FakeCollection()
        self.prompt_history = _FakeCollection()
        self.prompt_feedback = _FakeCollection()


@pytest.fixture
def client():
    return TestClient(server.app)


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["service"] == "promptai"


def test_optimize_prompt_handles_depth_and_request_id(monkeypatch, client):
    fake_db = _FakeDB()
    user = {
        "user_id": "user_1",
        "email": "u@example.com",
        "subscription": "free",
        "credits_balance": 10,
        "credits_used": 0,
    }
    fake_db.users.find_one_result = user
    monkeypatch.setattr(server, "db", fake_db)

    captured = {}

    async def fake_generate_text(*, instruction, user_text, request_id=None, context=None):
        captured["instruction"] = instruction
        captured["user_text"] = user_text
        captured["request_id"] = request_id
        captured["context"] = context
        return "Optimized production prompt"

    import services.nimo_client as nimo_client
    monkeypatch.setattr(nimo_client, "generate_text", fake_generate_text)

    token = server.create_access_token("user_1", "u@example.com")
    res = client.post(
        "/api/generate/optimize",
        json={
            "idea": "Prompt depth: high-level\nLaunch a developer newsletter",
            "model": "Claude",
            "category": "Writing",
            "request_id": "req-abc-123",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["prompt"] == "Optimized production prompt"
    assert body["request_id"] == "req-abc-123"
    assert body["prompt_depth"] == "high-level"
    assert body["credits"]["balance"] == 7

    assert captured["request_id"] == "req-abc-123"
    assert captured["context"] == {"promptDepth": "high-level"}
    # History title should be the clean user idea, not "Prompt depth: high-level".
    assert fake_db.prompt_history.inserted[0]["promptlet_name"] == "Launch a developer newsletter"


def test_optimize_prompt_rejects_when_credits_insufficient(monkeypatch, client):
    fake_db = _FakeDB()
    fake_db.users.find_one_result = {
        "user_id": "user_2",
        "email": "low@example.com",
        "subscription": "free",
        "credits_balance": 2,
        "credits_used": 98,
    }
    monkeypatch.setattr(server, "db", fake_db)
    token = server.create_access_token("user_2", "low@example.com")

    res = client.post(
        "/api/generate/optimize",
        json={"idea": "Build a CLI", "model": "Cursor", "category": "Coding"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 402


def test_toggle_favorite_accepts_slug(monkeypatch, client):
    fake_db = _FakeDB()
    fake_db.users.find_one_result = {
        "user_id": "user_3",
        "email": "fav@example.com",
        "subscription": "free",
    }
    fake_db.promptlets.find_one_result = {"promptlet_id": "plet_my-slug"}
    monkeypatch.setattr(server, "db", fake_db)
    token = server.create_access_token("user_3", "fav@example.com")

    res = client.post(
        "/api/promptlets/my-slug/favorite",
        json={"favorite": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200, res.text
    assert res.json() == {"ok": True, "favorited": True}
    assert fake_db.favorites.updated[0][0] == {"user_id": "user_3", "promptlet_id": "plet_my-slug"}


def test_refresh_token_rejects_revoked_tokens(monkeypatch, client):
    fake_db = _FakeDB()
    future_ts = int(datetime.now(timezone.utc).timestamp()) + 3600
    fake_db.users.find_one_result = {
        "user_id": "user_4",
        "email": "revoked@example.com",
        "tokens_valid_from": future_ts,
    }
    monkeypatch.setattr(server, "db", fake_db)

    refresh = server.create_refresh_token("user_4")
    res = client.post("/api/auth/refresh", cookies={"refresh_token": refresh})
    assert res.status_code == 401
    assert "revoked" in res.json()["detail"].lower()


def test_list_promptlets_escapes_special_regex_chars(monkeypatch, client):
    fake_db = _FakeDB()
    monkeypatch.setattr(server, "db", fake_db)

    res = client.get("/api/promptlets", params={"q": "[unclosed(regex*"})
    assert res.status_code == 200
    or_clauses = fake_db.promptlets.last_find_filter["$or"]
    assert or_clauses[0]["name"]["$regex"] == r"\[unclosed\(regex\*"


def test_admin_update_promptlet_increments_version_atomically(monkeypatch, client):
    fake_db = _FakeDB()
    fake_db.users.find_one_result = {
        "user_id": "admin_1",
        "email": "admin@example.com",
        "role": "admin",
        "subscription": "pro",
    }
    monkeypatch.setattr(server, "db", fake_db)
    token = server.create_access_token("admin_1", "admin@example.com")

    res = client.patch(
        "/api/admin/promptlets/demo-slug",
        json={
            "name": "Demo Promptlet",
            "category": "Coding",
            "plan": "free",
            "description": "Updated description for demo promptlet.",
            "prompt": "Write clean Python code.",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    _, update_doc, _ = fake_db.promptlets.updated[0]
    assert update_doc["$inc"] == {"version": 1}
    assert "version" not in update_doc["$set"]


@pytest.mark.asyncio
async def test_feedback_signal_skips_share_and_missing_key(monkeypatch):
    monkeypatch.delenv("NIMO_INTEGRATION_KEY", raising=False)
    body = PromptFeedbackBody(
        request_id="req-1",
        feedback="like",
        idea="secret idea",
        prompt="secret prompt",
        model="Claude",
        category="Coding",
    )
    assert await emit_prompt_aii_learning_signal(body) is False

    share_body = PromptFeedbackBody(
        request_id="req-2",
        feedback="share",
        idea="idea",
        prompt="prompt",
        model="Claude",
        category="Coding",
    )
    monkeypatch.setenv("NIMO_INTEGRATION_KEY", "test-key")
    assert await emit_prompt_aii_learning_signal(share_body) is False
