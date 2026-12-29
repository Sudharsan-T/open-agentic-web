# Werkk Hiring Agents — Demo Script (1:50)

> **Honest sample-data label:** All 5 job listings come from `data/jobs.json` (`sample_data: true`).
> They are **sample records only** — no live job board, no real employer submissions, and no host-paid LLM calls.
> Simulated application drafts (`prepare_application_draft`) stay in browser tab memory only.

**Order:** **Live GitHub Pages mirror first** (zero cold start) → **Render HTTP API second** (live `POST` backend).  
**Total runtime:** **1:50** (under 2 minutes).

---

## Pre-demo setup (optional, 15s)

1. Tab 1: `https://sudharsan-t.github.io/open-agentic-web/` (Live Mirror)
2. Tab 2: `https://open-agentic-web.onrender.com/` (Render HTTP API — free tier may sleep when idle; warm `/health` beforehand if desired)
3. Keep terminal open only for the optional 10-second `curl` proof in step 7.

---

## Click-by-click script

### 0:00–0:15 · Intro & honest scope (Live Mirror)
- **URL:** `https://sudharsan-t.github.io/open-agentic-web/`
- **Click:** none — point to the top status pill (`Static mirror`) and **Honest runtime note** card.
- **Expected result:** Header displays `Sample Dataset · 5 Roles · Zero API Keys`. The note confirms all responses run in-browser on the 5 sample records in `data/jobs.json` with `0` API keys.

### 0:15–0:35 · Skill normalization & ranked match (Live Mirror)
- **Click:** `Open workbench →` (scrolls to **Request inputs**).
- **Click:** `Skills` input → clear and type `py, postgres, rest api`.
- **Click:** `Match jobs`.
- **Expected result:**
  - Normalized skill chips appear under the input: `py → python`, `postgres → postgresql`, `rest api → api`.
  - **Result — match_jobs** displays chips `runtime: browser static mirror`, `sample_data: true`, `local endpoint: /api/match`.
  - Top match is **Backend Engineer** (`Acme Sample`, `sample-backend-1`, score **95**; matched `python`, `postgresql`, `api`; missing `fastapi`; reasons include Bengaluru and Backend Engineer).
  - **Execution trace** logs `mirror-js`, `match_jobs`, `in-browser · /api/match`, `OK`, latency in `ms`, and the amber `sample` chip.

### 0:35–0:55 · Fit check, factual intro & JSON envelope (Live Mirror)
- **Click:** `Check fit` (keeps default Job ID `sample-backend-1 — Backend Engineer (Acme Sample)`).
- **Expected result:** Score **75**, verdict **strong fit**, matched `python`, `postgresql`, `api`, missing `fastapi`, next step `"Apply and lead with the matched skills."`. Trace adds `check_fit` (`in-browser · /api/fit`, `OK`, `sample`).
- **Click:** `Draft intro`.
- **Expected result:** 50-word draft intro naming `Sudharsan`, `Backend Engineer`, `Acme Sample`, skills `python, postgresql, api`, and verbatim proof line `"I built werkk.app and it serves more than eight thousand users."`. Trace adds `draft_intro` (`in-browser · /api/intro`, `OK`, `sample`).
- **Click:** `Mirror /api/agent` → then click the `JSON` result tab.
- **Expected result:** Shows envelope `{ "task": "match_jobs", "result": { "sample_data": true, "count": 5, "jobs": [...] } }`.

### 0:55–1:15 · Open Agentic Web runtime & discovery (Live Mirror)
- **Click:** `Assistant` in the top nav bar.
- **Expected result:** Heading **Open Agentic Web browser assistant**, badge `Otari BYOK ready`, router line `Router: https://api.otari.ai/api/v1 · BYOK key needed for chat`, note confirming zero host-paid LLM calls and tab-memory-only drafts. Trace includes `oaw-runtime`, `boot(werkk_hiring)`, `./agent-manifest.json`, `READY`, `sample`.
- **Click:** `Discovery` in the top nav bar → click `Preview JSON` on `agent-manifest.json` → click `Close`.
- **Expected result:** Modal previews the live Open Agentic Web MVP 0.3 manifest naming `werkk_hiring` and the Mozilla Otari default router.

### 1:15–1:40 · Live HTTP POST backend (Render second)
- **Switch to Tab 2:** `https://open-agentic-web.onrender.com/`
- **Click:** `Open workbench →` (note status pill now reads `Live HTTP API` and form labels read `Place` and `Role filter`).
- **Click:** `Call /api/agent` (or first type `py, postgres, rest api` in `Skills`, then click `Call /api/agent`).
- **Expected result:**
  - Result meta bar switches to live server proof: `HTTP 200`, `<N> ms`, `endpoint: /api/agent`, and `sample_data: true`.
  - **Execution trace** logs `http-api`, `agent → match_jobs`, `POST /api/agent`, `HTTP 200`, latency in `ms`, and the amber `sample` chip.
  - Same deterministic scores and ranking as the mirror (e.g., `sample-backend-1` top at **95**).
  - *(Note: free-tier Render sleeps when idle. If the first request shows a cold-start message or takes a few seconds, wait for wake-up and click `Call /api/agent` again.)*

### 1:40–1:50 · Terminal proof & honest close
- **Run (optional, shown on screen):**
  ```bash
  curl -s -X POST https://open-agentic-web.onrender.com/api/agent \
    -H "Content-Type: application/json" \
    -d '{"task":"match_jobs","input":{"skills":["py","agents"],"location":"Bengaluru"}}'
  ```
- **Expected result:** HTTP `200` JSON with `"sample_data": true` and ranked sample jobs.
- **Close line:** "One deterministic hiring contract—identical in the browser mirror, Open Agentic Web runtime, and plain HTTP API—clearly labeled as 5 sample records with zero API keys."
