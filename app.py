"""Hiring help agents that other agents can call.

Plain Python only. No paid key is needed to run or test this demo.
The job list is sample data so the flow can be checked end to end.
Swap data/jobs.json for a real source before any public claim.
"""

import json
import math
import os
import re
import signal
import socketserver
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"
JOBS = json.loads((ROOT / "data" / "jobs.json").read_text(encoding="utf-8"))
PAGE = (STATIC_DIR / "index.html").read_text(encoding="utf-8")

MAX_BODY_BYTES = 65536
MAX_SKILLS = 64
MAX_FIELD_CHARS = 300
MAX_JOB_ID_CHARS = 80

RATE_LIMIT_MAX = max(1, int(os.environ.get("RATE_LIMIT_MAX", "60")))
RATE_LIMIT_WINDOW_S = max(1, int(os.environ.get("RATE_LIMIT_WINDOW_S", "60")))
MAX_RATE_LIMIT_CLIENTS = 4096
TRUST_PROXY_HEADERS = os.environ.get("TRUST_PROXY_HEADERS", "") == "1"
ALLOWED_ORIGINS = tuple(
    origin.strip().rstrip("/")
    for origin in os.environ.get("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
)

APP_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; "
    "font-src 'self' data:; "
    "connect-src 'self' https:; "
    "worker-src 'self' blob:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'self'"
)
BRIDGE_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "connect-src 'self' https:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors *"
)
SANDBOX_WORKER_CSP = "default-src 'none'; script-src blob:; connect-src 'none'; worker-src 'none'"


class SlidingWindowRateLimiter:
    """Thread-safe bounded sliding-window limiter for API POST routes."""

    def __init__(self, max_requests, window_seconds, max_clients=MAX_RATE_LIMIT_CLIENTS):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.max_clients = max_clients
        self._hits = {}
        self._lock = threading.Lock()

    def allow(self, key, now=None):
        ts = time.monotonic() if now is None else now
        cutoff = ts - self.window_seconds
        with self._lock:
            if len(self._hits) >= self.max_clients and key not in self._hits:
                stale = [k for k, dq in self._hits.items() if not dq or dq[-1] <= cutoff]
                for k in stale:
                    del self._hits[k]
                if len(self._hits) >= self.max_clients:
                    # Drop oldest bucket to keep memory strictly bounded.
                    oldest_key = min(self._hits, key=lambda k: self._hits[k][-1] if self._hits[k] else 0.0)
                    del self._hits[oldest_key]
            bucket = self._hits.get(key)
            if bucket is None:
                bucket = deque()
                self._hits[key] = bucket
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (ts - bucket[0])))
                return False, retry_after
            bucket.append(ts)
            return True, 0

    def reset(self):
        with self._lock:
            self._hits.clear()


RATE_LIMITER = SlidingWindowRateLimiter(RATE_LIMIT_MAX, RATE_LIMIT_WINDOW_S)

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
    seen_set = set()
    for value in values:
        if len(seen) >= MAX_SKILLS:
            break
        skill = clean_skill(str(value)[:MAX_FIELD_CHARS])
        if skill and skill not in seen_set:
            seen_set.add(skill)
            seen.append(skill)
    return seen


def _clip(value, limit=MAX_FIELD_CHARS, default=""):
    if value is None:
        return default
    return str(value).strip()[:limit]


def score_job(person_skills, job):
    wanted = clean_skills(job.get("skills", []))
    have = clean_skills(person_skills)
    matched = [s for s in wanted if s in have]
    missing = [s for s in wanted if s not in have]
    score = round(100 * len(matched) / len(wanted)) if wanted else 0
    return score, matched, missing


