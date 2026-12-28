// Registers Werkk Hiring Agents' deterministic operations with the Open Agentic Web browser runtime.
// Shares exact matching, fit, and intro logic with app.py via mirror-engine.js (verified by tests/test_app.py).
import "./mirror-engine.js";

const M = globalThis.WerkkMirror;
const draftStore = [];

function getJobs() {
  return Array.isArray(globalThis.__werkkJobs) && globalThis.__werkkJobs.length
    ? globalThis.__werkkJobs
    : M.FALLBACK_JOBS;
}

function readDomValue(id) {
  if (typeof document === "undefined") return "";
  const node = document.getElementById(id);
  return node && typeof node.value === "string" ? node.value : "";
}

function emitTrace(entry) {
  if (typeof globalThis.__werkkRecordTrace === "function") {
    globalThis.__werkkRecordTrace(entry);
  }
}

function wrapAction(name, fn) {
  return async args => {
    const started = typeof performance !== "undefined" ? performance.now() : Date.now();
    try {
      const result = await fn(args || {});
      const ended = typeof performance !== "undefined" ? performance.now() : Date.now();
      const ok = !(result && result.ok === false) && !(result && result.error);
      emitTrace({
        source: "oaw-runtime",
        tool: "website_" + name,
        endpoint: "in-browser action",
        status: ok ? "OK" : "REFUSED",
        latencyMs: Math.max(0, Math.round(ended - started)),
        sampleData: true
      });
      return result;
    } catch (err) {
      const ended = typeof performance !== "undefined" ? performance.now() : Date.now();
      emitTrace({
        source: "oaw-runtime",
        tool: "website_" + name,
        endpoint: "in-browser action",
        status: "ERR",
        latencyMs: Math.max(0, Math.round(ended - started)),
        sampleData: true
      });
      throw err;
    }
  };
}

class WerkkSiteActions {
  static registerActions(actions) {
    actions.register({
      name: "get_jobs_and_state",
      description: "Read the 5 sample job records, skill alias normalization rules, current workbench form values (if visible), saved simulated drafts in this tab, and available HTTP API routes. Always states sample_data: true.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: {},
        additionalProperties: false
      },
      execute: wrapAction("get_jobs_and_state", () => ({
        sample_data: true,
        jobs: getJobs(),
        synonyms: M.SYNONYMS,
        workbench: {
          name: readDomValue("name"),
          location: readDomValue("place"),
          role: readDomValue("role"),
          job_id: readDomValue("jobId"),
          skills: readDomValue("skills"),
          proof: readDomValue("proof")
        },
        simulated_drafts_count: draftStore.length,
        latest_draft: draftStore.length ? draftStore[draftStore.length - 1] : null,
        http_api: {
          agent: "/api/agent",
          match: "/api/match",
          fit: "/api/fit",
          intro: "/api/intro",
          manifest: "/.well-known/agent.json",
          openapi: "/openapi.json",
          health: "/health"
        }
      }))
    });

