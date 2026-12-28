# Werkk Hiring Agents

**Open Agentic Web Challenge** entry — a hiring service that both humans and AI agents can use directly in the browser (Open Agentic Web MVP Profile 0.3) or call over plain HTTP.

- **Zero-Cold-Start Mirror (GitHub Pages, live Stage 1 PASS):** https://sudharsan-t.github.io/open-agentic-web/
- **Primary HTTP Service (Render, live HTTP + POST + OAW runtime):** https://open-agentic-web.onrender.com/
  *(Note: free-tier Render sleeps when idle; if `/agent-manifest.json` returns 404, trigger a manual deploy of `main` in the Render dashboard.)*
- **Submission Copy:** [SUBMISSION.md](SUBMISSION.md) · **Demo Script (<2 min):** [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md) · **Captain Plan:** [CAPTAIN.md](CAPTAIN.md)

## Judge Quickstart (30 seconds)

1. **Open the live site:** https://open-agentic-web.onrender.com/ (or Pages mirror https://sudharsan-t.github.io/open-agentic-web/).
2. **Instant zero-key flow (<10s):** Type `py, postgres, rest api` in **Skills** -> watch live synonym normalization (`py -> python`, `postgres -> postgresql`, `rest api -> api`), ranked match cards, and the **Execution trace** strip logging tool name, endpoint, HTTP status, latency ms, and `sample_data: true`. Click **Check fit** -> **Draft intro**.
3. **Open Agentic Web browser assistant:** Scroll to **Open Agentic Web browser assistant**. It boots the official Apache-2.0 browser runtime directly on `werkk_hiring.network.json` with **Mozilla Otari** (`https://api.otari.ai/api/v1`) as the default BYOK router (zero host-paid LLM calls). Add your own Otari/BYOK key in **AI model settings** to chat and trigger `website_*` actions including `prepare_application_draft` (asks for confirmation before saving a simulated tab-only draft).
4. **Call it like another agent (plain HTTP):**
   ```bash
   curl -s https://open-agentic-web.onrender.com/agent-manifest.json | head -n 20
   curl -s -X POST https://open-agentic-web.onrender.com/api/agent \
     -H "Content-Type: application/json" \
     -d '{"task":"match_jobs","input":{"skills":["py","agents"],"location":"Bengaluru"}}'
   ```
5. **Run the official Stage 1 conformance checker:**
   ```bash
   node conformance/check_site.mjs https://open-agentic-web.onrender.com/ --scripted-only
   ```

## Why it was built

I am Sudharsan. I build backend systems and AI agents, and I independently built `werkk.app` (serving 8,000+ users). Most hiring sites trap workflows behind human-only forms. **Werkk Hiring Agents** exposes one transparent hiring workflow—match jobs, check skill fit, draft a factual intro—across **three interoperable surfaces**:
1. A warm-paper editorial **human workbench** (zero keys needed, instant feedback + execution trace).
2. A conforming **Open Agentic Web MVP 0.3 browser runtime** (`agent-manifest.json`, `werkk_hiring.network.json`, `site-actions.js`, Mozilla Otari BYOK default router, confirmation dialog for simulated draft saves).
3. A **plain HTTP REST API** (`/api/match`, `/api/fit`, `/api/intro`, `/api/agent`, `/.well-known/agent.json`, `/openapi.json`, `/health`) with CORS and `HEAD` support.

## Local run & tests

```bash
# Run server (Python stdlib only — zero pip installs, zero API keys)
python3 app.py
# Open http://127.0.0.1:8000

# Run sample agent client
python3 demo_client.py

# Run full unit + JS parity + OAW sync + UI guard + HTTP test suite
python3 -m unittest discover -s tests -v
```

## Key files & routes

| Surface | Path | Purpose |
|---|---|---|
| OAW Manifest | `/agent-manifest.json` | MVP 0.3 manifest: `werkk_hiring` network, Mozilla Otari BYOK router, `peer_policy: closed`, 5 local actions |
| Resolved Network | `/werkk_hiring.network.json` | Data-only network built from `static/werkk_hiring.hocon` via `build_network.mjs` |
| Actions & Mount | `/site-actions.js`, `/site.js` | Deterministic `website_*` actions (shared with `app.py` parity via `mirror-engine.js`) + confirmation dialog |
| Browser Runtime | `/runtime/*`, `/bridge/*` | Official Apache-2.0 Open Agentic Web browser runtime |
| Legacy Discovery | `/.well-known/agent.json`, `/openapi.json`, `/health` | Plain HTTP discovery & health |
| Task Endpoints | `POST /api/match`, `/api/fit`, `/api/intro`, `/api/agent` | CORS-enabled JSON endpoints (64 KB body cap) |
| Sample Data | `/data/jobs.json` | 5 clearly labeled sample job records (`sample_data: true`) |

## Honest status & limits

- The 5 jobs in `data/jobs.json` are **sample data**, and every match response, trace entry, and UI panel states that clearly.
- Simulated application drafts (`prepare_application_draft`) stay **in browser tab memory only**—nothing is sent to any employer.
- No authentication, database, or live job-board feed yet.
- Zero external Python packages; zero secrets stored in the repo. BYOK keys go directly from the visitor's browser to their selected router (Mozilla Otari default).

## Licence

- Project code: **MIT** (see [LICENSE](LICENSE)).
- Bundled `static/runtime/` & `docs/runtime/`: **Apache-2.0** (from `cognizant-ai-labs/agentic-web`, see `static/runtime/LICENSE.txt`).
