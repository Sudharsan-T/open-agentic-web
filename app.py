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


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Werkk Hiring Agents — Open Agentic Web</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='8' fill='%2314532D'/%3E%3Cpath d='M16 6v4M16 22v4M6 16h4M22 16h4' stroke='%23FFFCF6' stroke-width='2.4' stroke-linecap='round'/%3E%3Ccircle cx='16' cy='16' r='4.5' fill='none' stroke='%23FFFCF6' stroke-width='2.4'/%3E%3C/svg%3E">
<meta name="description" content="A hiring service that both people and other AI agents can call over plain HTTP. Match jobs, check fit, and draft a short intro.">
<style>
:root{
  --bg:#F6F1E7;
  --card:#FFFCF6;
  --surface:#F0E9DC;
  --surface-hover:#E7DECD;
  --ink:#181714;
  --ink-2:#4C473D;
  --ink-3:#635D52;
  --border:#DDD4C4;
  --border-strong:#C8BCA6;
  --green:#14532D;
  --green-hover:#0E3D21;
  --green-active:#092B17;
  --green-soft:#E6F0E8;
  --green-line:#B6CCB9;
  --amber-ink:#7F4700;
  --amber-bg:#FCF1D8;
  --amber-line:#E0C287;
  --amber-dot:#C67A12;
  --brick-ink:#8E241A;
  --brick-bg:#FBEAE7;
  --brick-line:#E3B2AB;
  --brick-dot:#B93B2E;
  --term-bg:#1B1A16;
  --term-bar:#27251F;
  --term-line:#3A372F;
  --term-ink:#F2ECE0;
  --term-muted:#B0A999;
  --term-green:#7FD19C;
  --term-amber:#F0BC60;
  --term-brick:#F2968A;
  --radius-card:20px;
  --radius-md:12px;
  --radius-pill:999px;
  --shadow-sm:0 1px 2px rgba(24,23,20,.05),0 4px 14px rgba(24,23,20,.04);
  --shadow-md:0 2px 6px rgba(24,23,20,.06),0 14px 32px rgba(24,23,20,.07);
  --font-serif:"Iowan Old Style","Palatino Linotype","Book Antiqua",Georgia,"Liberation Serif",serif;
  --font-sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI","Helvetica Neue",sans-serif;
  --font-mono:"JetBrains Mono","SFMono-Regular",Menlo,Monaco,Consolas,"Liberation Mono",monospace;
  --ease:cubic-bezier(.2,.7,.2,1);
}
*,*::before,*::after{box-sizing:border-box}
html{scroll-behavior:smooth;-webkit-text-size-adjust:100%}
body{
  margin:0;
  min-height:100vh;
  background-color:var(--bg);
  background-image:radial-gradient(rgba(24,23,20,.045) 1px,transparent 1px);
  background-size:22px 22px;
  color:var(--ink);
  font-family:var(--font-sans);
  font-size:15px;
  line-height:1.55;
  overflow-x:clip;
}
.skip-link{
  position:absolute;
  left:-9999px;
  top:12px;
  z-index:100;
  padding:10px 18px;
  min-height:44px;
  border-radius:var(--radius-pill);
  background:var(--green);
  color:#FFFCF6;
  font-weight:600;
  text-decoration:none;
  box-shadow:var(--shadow-md);
}
.skip-link:focus{left:12px}
:focus-visible{
  outline:2px solid var(--green);
  outline-offset:2px;
}
.wrap{
  width:100%;
  max-width:1160px;
  margin:0 auto;
  padding:0 16px;
}
@media(min-width:640px){.wrap{padding:0 24px}}
@media(min-width:1024px){.wrap{padding:0 32px}}

/* Top navigation */
.site-header{
  position:sticky;
  top:0;
  z-index:40;
  background:rgba(246,241,231,.92);
  backdrop-filter:blur(10px);
  -webkit-backdrop-filter:blur(10px);
  border-bottom:1px solid var(--border);
}
.nav-inner{
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:10px 16px;
  padding:12px 0;
}
.brand{
  display:inline-flex;
  align-items:center;
  gap:10px;
  color:var(--ink);
  text-decoration:none;
  font-weight:700;
  font-size:.98rem;
  letter-spacing:-.01em;
  min-width:0;
}
.brand-mark{
  width:34px;
  height:34px;
  border-radius:10px;
  background:var(--green);
  color:#FFFCF6;
  display:inline-flex;
  align-items:center;
  justify-content:center;
  flex-shrink:0;
  box-shadow:0 2px 6px rgba(20,83,45,.22);
}
.brand-row{
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:10px;
  width:100%;
}
@media(min-width:720px){.brand-row{width:auto}}
.brand-title{white-space:nowrap}
.version-pill{
  font-family:var(--font-mono);
  font-size:.72rem;
  font-weight:600;
  color:var(--ink-2);
  background:var(--card);
  border:1px solid var(--border);
  border-radius:var(--radius-pill);
  padding:2px 8px;
}
@media(max-width:440px){.version-pill{display:none}}
.nav-links{
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  gap:4px 6px;
}
.nav-link{
  display:inline-flex;
  align-items:center;
  min-height:36px;
  padding:6px 11px;
  border-radius:var(--radius-pill);
  color:var(--ink-2);
  text-decoration:none;
  font-size:.86rem;
  font-weight:600;
  border:1px solid transparent;
  transition:background .16s var(--ease),color .16s var(--ease),border-color .16s var(--ease);
}
.nav-link:hover{
  background:var(--card);
  border-color:var(--border);
  color:var(--ink);
}
.status-pill{
  display:inline-flex;
  align-items:center;
  gap:7px;
  padding:5px 11px;
  border-radius:var(--radius-pill);
  font-family:var(--font-mono);
  font-size:.73rem;
  font-weight:600;
  background:var(--green-soft);
  border:1px solid var(--green-line);
  color:var(--green);
  white-space:nowrap;
}
.status-desktop{display:none}
@media(min-width:720px){
  .status-mobile{display:none}
  .status-desktop{display:inline-flex}
}
.dot{
  width:7px;
  height:7px;
  border-radius:50%;
  background:currentColor;
  flex-shrink:0;
}

