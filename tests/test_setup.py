import unittest

from httpx import ASGITransport, AsyncClient
from backend.main import app


class TestPreview(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")
        self.addAsyncCleanup(self.client.aclose)

    async def test_sizes_and_paths(self):
        for size in (50, 100, 200):
            result = await self.client.get("/api/preview", params={"count": size})
            self.assertEqual(result.status_code, 200)
            data = result.json()
            self.assertEqual(len(data["students"]), size)
            for student in data["students"]:
                route = data["paths"][student["path"]]
                self.assertIn(route[-1], [[0, 6], [6, 0]])
                for (x, y), (u, v) in zip(route, route[1:]):
                    self.assertTrue((x == u) != (y == v))

    async def test_replay_is_repeatable(self):
        a = (await self.client.get("/api/preview")).json()
        self.assertEqual(a, (await self.client.get("/api/preview")).json())

    async def test_rejects_unsupported_count(self):
        self.assertEqual((await self.client.get("/api/preview?count=999")).status_code, 422)


if __name__ == "__main__":
    unittest.main()
