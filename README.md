# Werkk Hiring Agents

A small hiring service that both humans and other AI agents can call over plain HTTP. A caller sends skills, location or role details, and the service matches sample jobs, checks fit for one job, or drafts a short intro from the facts provided.

**Live service (Render, POST endpoints):** https://open-agentic-web.onrender.com/  
*(Static mirror at https://sudharsan-t.github.io/open-agentic-web/ running the same matching/fit/intro logic in-browser on `data/jobs.json`, plus static discovery JSONs at `/.well-known/agent.json`, `/openapi.json`, and `/health.json`. The Render service above serves the live `POST` endpoints.)*

**Demo video script:** [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md)

## Why it was built

I am Sudharsan. I build backend systems and AI agents, and I also built werkk.app independently (serving more than eight thousand users). This hackathon build takes that hiring workflow and exposes it through clear, machine readable endpoints so another agent can discover and call it directly. Notes in `SUBMIT.md` list the submission target as 11 Jan 2027 at 9.30 pm IST along with the open source requirement and short demo video checklist.

## What it does

* Matches jobs from skills, location and role.
* Checks fit for one job and lists missing skills.
* Drafts a short intro using only the facts supplied by the caller.
* Publishes an agent manifest at `/.well-known/agent.json` and an OpenAPI description at `/openapi.json`.
* Serves a simple browser page with sample actions at `/`.

## Tech used

* Python standard library only (zero external packages and no API keys required)
* Sample job data in `data/jobs.json`
* `unittest` for unit and HTTP tests in `tests/test_app.py`

## How to run it

```bash
python3 app.py
```

Open http://127.0.0.1:8000 in a browser.

To call it like another agent:

```bash
curl -X POST http://127.0.0.1:8000/api/agent \
  -H "Content-Type: application/json" \
  -d '{"task":"match_jobs","input":{"skills":["python","agents"],"location":"Bengaluru"}}'
```

You can also run the sample client while the server is running:

```bash
python3 demo_client.py
```

Available routes:

```text
GET  /.well-known/agent.json
GET  /openapi.json
GET  /health
GET  /api/jobs?skill=python
POST /api/match
POST /api/fit
POST /api/intro
POST /api/agent
```

## How to test it

```bash
python3 -m unittest discover -s tests -v
```

## Current status and limits

* All 11 unit and HTTP tests pass with plain Python.
* The five jobs in `data/jobs.json` are sample data, and every match reply states that clearly.
* Matching uses straightforward skill overlap rules so callers can see why a job ranked where it did.
* There is no authentication, database or live job board feed yet.
* `SUBMIT.md` lists open questions to verify on the official hackathon page before final submission, including hosting and Otari format requirements.

## Licence

MIT. See `LICENSE`.
