from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
import pytest

from backend.app.main import create_app

ROOT = "/api/v1/tasks"


@pytest.fixture
def client():
    with TestClient(create_app()) as api:
        yield api


def submit(client, text, mode="rules"):
    return client.post(ROOT + "/agent", json=dict(
        width=16, height=10, start=[1, 7], obstacles=[[4, 3]], text=text, mode=mode))


def test_round_trip(client):
    task = submit(client, "先去补给站，然后返回充电站").json()
    assert task["plan"] == [[14, 2], [1, 7]]
    url = ROOT + "/" + task["task_id"]
    cell = task["events"][-1]["path"][1]
    client.post(url + "/obstacles", json={"cell": cell})
    for _ in range(50):
        task = client.post(url + "/controls", json={"action": "step"}).json()
        assert task["position"] != cell
        if task["state"] != "running":
            break
    assert task["state"] == "completed" and task["position"] == [1, 7]
    kinds = [event["kind"] for event in task["events"]]
    assert kinds.count("navigate") == 2 and kinds.count("replanned") == 1
    assert task["map_version"] == 1


@pytest.mark.parametrize("text", ["去仓库", "去(16,1)", "去(1,7)，再去(4,3)",
                                  "再".join(["去补给站"] * 9)])
def test_reject(client, text):
    assert submit(client, text).status_code == 422


def test_model(client, monkeypatch):
    monkeypatch.setenv("AURA_OLLAMA_MODEL", "test")
    with patch("backend.app.agent.httpx.AsyncClient.post") as post:
        post.return_value = Mock()
        for tool, status in [("shell", 422), ("navigate", 201)]:
            post.return_value.json.return_value = {"message": {"content":
                '{"steps":[{"tool":"' + tool + '","target":[2,7]}]}'}}
            assert submit(client, "去隔壁", "ollama").status_code == status
        post.return_value.json.return_value = {"message": {"content": "invalid"}}
        assert submit(client, "去隔壁", "ollama").status_code == 422
    monkeypatch.delenv("AURA_OLLAMA_MODEL")
    assert submit(client, "去隔壁", "ollama").status_code == 503
