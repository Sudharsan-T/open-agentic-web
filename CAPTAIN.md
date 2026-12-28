# CAPTAIN.md — Werkk Hiring Agents (Open Agentic Web Challenge)

- **Repo:** `~/Projects/open-agentic-web` (`Sudharsan-T/open-agentic-web`, branch `main`)
- **Live Render URL:** `https://open-agentic-web.onrender.com/`
- **Static Mirror URL:** `https://sudharsan-t.github.io/open-agentic-web/`
- **Final Deadline:** **11 Jan 2027, 9:30 PM IST** (8:00 AM PST)
- **Captain Mode:** Single-controller local execution (Capy unavailable; running `/captain` discipline directly: `task -> acceptance -> commit+push -> evidence -> next`).

---

## 1. Official Judge Criteria & Weights

Source: Devpost **Open Agentic Web Challenge** & `cognizant-ai-labs/agentic-web` (`conformance/criteria.mjs`, `docs/worldwide_agentic_web_mvp_spec.md`).

*(Devpost does not publish percentage weights; below are the exact official stages/criteria and our internal priority weights for winning.)*

| Stage / Criterion | Official Requirement | Priority Weight |
|---|---|---|
| **Stage 1 — Conformance (Pass/Fail)** | Must pass `node conformance/check_site.mjs` on HTTPS: `agent-manifest.json` (CORS, `networks`, `llm_router`, `peer_policy`), resolved data-only `.network.json` (agents, `front_man`, instructions, grounded tools), browser runtime, BYOK/router config UI (Mozilla Otari default), interactive chat, no leaked keys, irreversible-action confirmation. | **Gate (Pass/Fail)** |
| **Stage 2 — Technological Implementation** | Clean, well-built use of the Open Agentic Web MVP Profile 0.3 spec, grounded site actions (`website_*`), CORS, OpenAPI/REST interoperability, zero secrets, real browser execution + Otari BYOK support. | **40%** |
| **Stage 2 — Design** | Complete, coherent product experience (not a bare PoC): clear human workbench + integrated browser agent assistant, warm editorial polish, mobile-responsive, accessible states, clear trace/latency/status. | **30%** |
| **Stage 2 — Potential Impact** | Credible, specific real-world problem (hiring workflows accessible to both humans & AI agents, grounded in creator's real werkk.app experience), honest sample data, reusable open-source contract/building block. | **30%** |

---

## 2. Tested Baseline Gap Audit (2026-12-28)

### What WORKS (Verified)
- `python3 -m unittest discover -s tests -v`: **16/16 pass in 0.809s** (including Node JS mirror parity).
- Live Render (`https://open-agentic-web.onrender.com/`): wakes in ~14s from free-tier sleep, then **HTTP 200** on `/health`, `/.well-known/agent.json`, `/openapi.json`, `/api/jobs` (`258 ms` on `POST /api/agent`).
- GitHub Pages (`https://sudharsan-t.github.io/open-agentic-web/`): **HTTP/2 200**, `access-control-allow-origin: *`.
- Clean warm-paper CSS (`static/styles.css`), zero gradients, zero purple/blue, `>=44px` touch targets, `HEAD`/`OPTIONS` CORS, 64 KB POST cap, path traversal blocked.

### What DOES NOT WORK / FAILS (Verified)
- **CRITICAL — Stage 1 Conformance FAIL (`node conformance/check_site.mjs https://open-agentic-web.onrender.com/ --files-only`):**
  - `FAIL S1 site.url`: `agent-manifest.json` returns **404**.
  - `M1–M5, L1, N1–N12, F1, R1, P1–P6`: **Unchecked / missing** (no `agent-manifest.json`, no resolved `.network.json`, no `site-actions.js`, no browser runtime, no BYOK/Otari router UI, no chat interface).
- **Render free-tier cold start:** Initial request hits `502` briefly while waking (~13.7s). Must document clearly and warm before demo/recording.
- **Missing visible agent proof panel:** UI shows HTTP status + elapsed ms, but lacks a structured **Run Trace** strip (tool/task invoked, normalized aliases, latency ms, HTTP status, runtime source, `sample_data: true`) and clear Mozilla Otari BYOK connection status.
- **Submission docs incomplete:** `SUBMIT.md` still has open questions that we just answered from the official repo/Devpost; needs crisp `SUBMISSION.md` + judge quickstart in `README.md` + updated <2 min `VIDEO_SCRIPT.md`.
- **Note on `docs/` static mirror:** Must mirror the OAW manifest, network JSON, runtime, and warm-paper assets so GitHub Pages also passes `check_site.mjs` as a zero-cold-start backup URL!

---

## 3. DO / DO NOT / DROP

### DO
- **T1 — OAW MVP Profile 0.3 Foundation:** Copy the official Apache-2.0 browser runtime (`skills/agentify-website/runtime/`), author `werkk_hiring.hocon` + `agent-manifest.json` (default BYOK router: **Mozilla Otari** `https://api.otari.ai/api/v1`, `peer_policy.mode: "closed"`, `deployment.mode: "static"`), `site-actions.js` wrapping our exact deterministic matching/fit/intro rules (`get_jobs_and_state`, `match_jobs`, `check_fit`, `draft_intro`, plus `prepare_application_draft` marked `effect: "irreversible"` for `P4 page.asks` confirmation demonstration — strictly simulated, never sends anything!), `links.json`, and build `werkk_hiring.network.json` + `.well-known/nsdeploy*.json` + `agent-mcp.json` + `bridge/` with `build_network.mjs`.
- **T2 — Server + UI + Visible Agent Proof:** Update `app.py` to serve root OAW files (`agent-manifest.json`, `werkk_hiring.network.json`, `links.json`, `agent-mcp.json`, `site-actions.js`, `site.js`, `runtime/*`, `bridge/*`, `.well-known/nsdeploy*.json`) safely with proper MIME types, CORS, HEAD, and traversal protection. Keep ALL existing REST routes (`/api/match`, `/api/fit`, `/api/intro`, `/api/agent`, `/.well-known/agent.json`, `/openapi.json`, `/health`) working. Mount the browser assistant in `static/index.html` themed in **warm paper (NO purple/blue)**, add a compact **Run Trace** log (last runs: tool/task, endpoint, status, latency ms, `sample_data: true`), and keep mobile responsive (`>=44px` targets).
- **T3 — GitHub Pages Backup Mirror + Tests + Official Conformance:** Sync OAW files and warm-paper assets to `docs/` (so Pages also passes Stage 1 with zero cold start!). Expand `tests/test_app.py` to verify OAW manifest/CORS/runtime/MIME/traversal/no-purple-blue/trace UI guards. Run **official `conformance/check_site.mjs`** (files + headless Chromium page check!).
- **T4 — Judge Docs & Golden Demo Script:** Update `README.md` with 30-second Judge Quickstart (both live URLs, curl, conformance command, honest sample-data note), create `SUBMISSION.md` (ready-to-paste Devpost answers + checklist), and tighten `VIDEO_SCRIPT.md` (<2 min, on-camera script + <30s golden flow).
- **T5 — Live Render & Pages Verification:** Push each task commit, wait for Render auto-deploy, run curl checks AND **official `conformance/check_site.mjs`** against `https://open-agentic-web.onrender.com/` (and Pages backup!).

### DO NOT
- Do NOT hardcode or leak any API key anywhere (BYOK only; Mozilla Otari default router).
- Do NOT add purple/blue accents, gradients, backdrop blur, or flashy AI slop.
- Do NOT add server-side LLM calls or paid external dependencies (keep Python stdlib-only).
- Do NOT fake live job boards, fake auth, or fake Otari credits/responses — every mock/sample is explicitly labeled `sample_data: true` and simulated.
- Do NOT break existing `/api/match`, `/api/fit`, `/api/intro`, `/api/agent`, `/.well-known/agent.json`, `/openapi.json`, `/health`.

### DROP (Out of Scope)
- Real database / auth / live job scraper (honest `data/jobs.json` sample dataset stays).
- External third-party partner network calls (keep `peer_policy.mode: "closed"` with clean empty/self-contained peers so `P5` is clean and deterministic).
- Custom LLM backend proxy / LangChain server / React rewrite (zero new build toolchain).

---

## 4. Golden Flow (<30s Demo Moment)

1. **0–8s (Human workbench):** Open `https://open-agentic-web.onrender.com/` (warmed). Type `py, postgres, rest api` -> instant live synonym chips (`py -> python`, `postgres -> postgresql`, `rest api -> api`) and ranked match cards + **Run Trace** strip showing `match_jobs · POST /api/match · HTTP 200 · XX ms · sample_data: true`.
2. **8–18s (Agent actions + confirmation):** Click **Check fit** on top card -> **Draft intro** -> scroll to the **Browser Agent Assistant** (Open Agentic Web runtime, warm-paper themed, Mozilla Otari BYOK default router ready). Show `agent-manifest.json` & connected `website_*` actions (`get_jobs_and_state`, `match_jobs`, `check_fit`, `draft_intro`, `prepare_application_draft` — asks before irreversible action).
3. **18–28s (Interoperability proof):** Run `curl -s .../api/agent` (plain HTTP agent call) and show `node conformance/check_site.mjs` **PASS** result.

---

## 5. Task Tracker (Commit -> Acceptance -> Push -> Evidence)

| ID | Task | Acceptance Criteria | Sponsor / Judge Proof | Status |
|---|---|---|---|---|
| **T0** | Baseline audit & `CAPTAIN.md` | Verified baseline tests (16/16), live Render wake+probe, baseline `check_site.mjs` FAIL captured, official criteria mapped. | Stage 1 gap exposed & planned | DONE |
| **T1** | OAW MVP 0.3 artifacts & runtime | `agent-manifest.json` (Otari router `https://api.otari.ai/api/v1`), `werkk_hiring.hocon`, `build_network.mjs` outputs `werkk_hiring.network.json`, `links.json`, `agent-mcp.json`, `.well-known/nsdeploy*.json`, `bridge/`, `site-actions.js`, `site.js`, `runtime/`. Zero secrets. | Stage 1 `S1–S2, M1–M5, L1, N1–N12, F1, R1` + Mozilla Otari BYOK | DONE (`54218ae`) |
| **T2** | Server routing, Run Trace UI & warm-paper `#agent-app` | `app.py` serves all OAW files (proper MIME, CORS, HEAD, traversal 404) + preserves all legacy API routes. `static/index.html` mounts `#agent-app` with warm paper theme (zero purple/blue, `>=44px` targets), compact **Run Trace** strip (tool, status, latency ms, `sample_data: true`), and honest runtime note. | Visible agent proof + Design (30%) + Tech (40%) | DONE (`e098069`) |
| **T3** | Mirror sync (`docs/`), tests & official conformance | `docs/` synced with OAW files + warm CSS (Pages passes Stage 1 too). `python3 -m unittest discover -s tests -v` passes 18/18 tests. Official `conformance/check_site.mjs` (`--scripted-only`, `TMPDIR=/tmp`) **PASS** on both local `app.py` and live GitHub Pages (`S1–S2, M1–M5, L1, N1–N12, F1, R1, P1, P3–P6`). | Automated Stage 1 PASS proof | DONE (`11bfbb0` + audit fixes) |
| **T4** | `README.md`, `SUBMISSION.md`, `VIDEO_SCRIPT.md` | Judge 30s quickstart, complete Devpost copy (honest sample data + Otari BYOK + werkk.app context), <2 min script with <30s golden flow, honest live-status notes. | Impact (30%) + judge readability | DONE (`2222242` + audit update) |
| **T5** | Live Render & Pages verification | GitHub Pages **VERIFIED PASS** (`pages build and deployment` green, all 20 OAW routes HTTP 200, full `check_site.mjs --scripted-only` **PASS**). **BLOCKED ON RENDER DASHBOARD:** `https://open-agentic-web.onrender.com/` is still serving a stale pre-`50fb008` build (inline `<style>`, HTTP 404 on `/agent-manifest.json` & `/static/styles.css`, HTTP 501 on `HEAD`/`OPTIONS`). Action required: trigger **Manual Deploy → Latest Commit** (or connect `render.yaml` / enable Auto-Deploy) in Render dashboard, then re-run `check_site.mjs https://open-agentic-web.onrender.com/ --scripted-only`. | GH Pages live PASS; Render redeploy pending | BLOCKED (manual Render deploy) |

---

## 6. Post-Quota Audit Findings & Fixes (2026-12-28)

1. **Blocking `socket.getfqdn()` startup bug fixed (`app.py`):** `HTTPServer.server_bind()` stalled >3s calling reverse-DNS `getfqdn("0.0.0.0")`, causing local `check_site.mjs` runs to hit `ECONNREFUSED` and slowing cold starts. Overrode `ReusableHTTPServer.server_bind()` to skip `getfqdn()`; local server now responds on `/health` in ~0.2s.
2. **Hardcoded runtime blue/purple/pink overridden (`static/styles.css`, `docs/styles.css`):** Official `runtime/ui.js` embeds `#7c3aed`, `#2563eb`, `#0891b2`, `#db2777`, `#38bdf8` on trace rows and status pills; added `#agent-app` overrides in warm-paper palette + regression assertions in `tests/test_app.py`.
3. **Dynamic BYOK/Otari status badge (`static/site.js`, `docs/site.js`):** `#assistant-key-pill` and `#assistant-router-info` now refresh on settings `change`/`click` instead of staying frozen at boot.
4. **Honest gaps remaining:**
   - **Render stale deploy (Blocker for primary URL):** Must trigger deploy from Render dashboard (`render` CLI and API key are not present locally). Until then, **GitHub Pages** (`https://sudharsan-t.github.io/open-agentic-web/`) is the verified live Stage 1 PASS URL.
   - **Live model check (`P2 page.model`):** Conformance passed with `--scripted-only`; verify once with a real Mozilla Otari key off-camera before recording.
   - **Human tasks:** Record <2 min public YouTube video, capture screenshots, register & submit on Devpost by **11 Jan 2027, 9:30 PM IST**.
