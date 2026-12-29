/* Werkk Hiring Agents — GitHub Pages Static Mirror Client */
(function () {
  "use strict";

  const M = window.WerkkMirror;
  const DEFAULTS = {
    name: "Sudharsan",
    place: "Bengaluru",
    role: "backend",
    jobId: "sample-backend-1",
    skills: "python, fastapi, postgresql, agents",
    proof: "I built werkk.app and it serves more than eight thousand users"
  };

  let JOBS = M.FALLBACK_JOBS;
  let lastKind = "match_jobs";
  let lastRawJson = "";
  let lastCurl = "";
  let lastDialogJson = "";
  let lastTriggerEl = null;
  let toastTimer = null;
  let debounceTimer = null;
  let dialogController = null;
  let traceEntries = [];
  let flowStep = 0;
  let flowMode = "human";
  let lastResultData = null;
  let lastResultTask = "match_jobs";

  function buildFlowSteps() {
    const skills = M.cleanSkillsWithAliases(val("skills"));
    const skillSummary = skills.length
      ? skills.slice(0, 4).map(s => (s.aliased ? s.raw + " → " + s.canonical : s.canonical)).join(", ")
      : "(enter skills below)";
    const miniSkill = skills.find(s => s.aliased)
      ? skills.find(s => s.aliased).raw + " → " + skills.find(s => s.aliased).canonical
      : (skills[0] ? skills[0].canonical : "alias map");
    const jobId = val("jobId") || "sample-backend-1";
    const job = JOBS.find(j => j.id === jobId) || { id: jobId, title: "Backend Engineer", company: "Acme Sample" };
    const topJob = (lastResultTask === "match_jobs" || lastResultTask === "agent_match") && lastResultData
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
        box: "GET agent-manifest.json\nGET .well-known/agent.json\n→ tasks: [match_jobs, check_fit, draft_intro]\n→ auth: none for this demo",
        action: () => inspectEndpoint(".well-known/agent.json", el("flowRunStepBtn"))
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
        action: () => runTask("match_jobs")
      },
      {
        eyebrow: "Step 4 of 5 · Inspect Fit",
        title: "See matched vs. missing skills for one role",
        text: "Click Check fit on any job card to get a clear verdict (strong / possible / weak) and the exact skills to highlight or learn.",
        box: "Selected role: " + job.id + "\n" + job.title + " · " + job.company + "\n→ mirror check_fit",
        action: () => runTask("check_fit")
      },
      {
        eyebrow: "Step 5 of 5 · Draft & Confirm",
        title: "Generate a factual intro or confirmed tab-only draft",
        text: "draft_intro echoes only your supplied name, skills, and proof line. Browser-runtime drafts always require confirmation and never send externally.",
        box: "Speaker: " + name + "\nRole: " + job.title + " at " + job.company + "\nSide effect: none (tab memory only)",
        action: () => runTask("draft_intro")
      }
    ];

    const agent = [
      {
        eyebrow: "Step 1 of 5 · Manifest",
        title: "Fetch OAW MVP 0.3 & OpenAPI descriptors",
        text: "Caller agents inspect capabilities, default BYOK router (Mozilla Otari), closed peer policy, and strict CORS headers.",
        box: "GET agent-manifest.json  → HTTP 200\nGET werkk_hiring.network.json → HTTP 200\nGET openapi.json → OpenAPI 3.0.0",
        action: () => inspectEndpoint("agent-manifest.json", el("flowRunStepBtn"))
      },
      {
        eyebrow: "Step 2 of 5 · Pure Transform",
        title: "Shared parity logic cleans & deduplicates skills",
        text: "Both Python app.py and JS mirror-engine.js produce identical normalized skills and scores.",
        box: JSON.stringify({ normalized: skills.slice(0, 6).map(s => s.canonical) }, null, 2),
        action: () => { setTab("json"); runTask("match_jobs"); }
      },
      {
        eyebrow: "Step 3 of 5 · Tool Call",
        title: "Preview the exact /api/agent payload",
        text: "Mirror computes the same JSON envelope returned by POST /api/agent on the live Python server.",
        box: JSON.stringify({ task: "match_jobs", input: { skills: M.cleanSkills(val("skills")).slice(0, 5), location: place, role } }, null, 2),
        action: () => runTask("agent_match")
      },
      {
        eyebrow: "Step 4 of 5 · Fit Contract",
        title: "Deterministic JSON verdict for one job_id",
        text: "Returns structured matched_skills, missing_skills, verdict, and next_step.",
        box: JSON.stringify({ skills: M.cleanSkills(val("skills")).slice(0, 5), job_id: job.id }, null, 2),
        action: () => { setTab("json"); runTask("check_fit"); }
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
      source: entry.source || "mirror-js",
      tool: entry.tool || "task",
      endpoint: entry.endpoint || "",
      status: String(entry.status || "OK"),
      latencyMs: Number.isFinite(entry.latencyMs) ? entry.latencyMs : 0,
      sampleData: Boolean(entry.sampleData)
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
      const ok = item.status === "OK" || item.status === "READY" || item.status.startsWith("2");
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

  const el = id => document.getElementById(id);
  const val = id => el(id).value;

  function esc(s) {
    return String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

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
    const list = M.cleanSkillsWithAliases(val("skills"));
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

  function setActiveTile(kind) {
    const target = kind === "agent_match" ? "match_jobs" : kind;
    document.querySelectorAll("[data-task-tile]").forEach(b => {
      const isActive = b.getAttribute("data-task-tile") === target;
      b.classList.toggle("active", isActive);
      b.setAttribute("aria-pressed", String(isActive));
    });
  }

  function renderPayload(taskName, data) {
    const box = el("panel-rendered");
    if (!data || data.error) {
      box.innerHTML =
        '<div class="state-box error">' +
          "<h3>Mirror returned an error</h3>" +
          "<p>" + esc((data && data.error) || "Unexpected error") + "</p>" +
          '<div class="state-actions"><button type="button" class="btn btn-secondary btn-sm" id="retryBtn">Retry</button></div>' +
        "</div>";
      el("retryBtn").addEventListener("click", () => runTask(lastKind));
      return;
    }

    const inner = (taskName === "agent_match" && data.result) ? data.result : data;
    const resolvedTask = taskName === "agent_match" ? "match_jobs" : taskName;

    if (resolvedTask === "match_jobs") {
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
          runTask("match_jobs");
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
          runTask("check_fit");
        });
      });
      box.querySelectorAll("[data-quick-intro]").forEach(btn => {
        btn.addEventListener("click", () => {
          el("jobId").value = btn.getAttribute("data-quick-intro");
          runTask("draft_intro");
        });
      });
      return;
    }

    if (resolvedTask === "check_fit") {
      const tone = scoreTone(inner.score || 0);
      const matched = inner.matched_skills || [];
      const missing = inner.missing_skills || [];
      const fitPct = Math.max(0, Math.min(100, Number(inner.score) || 0));
      box.innerHTML = '<article class="fit-card">' +
        '<div class="verdict-banner ' + tone + '">' +
          '<div><div class="verdict-label">' + esc(inner.verdict) + "</div>" +
          "<strong>" + esc(inner.title) + " · " + esc(inner.company) + "</strong></div>" +
          '<span class="score-badge score-' + tone + '">' + esc(fitPct) + "%</span>" +
        "</div>" +
        '<div class="meter ' + tone + '" role="progressbar" aria-valuenow="' + esc(fitPct) + '" aria-valuemin="0" aria-valuemax="100" aria-label="Fit score"><span style="width:' + fitPct + '%"></span></div>' +
        '<div class="fit-section-label">Matched skills</div>' +
        '<div class="chip-row">' + (matched.length ? matched.map(s => '<span class="chip olive">' + esc(s) + "</span>").join("") : '<span class="chip empty">None matched</span>') + "</div>" +
        '<div class="fit-section-label">Missing skills</div>' +
        '<div class="chip-row">' + (missing.length ? missing.map(s => '<span class="chip rust">' + esc(s) + "</span>").join("") : '<span class="chip olive">All listed skills covered</span>') + "</div>" +
        '<p class="next-step"><strong>Next step:</strong> ' + esc(inner.next_step) + "</p>" +
        '<div class="job-actions"><button type="button" class="btn btn-primary btn-sm" id="fitToIntroBtn">Draft intro for this role</button></div>' +
      "</article>";
      el("fitToIntroBtn").addEventListener("click", () => runTask("draft_intro"));
      return;
    }

    if (resolvedTask === "draft_intro") {
      const introText = inner.intro || "";
      box.innerHTML = '<article class="intro-card">' +
        '<p class="intro-text">' + esc(introText) + "</p>" +
        '<div class="intro-footer">' +
          '<span class="chip amber">' + esc(inner.word_count ?? 0) + " words</span>" +
          '<button type="button" class="btn btn-ghost btn-sm" id="copyIntroBtn">Copy intro</button>' +
        "</div>" +
      "</article>";
      el("copyIntroBtn").addEventListener("click", () => copyText(introText, "Intro copied"));
    }
  }

  function runTask(kind) {
    clearTimeout(debounceTimer);
    lastKind = kind;
    setActiveTile(kind);

    const skills = M.cleanSkills(val("skills"));
    const place = val("place");
    const role = val("role");
    const jobId = val("jobId") || "sample-backend-1";
    const name = val("name");
    const proof = val("proof");

    const task = kind === "agent_match" ? "match_jobs" : kind;
    let input;
    let result;
    let path = "/api/agent";

    const started = typeof performance !== "undefined" ? performance.now() : Date.now();
    if (kind === "match_jobs") {
      path = "/api/match";
      input = { skills, location: place, role };
      result = M.matchJobs(input, JOBS);
    } else if (kind === "check_fit") {
      path = "/api/fit";
      input = { skills, job_id: jobId };
      result = M.checkFit(input, JOBS);
    } else if (kind === "draft_intro") {
      path = "/api/intro";
      const job = JOBS.find(j => j.id === jobId) || { title: "Backend Engineer", company: "Acme Sample" };
      input = { name, role: job.title, company: job.company, skills, proof };
      result = M.draftIntro(input);
    } else {
      input = { skills, location: place, role };
      result = { task: "match_jobs", result: M.matchJobs(input, JOBS) };
    }
    const elapsed = Math.max(0, Math.round((typeof performance !== "undefined" ? performance.now() : Date.now()) - started));
    recordTrace({
      source: "mirror-js",
      tool: task,
      endpoint: "in-browser · " + path,
      status: result && result.error ? "REFUSED" : "OK",
      latencyMs: elapsed,
      sampleData: true
    });

    lastResultData = result;
    lastResultTask = kind;
    lastRawJson = JSON.stringify(result, null, 2);
    el("resTitle").textContent = "Result — " + task + (kind === "agent_match" ? " (envelope)" : "");
    el("resSub").textContent = "Computed in-browser (mirror of app.py on sample data).";
    el("jsonLabel").textContent = "mirror · " + path;
    el("meta").innerHTML =
      '<span class="chip amber">runtime: browser static mirror</span>' +
      '<span class="chip olive">sample_data: true</span>' +
      '<span class="chip">local endpoint: ' + esc(path) + "</span>";
    el("out").innerHTML = highlightJson(result);
    renderPayload(kind, result);
    renderFlowStage();

    const curlBody = kind === "agent_match" ? { task: "match_jobs", input } : input;
    const escapedBody = JSON.stringify(curlBody).replace(/'/g, "'\\''");
    lastCurl = "curl -X POST http://127.0.0.1:8000" + path + " \\\n" +
      '  -H "Content-Type: application/json" \\\n' +
      "  -d '" + escapedBody + "'";
    el("curlBox").innerHTML =
      '<span class="tok-cmd">curl</span> ' + esc("-X POST http://127.0.0.1:8000" + path + " \\\n") +
      "  " + esc('-H "Content-Type: application/json" \\\n') +
      "  " + esc("-d '" + escapedBody + "'");
  }

  function scheduleRefresh() {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => runTask(lastKind), 220);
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
    runTask("match_jobs");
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

  function populateJobs(jobs) {
    const sel = el("jobId");
    const prev = sel.value || DEFAULTS.jobId;
    sel.innerHTML = "";
    jobs.forEach(j => {
      const opt = document.createElement("option");
      opt.value = j.id;
      opt.textContent = j.id + " — " + j.title + " (" + j.company + ")";
      sel.appendChild(opt);
    });
    if (jobs.some(j => j.id === prev)) sel.value = prev;
  }

  function wireEvents() {
    document.querySelectorAll("[data-task-tile]").forEach(btn => {
      btn.addEventListener("click", () => runTask(btn.getAttribute("data-task-tile")));
    });
    document.querySelectorAll("[data-run]").forEach(btn => {
      btn.addEventListener("click", () => runTask(btn.getAttribute("data-run")));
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
      runTask(lastKind || "match_jobs");
    });

    el("agentForm").addEventListener("keydown", e => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
        e.preventDefault();
        runTask(lastKind || "match_jobs");
      }
    });

    el("skills").addEventListener("input", () => {
      renderSkillPreview();
      renderFlowStage();
      scheduleRefresh();
    });
    el("place").addEventListener("input", () => { renderFlowStage(); scheduleRefresh(); });
    el("role").addEventListener("input", () => { renderFlowStage(); scheduleRefresh(); });
    el("name").addEventListener("input", () => {
      renderFlowStage();
      if (lastKind === "draft_intro") scheduleRefresh();
    });
    el("proof").addEventListener("input", () => {
      renderFlowStage();
      if (lastKind === "draft_intro") scheduleRefresh();
    });
    el("jobId").addEventListener("change", () => {
      renderFlowStage();
      if (lastKind === "check_fit" || lastKind === "draft_intro") runTask(lastKind);
    });
  }

  async function init() {
    wireEvents();
    populateJobs(JOBS);
    renderSkillPreview();
    renderFlowStage();
    try {
      const r = await fetch("data/jobs.json");
      if (r.ok) {
        const data = await r.json();
        if (Array.isArray(data) && data.length) {
          JOBS = data;
          globalThis.__werkkJobs = data;
          populateJobs(JOBS);
        }
      }
    } catch (_) {
      /* Fallback jobs already populated */
    }
    runTask("match_jobs");
  }

  init();
})();
