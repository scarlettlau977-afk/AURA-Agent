from fastapi.testclient import TestClient

from backend.app.main import create_app


def test_websocket_stream_receives_initial_and_control_update():
    app = create_app()
    with TestClient(app) as client:
        created = client.post("/api/v1/tasks", json={
            "width": 5, "height": 3, "start": [0, 1], "goal": [4, 1]}).json()
        url = "/api/v1/tasks/" + created["task_id"] + "/stream"
        with client.websocket_connect(url) as socket:
            initial = socket.receive_json()
            assert initial["position"] == [0, 1]
            socket.send_json({"action": "step"})
            updated = socket.receive_json()
            assert updated["position"] == [1, 1]
            socket.send_json({"action": "ping"})
            assert socket.receive_json() == {"type": "pong"}


def test_websocket_rejects_unknown_task():
    app = create_app()
    with TestClient(app) as client:
        try:
            client.websocket_connect("/api/v1/tasks/00000000-0000-0000-0000-000000000000/stream")
        except Exception as error:
            assert "4404" in str(error)