/* Hero */
main{padding:28px 0 64px}
@media(min-width:768px){main{padding:40px 0 76px}}
.hero{
  display:grid;
  gap:20px;
  margin-bottom:28px;
}
@media(min-width:960px){
  .hero{
    grid-template-columns:minmax(0,1.45fr) minmax(0,.85fr);
    align-items:end;
    gap:28px;
  }
}
.eyebrow-row{
  display:flex;
  flex-wrap:wrap;
  gap:8px;
  margin-bottom:14px;
}
.eyebrow{
  display:inline-flex;
  align-items:center;
  gap:6px;
  padding:5px 13px;
  border-radius:var(--radius-pill);
  background:var(--card);
  border:1px solid var(--border);
  color:var(--green);
  font-family:var(--font-mono);
  font-size:.75rem;
  font-weight:600;
  letter-spacing:.01em;
}
.eyebrow.amber{
  background:var(--amber-bg);
  border-color:var(--amber-line);
  color:var(--amber-ink);
}
h1{
  margin:0 0 12px;
  font-family:var(--font-serif);
  font-size:clamp(2.05rem,5vw,3.35rem);
  font-weight:700;
  line-height:1.06;
  letter-spacing:-.025em;
  color:var(--ink);
  max-width:18ch;
}
.lead{
  margin:0;
  color:var(--ink-2);
  font-size:1.02rem;
  line-height:1.6;
  max-width:60ch;
}
.lead code,.inline-code{
  font-family:var(--font-mono);
  font-size:.86em;
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:6px;
  padding:1px 6px;
  color:var(--ink);
  white-space:nowrap;
}
.notice{
  background:var(--amber-bg);
  border:1px solid var(--amber-line);
  border-left:4px solid var(--amber-dot);
  color:var(--amber-ink);
  border-radius:var(--radius-md);
  padding:14px 16px;
  font-size:.89rem;
  line-height:1.5;
  box-shadow:var(--shadow-sm);
}
.notice strong{display:block;margin-bottom:3px;font-weight:700;color:#623500}
.notice code{
  font-family:var(--font-mono);
  font-size:.84em;
  background:rgba(255,252,246,.72);
  border:1px solid var(--amber-line);
  border-radius:5px;
  padding:0 5px;
  color:#5A3100;
}

/* Task quick strip */
.task-strip{
  display:grid;
  grid-template-columns:1fr;
  gap:12px;
  margin-bottom:24px;
}
@media(min-width:640px){.task-strip{grid-template-columns:repeat(3,minmax(0,1fr))}}
.task-tile{
  display:flex;
  flex-direction:column;
  align-items:flex-start;
  gap:6px;
  text-align:left;
  width:100%;
  min-height:44px;
  padding:14px 16px;
  background:var(--card);
  border:1px solid var(--border);
  border-radius:16px;
  color:var(--ink);
  font-family:inherit;
  cursor:pointer;
  box-shadow:var(--shadow-sm);
  transition:transform .18s var(--ease),border-color .18s var(--ease),box-shadow .18s var(--ease),background .18s var(--ease);
}
.task-tile:hover{
  transform:translateY(-2px);
  border-color:var(--green-line);
  box-shadow:var(--shadow-md);
}
.task-tile:active{transform:translateY(0)}
.task-tile.active{
  border-color:var(--green);
  background:var(--green-soft);
}
.task-tile-top{
  display:flex;
  align-items:center;
  justify-content:space-between;
  width:100%;
  gap:8px;
}
.task-name{
  font-family:var(--font-mono);
  font-size:.84rem;
  font-weight:700;
  color:var(--green);
}
.method-pill{
  font-family:var(--font-mono);
  font-size:.68rem;
  font-weight:700;
  letter-spacing:.04em;
  padding:2px 8px;
  border-radius:var(--radius-pill);
  border:1px solid transparent;
  text-transform:uppercase;
  flex-shrink:0;
}
.method-post{background:var(--amber-bg);color:var(--amber-ink);border-color:var(--amber-line)}
.method-get{background:var(--green-soft);color:var(--green);border-color:var(--green-line)}
.task-desc{font-size:.84rem;color:var(--ink-2);line-height:1.4}

/* Workbench grid */
.workbench{
  display:grid;
  grid-template-columns:1fr;
  gap:20px;
  align-items:start;
}
@media(min-width:980px){
  .workbench{
    grid-template-columns:minmax(0,1fr) minmax(0,1.16fr);
    gap:24px;
  }
  #workbench{
    position:sticky;
    top:78px;
  }
}
.stack{display:flex;flex-direction:column;gap:20px;min-width:0}
.card{
  background:var(--card);
  border:1px solid var(--border);
  border-radius:var(--radius-card);
  padding:20px;
  box-shadow:var(--shadow-sm);
  min-width:0;
}
@media(min-width:640px){.card{padding:24px}}
.card-head{
  display:flex;
  flex-wrap:wrap;
  align-items:flex-start;
  justify-content:space-between;
  gap:10px;
  margin-bottom:16px;
}
.card-head > div:first-child{flex:1 1 180px;min-width:0}
.card-title{
  margin:0;
  font-family:var(--font-serif);
  font-size:1.32rem;
  font-weight:700;
  letter-spacing:-.015em;
  line-height:1.2;
  color:var(--ink);
}
.card-sub{
  margin:4px 0 0;
  font-size:.86rem;
  color:var(--ink-3);
}

