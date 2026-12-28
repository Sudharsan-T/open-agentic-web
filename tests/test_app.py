import json
import re
import shutil
import subprocess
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
        zero_limit = app.match_jobs({"skills": ["python"], "limit": 0})
        self.assertEqual(zero_limit["count"], 1)
        self.assertEqual(app.check_fit({"job_id": "missing-id"})["error"], "job not found")

    def test_static_agent_json_matches_manifest_core(self):
        disk = json.loads((ROOT / "agent.json").read_text(encoding="utf-8"))
        self.assertEqual(disk["name"], app.MANIFEST["name"])
        self.assertEqual(disk["sample_data"], app.MANIFEST["sample_data"])
        self.assertEqual(disk["tasks"], [t["name"] for t in app.MANIFEST["tasks"]])
        self.assertEqual(disk["agent_call"]["path"], app.MANIFEST["agent_call"]["path"])

    def test_docs_discovery_files_match_server(self):
        docs_manifest = json.loads((ROOT / "docs" / ".well-known" / "agent.json").read_text(encoding="utf-8"))
        docs_openapi = json.loads((ROOT / "docs" / "openapi.json").read_text(encoding="utf-8"))
        docs_jobs = json.loads((ROOT / "docs" / "data" / "jobs.json").read_text(encoding="utf-8"))
        self.assertEqual(docs_manifest, app.MANIFEST)
        self.assertEqual(docs_openapi, app.openapi())
        self.assertEqual(docs_jobs, app.JOBS)

    def test_ui_warm_paper_and_layout_guards(self):
        html = (ROOT / "static" / "index.html").read_text(encoding="utf-8")
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        docs_css = (ROOT / "docs" / "styles.css").read_text(encoding="utf-8")
        self.assertEqual(css, docs_css, "static/styles.css and docs/styles.css must stay in sync")
        self.assertIn('name="viewport" content="width=device-width,initial-scale=1"', html)
        self.assertIn("box-sizing: border-box", css)
        self.assertIn("overflow: auto", css)
        self.assertIn("min-height: 44px", css)
        self.assertIn('href="/static/styles.css"', html)
        self.assertIn('src="/static/app.js"', html)
        self.assertNotIn("onclick=", html)
        for forbidden in ("linear-gradient", "radial-gradient", "conic-gradient", "backdrop-filter"):
            self.assertNotIn(forbidden, css, f"forbidden CSS effect found: {forbidden}")
        # Verify no inline script dump in static/index.html or docs/index.html
        self.assertNotIn("<style>", html)
        docs_html = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<style>", docs_html)
        self.assertNotIn("onclick=", docs_html)
        # Ensure touch targets on small buttons/tabs/nav links are >= 44px
        for selector in (".nav-link", ".btn-sm", ".tab", ".term-copy"):
            match = re.search(rf"{re.escape(selector)}\s*\{{[^}}]*min-height:\s*(\d+)px", css)
            self.assertIsNotNone(match, f"Missing min-height on {selector}")
            self.assertGreaterEqual(int(match.group(1)), 44, f"{selector} min-height must be >= 44px")

    def test_deploy_config_exists_and_targets_health(self):
        render_yaml = (ROOT / "render.yaml").read_text(encoding="utf-8")
        self.assertIn("startCommand: python3 app.py", render_yaml)
        self.assertIn("healthCheckPath: /health", render_yaml)
        self.assertIn("runtime: python", render_yaml)
        procfile = (ROOT / "Procfile").read_text(encoding="utf-8")
        self.assertIn("web: python3 app.py", procfile)

    def test_oaw_bundle_and_docs_sync(self):
        manifest = json.loads((ROOT / "static" / "agent-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["networks"][0]["name"], "werkk_hiring")
        self.assertEqual(manifest["networks"][0]["front_man"], "werkk_hiring_assistant")
        self.assertIn("otari.ai", manifest["llm_router"]["base_url"])
        self.assertEqual(manifest["peer_policy"]["mode"], "closed")
        self.assertIn("prepare_application_draft", manifest["actions"]["agentTools"])

        for rel in (
            "agent-manifest.json",
            "agent-mcp.json",
            "links.json",
            "werkk_hiring.hocon",
            "werkk_hiring.network.json",
            "mirror-engine.js",
            "site-actions.js",
            "site.js",
            ".well-known/nsdeploy.json",
            ".well-known/nsdeploy-agent.json",
            "bridge/action-bridge.html",
            "bridge/agent-manifest.json",
        ):
            self.assertEqual(
                (ROOT / "static" / rel).read_bytes(),
                (ROOT / "docs" / rel).read_bytes(),
                f"static/{rel} and docs/{rel} must stay in sync",
            )

        # Ensure OAW runtime mount, trace strip, and no purple/blue hex colors in styles.css
        css = (ROOT / "static" / "styles.css").read_text(encoding="utf-8")
        for forbidden_hex in ("#2563eb", "#7c3aed", "#6366f1", "#4f46e5", "#3b82f6", "#8b5cf6"):
            self.assertNotIn(forbidden_hex, css.lower(), f"purple/blue hex found: {forbidden_hex}")
        for override in (".ns-row.k-run", ".ns-row.k-agent", ".ns-llmbadge.pending", ".ns-pill"):
            self.assertIn(f"#agent-app {override}", css, f"missing warm-paper override for {override}")
        for page in (ROOT / "static" / "index.html", ROOT / "docs" / "index.html"):
            html = page.read_text(encoding="utf-8")
            self.assertIn('id="agent-app"', html)
            self.assertIn('id="traceList"', html)
            self.assertIn('rel="agent-manifest"', html)

    @unittest.skipUnless(shutil.which("node"), "node not available")
    def test_docs_mirror_engine_parity(self):
        script = r"""
        const m = require('./docs/mirror-engine.js');
        const jobs = require('./data/jobs.json');
        const out = {
          match: m.matchJobs({ skills: ['py', 'postgres', 'rest api'], location: 'Bengaluru', role: 'backend' }, jobs),
          matchZeroLimit: m.matchJobs({ skills: ['python'], limit: 0 }, jobs),
          fit: m.checkFit({ skills: ['py', 'postgres'], job_id: 'sample-backend-1' }, jobs),
          fitGiven: m.checkFit({ skills: ['python'], job_skills: ['python', 'sql'], title: 'X', company: 'Y' }, jobs),
          fitMissing: m.checkFit({ job_id: 'missing-id' }, jobs),
          intro: m.draftIntro({ name: 'Sudharsan', role: 'Backend Engineer', company: 'Acme', skills: ['py'], proof: 'I built a live product' })
        };
        console.log(JSON.stringify(out));
        """
        proc = subprocess.run(
            ["node", "-e", script],
            cwd=str(ROOT),
            check=True,
            capture_output=True,
            text=True,
        )
        js = json.loads(proc.stdout)
        py_match = app.match_jobs({"skills": ["py", "postgres", "rest api"], "location": "Bengaluru", "role": "backend"})
        py_zero = app.match_jobs({"skills": ["python"], "limit": 0})
        py_fit = app.check_fit({"skills": ["py", "postgres"], "job_id": "sample-backend-1"})
        py_given = app.check_fit({"skills": ["python"], "job_skills": ["python", "sql"], "title": "X", "company": "Y"})
        py_missing = app.check_fit({"job_id": "missing-id"})
        py_intro = app.draft_intro({"name": "Sudharsan", "role": "Backend Engineer", "company": "Acme", "skills": ["py"], "proof": "I built a live product"})
        self.assertEqual(js["match"], py_match)
        self.assertEqual(js["matchZeroLimit"], py_zero)
        self.assertEqual(js["fit"], py_fit)
        self.assertEqual(js["fitGiven"], py_given)
        self.assertEqual(js["fitMissing"], py_missing)
        self.assertEqual(js["intro"], py_intro)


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
            return r.status, r.read().decode(), dict(r.headers)

    def request_status(self, method, path, raw_bytes=None, headers=None):
        req = urllib.request.Request(
            self.base + path,
            data=raw_bytes,
            method=method,
            headers=headers or {},
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read(), dict(e.headers)

    def post_raw(self, path, raw_bytes):
        status, body, _ = self.request_status(
            "POST",
            path,
            raw_bytes=raw_bytes,
            headers={"Content-Type": "application/json"},
        )
        return status, json.loads(body.decode())

    def test_pages_and_discovery(self):
        status, html, _ = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("Hiring help", html)
        manifest_status, manifest_body, manifest_headers = self.get("/.well-known/agent.json")
        self.assertEqual(manifest_status, 200)
        self.assertEqual(manifest_headers.get("Access-Control-Allow-Origin"), "*")
        manifest = json.loads(manifest_body)
        self.assertEqual(manifest["agent_call"]["path"], "/api/agent")
        spec = json.loads(self.get("/openapi.json")[1])
        self.assertIn("/api/agent", spec["paths"])
        self.assertEqual(json.loads(self.get("/health")[1])["ok"], True)
        jobs = json.loads(self.get("/api/jobs?skill=py")[1])
        self.assertGreater(jobs["count"], 0)
        self.assertTrue(jobs["sample_data"])

    def test_head_and_cors_options(self):
        for path in ("/", "/health", "/.well-known/agent.json", "/openapi.json", "/static/styles.css"):
            status, body, headers = self.request_status("HEAD", path)
            self.assertEqual(status, 200, f"HEAD {path} returned {status}")
            self.assertEqual(body, b"")
            self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*")
        status, _, headers = self.request_status("OPTIONS", "/api/agent")
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*")
        self.assertIn("POST", headers.get("Access-Control-Allow-Methods", ""))

    def test_static_assets_and_traversal_blocked(self):
        css_status, _, css_headers = self.request_status("GET", "/static/styles.css")
        self.assertEqual(css_status, 200)
        self.assertIn("text/css", css_headers.get("Content-Type", ""))
        js_status, _, js_headers = self.request_status("GET", "/static/app.js")
        self.assertEqual(js_status, 200)
        self.assertIn("javascript", js_headers.get("Content-Type", ""))
        svg_status, _, svg_headers = self.request_status("GET", "/static/favicon.svg")
        self.assertEqual(svg_status, 200)
        self.assertIn("image/svg+xml", svg_headers.get("Content-Type", ""))
        for bad in (
            "/static/../app.py",
            "/static/%2e%2e/app.py",
            "/static/nonexistent.js",
            "/runtime/../app.py",
            "/runtime/%2e%2e/app.py",
            "/bridge/../app.py",
        ):
            status, _, _ = self.request_status("GET", bad)
            self.assertEqual(status, 404, f"Expected 404 for {bad}, got {status}")

    def test_oaw_routes_cors_and_mime(self):
        checks = [
            ("/agent-manifest.json", "application/json"),
            ("/werkk_hiring.network.json", "application/json"),
            ("/links.json", "application/json"),
            ("/.well-known/nsdeploy.json", "application/json"),
            ("/.well-known/nsdeploy-agent.json", "application/json"),
            ("/agent-mcp.json", "application/json"),
            ("/data/jobs.json", "application/json"),
            ("/site.js", "javascript"),
            ("/site-actions.js", "javascript"),
            ("/mirror-engine.js", "javascript"),
            ("/runtime/index.js", "javascript"),
            ("/runtime/generated/graph.gen.mjs", "javascript"),
            ("/bridge/action-bridge.html", "text/html"),
            ("/werkk_hiring", "text/html"),
        ]
        for path, expected_mime in checks:
            status, _, headers = self.request_status("GET", path)
            self.assertEqual(status, 200, f"GET {path} returned {status}")
            self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*", f"CORS missing on {path}")
            self.assertIn(expected_mime, headers.get("Content-Type", ""), f"Bad MIME on {path}")
            hstatus, hbody, _ = self.request_status("HEAD", path)
            self.assertEqual(hstatus, 200, f"HEAD {path} returned {hstatus}")
            self.assertEqual(hbody, b"")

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
        oversized = b'{"skills":["' + b"a" * 70000 + b'"]}'
        status, _ = self.post_raw("/api/match", oversized)
        self.assertEqual(status, 413)


if __name__ == "__main__":
    unittest.main()
