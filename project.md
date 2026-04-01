# AgentJ — Project

## Dev Sequence

---

### Sprint 0 — The Core ✓ COMPLETE
**Definition of done:** run an agent from CLI

- `config.json` — provider config, Gemini default
- `runner.py` — `load_spec()` + `run_agent()`, stateless, one public function
- CLI smoke test: `python runner.py <agent_name> "<input>"`

Nothing else. No Flask, no UI. If the runner breaks, nothing above it works.

---

### Sprint 1 — Manual Run Path
**Definition of done:** non-technical user runs an agent in a browser

- `dispatch.py` — normalizes `{agent_name, input, context}`, calls `run_agent()`, routes output back to caller
- `app.py` — Flask, `/agents` list endpoint + `/run` endpoint, calls `dispatch()` not `runner.py`
- `templates/index.html` + `static/style.css` — agent dropdown, input textarea, run button, output display
- `outputs/runs.json` — run log entry on every execution (timestamp, agent, trigger, success)

---

### Sprint 2 — Scheduling
**Definition of done:** agent runs unattended, output is waiting

- `scheduler.py` — APScheduler, reads `schedules/schedules.json`, calls `dispatch()` not `runner.py`, staggers simultaneous jobs
- Schedule UI — add to `index.html`: manual/weekly/daily/custom picker, input source, output folder
- Output router update — `dispatch()` writes to `/outputs/<agent>/<agent>_<timestamp>.md` for cron-triggered runs

---

## Post-MVP Backlog

Everything below goes in the backlog — do not touch during sprints.

**University / education specific:**
- [ ] Canvas API read integration — pull submissions directly
- [ ] Canvas API write integration — post feedback directly
- [ ] BYUI SSO / institutional SSO authentication for hosted deployment

**General open source:**
- [ ] Texting via app (Twilio/Signal — model after OpenClaw's messaging gateway pattern)
- [ ] Multi-file batch input — run against 30 documents at once
- [ ] Output history / run log UI with timestamps
- [ ] Email or Slack notification when scheduled run completes
- [ ] Per-agent API key override
- [ ] Docker container for easy self-hosting
- [ ] Multi-user support with isolated agent folders
- [ ] GitHub Actions runner — run agents in CI/CD
- [ ] REST API endpoint — call AgentJ from other tools
- [ ] MCP server wrapper — expose agents as MCP tools
- [ ] Dark mode
- [ ] AgentJ hosted cloud option
