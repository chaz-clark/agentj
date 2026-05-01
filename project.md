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

### Sprint 1 — Manual Run Path ✓ COMPLETE
**Definition of done:** non-technical user runs an agent in a browser

- `dispatch.py` — normalizes `{agent_name, input, context}`, calls `run_agent()`, routes output back to caller
- `app.py` — Flask, `/agents` list endpoint + `/run` endpoint, calls `dispatch()` not `runner.py`
- `templates/index.html` + `static/style.css` — agent dropdown, input textarea, run button, output display
- `outputs/runs.json` — run log entry on every execution (timestamp, agent, trigger, success)

---

### Sprint 2 — Scheduling ✓ COMPLETE
**Definition of done:** agent runs unattended, output is waiting

- `scheduler.py` — APScheduler, reads `schedules/schedules.json`, calls `dispatch()` not `runner.py`, staggers simultaneous jobs
- Schedule UI — add to `index.html`: manual/weekly/daily/custom picker, input source, output folder
- Output router update — `dispatch()` writes to `/outputs/<agent>/<agent>_<timestamp>.md` for cron-triggered runs

---

### Sprint 3 — Spec-Driven File I/O
**Definition of done:** non-technical user points an agent at a folder, gets per-file outputs in another folder, on demand or on a schedule — with the agent's spec declaring what kind of I/O it expects

**Why this is the right Sprint 3:** Without folder I/O, AgentJ's only differentiator over `claude.ai` is scheduling — and copy/paste alone isn't enough reason for faculty to pick it. With folder I/O, AgentJ becomes "process my batch of student work locally on a schedule," which is genuinely distinctive. This does NOT violate the security framing in AGENTS.md ("read input files + write output files only") — it implements it. The agent never gets autonomous file access; the user explicitly hands it a folder.

**Architectural anchor:** the agent's `io_contract` declares what it needs; the user supplies actual values; AgentJ renders the right UI control for each declared type. Paths are never hardcoded into specs — that breaks portability. Schedules persist user path choices so repeat runs are zero-effort.

#### Sprint 3a — AgentJ reads `io_contract` and renders matching controls
- Read `io_contract.inputs[0].type` from the agent's JSON when the user selects an agent
  - `string` → textarea (current behavior, default)
  - `file` → file path input + label from `io_contract.inputs[0].format`
  - `folder` → folder path input + label from `io_contract.inputs[0].format`
- Read `io_contract.outputs[0].type` similarly to determine output destination control
- Default output destination always under `outputs/<agent_name>/<timestamp>/` unless overridden
- Confirmation step before batch run: show file count + source folder + destination folder
- `dispatch.py`: when type=`folder`, list files, call `run_agent` once per file, write each output to destination