def match_jobs(payload):
    skills = clean_skills(payload.get("skills", []))
    place = _clip(payload.get("location", ""), MAX_FIELD_CHARS).lower()
    role = _clip(payload.get("role", ""), MAX_FIELD_CHARS).lower()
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
        job_id = _clip(payload.get("job_id"), MAX_JOB_ID_CHARS)
        job = next((j for j in JOBS if j["id"] == job_id), None)
        if job is None:
            return {"error": "job not found", "job_id": job_id}
    else:
        job = {"id": "given", "title": _clip(payload.get("title"), MAX_FIELD_CHARS, "Given role") or "Given role",
               "company": _clip(payload.get("company"), MAX_FIELD_CHARS, "Given company") or "Given company",
               "skills": payload.get("job_skills", [])}
    score, matched, missing = score_job(payload.get("skills", []), job)
    verdict = "strong fit" if score >= 70 else "possible fit" if score >= 40 else "weak fit"
    return {"job_id": job["id"], "title": job["title"], "company": job["company"],
            "score": score, "verdict": verdict, "matched_skills": matched,
            "missing_skills": missing,
            "next_step": "Apply and lead with the matched skills." if score >= 40
            else "Learn or prove one missing skill first."}


def draft_intro(payload):
    name = _clip(payload.get("name"), MAX_FIELD_CHARS, "I") or "I"
    role = _clip(payload.get("role"), MAX_FIELD_CHARS, "the open role") or "the open role"
    company = _clip(payload.get("company"), MAX_FIELD_CHARS, "your team") or "your team"
    skills = clean_skills(payload.get("skills", []))[:3]
    proof = _clip(payload.get("proof"), MAX_FIELD_CHARS)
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

TASK_EXAMPLES = {task["name"]: task["input"] for task in MANIFEST["tasks"]}
ROUTE_TASKS = {task["path"]: task["name"] for task in MANIFEST["tasks"]}
ROUTE_EXAMPLES = {
    **{task["path"]: task["input"] for task in MANIFEST["tasks"]},
    "/api/agent": MANIFEST["agent_call"]["input"],
}
TASK_SCHEMAS = {
    "match_jobs": {
        "skills": "string_list",
        "location": "string",
        "role": "string",
        "limit": "limit_int",
    },
    "check_fit": {
        "skills": "string_list",
        "job_id": "job_id_string",
        "title": "string",
        "company": "string",
        "job_skills": "string_list",
    },
    "draft_intro": {
        "name": "string",
        "role": "string",
        "company": "string",
        "skills": "string_list",
        "proof": "string",
    },
}


def validate_task_payload(task, payload):
    """Return an error string if payload violates the task's OpenAPI shape, else None."""
    schema = TASK_SCHEMAS[task]
    unknown = sorted(set(payload) - set(schema))
    if unknown:
        allowed = ", ".join(schema)
        return f"unexpected field(s): {', '.join(unknown)}; allowed fields: {allowed}"
    for key, rule in schema.items():
        if key not in payload:
            continue
        value = payload[key]
        if rule == "string_list":
            if isinstance(value, str):
                return f"field '{key}' must be an array of strings, not a string"
            if not isinstance(value, list):
                return f"field '{key}' must be an array of strings"
            if len(value) > MAX_SKILLS:
                return f"field '{key}' must have at most {MAX_SKILLS} items"
            if any(not isinstance(item, str) for item in value):
                return f"field '{key}' items must all be strings"
        elif rule == "string":
            if not isinstance(value, str):
                return f"field '{key}' must be a string"
            if len(value) > MAX_FIELD_CHARS:
                return f"field '{key}' must be at most {MAX_FIELD_CHARS} characters"
        elif rule == "job_id_string":
            if not isinstance(value, str):
                return f"field '{key}' must be a string"
            if len(value) > MAX_JOB_ID_CHARS:
                return f"field '{key}' must be at most {MAX_JOB_ID_CHARS} characters"
        elif rule == "limit_int":
            if isinstance(value, bool) or not isinstance(value, int) or not (1 <= value <= 10):
                return f"field '{key}' must be an integer between 1 and 10"
    return None


