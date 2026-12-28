# Werkk Hiring Agents

A small hiring service that both humans and other AI agents can call over plain HTTP. A caller sends skills, location or role details, and the service matches sample jobs, checks fit for one job, or drafts a short intro from the facts provided.

**Live service (Render, live HTTP + POST endpoints):** https://open-agentic-web.onrender.com/  
*(Free-tier Render services sleep when idle; the first request after sleep can briefly return 502 while waking up. Static mirror at https://sudharsan-t.github.io/open-agentic-web/ runs the exact matching/fit/intro logic in-browser on `data/jobs.json`, plus static discovery JSONs at `/.well-known/agent.json`, `/openapi.json`, and `/health.json`.)*

**Demo video script:** [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md)

## Why it was built

I am Sudharsan. I build backend systems and AI agents, and I also built werkk.app independently (serving more than eight thousand users). This hackathon build takes that hiring workflow and exposes it through clear, machine readable endpoints so another agent can discover and call it directly. Notes in `SUBMIT.md` list the submission target as 11 Jan 2027 at 9.30 pm IST along with the open source requirement and short demo video checklist.

## What it does

* Matches jobs from skills, location and role (with alias normalization like `py -> python`, `postgres -> postgresql`, `rest api -> api`).
* Checks fit for one job and lists matched and missing skills.
* Drafts a short intro using only the facts supplied by the caller.
* Publishes an agent manifest at `/.well-known/agent.json` and an OpenAPI description at `/openapi.json`.
* Serves a warm-paper editorial browser workbench from `static/` (`index.html`, `styles.css`, `app.js`) with debounced updates, quick fit/intro actions, keyboard shortcuts, and curl previews.
* Supports `HEAD` health/discovery checks, CORS (`OPTIONS` preflight + `Access-Control-Allow-Origin: *`), and a 64 KB POST payload cap.

## Tech used

* Python standard library only (zero external packages and no API keys required)
* Separated static frontend in `static/` (`index.html`, `styles.css`, `app.js`, `favicon.svg`) and GitHub Pages mirror in `docs/` (`mirror-engine.js` tested for parity against `app.py`)
* Sample job data in `data/jobs.json`
* Render deploy config in `render.yaml` and `Procfile`
* `unittest` for logic, JS-parity, UI-guard, and HTTP tests in `tests/test_app.py`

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
GET/HEAD /.well-known/agent.json
GET/HEAD /openapi.json
GET/HEAD /health
GET/HEAD /api/jobs?skill=python
GET/HEAD /static/{styles.css,app.js,favicon.svg}
OPTIONS  * (CORS preflight)
POST     /api/match
POST     /api/fit
POST     /api/intro
POST     /api/agent
```

## How to test it

```bash
python3 -m unittest discover -s tests -v
```

## Current status and limits

* All 16 unit, parity, UI-guard, and HTTP tests pass with plain Python (plus Node parity check when `node` is installed).
* The five jobs in `data/jobs.json` are sample data, and every match reply states that clearly.
* Matching uses straightforward skill overlap rules so callers can see why a job ranked where it did.
* There is no authentication, database or live job board feed yet.
* `SUBMIT.md` lists open questions to verify on the official hackathon page before final submission, including hosting and Otari format requirements.

## Licence

MIT. See `LICENSE`.
