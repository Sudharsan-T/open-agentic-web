/* Werkk Hiring Agents — Pure JS Mirror Engine
   Matches app.py logic closely for the GitHub Pages static mirror.
   Usable in browser (window.WerkkMirror) and Node (module.exports). */
(function (root) {
  "use strict";

  const FALLBACK_JOBS = [
    { company: "Acme Sample", id: "sample-backend-1", location: "Bengaluru", skills: ["python", "fastapi", "postgresql", "api"], title: "Backend Engineer" },
    { company: "North Sample", id: "sample-agents-1", location: "Remote India", skills: ["python", "agents", "api", "postgresql"], title: "AI Agent Engineer" },
    { company: "River Sample", id: "sample-backend-2", location: "Chennai", skills: ["python", "django", "postgresql"], title: "Python Developer" },
    { company: "Lake Sample", id: "sample-data-1", location: "Remote India", skills: ["python", "sql", "airflow"], title: "Data Engineer" },
    { company: "Sun Sample", id: "sample-frontend-1", location: "Bengaluru", skills: ["javascript", "react", "css"], title: "Frontend Engineer" }
  ];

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

  function cleanSkill(value) {
    const text = String(value ?? "")
      .toLowerCase()
      .replace(/[^a-z0-9+#. ]/g, " ")
      .trim()
      .replace(/\s+/g, " ");
    return Object.prototype.hasOwnProperty.call(SYNONYMS, text) ? SYNONYMS[text] : text;
  }

  function cleanSkillsWithAliases(values) {
    let arr;
    if (typeof values === "string") {
      arr = values.split(/[,/]/);
    } else if (Array.isArray(values)) {
      arr = values;
    } else {
      return [];
    }
    const seen = new Set();
    const out = [];
    for (const item of arr) {
      const raw = String(item ?? "")
        .toLowerCase()
        .replace(/[^a-z0-9+#. ]/g, " ")
        .trim()
        .replace(/\s+/g, " ");
      if (!raw) continue;
      const canonical = cleanSkill(raw);
      if (canonical && !seen.has(canonical)) {
        seen.add(canonical);
        out.push({ raw, canonical, aliased: raw !== canonical });
      }
    }
    return out;
  }

  function cleanSkills(values) {
    return cleanSkillsWithAliases(values).map(entry => entry.canonical);
  }

  function scoreJob(personSkills, job) {
    const wanted = cleanSkills(job && job.skills ? job.skills : []);
    const have = cleanSkills(personSkills);
    const matched = wanted.filter(s => have.includes(s));
    const missing = wanted.filter(s => !have.includes(s));
    const score = wanted.length ? Math.round((100 * matched.length) / wanted.length) : 0;
    return { score, matched, missing };
  }

  function parseLimit(raw) {
    if (raw === undefined || raw === null || raw === "") return 5;
    const n = Number(raw);
    if (!Number.isFinite(n) || typeof raw === "boolean") return 5;
    const truncated = Math.trunc(n);
    return Math.max(1, Math.min(truncated, 10));
  }

  function matchJobs(payload, jobs) {
    const p = payload || {};
    const jobList = Array.isArray(jobs) ? jobs : FALLBACK_JOBS;
    const skills = cleanSkills(p.skills || []);
    const place = String(p.location ?? "").trim().toLowerCase();
    const role = String(p.role ?? "").trim().toLowerCase();
    const limit = parseLimit(p.limit);
    const rows = [];

    for (const job of jobList) {
      let { score, matched, missing } = scoreJob(skills, job);
      const reasons = [];
      if (matched.length) reasons.push("Matches " + matched.join(", "));
      if (place && job.location.toLowerCase().includes(place)) {
        score = Math.min(100, score + 10);
        reasons.push("Place matches " + job.location);
      }
      if (role && job.title.toLowerCase().includes(role)) {
        score = Math.min(100, score + 10);
        reasons.push("Role matches " + job.title);
      }
      if (score > 0) {
        rows.push({
          ...job,
          score,
          matched_skills: matched,
          missing_skills: missing,
          reasons
        });
      }
    }

    rows.sort((a, b) => (b.score - a.score) || a.company.localeCompare(b.company));
    const sliced = rows.slice(0, limit);
    return { sample_data: true, count: sliced.length, jobs: sliced };
  }

  function checkFit(payload, jobs) {
    const p = payload || {};
    const jobList = Array.isArray(jobs) ? jobs : FALLBACK_JOBS;
    let job;
    if (p.job_id) {
      job = jobList.find(j => j.id === p.job_id);
      if (!job) return { error: "job not found", job_id: p.job_id };
    } else {
      job = {
        id: "given",
        title: p.title || "Given role",
        company: p.company || "Given company",
        skills: Array.isArray(p.job_skills) ? p.job_skills : []
      };
    }
    const { score, matched, missing } = scoreJob(p.skills || [], job);
    const verdict = score >= 70 ? "strong fit" : score >= 40 ? "possible fit" : "weak fit";
    return {
      job_id: job.id,
      title: job.title,
      company: job.company,
      score,
      verdict,
      matched_skills: matched,
      missing_skills: missing,
      next_step: score >= 40
        ? "Apply and lead with the matched skills."
        : "Learn or prove one missing skill first."
    };
  }

  function draftIntro(payload) {
    const p = payload || {};
    const name = String(p.name ?? "I").trim() || "I";
    const role = String(p.role ?? "the open role").trim();
    const company = String(p.company ?? "your team").trim();
    const skills = cleanSkills(p.skills || []).slice(0, 3);
    const proof = String(p.proof ?? "").trim();
    const skillLine = skills.length ? skills.join(", ") : "building useful software";
    const lines = [
      `Hi, I am ${name}. I saw the ${role} role at ${company} and it looks close to the work I want to do.`,
      `My strong areas are ${skillLine}.`
    ];
    if (proof) lines.push(proof.replace(/\.+$/, "") + ".");
    lines.push("Can we have a short chat this week?");
    const intro = lines.join(" ");
    return { intro, word_count: intro.split(/\s+/).filter(Boolean).length };
  }

  const api = {
    FALLBACK_JOBS,
    SYNONYMS,
    cleanSkill,
    cleanSkills,
    cleanSkillsWithAliases,
    scoreJob,
    matchJobs,
    checkFit,
    draftIntro
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = api;
  }
  root.WerkkMirror = api;
})(typeof window !== "undefined" ? window : globalThis);