def openapi():
    err_responses = {
        "400": {"description": "Invalid JSON body, Content-Length, payload shape, or unknown task (includes example)"},
        "404": {"description": "Requested job_id or route not found"},
        "413": {"description": "Payload exceeds 64 KB cap"},
        "429": {"description": "Rate limit exceeded (includes Retry-After header)"},
    }
    schemas = {
        "/api/match": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "skills": {"type": "array", "items": {"type": "string"}, "maxItems": MAX_SKILLS},
                "location": {"type": "string", "maxLength": MAX_FIELD_CHARS},
                "role": {"type": "string", "maxLength": MAX_FIELD_CHARS},
                "limit": {"type": "integer", "minimum": 1, "maximum": 10},
            },
        },
        "/api/fit": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "skills": {"type": "array", "items": {"type": "string"}, "maxItems": MAX_SKILLS},
                "job_id": {"type": "string", "maxLength": MAX_JOB_ID_CHARS},
                "title": {"type": "string", "maxLength": MAX_FIELD_CHARS},
                "company": {"type": "string", "maxLength": MAX_FIELD_CHARS},
                "job_skills": {"type": "array", "items": {"type": "string"}, "maxItems": MAX_SKILLS},
            },
        },
        "/api/intro": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "name": {"type": "string", "maxLength": MAX_FIELD_CHARS},
                "role": {"type": "string", "maxLength": MAX_FIELD_CHARS},
                "company": {"type": "string", "maxLength": MAX_FIELD_CHARS},
                "skills": {"type": "array", "items": {"type": "string"}, "maxItems": MAX_SKILLS},
                "proof": {"type": "string", "maxLength": MAX_FIELD_CHARS},
            },
        },
    }
    paths = {
        "/health": {"get": {"summary": "Service health check", "responses": {"200": {"description": "Healthy service status and task names"}}}},
        "/api/jobs": {
            "get": {
                "summary": "List sample jobs",
                "parameters": [{"name": "skill", "in": "query", "required": False, "schema": {"type": "string", "maxLength": MAX_FIELD_CHARS}}],
                "responses": {"200": {"description": "Filtered sample job records (sample_data: true)"}},
            }
        },
        "/.well-known/agent.json": {"get": {"summary": "Plain HTTP agent manifest", "responses": {"200": {"description": "Agent manifest JSON"}}}},
        "/agent-manifest.json": {"get": {"summary": "Open Agentic Web MVP 0.3 manifest", "responses": {"200": {"description": "OAW manifest JSON"}}}},
    }
    for task in MANIFEST["tasks"]:
        paths[task["path"]] = {
            "post": {
                "summary": task["name"],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": schemas[task["path"]], "example": task["input"]}},
                },
                "responses": {"200": {"description": "JSON result"}, **err_responses},
            }
        }
    paths["/api/agent"] = {
        "post": {
            "summary": "Call any task by name",
            "requestBody": {
                "required": True,
                "content": {
                    "application/json": {
                        "schema": {
                            "type": "object",
                            "additionalProperties": False,
                            "required": ["task"],
                            "properties": {
                                "task": {"type": "string", "enum": list(TASKS)},
                                "input": {"type": "object"},
                            },
                        },
                        "example": MANIFEST["agent_call"]["input"],
                    }
                },
            },
            "responses": {"200": {"description": "JSON envelope with task and result"}, **err_responses},
        }
    }
    return {
        "openapi": "3.0.0",
        "info": {"title": MANIFEST["name"], "version": MANIFEST["version"], "description": MANIFEST["description"]},
        "paths": paths,
    }