    actions.register({
      name: "match_jobs",
      description: "Rank the 5 sample jobs by deterministic skill overlap with alias normalization (py -> python, postgres -> postgresql, rest api -> api), plus optional location and role boosts.",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        properties: {
          skills: {
            oneOf: [
              { type: "array", items: { type: "string" } },
              { type: "string" }
            ],
            description: "Candidate skills as an array or comma/slash-separated string."
          },
          location: {
            type: "string",
            maxLength: 80,
            description: "Optional preferred location substring, e.g. Bengaluru or Remote."
          },
          role: {
            type: "string",
            maxLength: 80,
            description: "Optional target role substring, e.g. backend, data, or frontend."
          },
          limit: {
            type: "integer",
            minimum: 1,
            maximum: 10,
            description: "Maximum number of matched jobs to return (1-10)."
          }
        }
      },
      execute: wrapAction("match_jobs", args => M.matchJobs(args, getJobs()))
    });

    actions.register({
      name: "check_fit",
      description: "Score one sample job by job_id (or custom title/company/job_skills) against candidate skills and list matched skills, missing skills, verdict, and next step.",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["skills"],
        properties: {
          skills: {
            oneOf: [
              { type: "array", items: { type: "string" } },
              { type: "string" }
            ],
            description: "Candidate skills as an array or comma/slash-separated string."
          },
          job_id: {
            type: "string",
            maxLength: 64,
            description: "Sample job id such as sample-backend-1."
          },
          title: {
            type: "string",
            maxLength: 100,
            description: "Optional custom role title when job_id is omitted."
          },
          company: {
            type: "string",
            maxLength: 100,
            description: "Optional custom company name when job_id is omitted."
          },
          job_skills: {
            type: "array",
            items: { type: "string" },
            description: "Optional required skills when job_id is omitted."
          }
        }
      },
      execute: wrapAction("check_fit", args => {
        const res = M.checkFit(args, getJobs());
        if (res.error) return { ok: false, reason: res.error, job_id: res.job_id };
        return { sample_data: Boolean(args.job_id), ...res };
      })
    });

    actions.register({
      name: "draft_intro",
      description: "Draft a short intro paragraph using only the name, role, company, skills, and proof line supplied by the visitor. Never invents achievements.",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["name", "role", "company"],
        properties: {
          name: { type: "string", maxLength: 80, description: "Visitor name." },
          role: { type: "string", maxLength: 100, description: "Target role title." },
          company: { type: "string", maxLength: 100, description: "Target company name." },
          skills: {
            oneOf: [
              { type: "array", items: { type: "string" } },
              { type: "string" }
            ],
            description: "Up to 3 strongest skills are used."
          },
          proof: {
            type: "string",
            maxLength: 300,
            description: "Optional factual proof sentence supplied by the visitor."
          }
        }
      },
      execute: wrapAction("draft_intro", args => ({ sample_data: true, ...M.draftIntro(args) }))
    });

    actions.register({
      name: "prepare_application_draft",
      description: "Save a simulated application draft in this browser tab only (never sends an application or contacts any company). The browser asks the visitor to confirm before saving.",
      effect: "irreversible",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["name", "job_id", "skills"],
        properties: {
          name: { type: "string", minLength: 1, maxLength: 80, description: "Applicant name." },
          job_id: {
            type: "string",
            enum: getJobs().map(j => j.id),
            description: "Sample job id from website_get_jobs_and_state."
          },
          skills: {
            oneOf: [
              { type: "array", items: { type: "string" } },
              { type: "string" }
            ],
            description: "Skills to include in the draft."
          },
          proof: {
            type: "string",
            maxLength: 300,
            description: "Optional factual proof line."
          }
        }
      },
      execute: wrapAction("prepare_application_draft", args => {
        const jobs = getJobs();
        const job = jobs.find(j => j.id === args.job_id);
        if (!job) return { ok: false, reason: "job not found", field: "job_id" };
        const name = String(args.name || "").trim();
        if (!name) return { ok: false, reason: "name is required", field: "name" };
        const fit = M.checkFit({ skills: args.skills, job_id: job.id }, jobs);
        const intro = M.draftIntro({
          name,
          role: job.title,
          company: job.company,
          skills: args.skills,
          proof: args.proof || ""
        });
        const draft = {
          ok: true,
          simulated: true,
          sample_data: true,
          draft_id: "draft-" + String(draftStore.length + 1).padStart(3, "0"),
          job_id: job.id,
          role: job.title,
          company: job.company,
          name,
          score: fit.score,
          verdict: fit.verdict,
          matched_skills: fit.matched_skills,
          missing_skills: fit.missing_skills,
          intro: intro.intro,
          note: "Stored only in this browser tab. Nothing was sent to any employer."
        };
        draftStore.push(draft);
        return draft;
      })
    });
  }
}

export const registerActions = WerkkSiteActions.registerActions;
