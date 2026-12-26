import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app  # noqa: E402
import demo_client  # noqa: E402


class LogicTests(unittest.TestCase):
    def test_match_ranks_backend_first(self):
        result = app.match_jobs({"skills": ["python", "fastapi", "postgresql"],
                                 "location": "Bengaluru", "role": "backend"})
        self.assertTrue(result["sample_data"])
        self.assertEqual(result["jobs"][0]["id"], "sample-backend-1")
        self.assertGreaterEqual(result["jobs"][0]["score"], 80)

    def test_fit_names_missing_skills(self):
        result = app.check_fit({"skills": ["py", "postgres"], "job_id": "sample-backend-1"})
        self.assertEqual(result["matched_skills"], ["python", "postgresql"])
        self.assertIn("fastapi", result["missing_skills"])

    def test_intro_uses_given_proof_only(self):
        result = app.draft_intro({"name": "Sudharsan", "role": "Backend Engineer",
                                  "company": "Acme", "skills": ["python"],
                                  "proof": "I built a live product"})
        self.assertIn("I built a live product.", result["intro"])
        self.assertLess(result["word_count"], 60)

    def test_manifest_lists_all_tasks(self):
        names = [t["name"] for t in app.MANIFEST["tasks"]]
        self.assertEqual(names, ["match_jobs", "check_fit", "draft_intro"])

    def test_empty_and_malformed_inputs_do_not_crash(self):
        self.assertEqual(app.clean_skills(123), [])
        self.assertEqual(app.clean_skills(None), [])
        self.assertEqual(app.clean_skills("py, postgres / rest api"), ["python", "postgresql", "api"])
        empty = app.match_jobs({})
        self.assertEqual(empty["count"], 0)
        self.assertTrue(empty["sample_data"])
        bad_limit = app.match_jobs({"skills": ["python"], "limit": "not-a-number"})
        self.assertGreater(bad_limit["count"], 0)
        null_limit = app.match_jobs({"skills": ["python"], "limit": None})
        self.assertGreater(null_limit["count"], 0)
        self.assertEqual(app.check_fit({"job_id": "missing-id"})["error"], "job not found")

    def test_static_agent_json_matches_manifest_core(self):
        disk = json.loads((ROOT / "agent.json").read_text(encoding="utf-8"))
        self.assertEqual(disk["name"], app.MANIFEST["name"])
        self.assertEqual(disk["sample_data"], app.MANIFEST["sample_data"])
        self.assertEqual(disk["tasks"], [t["name"] for t in app.MANIFEST["tasks"]])
        self.assertEqual(disk["agent_call"]["path"], app.MANIFEST["agent_call"]["path"])

    def test_phone_layout_guards(self):
        self.assertIn('name="viewport" content="width=device-width,initial-scale=1"', app.PAGE)
        self.assertIn("box-sizing:border-box", app.PAGE)
        self.assertIn("overflow:auto", app.PAGE)
        self.assertIn("min-height:44px", app.PAGE)


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        with urllib.request.urlopen(self.base + path, timeout=5) as r:
            return r.status, r.read().decode()

    def post_raw(self, path, raw_bytes):
        req = urllib.request.Request(
            self.base + path,
            data=raw_bytes,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.load(e)

    def test_pages_and_discovery(self):
        self.assertIn("Hiring help", self.get("/")[1])
        manifest = json.loads(self.get("/.well-known/agent.json")[1])
        self.assertEqual(manifest["agent_call"]["path"], "/api/agent")
        spec = json.loads(self.get("/openapi.json")[1])
        self.assertIn("/api/agent", spec["paths"])
        self.assertEqual(json.loads(self.get("/health")[1])["ok"], True)
        jobs = json.loads(self.get("/api/jobs?skill=py")[1])
        self.assertGreater(jobs["count"], 0)
        self.assertTrue(jobs["sample_data"])

    def test_agent_call(self):
        status, body = self.post_raw(
            "/api/agent",
            json.dumps({"task": "check_fit",
                        "input": {"skills": ["python"], "job_id": "sample-backend-1"}}).encode(),
        )
        self.assertEqual(status, 200)
        self.assertEqual(body["task"], "check_fit")
        self.assertIn("score", body["result"])

    def test_full_demo_client_and_all_routes(self):
        old_base = demo_client.BASE
        demo_client.BASE = self.base
        try:
            out = demo_client.call("match_jobs", {"skills": ["python", "agents"], "location": "Bengaluru"})
        finally:
            demo_client.BASE = old_base
        self.assertEqual(out["task"], "match_jobs")
        self.assertGreater(out["result"]["count"], 0)

        status, intro = self.post_raw(
            "/api/intro",
            json.dumps({"name": "Sudharsan", "role": "Backend Engineer", "company": "Acme",
                        "skills": ["python"], "proof": "Built a demo"}).encode(),
        )
        self.assertEqual(status, 200)
        self.assertIn("Built a demo.", intro["intro"])

        status, matched = self.post_raw(
            "/api/match?source=agent",
            json.dumps({"skills": ["python"]}).encode(),
        )
        self.assertEqual(status, 200)
        self.assertGreater(matched["count"], 0)

    def test_failure_responses(self):
        status, _ = self.post_raw("/api/match", b"{not json")
        self.assertEqual(status, 400)
        status, _ = self.post_raw("/api/match", b'["array"]')
        self.assertEqual(status, 400)
        status, _ = self.post_raw("/api/agent", json.dumps({"task": "nope"}).encode())
        self.assertEqual(status, 400)
        status, _ = self.post_raw("/api/agent", json.dumps({"task": "match_jobs", "input": None}).encode())
        self.assertEqual(status, 400)
        status, _ = self.post_raw("/api/fit", json.dumps({"job_id": "unknown"}).encode())
        self.assertEqual(status, 404)
        status, _ = self.post_raw("/api/agent", json.dumps({"task": "check_fit", "input": {"job_id": "unknown"}}).encode())
        self.assertEqual(status, 404)
        status, _ = self.post_raw("/api/unknown", b"{}")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
