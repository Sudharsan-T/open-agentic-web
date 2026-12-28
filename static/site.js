// Mounts the Open Agentic Web browser runtime inside #agent-app.
// Runs entirely in the browser with Mozilla Otari as default BYOK router (zero host-paid LLM calls).

const DIALOGS = {
  prepare_application_draft: {
    title: "Save this simulated application draft?",
    sentence: "This saves a local draft in your browser tab only. It is simulated: nothing is submitted or emailed to any company.",
    confirm: "Save simulated draft",
    decline: "Don't save"
  }
};

const GREETING = "I can match our 5 sample jobs, check skill fit, draft a short intro using only your facts, and prepare a simulated application draft after you confirm.";

function needsKey(engine) {
  return !engine.mockLLM
    && !engine.publisherFundedLLM
    && (!engine.byokKey || engine.byokKey === "demo");
}

function setStatusBadge(label, tone) {
  const pill = document.getElementById("assistant-key-pill");
  if (!pill) return;
  pill.className = "chip " + (tone || "amber");
  pill.textContent = label;
}

function updateRouterSummary(engine) {
  const node = document.getElementById("assistant-router-info");
  if (!node) return;
  const router = engine.routerOverride || engine.defaultRouter || "https://api.otari.ai/api/v1";
  const mode = needsKey(engine) ? "BYOK key needed for chat" : "Ready (BYOK active)";
  node.textContent = "Router: " + router + " · " + mode;
}

function syncAssistantStatus(engine, status) {
  const missingKey = needsKey(engine);
  if (missingKey) {
    status.textContent = "Browser runtime ready. Add your Mozilla Otari (or other BYOK) key in AI model settings below to chat—or use the instant workbench above with zero keys.";
    setStatusBadge("Otari BYOK ready", "amber");
  } else {
    status.textContent = "Browser runtime connected with 5 local website actions.";
    setStatusBadge("Runtime active", "olive");
  }
  updateRouterSummary(engine);
}

function openReviewDialog(content, resolve) {
  const dialog = document.createElement("dialog");
  dialog.className = "assistant-review";
  dialog.setAttribute("aria-labelledby", "assistant-review-title");

  const heading = document.createElement("h2");
  heading.id = "assistant-review-title";
  heading.textContent = content.title;
  heading.tabIndex = -1;
  heading.autofocus = true;

  const sentence = document.createElement("p");
  sentence.textContent = content.sentence;
  dialog.append(heading, sentence);

  const list = document.createElement("dl");
  for (const [label, value] of Object.entries(content.details)) {
    const dt = document.createElement("dt");
    dt.textContent = label;
    const dd = document.createElement("dd");
    dd.textContent = String(value);
    list.append(dt, dd);
  }
  dialog.append(list);

  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = "Technical details";
  const pre = document.createElement("pre");
  pre.textContent = content.exact;
  details.append(summary, pre);
  dialog.append(details);

  const actions = document.createElement("div");
  actions.className = "assistant-review-actions";

  const confirmBtn = document.createElement("button");
  confirmBtn.type = "button";
  confirmBtn.className = "btn btn-primary btn-sm";
  confirmBtn.textContent = content.confirm;
  confirmBtn.addEventListener("click", () => dialog.close("confirm"));

  const declineBtn = document.createElement("button");
  declineBtn.type = "button";
  declineBtn.className = "btn btn-secondary btn-sm";
  declineBtn.textContent = content.decline;
  declineBtn.addEventListener("click", () => dialog.close("decline"));

  actions.append(confirmBtn, declineBtn);
  dialog.append(actions);

  dialog.addEventListener("close", () => {
    dialog.remove();
    resolve(dialog.returnValue === "confirm");
    if (document.activeElement === document.body || document.activeElement === null) {
      document.querySelector("#ns-input")?.focus();
    }
  });

  document.body.append(dialog);
  dialog.showModal();
}

export async function startAssistant() {
  const status = document.getElementById("assistant-status");
  if (!status || !document.getElementById("agent-app")) return null;
  const siteBase = new URL("./", import.meta.url).href;

  try {
    const { boot } = await import("./runtime/index.js");
    const booted = await boot("#agent-app", {
      originUrl: siteBase,
      sandboxWorkerUrl: new URL("runtime/sandbox-worker.js", siteBase).href
    });

    const engine = booted.engine;
    const defaultReview = engine.onActionConfirm;
    engine.onActionConfirm = async items => {
      const pageOrigin = new URL(document.URL).origin;
      if (items.length === 1 && items[0].origin === pageOrigin && Object.hasOwn(DIALOGS, items[0].action)) {
        const item = items[0];
        const args = item.arguments || {};
        const content = {
          ...DIALOGS[item.action],
          details: {
            "Name": args.name || "(missing)",
            "Sample Job ID": args.job_id || "(missing)",
            "Skills": Array.isArray(args.skills) ? args.skills.join(", ") : String(args.skills || "(none)"),
            "Proof line": args.proof || "(none)",
            "Side effect": "Tab memory only (simulated)"
          },
          exact: `${item.action} on ${item.origin} (${item.effect})\n${JSON.stringify(args, null, 2)}`
        };
        return new Promise(resolve => openReviewDialog(content, resolve));
      }
      return defaultReview(items);
    };

    const first = document.querySelector("#ns-msgs .ns-msg.bot");
    if (first && !needsKey(engine)) first.textContent = GREETING;

    syncAssistantStatus(engine, status);
    const settingsSlot = document.querySelector('#agent-app [data-ns-slot="settings"]');
    if (settingsSlot) {
      const refresh = () => setTimeout(() => syncAssistantStatus(engine, status), 0);
      settingsSlot.addEventListener("change", refresh);
      settingsSlot.addEventListener("click", refresh);
    }

    if (typeof globalThis.__werkkRecordTrace === "function") {
      globalThis.__werkkRecordTrace({
        source: "oaw-runtime",
        tool: "boot(werkk_hiring)",
        endpoint: "./agent-manifest.json",
        status: "READY",
        latencyMs: 0,
        sampleData: true
      });
    }
    return engine;
  } catch (error) {
    status.textContent = "The browser assistant could not load. The workbench and HTTP endpoints above remain fully usable.";
    setStatusBadge("Unavailable", "rust");
    console.error("OAW assistant startup failed", error);
    return null;
  }
}

if (typeof window !== "undefined") {
  startAssistant();
}
