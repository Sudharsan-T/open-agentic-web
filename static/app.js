/* Werkk Hiring Agents — Live HTTP Server Client */
(function () {
  "use strict";

  const DEFAULTS = {
    name: "Sudharsan",
    place: "Bengaluru",
    role: "backend",
    jobId: "sample-backend-1",
    skills: "python, fastapi, postgresql, agents",
    proof: "I built werkk.app and it serves more than eight thousand users"
  };

  const SYNONYMS = {
    "py": "python",
    "postgres": "postgresql",
    "js": "javascript",
    "ts": "typescript",
    "ml": "machine learning",
    "ai agents": "agents",
    "agent": "agents",
    "apis": "api",
    "rest api": "api",
    "rest": "api"
  };

  const el = id => document.getElementById(id);
  const val = id => el(id).value;

  let lastKind = "match";
  let lastRawJson = "";
  let lastCurl = "";
  let lastDialogJson = "";
  let lastTriggerEl = null;
  let toastTimer = null;
  let debounceTimer = null;
  let activeController = null;
  let dialogController = null;
  let cachedJobs = [];
  let traceEntries = [];
  let flowStep = 0;
  let flowMode = "human";
  let lastResultData = null;
  let lastResultTask = "match_jobs";

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function buildFlowSteps() {
    const skills = parseSkillsDetailed();
    const skillSummary = skills.length
      ? skills.slice(0, 4).map(s => (s.aliased ? s.raw + " → " + s.canonical : s.canonical)).join(", ")
      : "(enter skills below)";
    const miniSkill = skills.find(s => s.aliased)
      ? skills.find(s => s.aliased).raw + " → " + skills.find(s => s.aliased).canonical
      : (skills[0] ? skills[0].canonical : "alias map");
    const job = selectedJob();
    const topJob = (lastResultTask === "match_jobs" || lastResultTask === "match") && lastResultData
      ? (((lastResultData.result || lastResultData).jobs || [])[0] || null)
      : null;
    const scoreText = topJob ? (topJob.score + "% top") : "match_jobs";
    const place = val("place").trim() || "any";
    const role = val("role").trim() || "any";
    const name = val("name").trim() || "I";

    const human = [
      {
        eyebrow: "Step 1 of 5 · Discovery",
        title: "Read the open contract first",
        text: "Humans open the page and agents fetch the same CORS-open manifest. No scraping, no API key, no hidden rules.",
        box: "GET /agent-manifest.json\nGET /.well-known/agent.json\n→ tasks: [match_jobs, check_fit, draft_intro]\n→ auth: none for this demo",
        action: () => inspectEndpoint("/.well-known/agent.json", el("flowRunStepBtn"))
      },
      {
        eyebrow: "Step 2 of 5 · Normalize",
        title: "Clean & map skill aliases deterministically",
        text: "Shorthand like py, postgres, or rest api is normalized identically in Python and JS before any scoring runs.",
        box: "Raw input: " + (val("skills").trim() || "(empty)") + "\nNormalized: " + skillSummary,
        action: () => { el("skills").focus(); el("workbench").scrollIntoView({ behavior: "smooth" }); }
      },
      {
        eyebrow: "Step 3 of 5 · Score",
        title: "Rank the 5 sample jobs transparently",
        text: "Overlap score = matched / required skills, plus +10 for location match and +10 for target role match.",
        box: "Inputs: place=" + place + ", role=" + role + "\n" + (topJob
          ? "Top match: " + topJob.title + " (" + topJob.company + ") — " + topJob.score + "%"
          : "Run match_jobs to rank the 5 sample roles."),
        action: () => run("match")
      },
      {
        eyebrow: "Step 4 of 5 · Inspect Fit",
        title: "See matched vs. missing skills for one role",
        text: "Click Check fit on any job card to get a clear verdict (strong / possible / weak) and the exact skills to highlight or learn.",
        box: "Selected role: " + job.id + "\n" + job.title + " · " + job.company + "\n→ POST /api/fit",
        action: () => run("fit")
      },
      {
        eyebrow: "Step 5 of 5 · Draft & Confirm",
        title: "Generate a factual intro or confirmed tab-only draft",
        text: "draft_intro echoes only your supplied name, skills, and proof line. Browser-runtime drafts always require confirmation and never send externally.",
        box: "Speaker: " + name + "\nRole: " + job.title + " at " + job.company + "\nSide effect: none (tab memory only)",
        action: () => run("intro")
      }
    ];

    const agent = [
      {
        eyebrow: "Step 1 of 5 · Manifest",
        title: "Fetch OAW MVP 0.3 & OpenAPI descriptors",
        text: "Caller agents inspect capabilities, default BYOK router (Mozilla Otari), closed peer policy, and strict CORS headers.",
        box: "GET /agent-manifest.json  → HTTP 200\nGET /werkk_hiring.network.json → HTTP 200\nGET /openapi.json → OpenAPI 3.0.0",
        action: () => inspectEndpoint("/agent-manifest.json", el("flowRunStepBtn"))
      },
      {
        eyebrow: "Step 2 of 5 · Pure Transform",
        title: "Bounded clean_skills() prevents abuse",
        text: "Server deduplicates in O(N), caps skill count (64) and field length (300 chars), and enforces 64 KB POST limit.",
        box: JSON.stringify({ skills: rawSkills().slice(0, 6), normalized: skills.slice(0, 6).map(s => s.canonical) }, null, 2),
        action: () => { setTab("json"); run("match"); }
      },
      {
        eyebrow: "Step 3 of 5 · Tool Call",
        title: "Invoke match_jobs via /api/match or /api/agent",
        text: "Rate-limited sliding window (60 req/60s default) returns structured JSON tagged with sample_data: true.",
        box: JSON.stringify({ task: "match_jobs", input: { skills: rawSkills().slice(0, 5), location: place, role } }, null, 2),
        action: () => run("agent")
      },
      {
        eyebrow: "Step 4 of 5 · Fit Contract",
        title: "Deterministic JSON verdict for one job_id",
        text: "Returns 404 safely on unknown job_id (clipped to 80 chars) or structured matched_skills, missing_skills, and next_step.",
        box: JSON.stringify({ skills: rawSkills().slice(0, 5), job_id: job.id }, null, 2),
        action: () => { setTab("json"); run("fit"); }
      },
      {
        eyebrow: "Step 5 of 5 · Confirm Gate",
        title: "Irreversible browser action stays gated",
        text: "website_prepare_application_draft is marked effect: 'irreversible', triggering the native browser review modal before saving locally.",
        box: JSON.stringify({ action: "website_prepare_application_draft", effect: "irreversible", storage: "tab-memory-only" }, null, 2),
        action: () => el("assistant").scrollIntoView({ behavior: "smooth" })
      }
    ];

    if (el("flowMiniSkills")) el("flowMiniSkills").textContent = miniSkill;
    if (el("flowMiniScore")) el("flowMiniScore").textContent = scoreText;
    if (el("flowMiniJob")) el("flowMiniJob").textContent = job.id;

    return flowMode === "agent" ? agent : human;
  }

  function renderFlowStage() {
    const steps = buildFlowSteps();
    const idx = Math.max(0, Math.min(steps.length - 1, flowStep));
    flowStep = idx;
    const step = steps[idx];

    if (el("flowCaptionEyebrow")) el("flowCaptionEyebrow").textContent = step.eyebrow;
    if (el("flowCaptionTitle")) el("flowCaptionTitle").textContent = step.title;
    if (el("flowCaptionText")) el("flowCaptionText").textContent = step.text;
    if (el("flowLiveBox")) el("flowLiveBox").textContent = step.box;
    if (el("flowProgressLabel")) el("flowProgressLabel").textContent = (idx + 1) + " / " + steps.length;
    if (el("flowPanel")) el("flowPanel").setAttribute("aria-labelledby", "flowTab" + idx);

    document.querySelectorAll("[data-flow-step]").forEach(btn => {
      const n = Number(btn.getAttribute("data-flow-step"));
      const isActive = n === idx;
      btn.classList.toggle("active", isActive);
      btn.classList.toggle("visited", n < idx);
      btn.setAttribute("aria-selected", String(isActive));
      btn.tabIndex = isActive ? 0 : -1;
    });

    const dots = el("flowDots");
    if (dots) {
      dots.querySelectorAll(".flow-dot").forEach((d, i) => {
        d.classList.toggle("active", i === idx);
        d.classList.toggle("done", i < idx);
      });
    }

    if (el("flowBackBtn")) el("flowBackBtn").disabled = idx === 0;
    if (el("flowNextBtn")) el("flowNextBtn").disabled = idx === steps.length - 1;
  }

  function setFlowStep(idx) {
    flowStep = Math.max(0, Math.min(4, idx));
    renderFlowStage();
  }

  function setFlowMode(mode) {
    flowMode = mode === "agent" ? "agent" : "human";
    if (el("modeHumanBtn")) {
      el("modeHumanBtn").classList.toggle("active", flowMode === "human");
      el("modeHumanBtn").setAttribute("aria-pressed", String(flowMode === "human"));
    }
    if (el("modeAgentBtn")) {
      el("modeAgentBtn").classList.toggle("active", flowMode === "agent");
      el("modeAgentBtn").setAttribute("aria-pressed", String(flowMode === "agent"));
    }
    renderFlowStage();
  }

  function recordTrace(entry) {
    if (!entry) return;
    traceEntries.unshift({
      source: entry.source || "http-api",
      tool: entry.tool || "request",
      endpoint: entry.endpoint || "",
      status: String(entry.status || "OK"),
      latencyMs: Number.isFinite(entry.latencyMs) ? entry.latencyMs : 0,
      sampleData: Boolean(entry.sampleData),
      at: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })
    });
    if (traceEntries.length > 6) traceEntries = traceEntries.slice(0, 6);
    renderTrace();
  }

  function renderTrace() {
    const box = el("traceList");
    if (!box) return;
    if (!traceEntries.length) {
      box.innerHTML = '<p class="trace-empty">Run a task above to record latency, tool name, and sample-data proof.</p>';
      return;
    }
    box.innerHTML = traceEntries.map(item => {
      const ok = item.status.startsWith("2") || item.status === "OK" || item.status === "READY";
      const tone = ok ? "olive" : (item.status === "REFUSED" ? "amber" : "rust");
      const srcTone = item.source === "oaw-runtime" ? "terracotta" : "";
      return '<div class="trace-row">' +
        '<div class="trace-left">' +
          '<span class="chip ' + srcTone + '">' + esc(item.source) + "</span>" +
          '<span class="trace-tool">' + esc(item.tool) + "</span>" +
          '<span class="trace-endpoint">' + esc(item.endpoint) + "</span>" +
        "</div>" +
        '<div class="trace-right">' +
          '<span class="chip ' + tone + '">' + esc(item.status) + "</span>" +
          '<span class="chip">' + esc(item.latencyMs) + " ms</span>" +
          (item.sampleData ? '<span class="chip amber">sample</span>' : "") +
        "</div>" +
      "</div>";
    }).join("");
  }

  globalThis.__werkkRecordTrace = recordTrace;

  function highlightJson(obj) {
    const text = typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
    return esc(text).replace(
      /("(?:\\.|[^"\\])*")(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/g,
      (m, str, colon, bool) => {
        if (str) {
          return colon
            ? '<span class="tok-key">' + str + "</span>" + colon
            : '<span class="tok-str">' + str + "</span>";
        }
        if (bool) return '<span class="tok-bool">' + bool + "</span>";
        return '<span class="tok-num">' + m + "</span>";
      }
    );
  }

  function parseSkillsDetailed() {
    const parts = val("skills").split(/[,/]/);
    const seen = new Set();
    const out = [];
    for (const item of parts) {
      const raw = item.toLowerCase().replace(/[^a-z0-9+#. ]/g, " ").trim().replace(/\s+/g, " ");
      if (!raw) continue;
      const canonical = Object.prototype.hasOwnProperty.call(SYNONYMS, raw) ? SYNONYMS[raw] : raw;
      if (canonical && !seen.has(canonical)) {
        seen.add(canonical);
        out.push({ raw, canonical, aliased: raw !== canonical });
      }
    }
    return out;
  }

  function rawSkills() {
    return val("skills").split(/[,/]/).map(s => s.trim()).filter(Boolean);
  }

  function toast(msg, isError) {
    const t = el("toast");
    t.textContent = msg;
    t.className = "toast show" + (isError ? " error" : "");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.className = "toast"; }, 2400);
  }

  async function copyText(text, okMsg) {
    if (!text) {
      toast("Nothing to copy yet", true);
      return;
    }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        const ta = document.createElement("textarea");
        ta.value = text;
        ta.style.position = "fixed";
        ta.style.opacity = "0";
        document.body.appendChild(ta);
        ta.select();
        document.execCommand("copy");
        ta.remove();
      }
      toast(okMsg || "Copied");
    } catch (_) {
      toast("Could not copy automatically", true);
    }
  }

  function renderSkillPreview() {
    const list = parseSkillsDetailed();
    const box = el("skillPreview");
    if (!list.length) {
      box.innerHTML = '<span class="chip empty">No skills entered yet</span>';
      return;
    }
    box.innerHTML = list.slice(0, 16).map(item => {
      if (item.aliased) {
        return '<span class="chip olive"><span class="syn-from">' + esc(item.raw) + "</span> → " + esc(item.canonical) + "</span>";
      }
      return '<span class="chip olive">' + esc(item.canonical) + "</span>";
    }).join("") + (list.length > 16 ? '<span class="chip amber">+' + (list.length - 16) + " more</span>" : "");
  }

  function setTab(name) {
    const isRendered = name === "rendered";
    const tRendered = el("tab-rendered");
    const tJson = el("tab-json");
    tRendered.setAttribute("aria-selected", String(isRendered));
    tJson.setAttribute("aria-selected", String(!isRendered));
    tRendered.tabIndex = isRendered ? 0 : -1;
    tJson.tabIndex = isRendered ? -1 : 0;
    el("panel-rendered").classList.toggle("hidden", !isRendered);
    el("panel-json").classList.toggle("hidden", isRendered);
  }

  function scoreTone(score) {
    return score >= 70 ? "high" : score >= 40 ? "mid" : "low";
  }

  function selectedJob() {
    const sel = el("jobId");
    const id = sel.value;
    const cached = cachedJobs.find(j => j.id === id);
    if (cached) return cached;
    const opt = sel.options[sel.selectedIndex];
    return {
      id,
      title: (opt && opt.dataset.title) || "Backend Engineer",
      company: (opt && opt.dataset.company) || "Acme Sample"
    };
  }

  function setBusy(busy) {
    document.querySelectorAll("[data-run],[data-task-tile]").forEach(b => {
      b.setAttribute("aria-busy", String(busy));
    });
  }

  function setActiveTile(kind) {
    const target = kind === "agent" ? "match" : kind;
    document.querySelectorAll("[data-task-tile]").forEach(b => {
      const isActive = b.getAttribute("data-task-tile") === target;
      b.classList.toggle("active", isActive);
      b.setAttribute("aria-pressed", String(isActive));
    });
  }

  function updateCurl(path, body) {
    const origin = window.location.origin || "http://127.0.0.1:8000";
    const escapedBody = JSON.stringify(body).replace(/'/g, "'\\''");
    lastCurl = "curl -X POST " + origin + path + " \\\n" +
      '  -H "Content-Type: application/json" \\\n' +
      "  -d '" + escapedBody + "'";
    el("curlBox").innerHTML =
      '<span class="tok-cmd">curl</span> ' + esc("-X POST " + origin + path + " \\\n") +
      "  " + esc('-H "Content-Type: application/json" \\\n') +
      "  " + esc("-d '" + escapedBody + "'");
  }

  function renderPayload(taskName, data) {
    const box = el("panel-rendered");
    if (!data || data.error) {
      const retryAfter = Number(data && data.retry_after);
      const isRateLimit = data && data.error === "rate limit exceeded";
      const heading = isRateLimit ? "Rate limit reached" : "Request returned an error";
      const detail = isRateLimit
        ? "Too many rapid requests. Wait " + (Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter : "a few") + " seconds and retry."
        : (esc((data && data.error) || "Unexpected error") + (data && data.job_id ? " (" + esc(data.job_id) + ")" : ""));
      box.innerHTML =
        '<div class="state-box error">' +
          "<h3>" + heading + "</h3>" +
          "<p>" + detail + "</p>" +
          '<div class="state-actions"><button type="button" class="btn btn-secondary btn-sm" id="retryBtn">Retry</button></div>' +
        "</div>";
      el("retryBtn").addEventListener("click", () => run(lastKind));
      return;
    }

    const inner = (taskName === "agent" && data.result) ? data.result : data;
    const resolvedTask = (taskName === "agent" && data.task) ? data.task : taskName;

    if (resolvedTask === "match_jobs" || resolvedTask === "match") {
      const jobs = inner.jobs || [];
      if (!jobs.length) {
        box.innerHTML =
          '<div class="state-box">' +
            "<h3>No matching roles found</h3>" +
            "<p>Try skills like <code>python</code>, <code>fastapi</code>, <code>sql</code>, or <code>react</code>, or a place such as <code>Bengaluru</code>.</p>" +
            '<div class="state-actions"><button type="button" class="btn btn-primary btn-sm" id="loadSampleBtn">Load example skills</button></div>' +
          "</div>";
        el("loadSampleBtn").addEventListener("click", () => {
          el("skills").value = DEFAULTS.skills;
          el("place").value = DEFAULTS.place;
          el("role").value = DEFAULTS.role;
          renderSkillPreview();
          run("match");
        });
        return;
      }
      box.innerHTML = '<div class="job-list">' + jobs.map(j => {
        const tone = scoreTone(j.score || 0);
        const matched = (j.matched_skills || []).map(s => '<span class="chip olive">' + esc(s) + "</span>").join("");
        const missing = (j.missing_skills || []).map(s => '<span class="chip rust">' + esc(s) + "</span>").join("");
        const reasons = (j.reasons || []).map(r => "<li>" + esc(r) + "</li>").join("");
          const pct = Math.max(0, Math.min(100, Number(j.score) || 0));
          return '<article class="job-card">' +
            '<div class="job-top"><div><h3 class="job-title">' + esc(j.title) + "</h3>" +
            '<div class="job-meta">' + esc(j.company) + " · " + esc(j.location) + ' · <span class="inline-code">' + esc(j.id) + "</span></div></div>" +
            '<span class="score-badge score-' + tone + '">' + esc(pct) + "% match</span></div>" +
            '<div class="meter ' + tone + '" role="progressbar" aria-valuenow="' + esc(pct) + '" aria-valuemin="0" aria-valuemax="100" aria-label="Match score for ' + esc(j.title) + '"><span style="width:' + pct + '%"></span></div>' +
          '<div class="chip-row">' + matched + missing + "</div>" +
          (reasons ? '<ul class="reason-list">' + reasons + "</ul>" : "") +
          '<div class="job-actions">' +
            '<button type="button" class="btn btn-secondary btn-sm" data-quick-fit="' + esc(j.id) + '">Check fit</button>' +
            '<button type="button" class="btn btn-ghost btn-sm" data-quick-intro="' + esc(j.id) + '">Draft intro</button>' +
          "</div>" +
        "</article>";
      }).join("") + "</div>";

      box.querySelectorAll("[data-quick-fit]").forEach(btn => {
        btn.addEventListener("click", () => {
          el("jobId").value = btn.getAttribute("data-quick-fit");
          run("fit");
        });
      });
      box.querySelectorAll("[data-quick-intro]").forEach(btn => {
        btn.addEventListener("click", () => {
          el("jobId").value = btn.getAttribute("data-quick-intro");
          run("intro");
        });
      });
      return;
    }

    if (resolvedTask === "check_fit" || resolvedTask === "fit") {
      const tone = scoreTone(inner.score || 0);
      const matched = inner.matched_skills || [];
      const missing = inner.missing_skills || [];
      const fitPct = Math.max(0, Math.min(100, Number(inner.score) || 0));
      box.innerHTML = '<article class="fit-card">' +
        '<div class="verdict-banner ' + tone + '">' +
          '<div><div class="verdict-label">' + esc(inner.verdict || "fit check") + "</div>" +
          "<strong>" + esc(inner.title) + " · " + esc(inner.company) + "</strong></div>" +
          '<span class="score-badge score-' + tone + '">' + esc(fitPct) + "%</span>" +
        "</div>" +
        '<div class="meter ' + tone + '" role="progressbar" aria-valuenow="' + esc(fitPct) + '" aria-valuemin="0" aria-valuemax="100" aria-label="Fit score"><span style="width:' + fitPct + '%"></span></div>' +
        '<div class="fit-section-label">Matched skills</div>' +
        '<div class="chip-row">' + (matched.length ? matched.map(s => '<span class="chip olive">' + esc(s) + "</span>").join("") : '<span class="chip empty">None matched</span>') + "</div>" +
        '<div class="fit-section-label">Missing skills</div>' +
        '<div class="chip-row">' + (missing.length ? missing.map(s => '<span class="chip rust">' + esc(s) + "</span>").join("") : '<span class="chip olive">All listed skills covered</span>') + "</div>" +
        '<p class="next-step"><strong>Next step:</strong> ' + esc(inner.next_step || "") + "</p>" +
        '<div class="job-actions"><button type="button" class="btn btn-primary btn-sm" id="fitToIntroBtn">Draft intro for this role</button></div>' +
      "</article>";
      el("fitToIntroBtn").addEventListener("click", () => run("intro"));
      return;
    }

    if (resolvedTask === "draft_intro" || resolvedTask === "intro") {
      const introText = inner.intro || "";
      box.innerHTML = '<article class="intro-card">' +
        '<p class="intro-text">' + esc(introText) + "</p>" +
        '<div class="intro-footer">' +
          '<span class="chip amber">' + esc(inner.word_count ?? 0) + " words</span>" +
          '<button type="button" class="btn btn-ghost btn-sm" id="copyIntroBtn">Copy intro</button>' +
        "</div>" +
      "</article>";
      el("copyIntroBtn").addEventListener("click", () => copyText(introText, "Intro copied"));
      return;
    }

    box.innerHTML = '<div class="state-box"><p>Switch to the JSON tab to inspect the full payload.</p></div>';
  }

  async function run(kind, opts) {
    const options = opts || {};
    clearTimeout(debounceTimer);
    if (activeController) activeController.abort();
    const controller = new AbortController();
    activeController = controller;

    lastKind = kind;
    setActiveTile(kind);
    let path = "/api/agent";
    let body = {};
    let label = "match_jobs";
    const skills = rawSkills();

    if (kind === "match") {
      path = "/api/match";
      label = "match_jobs";
      body = { skills, location: val("place"), role: val("role") };
    } else if (kind === "fit") {
      path = "/api/fit";
      label = "check_fit";
      body = { skills, job_id: val("jobId") || "sample-backend-1" };
    } else if (kind === "intro") {
      const job = selectedJob();
      path = "/api/intro";
      label = "draft_intro";
      body = { name: val("name"), role: job.title, company: job.company, skills, proof: val("proof") };
    } else {
      path = "/api/agent";
      label = "agent → match_jobs";
      body = { task: "match_jobs", input: { skills, location: val("place"), role: val("role") } };
    }

    updateCurl(path, body);
    el("resTitle").textContent = "Result — " + label;
    el("resSub").textContent = options.optimistic ? "Refreshing POST " + path + "…" : "Calling POST " + path + "…";
    el("jsonLabel").textContent = "POST " + path;
    el("meta").innerHTML = '<span class="chip amber">updating…</span>';
    if (!options.optimistic) {
      el("panel-rendered").innerHTML =
        '<div class="skeleton-list" aria-label="Loading response"><div class="skeleton"></div><div class="skeleton"></div></div>';
    }
    setBusy(true);

    const started = performance.now();
    try {
      const r = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal: controller.signal
      });
      const elapsed = Math.round(performance.now() - started);
      const rawText = await r.text();
      let data;
      try {
        data = rawText ? JSON.parse(rawText) : {};
      } catch (_) {
        data = {
          error: r.status >= 500
            ? "Server returned HTTP " + r.status + " (possibly waking from cold start). Wait a few seconds and retry."
            : "Unexpected non-JSON response (HTTP " + r.status + ")."
        };
      }
      if (r.status === 429 && !data.retry_after) {
        const hdr = Number(r.headers.get("Retry-After"));
        if (Number.isFinite(hdr) && hdr > 0) data.retry_after = hdr;
      }
      if (activeController !== controller) return;
      lastResultData = data;
      lastResultTask = kind === "agent" ? "agent" : label;
      lastRawJson = JSON.stringify(data, null, 2);
      el("out").innerHTML = highlightJson(data);
      renderFlowStage();
      const isSample = Boolean(data && (data.sample_data || (data.result && data.result.sample_data)));
      el("meta").innerHTML =
        '<span class="chip ' + (r.ok ? "olive" : "rust") + '">HTTP ' + r.status + "</span>" +
        '<span class="chip">' + elapsed + " ms</span>" +
        '<span class="chip">endpoint: ' + esc(path) + "</span>" +
        (isSample ? '<span class="chip amber">sample_data: true</span>' : "");
      el("resSub").textContent = r.ok ? "Live response from POST " + path : "Server returned HTTP " + r.status;
      recordTrace({
        source: "http-api",
        tool: label,
        endpoint: "POST " + path,
        status: "HTTP " + r.status,
        latencyMs: elapsed,
        sampleData: isSample
      });
      renderPayload(kind === "agent" ? "agent" : label, data);
      if (!r.ok) toast("Request returned HTTP " + r.status, true);
    } catch (err) {
      if (err && err.name === "AbortError") return;
      recordTrace({
        source: "http-api",
        tool: label,
        endpoint: "POST " + path,
        status: "ERR",
        latencyMs: Math.round(performance.now() - started),
        sampleData: false
      });
      lastRawJson = JSON.stringify({ error: String((err && err.message) || err) }, null, 2);
      el("out").innerHTML = highlightJson(lastRawJson);
      el("meta").innerHTML = '<span class="chip rust">network error</span><span class="chip">endpoint: ' + esc(path) + "</span>";
      el("resSub").textContent = "Could not reach " + path;
      el("panel-rendered").innerHTML =
        '<div class="state-box error">' +
          "<h3>Connection error</h3>" +
          "<p>" + esc((err && err.message) || "Request failed. Check that the server is running and try again.") + "</p>" +
          '<div class="state-actions"><button type="button" class="btn btn-secondary btn-sm" id="retryErrBtn">Retry</button></div>' +
        "</div>";
      el("retryErrBtn").addEventListener("click", () => run(lastKind));
      toast("Could not reach server", true);
    } finally {
      if (activeController === controller) setBusy(false);
    }
  }

  function scheduleLiveRefresh() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      run(lastKind, { optimistic: true });
    }, 360);
  }

  function resetDefaults() {
    el("name").value = DEFAULTS.name;
    el("place").value = DEFAULTS.place;
    el("role").value = DEFAULTS.role;
    el("jobId").value = DEFAULTS.jobId;
    el("skills").value = DEFAULTS.skills;
    el("proof").value = DEFAULTS.proof;
    renderSkillPreview();
    toast("Sample inputs restored");
    run("match");
  }

  async function inspectEndpoint(path, triggerEl) {
    lastTriggerEl = triggerEl || document.activeElement;
    if (dialogController) dialogController.abort();
    const controller = new AbortController();
    dialogController = controller;

    const dlg = el("jsonDialog");
    el("dialogTitle").textContent = path;
    el("dialogMeta").textContent = "GET " + path + " · loading…";
    el("dialogPre").textContent = "Loading…";
    lastDialogJson = "";
    if (typeof dlg.showModal === "function") {
      dlg.showModal();
    } else {
      dlg.setAttribute("open", "open");
    }

    try {
      const r = await fetch(path, { signal: controller.signal });
      const rawText = await r.text();
      let data;
      try {
        data = JSON.parse(rawText);
      } catch (_) {
        throw new Error(r.status >= 500
          ? "HTTP " + r.status + " (server may be waking up or not deployed yet)"
          : "Non-JSON response (HTTP " + r.status + ")");
      }
      if (dialogController !== controller) return;
      lastDialogJson = JSON.stringify(data, null, 2);
      el("dialogMeta").textContent = "GET " + path + " · HTTP " + r.status;
      el("dialogPre").innerHTML = highlightJson(data);
    } catch (err) {
      if (err && err.name === "AbortError") return;
      lastDialogJson = String((err && err.message) || err);
      el("dialogMeta").textContent = "GET " + path + " · error";
      el("dialogPre").textContent = "Could not load " + path + ": " + lastDialogJson;
    }
  }

  function closeDialog() {
    if (dialogController) dialogController.abort();
    const dlg = el("jsonDialog");
    if (typeof dlg.close === "function") {
      dlg.close();
    } else {
      dlg.removeAttribute("open");
    }
    if (lastTriggerEl && typeof lastTriggerEl.focus === "function") {
      lastTriggerEl.focus();
    }
  }

  function wireEvents() {
    document.querySelectorAll("[data-task-tile]").forEach(btn => {
      btn.addEventListener("click", () => run(btn.getAttribute("data-task-tile")));
    });

    document.querySelectorAll("[data-run]").forEach(btn => {
      btn.addEventListener("click", () => run(btn.getAttribute("data-run")));
    });

    document.querySelectorAll("[data-inspect]").forEach(btn => {
      btn.addEventListener("click", () => inspectEndpoint(btn.getAttribute("data-inspect"), btn));
    });

    el("resetBtn").addEventListener("click", resetDefaults);
    if (el("clearTraceBtn")) {
      el("clearTraceBtn").addEventListener("click", () => {
        traceEntries = [];
        renderTrace();
      });
    }

    document.querySelectorAll("[data-flow-step]").forEach(btn => {
      btn.addEventListener("click", () => setFlowStep(Number(btn.getAttribute("data-flow-step"))));
      btn.addEventListener("keydown", e => {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft" || e.key === "Home" || e.key === "End") {
          e.preventDefault();
          const cur = Number(btn.getAttribute("data-flow-step"));
          const next = e.key === "Home" ? 0 : e.key === "End" ? 4 : (e.key === "ArrowRight" ? Math.min(4, cur + 1) : Math.max(0, cur - 1));
          setFlowStep(next);
          const target = document.querySelector('[data-flow-step="' + next + '"]');
          if (target) target.focus();
        }
      });
    });
    if (el("flowBackBtn")) el("flowBackBtn").addEventListener("click", () => setFlowStep(flowStep - 1));
    if (el("flowNextBtn")) el("flowNextBtn").addEventListener("click", () => setFlowStep(flowStep + 1));
    if (el("flowRunStepBtn")) {
      el("flowRunStepBtn").addEventListener("click", () => {
        const steps = buildFlowSteps();
        if (steps[flowStep] && typeof steps[flowStep].action === "function") steps[flowStep].action();
      });
    }
    if (el("modeHumanBtn")) el("modeHumanBtn").addEventListener("click", () => setFlowMode("human"));
    if (el("modeAgentBtn")) el("modeAgentBtn").addEventListener("click", () => setFlowMode("agent"));
    el("copyJsonBtn").addEventListener("click", () => copyText(lastRawJson, "JSON copied"));
    el("copyCurlBtn").addEventListener("click", () => copyText(lastCurl, "curl command copied"));
    el("copyDialogBtn").addEventListener("click", () => copyText(lastDialogJson, "Preview JSON copied"));
    el("closeDialogBtn").addEventListener("click", closeDialog);

    el("jsonDialog").addEventListener("click", e => {
      if (e.target === el("jsonDialog")) closeDialog();
    });
    el("jsonDialog").addEventListener("cancel", e => {
      e.preventDefault();
      closeDialog();
    });

    el("tab-rendered").addEventListener("click", () => setTab("rendered"));
    el("tab-json").addEventListener("click", () => setTab("json"));

    document.querySelectorAll('[role="tab"]').forEach(tab => {
      tab.addEventListener("keydown", e => {
        if (e.key === "ArrowRight" || e.key === "ArrowLeft" || e.key === "Home" || e.key === "End") {
          e.preventDefault();
          const targetId = e.key === "Home"
            ? "tab-rendered"
            : e.key === "End"
              ? "tab-json"
              : (tab.id === "tab-rendered" ? "tab-json" : "tab-rendered");
          setTab(targetId === "tab-rendered" ? "rendered" : "json");
          el(targetId).focus();
        }
      });
    });

    el("agentForm").addEventListener("submit", e => {
      e.preventDefault();
      run(lastKind || "match");
    });

    el("agentForm").addEventListener("keydown", e => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        run(lastKind || "match");
      }
    });

    el("skills").addEventListener("input", () => {
      renderSkillPreview();
      renderFlowStage();
      scheduleLiveRefresh();
    });
    el("place").addEventListener("input", () => { renderFlowStage(); scheduleLiveRefresh(); });
    el("role").addEventListener("input", () => { renderFlowStage(); scheduleLiveRefresh(); });
    el("name").addEventListener("input", () => {
      renderFlowStage();
      if (lastKind === "intro") scheduleLiveRefresh();
    });
    el("proof").addEventListener("input", () => {
      renderFlowStage();
      if (lastKind === "intro") scheduleLiveRefresh();
    });
    el("jobId").addEventListener("change", () => {
      renderFlowStage();
      if (lastKind === "fit" || lastKind === "intro") run(lastKind, { optimistic: true });
    });
  }

  async function init() {
    wireEvents();
    renderSkillPreview();
    renderFlowStage();
    try {
      const r = await fetch("/api/jobs");
      if (r.ok) {
        const d = await r.json();
        if (Array.isArray(d.jobs) && d.jobs.length) {
          cachedJobs = d.jobs;
          globalThis.__werkkJobs = d.jobs;
          const sel = el("jobId");
          const prev = sel.value;
          sel.innerHTML = "";
          d.jobs.forEach(j => {
            const opt = document.createElement("option");
            opt.value = j.id;
            opt.dataset.title = j.title;
            opt.dataset.company = j.company;
            opt.textContent = j.id + " — " + j.title + " (" + j.company + ")";
            sel.appendChild(opt);
          });
          if (d.jobs.some(j => j.id === prev)) sel.value = prev;
        }
      }
    } catch (_) {
      /* Fallback options remain intact in DOM */
    }
    run("match");
  }

  init();
})();
