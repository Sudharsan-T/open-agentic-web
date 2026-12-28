"""Hiring help agents that other agents can call.

Plain Python only. No paid key is needed to run or test this demo.
The job list is sample data so the flow can be checked end to end.
Swap data/jobs.json for a real source before any public claim.
"""

import json
import os
import re
import signal
import socketserver
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
JOBS = json.loads((ROOT / "data" / "jobs.json").read_text(encoding="utf-8"))
PAGE = (STATIC_DIR / "index.html").read_text(encoding="utf-8")

MAX_BODY_BYTES = 65536

STATIC_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".mjs": "text/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".html": "text/html; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".hocon": "text/plain; charset=utf-8",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
}

OAW_ROOT_FILES = {
    "/agent-manifest.json": "agent-manifest.json",
    "/agent-mcp.json": "agent-mcp.json",
    "/links.json": "links.json",
    "/werkk_hiring.hocon": "werkk_hiring.hocon",
    "/werkk_hiring.network.json": "werkk_hiring.network.json",
    "/mirror-engine.js": "mirror-engine.js",
    "/site-actions.js": "site-actions.js",
    "/site.js": "site.js",
    "/.well-known/nsdeploy.json": ".well-known/nsdeploy.json",
    "/.well-known/nsdeploy-agent.json": ".well-known/nsdeploy-agent.json",
}

SYNONYMS = {
    "py": "python",
    "postgres": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "ml": "machine learning",
    "ai agents": "agents",
    "agent": "agents",
    "apis": "api",
    "rest api": "api",
    "rest": "api",
}


def clean_skill(value):
    text = re.sub(r"[^a-z0-9+#. ]", " ", str(value).lower()).strip()
    text = re.sub(r"\s+", " ", text)
    return SYNONYMS.get(text, text)


def clean_skills(values):
    if isinstance(values, str):
        values = re.split(r"[,/]", values)
    elif not isinstance(values, (list, tuple, set)):
        return []
    seen = []
    for value in values:
        skill = clean_skill(value)
        if skill and skill not in seen:
            seen.append(skill)
    return seen


def score_job(person_skills, job):
    wanted = clean_skills(job.get("skills", []))
    have = clean_skills(person_skills)
    matched = [s for s in wanted if s in have]
    missing = [s for s in wanted if s not in have]
    score = round(100 * len(matched) / len(wanted)) if wanted else 0
    return score, matched, missing


def match_jobs(payload):
    skills = clean_skills(payload.get("skills", []))
    place = str(payload.get("location", "")).strip().lower()
    role = str(payload.get("role", "")).strip().lower()
    try:
        raw_limit = int(payload.get("limit", 5))
    except (TypeError, ValueError):
        raw_limit = 5
    limit = max(1, min(raw_limit, 10))
    rows = []
    for job in JOBS:
        score, matched, missing = score_job(skills, job)
        reasons = []
        if matched:
            reasons.append("Matches " + ", ".join(matched))
        if place and place in job["location"].lower():
            score = min(100, score + 10)
            reasons.append("Place matches " + job["location"])
        if role and role in job["title"].lower():
            score = min(100, score + 10)
            reasons.append("Role matches " + job["title"])
        if score > 0:
            rows.append({**job, "score": score, "matched_skills": matched,
                         "missing_skills": missing, "reasons": reasons})
    rows.sort(key=lambda r: (-r["score"], r["company"]))
    return {"sample_data": True, "count": len(rows[:limit]), "jobs": rows[:limit]}


def check_fit(payload):
    job = None
    if payload.get("job_id"):
        job = next((j for j in JOBS if j["id"] == payload["job_id"]), None)
        if job is None:
            return {"error": "job not found", "job_id": payload["job_id"]}
    else:
        job = {"id": "given", "title": payload.get("title", "Given role"),
               "company": payload.get("company", "Given company"),
               "skills": payload.get("job_skills", [])}
    score, matched, missing = score_job(payload.get("skills", []), job)
    verdict = "strong fit" if score >= 70 else "possible fit" if score >= 40 else "weak fit"
    return {"job_id": job["id"], "title": job["title"], "company": job["company"],
            "score": score, "verdict": verdict, "matched_skills": matched,
            "missing_skills": missing,
            "next_step": "Apply and lead with the matched skills." if score >= 40
            else "Learn or prove one missing skill first."}


