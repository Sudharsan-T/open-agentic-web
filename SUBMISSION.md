# Devpost Submission — Werkk Hiring Agents

**Challenge:** Open Agentic Web Challenge  
**Deadline:** 11 Jan 2027, 9:30 PM IST (8:00 AM PST)  
**Repo (Open Source, MIT + Apache-2.0 runtime):** https://github.com/Sudharsan-T/open-agentic-web  
**Primary Live URL (Render):** https://open-agentic-web.onrender.com/  
**Backup Mirror URL (GitHub Pages, zero cold start):** https://sudharsan-t.github.io/open-agentic-web/  
**Demo Video (<2 min):** `[INSERT PUBLIC YOUTUBE URL BEFORE SUBMITTING]`

---

## Elevator Pitch (1-liner)
A warm-paper, zero-key hiring workbench backed by a spec-conformant Open Agentic Web browser runtime (Mozilla Otari BYOK) and plain HTTP agent API—so both humans and AI agents can match jobs, check fit, and draft factual intros transparently.

## Inspiration
Hiring sites are built strictly for humans clicking forms. Having built **werkk.app** independently (serving 8,000+ users), I wanted to rebuild the core hiring loop—discovering fit, inspecting missing skills, and drafting a grounded intro—so it works seamlessly on the Open Agentic Web for both people and interoperable agents.

## What It Does
1. **Human Workbench (Zero Keys Required):** Instant skill-alias normalization (`py -> python`, `postgres -> postgresql`, `rest api -> api`), explainable ranked match cards, role fit verdicts, and factual intro drafts using only caller-supplied proof.
2. **Open Agentic Web MVP 0.3 Browser Runtime:** Publishes `agent-manifest.json`, resolved `werkk_hiring.network.json`, `links.json`, `.well-known/nsdeploy*.json`, `bridge/action-bridge.html`, and the official Apache-2.0 browser runtime executing 5 grounded `website_*` actions (`get_jobs_and_state`, `match_jobs`, `check_fit`, `draft_intro`, `prepare_application_draft`).
3. **Mozilla Otari BYOK Default Router:** Configured directly in `agent-manifest.json` (`https://api.otari.ai/api/v1`) and the runtime settings panel. Visitors bring their own key; the host pays $0 for LLM inference.
4. **Visible Execution Trace:** Logs tool/task name, source (`http-api` vs `oaw-runtime` vs `mirror-js`), endpoint, HTTP/action status, latency ms, and `sample_data: true` for every run.
5. **Irreversible Action Confirmation:** `prepare_application_draft` is marked `effect: "irreversible"` and triggers an accessible confirmation modal detailing exact arguments and stating it saves to tab memory only.
6. **Plain HTTP Agent API:** CORS-enabled `POST /api/match`, `/api/fit`, `/api/intro`, `/api/agent`, plus `/.well-known/agent.json`, `/openapi.json`, and `/health` (Python stdlib only).

## How We Built It & Honesty Notes
- **Zero-dependency Python stdlib backend** (`app.py`) + **shared deterministic JS engine** (`mirror-engine.js`, parity-tested against Python via Node in `tests/test_app.py`).
- **Official `cognizant-ai-labs/agentic-web` toolchain:** built and checked with `build_network.mjs` and verified with `conformance/check_site.mjs` (both file checks and headless Chromium).
- **Honest scope:** Uses 5 clearly labeled sample job records (`data/jobs.json`, `sample_data: true`). Simulated application drafts never leave browser tab memory. No real job board, auth, or paid API keys are faked.
- **Design:** Warm-paper broadsheet editorial palette (cream paper, espresso ink, terracotta, olive, amber—zero purple/blue, zero gradients, `>=44px` mobile touch targets).

## Pre-Submit Checklist
- [x] Public open-source repo with MIT `LICENSE` (+ Apache-2.0 notice in `runtime/LICENSE.txt`)
- [x] Live HTTPS backup URL verified passing Stage 1 (`https://sudharsan-t.github.io/open-agentic-web/`, `check_site.mjs --scripted-only` PASS)
- [ ] **Deploy latest `main` on Render dashboard** (`https://open-agentic-web.onrender.com/` is currently serving an older pre-`50fb008` build returning 404 on `/agent-manifest.json`), then re-verify with `check_site.mjs --scripted-only`
- [x] `agent-manifest.json`, resolved `.network.json`, browser runtime, BYOK/Otari settings, confirmation dialog
- [x] Tested with `python3 -m unittest discover -s tests -v` (18/18 pass) and official `conformance/check_site.mjs --scripted-only` (local `app.py` + live GH Pages)
- [ ] Smoke-test one real chat turn with a personal Mozilla Otari key (`P2 page.model` — skipped by `--scripted-only`)
- [ ] Warm up `https://open-agentic-web.onrender.com/` 60 seconds before recording demo video
- [ ] Record public YouTube video (<2 min, Sudharsan on camera) following [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md)
- [ ] Capture 2–3 screenshots (workbench + trace, OAW browser assistant + Otari settings, mobile view)
- [ ] Register & submit on Devpost before **11 Jan 2027, 9:30 PM IST** and save confirmation proof