#### Sprint 3b — Same spec-driven controls on schedules
- Schedule form gains the same input/output controls (rendered based on the selected agent's `io_contract`)
- `schedules.json` adds `input_mode` (string/file/folder), `input_path`, `output_path`
- Scheduled folder runs write per-file outputs to the destination on each fire

#### Sprint 3c — Auto-suggest spec fix for legacy/unflagged agents
- When an agent's spec lacks an `io_contract.inputs[0].type` (or has `string` but the system prompt suggests folder usage), AgentJ scans the `.md` system prompt for folder/file keywords (e.g. "files", "submissions", "documents", "batch", "each one")
- If matched, AgentJ shows an inline suggestion: *"This agent appears to work on files but isn't declared as folder type. Want to update its spec?"*
- "Yes" triggers a **deterministic Python script** (not an agent) that:
  - Adds `type: "folder"` to `io_contract.inputs[0]`
  - Inserts per-file invocation language at the top of the system prompt MD
  - Writes the updated spec back to `agents/<name>/`
  - Reloads the dropdown so the new controls appear
- The script does NOT call an LLM — it's a templated edit
- This pattern preserves the architecture rule: agents reason, scripts do deterministic operations

#### Sprint 3d — Trust UX
- Output destination defaults are always under AgentJ's `outputs/` tree unless explicitly overridden
- UI shows exact folder paths that will be read and written, with file count, before running
- Run log records `input_path`, `output_path`, and per-file output files for every batch run

#### Sprint 3 deliverable to the Make-AI-Agents repo ✓ LANDED 2026-04-30
The build-side counterpart of this sprint lives in your other repo. The handoff in [`HANDOFF_make_ai_agents_folder_io.md`](HANDOFF_make_ai_agents_folder_io.md) has been applied upstream:
- `make_agent.json` — `io_contract.inputs[].type` accepts `string|file|folder|<other>`; new optional `file_filter` field for folder-mode glob patterns
- `make_agent_qc.json` — new `io_contract_consistency` quality dimension (weight 0.10) flags missing per-file/single-file invocation language when type is `file` or `folder`
- The handoff's proposed `rule_id 11` was renumbered to `16` in QC to avoid collision with v1.3 additions made independently in Make-AI-Agents — internal to that repo, transparent to AgentJ
- Quality Dimensions count in `make_agent_qc.md` is now 15

Sprint 3a is unblocked: AgentJ can now rely on the spec to declare its I/O type rather than inferring it.

**Constraint:** `runner.py` does not change. It stays text-in/text-out. All file I/O happens in `dispatch.py`. The agent itself never gets tool/file access. This keeps the security boundary in AGENTS.md intact.

---

### Sprint 4 — Agent Lifecycle (QC → Deploy)
**Definition of done:** user takes a spec built elsewhere (e.g. Claude Code with Make-AI-Agents), validates it in AgentJ, and deploys it to `agents/` without touching the filesystem

- `setup.py` — onboarding script: clones Make-AI-Agents into local dir, pulls Ollama model, copies `example.env` to `.env`, creates required folders
- Drop `make_agent_qc` spec from Make-AI-Agents into `agents/` at setup time so users can QC inside AgentJ
- User pastes (or uploads via Sprint 3 file input) a spec's `.md` + `.json` → runs `make_agent_qc` → gets a QC report
- "Deploy Agent" button — Python script writes validated `.md` + `.json` into `agents/<name>/`, new agent appears in dropdown
- **Note:** the *building* step (`make_agent`) is intentionally NOT in AgentJ — it requires agentic tool use that AgentJ deliberately doesn't have. Faculty build specs in Claude Code or any agentic CLI, then bring them to AgentJ to QC, deploy, and run.

**Boundary:** agents do reasoning (QC). Scripts do deterministic operations (move files). Keep that boundary clean.

---

## Post-Sprint 3 Polish (circle back after MVP)

Things that don't block any sprint but need attention before public release:

- [ ] FERPA note in UI provider selector and README — free tier Gemini OK for building/testing, not for student data
- [ ] SLM output formatting — llama3.2 ignores "output only" instructions; document as known limitation, test with Gemini/Claude
- [ ] Web UI testing notes — explicitly state input must be a meaningful prompt, not "test"
- [ ] README setup instructions — cover uv, Ollama install, model pull, .env setup end to end
- [ ] QC the email_rewriter spec against make_agent_qc once Sprint 3 pipeline is live
- [ ] QC the example_agent spec or replace it with something spec-compliant
- [ ] Logging — file-based app log (Flask + scheduler errors with stack traces), log rotation, structured format, and a UI tab to view recent logs alongside `outputs/runs.json`
- [ ] SSE progress streaming for batch folder runs — when an agent processes a folder of N files, stream "Processing 4 of 30…" updates to the UI so it doesn't appear hung. Inspired by Multica's WebSocket pattern; SSE is enough for our scope (one-way server → client). Build alongside Sprint 3a folder-mode dispatch.

---

## Post-MVP Backlog

Everything below goes in the backlog — do not touch during sprints.

**University / education specific:**
- [ ] Canvas API read integration — pull submissions directly
- [ ] Canvas API write integration — post feedback directly
- [ ] BYUI SSO / institutional SSO authentication for hosted deployment

**General open source:**
- [ ] Texting via app (Twilio/Signal — model after OpenClaw's messaging gateway pattern)
- [ ] Native folder picker via PyWebView/Electron — replace paste-a-path with a real OS folder dialog
- [ ] Settings tab in UI (Settings → Providers, Settings → Schedules, Settings → Library) once the single-page UI gets crowded — pattern borrowed from Multica
- [ ] Subtree the [`handoff` repo](https://github.com/chaz-clark/handoff) into AgentJ once it stabilizes; reference the convention from AGENTS.md
- [ ] Build `chaz-template` GitHub template repo with starter `AGENTS.md`, `handoffs/.gitkeep`, standard `.gitignore`, and `tools/setup-subtrees.sh` (adds `handoff` and `Make-AI-Agents` subtrees in one command). Trigger: when setting up the 3rd or 4th new repo and feeling copy-paste pain. Companion: a small `~/.local/bin/update-subtrees.sh` that pulls subtree updates inside any repo.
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