def draft_intro(payload):
    name = str(payload.get("name", "I")).strip() or "I"
    role = str(payload.get("role", "the open role")).strip()
    company = str(payload.get("company", "your team")).strip()
    skills = clean_skills(payload.get("skills", []))[:3]
    proof = str(payload.get("proof", "")).strip()
    skill_line = ", ".join(skills) if skills else "building useful software"
    lines = [
        f"Hi, I am {name}. I saw the {role} role at {company} and it looks close to the work I want to do.",
        f"My strong areas are {skill_line}.",
    ]
    if proof:
        lines.append(proof.rstrip(".") + ".")
    lines.append("Can we have a short chat this week?")
    return {"intro": " ".join(lines), "word_count": len(" ".join(lines).split())}


TASKS = {"match_jobs": match_jobs, "check_fit": check_fit, "draft_intro": draft_intro}

MANIFEST = {
    "name": "Werkk Hiring Agents",
    "description": "Small hiring help agents that other agents can call over plain web requests.",
    "version": "0.1.0",
    "sample_data": True,
    "auth": "none for this demo",
    "tasks": [
        {"name": "match_jobs", "path": "/api/match", "method": "POST",
         "input": {"skills": ["python", "fastapi"], "location": "Bengaluru", "role": "backend"}},
        {"name": "check_fit", "path": "/api/fit", "method": "POST",
         "input": {"skills": ["python", "postgresql"], "job_id": "sample-backend-1"}},
        {"name": "draft_intro", "path": "/api/intro", "method": "POST",
         "input": {"name": "Sudharsan", "role": "Backend Engineer", "company": "Acme",
                   "skills": ["python", "agents"], "proof": "I built a live product used by real people"}},
    ],
    "agent_call": {"path": "/api/agent", "method": "POST",
                   "input": {"task": "match_jobs", "input": {"skills": ["python"]}}},
    "openapi": "/openapi.json",
}


def openapi():
    paths = {}
    for task in MANIFEST["tasks"]:
        paths[task["path"]] = {"post": {"summary": task["name"],
            "requestBody": {"content": {"application/json": {"example": task["input"]}}},
            "responses": {"200": {"description": "JSON result"}}}}
    paths["/api/agent"] = {"post": {"summary": "Call any task by name",
        "responses": {"200": {"description": "JSON result"}}}}
    return {"openapi": "3.0.0", "info": {"title": MANIFEST["name"], "version": "0.1.0"},
            "paths": paths}


def resolve_under(base_dir, rel_path):
    """Return (Path, content_type) for a safe file inside base_dir."""
    rel = unquote(rel_path)
    if not rel or ".." in rel.split("/") or rel.startswith("/"):
        return None, None
    root_dir = base_dir.resolve()
    candidate = (root_dir / rel).resolve()
    try:
        candidate.relative_to(root_dir)
    except ValueError:
        return None, None
    if not candidate.is_file():
        return None, None
    ctype = STATIC_TYPES.get(candidate.suffix.lower())
    if not ctype:
        return None, None
    return candidate, ctype


def resolve_static(url_path):
    """Return (Path, content_type) for a safe static asset under STATIC_DIR."""
    return resolve_under(STATIC_DIR, url_path[len("/static/"):])


class ReusableHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def server_bind(self):
        # Skip HTTPServer's blocking reverse-DNS socket.getfqdn() on bind (stalls cold starts / local runs).
        socketserver.TCPServer.server_bind(self)
        host, port = self.server_address[:2]
        self.server_name = host
        self.server_port = port


