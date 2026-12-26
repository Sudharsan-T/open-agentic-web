"""Show how another agent calls this service. Start app.py first."""

import json
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(task, payload):
    req = urllib.request.Request(
        BASE + "/api/agent",
        data=json.dumps({"task": task, "input": payload}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=5) as response:
        return json.load(response)


if __name__ == "__main__":
    print(json.dumps(call("match_jobs", {"skills": ["python", "agents"],
                                          "location": "Bengaluru"}), indent=2))