/* Form */
.field-grid{
  display:grid;
  grid-template-columns:1fr;
  gap:14px;
}
@media(min-width:540px){
  .field-grid.two{grid-template-columns:repeat(2,minmax(0,1fr))}
}
.field{display:flex;flex-direction:column;gap:6px;min-width:0}
label{
  font-size:.83rem;
  font-weight:700;
  color:var(--ink);
  letter-spacing:.005em;
}
.hint{
  font-size:.77rem;
  color:var(--ink-3);
  font-weight:400;
}
input,select,textarea{
  width:100%;
  min-height:44px;
  padding:10px 13px;
  border:1px solid var(--border-strong);
  border-radius:var(--radius-md);
  background:#FFFDF9;
  color:var(--ink);
  font-family:var(--font-sans);
  font-size:16px;
  line-height:1.4;
  transition:border-color .16s var(--ease),box-shadow .16s var(--ease),background .16s var(--ease);
}
@media(min-width:640px){input,select,textarea{font-size:.94rem}}
input:hover,select:hover,textarea:hover{border-color:#9C907A}
input:focus,select:focus,textarea:focus{
  outline:none;
  border-color:var(--green);
  box-shadow:0 0 0 3px rgba(20,83,45,.15);
  background:#FFFFFF;
}
input:disabled,select:disabled,textarea:disabled{
  opacity:.6;
  cursor:not-allowed;
  background:var(--surface);
}
textarea{resize:vertical;min-height:66px}
.skill-preview{
  display:flex;
  flex-wrap:wrap;
  gap:6px;
  margin-top:2px;
  min-height:24px;
}
.chip{
  display:inline-flex;
  align-items:center;
  gap:5px;
  padding:3px 10px;
  border-radius:var(--radius-pill);
  font-family:var(--font-mono);
  font-size:.74rem;
  font-weight:600;
  border:1px solid var(--border);
  background:var(--surface);
  color:var(--ink-2);
  word-break:break-word;
}
.chip.green{background:var(--green-soft);border-color:var(--green-line);color:var(--green)}
.chip.amber{background:var(--amber-bg);border-color:var(--amber-line);color:var(--amber-ink)}
.chip.brick{background:var(--brick-bg);border-color:var(--brick-line);color:var(--brick-ink)}
.chip.empty{background:transparent;border-style:dashed;color:var(--ink-3);font-family:var(--font-sans);font-weight:500}

/* Buttons */
.actions{
  display:flex;
  flex-wrap:wrap;
  gap:8px;
  margin-top:18px;
  padding-top:16px;
  border-top:1px solid var(--border);
}
.btn{
  display:inline-flex;
  align-items:center;
  justify-content:center;
  gap:8px;
  min-height:44px;
  padding:10px 18px;
  border-radius:var(--radius-pill);
  border:1px solid transparent;
  font-family:var(--font-sans);
  font-size:.9rem;
  font-weight:700;
  line-height:1.1;
  cursor:pointer;
  text-decoration:none;
  transition:background .16s var(--ease),border-color .16s var(--ease),color .16s var(--ease),transform .12s var(--ease),box-shadow .16s var(--ease);
}
.btn:active:not(:disabled){transform:translateY(1px)}
.btn:disabled{opacity:.55;cursor:not-allowed}
.btn-primary{
  background:var(--green);
  color:#FFFCF6;
  box-shadow:0 2px 6px rgba(20,83,45,.2);
}
.btn-primary:hover:not(:disabled){background:var(--green-hover)}
.btn-primary:active:not(:disabled){background:var(--green-active)}
.btn-secondary{
  background:var(--card);
  color:var(--ink);
  border-color:var(--border-strong);
}
.btn-secondary:hover:not(:disabled){background:var(--surface);border-color:#A89B84}
.btn-ghost{
  background:var(--green-soft);
  color:var(--green);
  border-color:var(--green-line);
}
.btn-ghost:hover:not(:disabled){background:#D8E7DB}
.btn-subtle{
  background:transparent;
  color:var(--ink-2);
  border-color:transparent;
  padding:10px 12px;
}
.btn-subtle:hover:not(:disabled){background:var(--surface);color:var(--ink)}
.btn-sm{
  min-height:36px;
  padding:6px 12px;
  font-size:.78rem;
}
@media(max-width:479px){
  .actions .btn-primary,.actions .btn-secondary,.actions .btn-ghost{flex:1 1 calc(50% - 4px)}
  .actions .btn-subtle{flex:1 1 100%}
}

/* View tabs */
.tablist{
  display:inline-flex;
  align-items:center;
  background:var(--surface);
  border:1px solid var(--border);
  border-radius:var(--radius-pill);
  padding:3px;
  gap:2px;
}
.tab{
  min-height:36px;
  padding:6px 14px;
  border-radius:var(--radius-pill);
  border:0;
  background:transparent;
  color:var(--ink-2);
  font-family:var(--font-sans);
  font-size:.81rem;
  font-weight:700;
  cursor:pointer;
  transition:background .15s var(--ease),color .15s var(--ease),box-shadow .15s var(--ease);
}
.tab[aria-selected="true"]{
  background:var(--card);
  color:var(--ink);
  box-shadow:0 1px 3px rgba(24,23,20,.1);
}
.tab:hover:not([aria-selected="true"]){color:var(--ink)}

/* Meta bar */
.meta-bar{
  display:flex;
  flex-wrap:wrap;
  gap:6px;
  margin-bottom:14px;
}

/* Rendered result cards */
.state-box{
  border:1px dashed var(--border-strong);
  border-radius:var(--radius-md);
  background:var(--bg);
  padding:22px 18px;
  text-align:center;
  color:var(--ink-2);
}
.state-box h3{
  margin:0 0 6px;
  font-family:var(--font-serif);
  font-size:1.1rem;
  color:var(--ink);
}
.state-box p{margin:0;font-size:.9rem}
.state-box.error{
  border-style:solid;
  border-color:var(--brick-line);
  background:var(--brick-bg);
  color:var(--brick-ink);
  text-align:left;
}
.state-box.error h3{color:#6E1911}

.skeleton-list{display:flex;flex-direction:column;gap:12px}
.skeleton{
  height:92px;
  border-radius:14px;
  background:linear-gradient(90deg,var(--surface) 25%,#E7DFD0 50%,var(--surface) 75%);
  background-size:200% 100%;
  animation:shimmer 1.3s ease-in-out infinite;
  border:1px solid var(--border);
}
@keyframes shimmer{0%{background-position:200% 0}100%{background-position:-200% 0}}

.job-list{
  display:flex;
  flex-direction:column;
  gap:12px;
}
.job-card{
  background:#FFFDF9;
  border:1px solid var(--border);
  border-radius:16px;
  padding:15px 16px;
  transition:border-color .16s var(--ease),box-shadow .16s var(--ease);
}
.job-card:hover{border-color:var(--border-strong);box-shadow:var(--shadow-sm)}
.job-top{
  display:flex;
  flex-wrap:wrap;
  align-items:flex-start;
  justify-content:space-between;
  gap:8px 12px;
  margin-bottom:8px;
}
.job-title{
  margin:0;
  font-family:var(--font-serif);
  font-size:1.12rem;
  font-weight:700;
  color:var(--ink);
}
.job-meta{
  font-size:.83rem;
  color:var(--ink-3);
  margin-top:2px;
}
.score-badge{
  font-family:var(--font-mono);
  font-size:.82rem;
  font-weight:700;
  padding:4px 10px;
  border-radius:var(--radius-pill);
  border:1px solid transparent;
  white-space:nowrap;
}
.score-high{background:var(--green-soft);border-color:var(--green-line);color:var(--green)}
.score-mid{background:var(--amber-bg);border-color:var(--amber-line);color:var(--amber-ink)}
.score-low{background:var(--brick-bg);border-color:var(--brick-line);color:var(--brick-ink)}
.meter{
  height:7px;
  width:100%;
  background:var(--surface);
  border-radius:var(--radius-pill);
  overflow:hidden;
  margin:8px 0 11px;
}
.meter > span{
  display:block;
  height:100%;
  border-radius:var(--radius-pill);
  transition:width .35s var(--ease);
}
.meter.high > span{background:var(--green)}
.meter.mid > span{background:var(--amber-dot)}
.meter.low > span{background:var(--brick-dot)}
.chip-row{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.reason-list{
  margin:10px 0 0;
  padding:0;
  list-style:none;
  display:flex;
  flex-direction:column;
  gap:4px;
  font-size:.83rem;
  color:var(--ink-2);
}
.reason-list li::before{content:"→ ";color:var(--green);font-weight:700}

.fit-card{
  background:#FFFDF9;
  border:1px solid var(--border);
  border-radius:16px;
  padding:18px;
}
.verdict-banner{
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:10px;
  padding:12px 14px;
  border-radius:12px;
  border:1px solid transparent;
  margin-bottom:12px;
}
.verdict-banner.high{background:var(--green-soft);border-color:var(--green-line);color:var(--green)}
.verdict-banner.mid{background:var(--amber-bg);border-color:var(--amber-line);color:var(--amber-ink)}
.verdict-banner.low{background:var(--brick-bg);border-color:var(--brick-line);color:var(--brick-ink)}
.verdict-label{
  font-family:var(--font-mono);
  font-size:.8rem;
  font-weight:700;
  text-transform:uppercase;
  letter-spacing:.05em;
}
.fit-section-label{
  font-size:.77rem;
  font-weight:700;
  text-transform:uppercase;
  letter-spacing:.05em;
  color:var(--ink-3);
  margin:12px 0 6px;
}
.next-step{
  margin:12px 0 0;
  padding:11px 13px;
  border-radius:10px;
  background:var(--surface);
  border:1px solid var(--border);
  font-size:.9rem;
  color:var(--ink);
}

.intro-card{
  background:#FFFDF9;
  border:1px solid var(--border);
  border-left:4px solid var(--green);
  border-radius:16px;
  padding:20px;
}
.intro-text{
  margin:0;
  font-family:var(--font-serif);
  font-size:1.12rem;
  line-height:1.62;
  color:var(--ink);
}
.intro-footer{
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:10px;
  margin-top:16px;
  padding-top:12px;
  border-top:1px solid var(--border);
}

/* Terminal / code panel */
.terminal{
  border-radius:14px;
  overflow:hidden;
  background:var(--term-bg);
  border:1px solid var(--term-line);
  box-shadow:var(--shadow-sm);
}
.terminal-bar{
  display:flex;
  flex-wrap:nowrap;
  align-items:center;
  justify-content:space-between;
  gap:8px;
  padding:8px 12px;
  background:var(--term-bar);
  border-bottom:1px solid var(--term-line);
}
.terminal-label{
  display:inline-flex;
  align-items:center;
  gap:8px;
  font-family:var(--font-mono);
  font-size:.75rem;
  font-weight:600;
  color:var(--term-muted);
  min-width:0;
  overflow:hidden;
  text-overflow:ellipsis;
  white-space:nowrap;
}
.term-dots{display:inline-flex;gap:5px;flex-shrink:0}
.term-dots i{width:8px;height:8px;border-radius:50%;display:block}
.term-dots i:nth-child(1){background:var(--brick-dot)}
.term-dots i:nth-child(2){background:var(--amber-dot)}
.term-dots i:nth-child(3){background:#3F8F5A}
.term-copy{
  min-height:32px;
  padding:4px 11px;
  border-radius:var(--radius-pill);
  border:1px solid var(--term-line);
  background:rgba(255,252,246,.07);
  color:var(--term-ink);
  font-family:var(--font-mono);
  font-size:.73rem;
  font-weight:600;
  cursor:pointer;
  transition:background .15s var(--ease),border-color .15s var(--ease);
}
.term-copy:hover{background:rgba(255,252,246,.15);border-color:#5A554A}
pre{
  margin:0;
  padding:14px 16px;
  background:var(--term-bg);
  color:var(--term-ink);
  font-family:var(--font-mono);
  font-size:.82rem;
  line-height:1.58;
  overflow:auto;
  max-height:420px;
  tab-size:2;
}
pre#curlBox{
  white-space:pre-wrap;
  overflow-wrap:anywhere;
}
.term-copy{flex-shrink:0}
.tok-key{color:var(--term-amber)}
.tok-str{color:var(--term-ink)}
.tok-num{color:var(--term-green)}
.tok-bool{color:var(--term-brick)}
.tok-cmd{color:var(--term-green);font-weight:700}

/* Endpoints section */
.section{margin-top:26px}
.endpoint-grid{
  display:grid;
  grid-template-columns:1fr;
  gap:12px;
}
@media(min-width:680px){.endpoint-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.endpoint-item{
  display:flex;
  flex-direction:column;
  justify-content:space-between;
  gap:10px;
  padding:14px 16px;
  border-radius:14px;
  background:#FFFDF9;
  border:1px solid var(--border);
  min-width:0;
}
.endpoint-row{
  display:flex;
  align-items:center;
  gap:8px;
  flex-wrap:wrap;
  min-width:0;
}
.endpoint-path{
  font-family:var(--font-mono);
  font-size:.84rem;
  font-weight:700;
  color:var(--ink);
  text-decoration:none;
  word-break:break-word;
}
a.endpoint-path:hover{color:var(--green);text-decoration:underline}
.endpoint-desc{margin:0;font-size:.84rem;color:var(--ink-2)}
.endpoint-actions{display:flex;flex-wrap:wrap;gap:8px;align-items:center}

/* Footer */
.site-footer{
  margin-top:34px;
  padding-top:18px;
  border-top:1px solid var(--border);
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:10px;
  font-size:.84rem;
  color:var(--ink-3);
}
.site-footer a{color:var(--green);font-weight:600;text-decoration:none}
.site-footer a:hover{text-decoration:underline}

/* Dialog */
dialog{
  width:min(760px,calc(100vw - 24px));
  max-height:86vh;
  padding:0;
  border:1px solid var(--border-strong);
  border-radius:20px;
  background:var(--card);
  color:var(--ink);
  box-shadow:0 24px 64px rgba(24,23,20,.26);
  overflow:hidden;
}
dialog::backdrop{
  background:rgba(24,23,20,.48);
  backdrop-filter:blur(3px);
}
.dialog-head{
  display:flex;
  align-items:center;
  justify-content:space-between;
  gap:12px;
  padding:16px 20px;
  border-bottom:1px solid var(--border);
  background:var(--bg);
}
.dialog-title{
  margin:0;
  font-family:var(--font-mono);
  font-size:.9rem;
  font-weight:700;
  color:var(--ink);
  word-break:break-word;
}
.dialog-body{
  padding:16px 20px 20px;
  overflow:auto;
  max-height:calc(86vh - 76px);
}

/* Toast */
.toast{
  position:fixed;
  bottom:20px;
  left:50%;
  transform:translate(-50%,16px);
  z-index:90;
  display:inline-flex;
  align-items:center;
  gap:8px;
  max-width:calc(100vw - 28px);
  padding:10px 18px;
  border-radius:var(--radius-pill);
  background:var(--term-bg);
  color:var(--term-ink);
  border:1px solid var(--term-line);
  font-size:.86rem;
  font-weight:600;
  box-shadow:var(--shadow-md);
  opacity:0;
  pointer-events:none;
  transition:opacity .2s var(--ease),transform .2s var(--ease);
}
.toast.show{opacity:1;transform:translate(-50%,0)}
.toast.error{background:var(--brick-ink);border-color:var(--brick-line);color:#FFF8F6}

.hidden{display:none!important}
.sr-only{
  position:absolute;
  width:1px;
  height:1px;
  padding:0;
  margin:-1px;
  overflow:hidden;
  clip:rect(0,0,0,0);
  white-space:nowrap;
  border:0;
}

@media(prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *,*::before,*::after{
    animation-duration:.01ms!important;
    animation-iteration-count:1!important;
    transition-duration:.01ms!important;
  }
  .skeleton{animation:none}
}
</style>
</head>
<body>
<a class="skip-link" href="#main">Skip to main content</a>

<header class="site-header">
  <div class="wrap nav-inner">
    <div class="brand-row">
      <a class="brand" href="#top">
        <span class="brand-mark" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 3v4M12 17v4M3 12h4M17 12h4"/>
            <circle cx="12" cy="12" r="4.2"/>
          </svg>
        </span>
        <span class="brand-title">Werkk Hiring Agents</span>
        <span class="version-pill">v0.1.0</span>
      </a>
      <span class="status-pill status-mobile"><span class="dot" aria-hidden="true"></span>Live API</span>
    </div>
    <nav class="nav-links" aria-label="Primary">
      <a class="nav-link" href="#workbench">Workbench</a>
      <a class="nav-link" href="#results">Result</a>
      <a class="nav-link" href="#endpoints">Endpoints</a>
      <span class="status-pill status-desktop"><span class="dot" aria-hidden="true"></span>Live HTTP API</span>
    </nav>
  </div>
</header>

<main id="main" class="wrap">
  <section id="top" class="hero" aria-labelledby="hero-title">
    <div>
      <div class="eyebrow-row">
        <span class="eyebrow">Open Agentic Web</span>
        <span class="eyebrow amber">Sample dataset · 5 roles</span>
      </div>
      <h1 id="hero-title">Hiring help that other agents can call</h1>
      <p class="lead">
        One small service with three clear tasks: find matching jobs, check fit for one job, and draft a short intro.
        Built so both humans and AI agents can discover and invoke one plain HTTP contract — no paid key needed.
      </p>
    </div>
    <aside class="notice" aria-label="Runtime note">
      <strong>Sample data &amp; open contract</strong>
      This demo uses the sample roles in <code>data/jobs.json</code> so every flow can be verified end to end.
      Auth is <code>none for this demo</code>. Inspect <code>/.well-known/agent.json</code> or call <code>POST /api/agent</code> directly.
    </aside>
  </section>

  <section aria-label="Available tasks" class="task-strip">
    <button type="button" class="task-tile active" data-task-tile="match" onclick="run('match')">
      <span class="task-tile-top">
        <span class="task-name">match_jobs</span>
        <span class="method-pill method-post">POST</span>
      </span>
      <span class="task-desc">Rank sample jobs by skill overlap, preferred location, and target role.</span>
    </button>
    <button type="button" class="task-tile" data-task-tile="fit" onclick="run('fit')">
      <span class="task-tile-top">
        <span class="task-name">check_fit</span>
        <span class="method-pill method-post">POST</span>
      </span>
      <span class="task-desc">Score one selected role and list matched vs. missing skills clearly.</span>
    </button>
    <button type="button" class="task-tile" data-task-tile="intro" onclick="run('intro')">
      <span class="task-tile-top">
        <span class="task-name">draft_intro</span>
        <span class="method-pill method-post">POST</span>
      </span>
      <span class="task-desc">Write a short intro using only the name, skills, and proof line you provide.</span>
    </button>
  </section>

  <div class="workbench">
    <section id="workbench" class="card" aria-labelledby="workbench-title">
      <div class="card-head">
        <div>
          <h2 id="workbench-title" class="card-title">Request inputs</h2>
          <p class="card-sub">Edit details below and run any task against the live server.</p>
        </div>
        <span class="method-pill method-post">JSON body</span>
      </div>

      <form id="agentForm" onsubmit="event.preventDefault();run(lastKind || 'match')">
        <div class="field-grid two">
          <div class="field">
            <label for="name">Your name</label>
            <input id="name" name="name" value="Sudharsan" autocomplete="name">
          </div>
          <div class="field">
            <label for="place">Place</label>
            <input id="place" name="place" value="Bengaluru" placeholder="e.g. Bengaluru or Remote">
          </div>
          <div class="field">
            <label for="role">Role</label>
            <input id="role" name="role" value="backend" placeholder="e.g. backend, data, frontend">
          </div>
          <div class="field">
            <label for="jobId">Job ID <span class="hint">(check_fit &amp; intro)</span></label>
            <select id="jobId" name="jobId">
              <option value="sample-backend-1">sample-backend-1 — Backend Engineer (Acme Sample)</option>
              <option value="sample-agents-1">sample-agents-1 — AI Agent Engineer (North Sample)</option>
              <option value="sample-backend-2">sample-backend-2 — Python Developer (River Sample)</option>
              <option value="sample-data-1">sample-data-1 — Data Engineer (Lake Sample)</option>
              <option value="sample-frontend-1">sample-frontend-1 — Frontend Engineer (Sun Sample)</option>
            </select>
          </div>
        </div>

        <div class="field" style="margin-top:14px">
          <label for="skills">Skills <span class="hint">(split by commas or slashes)</span></label>
          <input id="skills" name="skills" value="python, fastapi, postgresql, agents" placeholder="python, fastapi, postgresql">
          <div id="skillPreview" class="skill-preview" aria-label="Parsed skills preview"></div>
        </div>

        <div class="field" style="margin-top:14px">
          <label for="proof">Proof line <span class="hint">(used verbatim in draft_intro)</span></label>
          <textarea id="proof" name="proof" rows="2">I built werkk.app and it serves more than eight thousand users</textarea>
        </div>

        <div class="actions">
          <button type="button" class="btn btn-primary" data-run="match" onclick="run('match')">Match jobs</button>
          <button type="button" class="btn btn-secondary" data-run="fit" onclick="run('fit')">Check fit</button>
          <button type="button" class="btn btn-secondary" data-run="intro" onclick="run('intro')">Draft intro</button>
          <button type="button" class="btn btn-ghost" data-run="agent" onclick="run('agent')">Call /api/agent</button>
          <button type="button" class="btn btn-subtle" onclick="resetDefaults()">Reset</button>
        </div>
      </form>
    </section>

    <div id="results" class="stack">
      <section class="card" aria-labelledby="resTitle" aria-live="polite">
        <div class="card-head">
          <div>
            <h2 id="resTitle" class="card-title">Result</h2>
            <p id="resSub" class="card-sub">Pick a task to call the live endpoint.</p>
          </div>
          <div class="tablist" role="tablist" aria-label="Result view">
            <button type="button" id="tab-rendered" class="tab" role="tab" aria-selected="true" aria-controls="panel-rendered" onclick="setTab('rendered')">Rendered</button>
            <button type="button" id="tab-json" class="tab" role="tab" aria-selected="false" aria-controls="panel-json" onclick="setTab('json')">JSON</button>
          </div>
        </div>

        <div id="meta" class="meta-bar"></div>

        <div id="panel-rendered" role="tabpanel" aria-labelledby="tab-rendered">
          <div class="state-box">
            <h3>Waiting for a task</h3>
            <p>Choose Match jobs, Check fit, Draft intro, or Call /api/agent to inspect the live response.</p>
          </div>
        </div>

        <div id="panel-json" role="tabpanel" aria-labelledby="tab-json" class="hidden">
          <div class="terminal">
            <div class="terminal-bar">
              <span class="terminal-label">
                <span class="term-dots" aria-hidden="true"><i></i><i></i><i></i></span>
                <span id="jsonLabel">response.json</span>
              </span>
              <button type="button" class="term-copy" onclick="copyText(lastRawJson,'JSON copied')">Copy JSON</button>
            </div>
            <pre id="out">Pick a task above.</pre>
          </div>
        </div>
      </section>

      <section class="card" aria-labelledby="curlTitle">
        <div class="card-head">
          <div>
            <h2 id="curlTitle" class="card-title">Agent call (curl)</h2>
            <p class="card-sub">Equivalent plain HTTP request for scripts or other agents.</p>
          </div>
          <span class="method-pill method-post">POST</span>
        </div>
        <div class="terminal">
          <div class="terminal-bar">
            <span class="terminal-label">
              <span class="term-dots" aria-hidden="true"><i></i><i></i><i></i></span>
              <span>terminal · http request</span>
            </span>
            <button type="button" class="term-copy" onclick="copyText(lastCurl,'curl command copied')">Copy curl</button>
          </div>
          <pre id="curlBox">Run a task above to generate its matching curl command.</pre>
        </div>
      </section>
    </div>
  </div>

  <section id="endpoints" class="section card" aria-labelledby="endpointsTitle">
    <div class="card-head">
      <div>
        <h2 id="endpointsTitle" class="card-title">Discovery &amp; API routes</h2>
        <p class="card-sub">Other agents can read the manifest directly or invoke any task via <code>POST /api/agent</code>.</p>
      </div>
      <span class="chip green">Zero API keys</span>
    </div>

    <div class="endpoint-grid">
      <div class="endpoint-item">
        <div>
          <div class="endpoint-row">
            <span class="method-pill method-get">GET</span>
            <a class="endpoint-path" href="/.well-known/agent.json">/.well-known/agent.json</a>
          </div>
          <p class="endpoint-desc">Agent manifest describing tasks, paths, sample payloads, and auth status.</p>
        </div>
        <div class="endpoint-actions">
          <button type="button" class="btn btn-secondary btn-sm" onclick="inspectEndpoint('/.well-known/agent.json')">Preview JSON</button>
        </div>
      </div>

      <div class="endpoint-item">
        <div>
          <div class="endpoint-row">
            <span class="method-pill method-get">GET</span>
            <a class="endpoint-path" href="/openapi.json">/openapi.json</a>
          </div>
          <p class="endpoint-desc">OpenAPI 3.0 specification covering all task routes and /api/agent.</p>
        </div>
        <div class="endpoint-actions">
          <button type="button" class="btn btn-secondary btn-sm" onclick="inspectEndpoint('/openapi.json')">Preview JSON</button>
        </div>
      </div>

      <div class="endpoint-item">
        <div>
          <div class="endpoint-row">
            <span class="method-pill method-get">GET</span>
            <a class="endpoint-path" href="/api/jobs">/api/jobs</a>
          </div>
          <p class="endpoint-desc">List sample jobs from data/jobs.json. Accepts optional ?skill= filter.</p>
        </div>
        <div class="endpoint-actions">
          <button type="button" class="btn btn-secondary btn-sm" onclick="inspectEndpoint('/api/jobs')">Preview JSON</button>
        </div>
      </div>

      <div class="endpoint-item">
        <div>
          <div class="endpoint-row">
            <span class="method-pill method-get">GET</span>
            <a class="endpoint-path" href="/health">/health</a>
          </div>
          <p class="endpoint-desc">Service health check listing available task names and sample_data flag.</p>
        </div>
        <div class="endpoint-actions">
          <button type="button" class="btn btn-secondary btn-sm" onclick="inspectEndpoint('/health')">Preview JSON</button>
        </div>
      </div>
    </div>
  </section>

  <footer class="site-footer">
    <span>Werkk Hiring Agents · Plain Python stdlib · MIT Licence</span>
    <span>Sample job records only · <a href="/.well-known/agent.json">agent.json</a> · <a href="/openapi.json">openapi.json</a></span>
  </footer>
</main>

<dialog id="jsonDialog" aria-labelledby="dialogTitle">
  <div class="dialog-head">
    <h3 id="dialogTitle" class="dialog-title">Response preview</h3>
    <button type="button" class="btn btn-secondary btn-sm" onclick="closeDialog()">Close</button>
  </div>
  <div class="dialog-body">
    <div class="terminal">
      <div class="terminal-bar">
        <span class="terminal-label" id="dialogMeta">GET</span>
        <button type="button" class="term-copy" onclick="copyText(lastDialogJson,'Preview JSON copied')">Copy JSON</button>
      </div>
      <pre id="dialogPre">Loading...</pre>
    </div>
  </div>
</dialog>

<div id="toast" class="toast" role="status" aria-live="polite"></div>

<script>
const DEFAULTS={
  name:"Sudharsan",
  place:"Bengaluru",
  role:"backend",
  jobId:"sample-backend-1",
  skills:"python, fastapi, postgresql, agents",
  proof:"I built werkk.app and it serves more than eight thousand users"
};
const el=id=>document.getElementById(id);
const val=id=>el(id).value;
const rawSkills=()=>val("skills").split(/[,/]/).map(s=>s.trim()).filter(Boolean);
let lastKind="match";
let lastRawJson="Pick a task above.";
let lastCurl="";
let lastDialogJson="";
let toastTimer=null;
let cachedJobs=[];

function esc(s){
  return String(s??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}

function highlightJson(obj){
  const text=typeof obj==="string"?obj:JSON.stringify(obj,null,2);
  const safe=esc(text);
  return safe.replace(
    /("(?:\\.|[^"\\])*")(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g,
    (m,str,colon,bool)=>{
      if(str){
        if(colon) return '<span class="tok-key">'+str+'</span>'+colon;
        return '<span class="tok-str">'+str+'</span>';
      }
      if(bool) return '<span class="tok-bool">'+bool+'</span>';
      return '<span class="tok-num">'+m+'</span>';
    }
  );
}

function toast(msg,isError){
  const t=el("toast");
  t.textContent=msg;
  t.className="toast show"+(isError?" error":"");
  clearTimeout(toastTimer);
  toastTimer=setTimeout(()=>{t.className="toast"},2400);
}

async function copyText(text,okMsg){
  if(!text){toast("Nothing to copy yet",true);return;}
  try{
    if(navigator.clipboard&&navigator.clipboard.writeText){
      await navigator.clipboard.writeText(text);
    }else{
      const ta=document.createElement("textarea");
      ta.value=text;ta.style.position="fixed";ta.style.opacity="0";
      document.body.appendChild(ta);ta.select();document.execCommand("copy");ta.remove();
    }
    toast(okMsg||"Copied");
  }catch(_){
    toast("Could not copy automatically",true);
  }
}

function renderSkillPreview(){
  const list=rawSkills();
  const box=el("skillPreview");
  if(!list.length){
    box.innerHTML='<span class="chip empty">No skills entered yet</span>';
    return;
  }
  box.innerHTML=list.slice(0,16).map(s=>'<span class="chip">'+esc(s)+'</span>').join("")+
    (list.length>16?'<span class="chip amber">+'+(list.length-16)+' more</span>':"");
}

function setTab(name){
  const isRendered=name==="rendered";
  el("tab-rendered").setAttribute("aria-selected",String(isRendered));
  el("tab-json").setAttribute("aria-selected",String(!isRendered));
  el("panel-rendered").classList.toggle("hidden",!isRendered);
  el("panel-json").classList.toggle("hidden",isRendered);
}

function scoreTone(score){
  return score>=70?"high":score>=40?"mid":"low";
}

function renderPayload(taskName,data){
  const box=el("panel-rendered");
  if(!data||data.error){
    box.innerHTML='<div class="state-box error"><h3>Request returned an error</h3><p>'+
      esc((data&&data.error)||"Unexpected error")+(data&&data.job_id?' ('+esc(data.job_id)+')':"")+
      '</p></div>';
    return;
  }
  const inner=(taskName==="agent"&&data.result)?data.result:data;
  const resolvedTask=(taskName==="agent"&&data.task)?data.task:taskName;

  if(resolvedTask==="match_jobs"||resolvedTask==="match"){
    const jobs=inner.jobs||[];
    if(!jobs.length){
      box.innerHTML='<div class="state-box"><h3>No matching roles found</h3><p>Try adding a skill like <code>python</code>, <code>fastapi</code>, <code>sql</code>, or <code>react</code>, or a place such as <code>Bengaluru</code>.</p></div>';
      return;
    }
    box.innerHTML='<div class="job-list">'+jobs.map(j=>{
      const tone=scoreTone(j.score||0);
      const matched=(j.matched_skills||[]).map(s=>'<span class="chip green">'+esc(s)+'</span>').join("");
      const missing=(j.missing_skills||[]).map(s=>'<span class="chip brick">'+esc(s)+'</span>').join("");
      const reasons=(j.reasons||[]).map(r=>'<li>'+esc(r)+'</li>').join("");
      return '<article class="job-card">'+
        '<div class="job-top"><div><h3 class="job-title">'+esc(j.title)+'</h3>'+
        '<div class="job-meta">'+esc(j.company)+' · '+esc(j.location)+' · <span class="inline-code">'+esc(j.id)+'</span></div></div>'+
        '<span class="score-badge score-'+tone+'">'+esc(j.score)+'% match</span></div>'+
        '<div class="meter '+tone+'" role="progressbar" aria-valuenow="'+esc(j.score)+'" aria-valuemin="0" aria-valuemax="100" aria-label="Match score for '+esc(j.title)+'"><span style="width:'+Math.max(0,Math.min(100,j.score||0))+'%"></span></div>'+
        '<div class="chip-row">'+matched+missing+'</div>'+
        (reasons?'<ul class="reason-list">'+reasons+'</ul>':"")+
      '</article>';
    }).join("")+'</div>';
    return;
  }

  if(resolvedTask==="check_fit"||resolvedTask==="fit"){
    const tone=scoreTone(inner.score||0);
    const matched=(inner.matched_skills||[]);
    const missing=(inner.missing_skills||[]);
    box.innerHTML='<article class="fit-card">'+
      '<div class="verdict-banner '+tone+'">'+
        '<div><div class="verdict-label">'+esc(inner.verdict||"fit check")+'</div>'+
        '<strong>'+esc(inner.title)+' · '+esc(inner.company)+'</strong></div>'+
        '<span class="score-badge score-'+tone+'">'+esc(inner.score)+'%</span>'+
      '</div>'+
      '<div class="meter '+tone+'" role="progressbar" aria-valuenow="'+esc(inner.score)+'" aria-valuemin="0" aria-valuemax="100" aria-label="Fit score"><span style="width:'+Math.max(0,Math.min(100,inner.score||0))+'%"></span></div>'+
      '<div class="fit-section-label">Matched skills</div>'+
      '<div class="chip-row">'+(matched.length?matched.map(s=>'<span class="chip green">'+esc(s)+'</span>').join(""):'<span class="chip empty">None matched</span>')+'</div>'+
      '<div class="fit-section-label">Missing skills</div>'+
      '<div class="chip-row">'+(missing.length?missing.map(s=>'<span class="chip brick">'+esc(s)+'</span>').join(""):'<span class="chip green">All listed skills covered</span>')+'</div>'+
      '<p class="next-step"><strong>Next step:</strong> '+esc(inner.next_step||"")+'</p>'+
    '</article>';
    return;
  }

  if(resolvedTask==="draft_intro"||resolvedTask==="intro"){
    const introText=inner.intro||"";
    box.innerHTML='<article class="intro-card">'+
      '<p class="intro-text">'+esc(introText)+'</p>'+
      '<div class="intro-footer">'+
        '<span class="chip amber">'+esc(inner.word_count??0)+' words</span>'+
        '<button type="button" class="btn btn-ghost btn-sm" id="copyIntroBtn">Copy intro</button>'+
      '</div>'+
    '</article>';
    el("copyIntroBtn").addEventListener("click",()=>copyText(introText,"Intro copied"));
    return;
  }

  box.innerHTML='<div class="state-box"><p>Switch to the JSON tab to inspect the full payload.</p></div>';
}

function setBusy(busy){
  document.querySelectorAll("[data-run],[data-task-tile]").forEach(b=>{b.disabled=busy});
}

function setActiveTile(kind){
  document.querySelectorAll("[data-task-tile]").forEach(b=>{
    b.classList.toggle("active",b.getAttribute("data-task-tile")===kind);
  });
}

function updateCurl(path,body){
  const origin=window.location.origin||"http://127.0.0.1:8000";
  const escapedBody=JSON.stringify(body).replace(/'/g,"'\\''");
  lastCurl="curl -X POST "+origin+path+" \\\n"+
    '  -H "Content-Type: application/json" \\\n'+
    "  -d '"+escapedBody+"'";
  el("curlBox").innerHTML='<span class="tok-cmd">curl</span> '+esc("-X POST "+origin+path+" \\\n")+
    '  '+esc('-H "Content-Type: application/json" \\\n')+
    '  '+esc("-d '"+escapedBody+"'");
}

function selectedJob(){
  const id=val("jobId");
  return cachedJobs.find(j=>j.id===id)||{id,title:"Backend Engineer",company:"Acme"};
}

async function run(kind){
  lastKind=kind;
  setActiveTile(kind==="agent"?"match":kind);
  let path="/api/agent",body={},label="match_jobs";
  const skills=rawSkills();
  if(kind==="match"){
    path="/api/match";label="match_jobs";
    body={skills,location:val("place"),role:val("role")};
  }else if(kind==="fit"){
    path="/api/fit";label="check_fit";
    body={skills,job_id:val("jobId")||"sample-backend-1"};
  }else if(kind==="intro"){
    const job=selectedJob();
    path="/api/intro";label="draft_intro";
    body={name:val("name"),role:job.title,company:job.company,skills,proof:val("proof")};
  }else{
    path="/api/agent";label="agent → match_jobs";
    body={task:"match_jobs",input:{skills,location:val("place"),role:val("role")}};
  }

  updateCurl(path,body);
  el("resTitle").textContent="Result — "+label;
  el("resSub").textContent="Calling POST "+path+"…";
  el("jsonLabel").textContent="POST "+path;
  el("meta").innerHTML='<span class="chip amber">loading…</span>';
  el("panel-rendered").innerHTML='<div class="skeleton-list" aria-label="Loading response"><div class="skeleton"></div><div class="skeleton"></div></div>';
  setBusy(true);

  const started=performance.now();
  try{
    const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const elapsed=Math.round(performance.now()-started);
    const data=await r.json();
    lastRawJson=JSON.stringify(data,null,2);
    el("out").innerHTML=highlightJson(data);
    el("meta").innerHTML=
      '<span class="chip '+(r.ok?"green":"brick")+'">HTTP '+r.status+'</span>'+
      '<span class="chip">'+elapsed+' ms</span>'+
      '<span class="chip">endpoint: '+esc(path)+'</span>'+
      (data&&data.sample_data?'<span class="chip amber">sample_data: true</span>':"");
    el("resSub").textContent=r.ok?"Live response from POST "+path:"Server returned HTTP "+r.status;
    renderPayload(kind==="agent"?"agent":label,data);
    if(!r.ok) toast("Request returned HTTP "+r.status,true);
  }catch(err){
    lastRawJson=JSON.stringify({error:String(err&&err.message||err)},null,2);
    el("out").innerHTML=highlightJson(lastRawJson);
    el("meta").innerHTML='<span class="chip brick">network error</span><span class="chip">endpoint: '+esc(path)+'</span>';
    el("resSub").textContent="Could not reach "+path;
    el("panel-rendered").innerHTML='<div class="state-box error"><h3>Connection error</h3><p>'+esc(err&&err.message||"Request failed. Check that the server is running and try again.")+'</p></div>';
    toast("Could not reach server",true);
  }finally{
    setBusy(false);
  }
}

function resetDefaults(){
  el("name").value=DEFAULTS.name;
  el("place").value=DEFAULTS.place;
  el("role").value=DEFAULTS.role;
  el("jobId").value=DEFAULTS.jobId;
  el("skills").value=DEFAULTS.skills;
  el("proof").value=DEFAULTS.proof;
  renderSkillPreview();
  toast("Sample inputs restored");
  run("match");
}

async function inspectEndpoint(path){
  const dlg=el("jsonDialog");
  el("dialogTitle").textContent=path;
  el("dialogMeta").textContent="GET "+path+" · loading…";
  el("dialogPre").textContent="Loading…";
  lastDialogJson="";
  if(typeof dlg.showModal==="function"){dlg.showModal()}else{dlg.setAttribute("open","open")}
  try{
    const r=await fetch(path);
    const data=await r.json();
    lastDialogJson=JSON.stringify(data,null,2);
    el("dialogMeta").textContent="GET "+path+" · HTTP "+r.status;
    el("dialogPre").innerHTML=highlightJson(data);
  }catch(err){
    lastDialogJson=String(err&&err.message||err);
    el("dialogMeta").textContent="GET "+path+" · error";
    el("dialogPre").textContent="Could not load "+path+": "+lastDialogJson;
  }
}

function closeDialog(){
  const dlg=el("jsonDialog");
  if(typeof dlg.close==="function"){dlg.close()}else{dlg.removeAttribute("open")}
}

el("jsonDialog").addEventListener("click",e=>{
  if(e.target===el("jsonDialog")) closeDialog();
});

document.querySelectorAll('[role="tab"]').forEach(tab=>{
  tab.addEventListener("keydown",e=>{
    if(e.key==="ArrowRight"||e.key==="ArrowLeft"){
      e.preventDefault();
      const next=tab.id==="tab-rendered"?el("tab-json"):el("tab-rendered");
      setTab(next.id==="tab-rendered"?"rendered":"json");
      next.focus();
    }
  });
});

el("skills").addEventListener("input",renderSkillPreview);

async function init(){
  renderSkillPreview();
  try{
    const r=await fetch("/api/jobs");
    if(r.ok){
      const d=await r.json();
      if(Array.isArray(d.jobs)&&d.jobs.length){
        cachedJobs=d.jobs;
        const sel=el("jobId");
        const prev=sel.value;
        sel.innerHTML="";
        d.jobs.forEach(j=>{
          const opt=document.createElement("option");
          opt.value=j.id;
          opt.textContent=j.id+" — "+j.title+" ("+j.company+")";
          sel.appendChild(opt);
        });
        if(d.jobs.some(j=>j.id===prev)) sel.value=prev;
      }
    }
  }catch(_){}
  run("match");
}
init();
</script>
</body>
</html>"""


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
    print(f"Serving on http://0.0.0.0:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