class Handler(BaseHTTPRequestHandler):
    def _send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_bytes(self, body, content_type, status=200, head_only=False, cache_control=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if cache_control:
            self.send_header("Cache-Control", cache_control)
        self._send_cors_headers()
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def send_json(self, data, status=200, head_only=False):
        body = json.dumps(data, indent=2).encode("utf-8")
        self._send_bytes(body, "application/json", status=status, head_only=head_only)

    def _handle_get_or_head(self, head_only=False):
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/werkk_hiring"):
            html = (STATIC_DIR / "index.html").read_bytes()
            self._send_bytes(html, "text/html; charset=utf-8", head_only=head_only)
        elif path in OAW_ROOT_FILES:
            asset, ctype = resolve_under(STATIC_DIR, OAW_ROOT_FILES[path])
            if asset is None:
                self.send_json({"error": "not found"}, 404, head_only=head_only)
            else:
                self._send_bytes(
                    asset.read_bytes(),
                    ctype,
                    head_only=head_only,
                    cache_control="no-cache",
                )
        elif path == "/data/jobs.json":
            self._send_bytes(
                (ROOT / "data" / "jobs.json").read_bytes(),
                "application/json; charset=utf-8",
                head_only=head_only,
                cache_control="no-cache",
            )
        elif path.startswith("/runtime/") or path.startswith("/bridge/"):
            asset, ctype = resolve_under(STATIC_DIR, path.lstrip("/"))
            if asset is None:
                self.send_json({"error": "not found"}, 404, head_only=head_only)
            else:
                self._send_bytes(
                    asset.read_bytes(),
                    ctype,
                    head_only=head_only,
                    cache_control="public, max-age=300",
                )
        elif path.startswith("/static/"):
            asset, ctype = resolve_static(path)
            if asset is None:
                self.send_json({"error": "not found"}, 404, head_only=head_only)
            else:
                self._send_bytes(
                    asset.read_bytes(),
                    ctype,
                    head_only=head_only,
                    cache_control="public, max-age=300",
                )
        elif path == "/favicon.ico":
            svg = (STATIC_DIR / "favicon.svg").read_bytes()
            self._send_bytes(svg, "image/svg+xml", head_only=head_only, cache_control="public, max-age=3600")
        elif path in ("/.well-known/agent.json", "/agent.json"):
            self.send_json(MANIFEST, head_only=head_only)
        elif path == "/openapi.json":
            self.send_json(openapi(), head_only=head_only)
        elif path == "/health":
            self.send_json({"ok": True, "tasks": list(TASKS), "sample_data": True}, head_only=head_only)
        elif path == "/api/jobs":
            q = parse_qs(parsed.query)
            skill = clean_skill(q.get("skill", [""])[0])
            jobs = [j for j in JOBS if not skill or skill in clean_skills(j["skills"])]
            self.send_json({"sample_data": True, "count": len(jobs), "jobs": jobs}, head_only=head_only)
        else:
            self.send_json({"error": "not found"}, 404, head_only=head_only)

    def do_GET(self):
        self._handle_get_or_head(head_only=False)

    def do_HEAD(self):
        self._handle_get_or_head(head_only=True)

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_cors_headers()
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
            if length < 0:
                raise ValueError("Content-Length must be non-negative")
        except ValueError:
            return self.send_json({"error": "send a valid Content-Length"}, 400)
        if length > MAX_BODY_BYTES:
            return self.send_json({"error": "payload too large"}, 413)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                raise ValueError("body must be a JSON object")
        except (ValueError, json.JSONDecodeError):
            return self.send_json({"error": "send a valid JSON object"}, 400)
        path = urlparse(self.path).path
        routes = {"/api/match": match_jobs, "/api/fit": check_fit, "/api/intro": draft_intro}
        if path in routes:
            result = routes[path](payload)
            return self.send_json(result, 404 if result.get("error") == "job not found" else 200)
        if path == "/api/agent":
            task = payload.get("task")
            if task not in TASKS:
                return self.send_json({"error": "unknown task", "tasks": list(TASKS)}, 400)
            task_input = payload.get("input", {})
            if not isinstance(task_input, dict):
                return self.send_json({"error": "input must be a JSON object"}, 400)
            result = TASKS[task](task_input)
            return self.send_json({"task": task, "result": result},
                                  404 if result.get("error") == "job not found" else 200)
        return self.send_json({"error": "not found"}, 404)

    def log_message(self, *args):
        pass


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ReusableHTTPServer(("0.0.0.0", port), Handler)

    def _shutdown(signum, frame):
        server.server_close()
        raise SystemExit(0)

    for sig in (signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, _shutdown)

    print(f"Serving on http://0.0.0.0:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
