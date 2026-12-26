"""Hiring help agents that other agents can call.

Plain Python only. No paid key is needed to run or test this demo.
The job list is sample data so the flow can be checked end to end.
Swap data/jobs.json for a real source before any public claim.
"""

import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
JOBS = json.loads((ROOT / "data" / "jobs.json").read_text(encoding="utf-8"))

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


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Werkk Hiring Agents</title>
<style>body{font-family:system-ui,sans-serif;max-width:820px;margin:40px auto;padding:0 18px;line-height:1.5;color:#17202a}
.card{border:1px solid #d8dee6;border-radius:14px;padding:18px;margin:16px 0}label{display:block;margin:10px 0 4px;font-weight:600}
input{width:100%;padding:10px;border:1px solid #b9c4d0;border-radius:8px;box-sizing:border-box}
button{margin:14px 8px 0 0;padding:10px 16px;min-height:44px;border:0;border-radius:8px;background:#14532d;color:#fff;cursor:pointer}
pre{background:#0f172a;color:#e2e8f0;padding:16px;border-radius:12px;overflow:auto;min-height:120px}.note{color:#52606d}</style></head>
<body><h1>Hiring help that other agents can call</h1>
<p>One small service with three clear tasks. Find matching jobs. Check fit for one job. Draft a short intro.</p>
<p class="note">This demo uses sample jobs. It needs no paid key.</p>
<div class="card"><label>Your name</label><input id="name" value="Sudharsan">
<label>Skills, split by commas</label><input id="skills" value="python, fastapi, postgresql, agents">
<label>Place</label><input id="place" value="Bengaluru">
<label>Role</label><input id="role" value="backend">
<button onclick="run('match')">Match jobs</button><button onclick="run('fit')">Check fit</button>
<button onclick="run('intro')">Draft intro</button></div>
<h2>Result</h2><pre id="out">Pick a task above.</pre>
<p>Other agents can read <a href="/.well-known/agent.json">the agent manifest</a> or call <code>POST /api/agent</code>.</p>
<script>
const val=id=>document.getElementById(id).value;
const skills=()=>val('skills').split(',').map(s=>s.trim()).filter(Boolean);
async function run(kind){
 let path,body;
 if(kind==='match'){path='/api/match';body={skills:skills(),location:val('place'),role:val('role')};}
 if(kind==='fit'){path='/api/fit';body={skills:skills(),job_id:'sample-backend-1'};}
 if(kind==='intro'){path='/api/intro';body={name:val('name'),role:'Backend Engineer',company:'Acme',skills:skills(),proof:'I built werkk.app and it serves more than eight thousand users'};}
 const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
 document.getElementById('out').textContent=JSON.stringify(await r.json(),null,2);
}
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data, indent=2).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = PAGE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path in ("/.well-known/agent.json", "/agent.json"):
            self.send_json(MANIFEST)
        elif parsed.path == "/openapi.json":
            self.send_json(openapi())
        elif parsed.path == "/health":
            self.send_json({"ok": True, "tasks": list(TASKS), "sample_data": True})
        elif parsed.path == "/api/jobs":
            q = parse_qs(parsed.query)
            skill = clean_skill(q.get("skill", [""])[0])
            jobs = [j for j in JOBS if not skill or skill in clean_skills(j["skills"])]
            self.send_json({"sample_data": True, "count": len(jobs), "jobs": jobs})
        else:
            self.send_json({"error": "not found"}, 404)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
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
    print(f"Serving on http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
