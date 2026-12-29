# Werkk Hiring Agents

**Live demo:** https://open-agentic-web.onrender.com/  
**Static backup mirror:** https://sudharsan-t.github.io/open-agentic-web/  
**Demo script:** [DEMO.md](DEMO.md)

## What it does

A simple hiring service built so both people and AI agents can run the same three tasks on five sample job records:

* Match jobs by skill overlap, location, and role
* Check fit for one role with matched and missing skills
* Draft a short intro using only the facts you give

Every result clearly states that it uses sample data from `data/jobs.json`. There is no live job board, no real employer sending, and no login. Simulated application drafts in the browser assistant stay inside your open tab only.

## What we use

* Python standard library server (`app.py`) with no pip installs and no paid API keys
* Plain HTML, CSS, and JavaScript workbench (`static/`) with the same rules mirrored in `docs/` for GitHub Pages
* Open Agentic Web browser runtime (`runtime/`, Apache 2.0) with Mozilla Otari as the optional bring your own key router for chat
* Automated Python and Node checks (`tests/test_app.py`)

## How to run

```bash
python3 app.py
```

Open `http://127.0.0.1:8000` in your browser.

Call the API directly:

```bash
curl -s -X POST http://127.0.0.1:8000/api/agent \
  -H "Content-Type: application/json" \
  -d '{"task":"match_jobs","input":{"skills":["py","agents"],"location":"Bengaluru"}}'
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## License

Project code uses the MIT license ([LICENSE](LICENSE)). The bundled Open Agentic Web browser runtime uses Apache 2.0 (`static/runtime/LICENSE.txt`).
