# Werkk Hiring Agents — Demo Video Script (< 2 Minutes)

Target: **public YouTube video, under 2 minutes**, **Sudharsan on camera** explaining the project clearly.

## Pre-Recording Setup (60s before)
1. Warm up Render: `curl -s https://open-agentic-web.onrender.com/health` (confirm HTTP 200).
2. Browser Tab 1: `https://open-agentic-web.onrender.com/` (fallback if wifi blips: `https://sudharsan-t.github.io/open-agentic-web/`).
3. Terminal ready with:
   - `curl -s -X POST https://open-agentic-web.onrender.com/api/agent -H "Content-Type: application/json" -d '{"task":"match_jobs","input":{"skills":["py","agents"],"location":"Bengaluru"}}'`
   - `node conformance/check_site.mjs https://open-agentic-web.onrender.com/ --scripted-only` (or show screenshot/output)
4. *Optional:* Paste your own Mozilla Otari key into **AI model settings** right before recording if you want to show a live chat turn triggering `website_match_jobs` + confirmation dialog. Never show your key on screen!

---

## Script

### 0:00–0:15 — Hook (Sudharsan on camera)
> "Hi, I'm Sudharsan. I built **werkk.app**, which serves over 8,000 users. Most hiring sites lock workflows behind human-only forms. With **Werkk Hiring Agents**, both humans and AI agents share one open, inspectable workflow—in the browser and over plain HTTP."

### 0:15–0:45 — Golden Flow (<30s, Screen share)
- Show the warm-paper workbench at `https://open-agentic-web.onrender.com/`.
- Type `py, postgres, rest api` into **Skills**. Point out live alias chips (`py → python`, `postgres → postgresql`, `rest api → api`).
- Point to the ranked match card + **Execution trace** strip (`POST /api/match`, `HTTP 200`, latency in ms, `sample_data: true`).
- Click **Check fit** → then **Draft intro**.
- Voiceover: *"Zero API keys needed for the workbench, and every result states honestly that it runs on five sample records."*

### 0:45–1:20 — Open Agentic Web Browser Runtime + Mozilla Otari
- Scroll to **Open Agentic Web browser assistant**.
- Point to `agent-manifest.json`, `werkk_hiring.network.json`, and the **Mozilla Otari** default BYOK router (`https://api.otari.ai/api/v1`).
- Show the 5 connected local `website_*` actions (`get_jobs_and_state`, `match_jobs`, `check_fit`, `draft_intro`, `prepare_application_draft` — asks before saving).
- *(If Otari key configured off-camera)*: Send *"Prepare a simulated application draft for sample-backend-1 as Sudharsan"* and show the confirmation dialog explaining it saves to tab memory only.

### 1:20–1:42 — Agent-to-Agent HTTP & Conformance Proof (Terminal)
- Run the `curl` call to `POST /api/agent` showing structured JSON with `sample_data: true`.
- Show the `conformance/check_site.mjs` **PASS** output.
- Voiceover: *"Zero Python dependencies, MIT-licensed, and verified with 18 unit/parity/HTTP tests plus the official Stage 1 conformance checker."*

### 1:42–1:55 — Close (On camera)
> "Next steps are live job feeds and verified employer endpoints. Links to the live Render site, GitHub Pages mirror, and repo are below—thanks!"
