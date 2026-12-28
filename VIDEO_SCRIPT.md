# Werkk Hiring Agents — Video Script (Under 2 Minutes)

Target: public video, under 2 minutes, **Sudharsan on camera** explaining the project clearly.

## Setup
- Browser tab 1: `https://sudharsan-t.github.io/open-agentic-web/` (or live Render URL `https://open-agentic-web.onrender.com/`, warmed up beforehand)
- Terminal ready with `python3 app.py` running locally and `python3 demo_client.py` (or a prepared `curl` to `POST /api/agent`)
- Optional tab 2: `/.well-known/agent.json` and `/openapi.json`

## Script

### 0:00–0:18 — Hook (Sudharsan on camera)
> "Hi, I'm Sudharsan. I built werkk.app, which serves over 8,000 users. Most hiring sites are built only for humans clicking buttons. With **Werkk Hiring Agents**, both humans and other AI agents can discover and call the same hiring workflow over plain HTTP."

### 0:18–0:45 — Live Demo (Screen share)
- Show `https://sudharsan-t.github.io/open-agentic-web/` (or the live Render workbench).
- Type `py, postgres, rest api` to show live synonym normalization (`py -> python`, `postgres -> postgresql`, `rest api -> api`).
- Click **Match jobs**, then jump from a ranked card to **Check fit** and **Draft intro**.
- Explain honestly: *"This GitHub Pages demo mirrors our exact Python logic in the browser on five sample jobs—zero paid keys, zero hidden services."*

### 0:45–1:25 — Real Agent-to-Agent Call (Terminal)
- Run:
  ```bash
  curl -s http://127.0.0.1:8000/.well-known/agent.json | head -n 20
  curl -s -X POST http://127.0.0.1:8000/api/agent \
    -H "Content-Type: application/json" \
    -d '{"task":"match_jobs","input":{"skills":["python","agents"],"location":"Bengaluru"}}'
  ```
- Point out: discovery manifest at `/.well-known/agent.json`, OpenAPI spec at `/openapi.json`, unified `POST /api/agent` endpoint, CORS/HEAD support, and explicit `sample_data: true` transparency.

### 1:25–1:50 — Why It Matters & Close (On camera)
- Mention: *"It runs on plain Python standard library with zero external dependencies and passes all 16 unit, parity, UI-guard, and HTTP tests. Next step is connecting a live job feed and verified agent auth. Repo and demo links are below—thanks!"*