def resolve_under(base_dir, rel_path):
    """Return (Path, content_type) for a safe file inside base_dir."""
    rel = unquote(rel_path)
    if (
        not rel
        or "\x00" in rel
        or "\\" in rel
        or ".." in rel.split("/")
        or rel.startswith("/")
    ):
        return None, None
    root_dir = base_dir.resolve()
    try:
        candidate = (root_dir / rel).resolve()
        candidate.relative_to(root_dir)
    except (ValueError, OSError):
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
    server_version = "WerkkOAW"
    sys_version = ""
    timeout = 10

    def version_string(self):
        return self.server_version

    def _client_ip(self):
        if TRUST_PROXY_HEADERS:
            fwd = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            if fwd:
                return fwd[:64]
        return self.client_address[0] if self.client_address else "unknown"

    def _is_api_post_path(self, path):
        return path in ("/api/match", "/api/fit", "/api/intro", "/api/agent")

    def _send_cors_headers(self, allowlist_mode=False):
        if allowlist_mode and ALLOWED_ORIGINS:
            origin = self.headers.get("Origin", "").rstrip("/")
            if origin and origin in ALLOWED_ORIGINS:
                self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        else:
            # Public zero-auth Open Agentic Web discovery & demo API (no credentials allowed).
            self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_security_headers(self, csp=None, allow_framing=False):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=()")
        if not allow_framing:
            self.send_header("X-Frame-Options", "SAMEORIGIN")
        if csp:
            self.send_header("Content-Security-Policy", csp)
        proto = self.headers.get("X-Forwarded-Proto", "").split(",")[0].strip().lower()
        if proto == "https":
            self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")

    def _send_bytes(
        self,
        body,
        content_type,
        status=200,
        head_only=False,
        cache_control=None,
        csp=None,
        allow_framing=False,
        allowlist_cors=False,
        extra_headers=None,
    ):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if cache_control:
            self.send_header("Cache-Control", cache_control)
        self._send_security_headers(csp=csp, allow_framing=allow_framing)
        self._send_cors_headers(allowlist_mode=allowlist_cors)
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, str(v))
        self.end_headers()
        if not head_only:
            self.wfile.write(body)

    def send_json(self, data, status=200, head_only=False, allowlist_cors=False, extra_headers=None):
        body = json.dumps(data, indent=2).encode("utf-8")
        self._send_bytes(
            body,
            "application/json; charset=utf-8",
            status=status,
            head_only=head_only,
            allowlist_cors=allowlist_cors,
            extra_headers=extra_headers,
        )

    def _handle_get_or_head(self, head_only=False):
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/werkk_hiring"):
            html = (STATIC_DIR / "index.html").read_bytes()
            self._send_bytes(
                html,
                "text/html; charset=utf-8",
                head_only=head_only,
                csp=APP_CSP,
            )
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
                is_bridge = path.startswith("/bridge/")
                is_sandbox_worker = path == "/runtime/sandbox-worker.js"
                csp = SANDBOX_WORKER_CSP if is_sandbox_worker else (BRIDGE_CSP if is_bridge else None)
                self._send_bytes(
                    asset.read_bytes(),
                    ctype,
                    head_only=head_only,
                    cache_control="public, max-age=300",
                    csp=csp,
                    allow_framing=is_bridge,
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
            skill = clean_skill(_clip(q.get("skill", [""])[0], MAX_FIELD_CHARS))
            jobs = [j for j in JOBS if not skill or skill in clean_skills(j["skills"])]
            self.send_json({"sample_data": True, "count": len(jobs), "jobs": jobs}, head_only=head_only)
        else:
            self.send_json({"error": "not found"}, 404, head_only=head_only)

    def do_GET(self):
        try:
            self._handle_get_or_head(head_only=False)
        except Exception:
            self.send_json({"error": "internal server error"}, 500)

    def do_HEAD(self):
        try:
            self._handle_get_or_head(head_only=True)
        except Exception:
            self.send_json({"error": "internal server error"}, 500, head_only=True)

    def do_OPTIONS(self):
        path = urlparse(self.path).path
        self.send_response(204)
        self._send_security_headers(allow_framing=path.startswith("/bridge/"))
        self._send_cors_headers(allowlist_mode=self._is_api_post_path(path))
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_bad_request(self, message, example=None, allowlist_cors=False, extra=None):
        body = {"error": message}
        if extra:
            body.update(extra)
        if example is not None:
            body["example"] = example
        return self.send_json(body, 400, allowlist_cors=allowlist_cors)

    def do_POST(self):
        try:
            path = urlparse(self.path).path
            allowlist_cors = self._is_api_post_path(path)
            route_example = ROUTE_EXAMPLES.get(path)
            if allowlist_cors and ALLOWED_ORIGINS:
                origin = self.headers.get("Origin", "").rstrip("/")
                if origin and origin not in ALLOWED_ORIGINS:
                    return self.send_json({"error": "origin not allowed"}, 403, allowlist_cors=True)
            if allowlist_cors:
                allowed, retry_after = RATE_LIMITER.allow(self._client_ip())
                if not allowed:
                    return self.send_json(
                        {"error": "rate limit exceeded", "retry_after": retry_after},
                        429,
                        allowlist_cors=True,
                        extra_headers={"Retry-After": retry_after},
                    )
            raw_length = self.headers.get("Content-Length", "0")
            try:
                length = int(raw_length)
                if length < 0:
                    raise ValueError("Content-Length must be non-negative")
            except ValueError:
                return self._send_bad_request(
                    "send a valid Content-Length",
                    example=route_example,
                    allowlist_cors=allowlist_cors,
                )
            if length > MAX_BODY_BYTES:
                return self.send_json({"error": "payload too large"}, 413, allowlist_cors=allowlist_cors)
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(payload, dict):
                    raise ValueError("body must be a JSON object")
            except (ValueError, json.JSONDecodeError):
                return self._send_bad_request(
                    "send a valid JSON object",
                    example=route_example,
                    allowlist_cors=allowlist_cors,
                )
            if path in ROUTE_TASKS:
                task = ROUTE_TASKS[path]
                err = validate_task_payload(task, payload)
                if err:
                    return self._send_bad_request(
                        err,
                        example=TASK_EXAMPLES[task],
                        allowlist_cors=allowlist_cors,
                    )
                result = TASKS[task](payload)
                return self.send_json(
                    result,
                    404 if result.get("error") == "job not found" else 200,
                    allowlist_cors=allowlist_cors,
                )
            if path == "/api/agent":
                if "task" not in payload:
                    return self._send_bad_request(
                        "missing required field 'task'",
                        example=route_example,
                        allowlist_cors=True,
                        extra={"tasks": list(TASKS)},
                    )
                task = payload.get("task")
                if not isinstance(task, str):
                    return self._send_bad_request(
                        "field 'task' must be a string",
                        example=route_example,
                        allowlist_cors=True,
                        extra={"tasks": list(TASKS)},
                    )
                if task not in TASKS:
                    return self._send_bad_request(
                        "unknown task",
                        example=route_example,
                        allowlist_cors=True,
                        extra={"tasks": list(TASKS)},
                    )
                task_example = {"task": task, "input": TASK_EXAMPLES[task]}
                unknown_top = sorted(set(payload) - {"task", "input"})
                if unknown_top:
                    return self._send_bad_request(
                        f"unexpected field(s): {', '.join(unknown_top)}; allowed fields: task, input",
                        example=task_example,
                        allowlist_cors=True,
                    )
                if "input" in payload:
                    task_input = payload["input"]
                    if not isinstance(task_input, dict):
                        return self._send_bad_request(
                            "field 'input' must be a JSON object",
                            example=task_example,
                            allowlist_cors=True,
                        )
                else:
                    task_input = {}
                err = validate_task_payload(task, task_input)
                if err:
                    return self._send_bad_request(
                        err,
                        example=task_example,
                        allowlist_cors=True,
                    )
                result = TASKS[task](task_input)
                return self.send_json(
                    {"task": task, "result": result},
                    404 if result.get("error") == "job not found" else 200,
                    allowlist_cors=True,
                )
            return self.send_json({"error": "not found"}, 404)
        except Exception:
            return self.send_json({"error": "internal server error"}, 500)

    def log_message(self, *args):
        pass


def main():
    raw_port = os.environ.get("PORT", "8000").strip()
    try:
        port = int(raw_port)
        if not (1 <= port <= 65535):
            raise ValueError("out of range")
    except ValueError:
        raise SystemExit(f"Invalid PORT value: {raw_port!r} (expected 1-65535)")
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
