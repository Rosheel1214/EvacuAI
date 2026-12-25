"""Checks that the dashboard shows the same results as the separate pages."""
import json
import re
import unittest

from httpx import ASGITransport, AsyncClient

from backend import emergency_crowd, risk_crowd, smart_crowd
from backend.dashboard import FRONTEND, TABS, app


class DashboardTests(unittest.IsolatedAsyncioTestCase):
    async def get(self, url):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            return await client.get(url)

    async def test_every_tab_opens_with_all_its_files(self):
        for url, name in TABS:
            page = await self.get(url)
            self.assertEqual(page.status_code, 200)
            self.assertEqual(page.text.count("<nav"), 1)
            self.assertIn(f'<a href="{url}" aria-current="page">{name}</a>', page.text)
            files = re.findall(r'(?:href|src)="([^"]+\.(?:css|js))"', page.text)
            self.assertGreaterEqual(len(files), 3)
            for file in files:
                path = file if file.startswith("/") else url + file
                self.assertEqual((await self.get(path)).status_code, 200, path)

    async def test_results_match_the_separate_pages(self):
        same = (("/api/compare?size=25", smart_crowd.comparison(25)),
                ("/api/runs?size=25", risk_crowd.runs(25)),
                ("/api/decisions?size=25", risk_crowd.decisions(25)),
                ("/api/scenarios", emergency_crowd.scenarios()))
        for url, expected in same:
            with self.subTest(url=url):
                answer = (await self.get(url)).json()
                self.assertEqual(answer, json.loads(json.dumps(expected)))
        play = (await self.get("/api/play?size=25&scenario=3-main-gate-closed")).json()
        old = emergency_crowd.play_scenario(25, "3-main-gate-closed")
        for name in ("basic", "smart"):
            self.assertEqual(play[name]["summary"], old[name]["summary"])
            self.assertEqual([s["end"] for s in play[name]["students"]],
                             [s["end"] for s in old[name]["students"]])
        self.assertEqual(len(play["why"]), 25)
        self.assertIn("nearest gate", play["why"][0])

    async def test_both_methods_start_with_the_same_students(self):
        play = (await self.get("/api/play?size=25&scenario=5-everything")).json()
        who = [[(s["id"], s["speed"], s["building"]) for s in play[name]["students"]]
               for name in ("basic", "smart")]
        self.assertEqual(who[0], who[1])

    async def test_mistakes_get_a_clear_answer(self):
        for url, code in (("/api/play?size=26", 400), ("/api/play?size=25&scenario=none", 404),
                          ("/api/compare?size=26", 400), ("/api/runs?size=26", 400),
                          ("/api/decisions?size=25&prior=2", 400)):
            self.assertEqual((await self.get(url)).status_code, code, url)

    def test_page_has_everything_the_scripts_look_for(self):
        html = (FRONTEND / "dashboard" / "index.html").read_text(encoding="utf-8")
        for file in ("emergency/emergency.js", "dashboard/dashboard.js"):
            script = (FRONTEND / file).read_text(encoding="utf-8")
            for name in re.findall(r"\$\('(\w+)'\)", script):
                self.assertIn(f'id="{name}"', html, file)


if __name__ == "__main__":
    unittest.main()
