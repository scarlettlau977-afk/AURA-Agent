from unittest import IsolatedAsyncioTestCase
from uuid import uuid4

from httpx import ASGITransport, AsyncClient

from backend.app.main import create_app

ROOT = "/api/v1/tasks"
MAP = {"width": 5, "height": 3, "start": [0, 1], "goal": [4, 1]}


class TaskApiTests(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=create_app()),
                                  base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)
        response = await self.client.post(ROOT, json=MAP)
        self.assertEqual(response.status_code, 201)
        self.initial = response.json()
        self.url = ROOT + "/" + self.initial["task_id"]

    async def control(self, action):
        response = await self.client.post(self.url + "/controls", json={"action": action})
        self.assertEqual(response.status_code, 200)
        return response.json()

    async def test_detour(self):
        self.assertEqual((await self.control("step"))["position"], [1, 1])
        changed = await self.client.post(self.url + "/obstacles", json={"cell": [2, 1]})
        self.assertEqual(changed.json()["map_version"], 1)
        result = await self.control("step")
        self.assertEqual(result["position"], [1, 1])
        self.assertEqual(result["events"][-1]["kind"], "replanned")
        for _ in range(5):
            result = await self.control("step")
            self.assertNotEqual(result["position"], [2, 1])
        self.assertEqual(result["state"], "completed")
        self.assertEqual(result["position"], MAP["goal"])
        self.assertEqual((await self.client.get(self.url)).json(), result)

    async def test_isolated_tasks_and_controls(self):
        other = (await self.client.post(ROOT, json=MAP)).json()
        self.assertNotEqual(self.initial["task_id"], other["task_id"])
        paused = await self.control("pause")
        self.assertEqual(paused["state"], "paused")
        self.assertEqual(await self.control("step"), paused)
        await self.control("resume")
        self.assertEqual((await self.control("step"))["position"], [1, 1])
        cancelled = await self.control("cancel")
        self.assertEqual(cancelled["state"], "cancelled")
        self.assertEqual(await self.control("step"), cancelled)
        response = await self.client.post(self.url + "/obstacles", json={"cell": [2, 0]})
        self.assertEqual(response.status_code, 409)
        self.assertEqual((await self.client.get(ROOT + "/" + other["task_id"])).json(), other)

    async def test_no_path_is_a_task_result(self):
        wall = [[2, y] for y in range(3)]
        response = await self.client.post(ROOT, json={**MAP, "obstacles": wall})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["state"], "failed")
        self.assertEqual(response.json()["events"][-1]["error"], "NO_PATH")

    async def test_invalid_tasks(self):
        for change in ({"width": 65}, {"height": 0}, {"start": [True, 1]},
                       {"goal": ["4", 1]}, {"obstacles": [[0, 1]]},
                       {"goal": [5, 1]}, {"unknown": 1}):
            with self.subTest(change=change):
                response = await self.client.post(ROOT, json={**MAP, **change})
                self.assertEqual(response.status_code, 422)

    async def test_invalid_commands_preserve_state(self):
        for route, payload in [("/controls", {"action": "execute"}),
                               ("/controls", {"action": "step", "extra": 1}),
                               ("/obstacles", {"cell": [0, 1]}),
                               ("/obstacles", {"cell": [1, -1]})]:
            response = await self.client.post(self.url + route, json=payload)
            self.assertEqual(response.status_code, 422)
        self.assertEqual((await self.client.get(self.url)).json(), self.initial)

    async def test_missing_task(self):
        response = await self.client.get(f"{ROOT}/{uuid4()}")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "TASK_NOT_FOUND")

    async def test_api_docs(self):
        self.assertEqual((await self.client.get("/docs")).status_code, 200)
        paths = (await self.client.get("/openapi.json")).json()["paths"]
        self.assertEqual(len(paths), 5)
        self.assertIn("/api/v1/tasks/agent", paths)

    async def test_healthz(self):
        response = await self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "service": "aura-agent"})
