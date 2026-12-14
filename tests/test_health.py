import os

os.environ["LLM_MOCK_MODE"] = "true"

from fastapi.testclient import TestClient

from src.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "mock_mode" in data


def test_chat_mock():
    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "你好"}],
            "stream": False,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mock"] is True
    assert "Mock" in data["answer"]
    assert data["session_id"]
