# AgentJ

A lightweight local agent runner for [Make-AI-Agents](https://github.com/chaz-clark/Make-AI-Agents) specs — drop a `.md`+`.json` pair into `agents/`, click run, optionally schedule it.

## Project Purpose

**This is**:
- A Flask web UI that loads Make-AI-Agents spec files and runs them against a configurable AI provider (Gemini, Claude, or local Ollama)
- A cron scheduler — agents run unattended, output lands in `outputs/<agent>/<timestamp>.md`, every run is recorded in `outputs/runs.json`
- Brain-agnostic — swap providers in `config.json` without changing a single spec file
- Local-first by design: filesystem-only, no database, no daemon, no cloud; FERPA-friendly when paired with Ollama
- The **runner** half of the Library → Antigravity → AgentJ ecosystem (see `ecosystem.md` for the full picture)

**This is NOT**:
- A spec builder — agents are built in Antigravity / Claude Code / any agentic CLI, then deployed here
- A chatbot — no conversation history, no memory between runs
- A sub-agent orchestrator — one spec per run
- A pipeline tool like n8n, a skills marketplace like OpenClaw, or a managed agents platform like Multica

**Audience**: Non-technical faculty, department admins, HR managers, and IT teams who want to run Make-AI-Agents specs without developer tooling. Open source — any organization using the spec format is a target user; the BYUI/AI 201 origin is the story, not the scope.

## Structure

```
agentj/
├── AGENTS.md                                 # this file — project context for any agentic dev tool
├── README.md                                 # user-facing setup guide
├── agentj.md                                 # original pre-build side-project spec (still useful as origin)
├── architecture.md                           # component contracts (dispatch pattern, run log, output router)
├── ecosystem.md                              # canonical Library → Antigravity → AgentJ positioning
├── project.md                                # sprint plan, post-Sprint-3 polish, post-MVP backlog
├── agentj_viability.md                       # competitive landscape, strategic positioning
├── config.json                               # provider routing (Gemini / Claude / Ollama)
├── pyproject.toml / uv.lock                  # Python deps via uv (NOT pip)
├── runner.py                                 # stateless core: load spec → call AI → return string
├── dispatch.py                               # single entry point; routes output; writes audit log
├── scheduler.py                              # APScheduler cron integration
├── app.py                                    # Flask routes + provider auto-detect
├── agents/                                   # spec folders — each subfolder is one runnable agent
│   ├── example_agent/                        # minimal smoke-test spec (intentionally not full Tier 1)
│   └── email_rewriter/                       # Tier 1 Make-AI-Agents spec used for Sprint 2 testing
├── templates/index.html                      # single-page UI
├── static/style.css                          # minimal CSS, no framework
├── handoffs/                                 # canonical record of cross-repo handoffs authored or received here
├── outputs/                                  # run outputs + runs.json audit log (gitignored, .gitkeep tracked)
└── schedules/                                # schedules.json runtime data (gitignored)
```

Sibling repos cloned locally for reference (gitignored): `Make-AI-Agents/`, `handoff/`, `gh-issues-agent/`.

## Working Style

This project follows the behavioral discipline defined in `Make-AI-Agents/knowledge/behavioral_discipline.md` — the discipline file lives inside the `Make-AI-Agents/` clone at this repo's root (gitignored per the clone+gitignore convention noted in Project-specific rules below). To refresh the discipline: `cd Make-AI-Agents && git pull`. **Read that file before doing non-trivial work in this repo.**

For model-selection decisions (which brain to point an agent at), read [`knowledge/slm_right_sizing.md`](knowledge/slm_right_sizing.md) — it captures the NVIDIA "SLMs are the future of agentic AI" thesis (Belcak et al. 2025) and Andrew Ng's "workflow dwarfs model size" finding, synthesized into a concrete decision rule for AgentJ. The deliberate counterweight is [`knowledge/llm_first_agent_engineering.md`](knowledge/llm_first_agent_engineering.md) — the LangChain perspective (Lance Martin, Harrison Chase) that argues for stripping out workflow scaffolding and trusting the LLM more directly. Both files cross-link; read either one fully and follow the link.

The four no-override principles — **P-001 Read Before Claiming, P-003 Stop on Defect, P-007 Pull Don't Push, P-010 Respect Intent** — apply unconditionally; the other six (P-002, P-004, P-005, P-006, P-008, P-009) have documented override conditions in the discipline file.

**Project-specific rules (settled architecture decisions — do not re-open):**

- **Brain-agnostic** — provider is a config swap. Specs never change because the brain changes.
- **Read input files + write output files only** — no bash execution, no browser control. Institutional security boundary.
- **Filesystem only for MVP** — no database. SQLite later if it earns its place.
- **Flask not FastAPI; plain HTML not React** — readability for faculty/IT > developer ergonomics.
- **APScheduler not system cron** — cross-platform, in-process, no external service.
- **No personality, no skills marketplace, no sub-agent orchestration** — AgentJ is a tool, not a teammate.
- **Comment Python source thoroughly** — audience is faculty/IT, not just devs.
- **Default port 8765** — avoids macOS AirPlay (5000) and contested dev ports (3000/4000/8000/8080/8888). Override with `PORT` env var.
- **Build elsewhere, run here** — Antigravity builds specs, AgentJ runs them. Adding a builder UI re-opens settled scope.
- **Use `uv`, not pip** — repo is uv-based; commit `uv.lock`; ignore `__pycache__/`.

**Build-order discipline:** `runner.py` → `dispatch.py` → `app.py` → `templates/` → `scheduler.py` → schedule UI. Don't skip ahead. If an idea surfaces mid-session that isn't on the plan, it goes in `project.md`'s backlog, not in code. *Stay on the Mark I.*

## Toyota Quality Loop

Every task must complete the quality loop: **Prevent → Detect → Verify**.

### 1. Genchi Gembutsu (現地現物) - Go and See

**Don't assume, verify with real data:**
- Test with REAL user data, not synthetic fixtures
- When uncertain about format, examine actual files
- Verify in real environment, don't trust docs alone
- Read actual code before claiming understanding

**Behavioral trigger**: When you say "probably" or "should" → STOP and verify

### 2. Jidoka (自働化) - Built-in Quality / Stop on Defect

**Build quality in, stop when defect detected:**
- Write tests WITH code, not after
- Red tests block progress - fix immediately, don't defer
- Validation runs automatically (not manual step)
- Can't merge/export with errors (blocked by design)

**Behavioral trigger**: When you want to say "we'll fix this later" → STOP and fix now

**Aligns with**: P-003 Stop on Defect

### 3. Poka-yoke (ポカヨケ) - Mistake-Proofing

**Design so mistakes can't happen:**
- Automate validation (no manual steps)
- Use pre-commit hooks to catch errors
- Type hints catch errors at write-time
- Block operations that would create defects

**Behavioral trigger**: When manual verification required → Design it out

---

**The Quality Loop in action:**

When you find a defect:
1. **Fix it** (Jidoka - stop and correct)
2. **Verify the fix** (Genchi Gembutsu - test with real data)
3. **Prevent recurrence** (Poka-yoke - add automated check)

## Active Context

_Last updated: 2026-05-14_

**Recently shipped (commits `ba9bd36`, `762de6a`, `c7d2d3b`, `99da42f`):**
- **Sprint 0** — `runner.py` + `config.json`, CLI smoke test against Ollama
- **Sprint 1** — `dispatch.py`, `app.py`, `templates/index.html`, `static/style.css` — manual run path through web UI
- **Sprint 2** — `scheduler.py` (APScheduler), cron output routing, schedule UI + endpoints. Tested end-to-end (3 cron fires, output files written, audit log entries match)
- **AGENTS.md migration** — `CLAUDE.md` → `AGENTS.md`, rationale captured in user-level `~/.claude/CLAUDE.md`
- **Polish** — provider auto-detect (Ollama ping + env-var checks), `HANDOFF_*` filename convention (borrowed from Multica), sibling repos (`Make-AI-Agents/`, `handoff/`, `gh-issues-agent/`) cloned and gitignored
- **Sprint 3a — Spec-driven file/folder I/O (manual run path)** — `dispatch.py` now reads `io_contract.inputs[0].type` and branches: `string` (legacy), `file` (read one file → run once → write `<basename>.md`), `folder` (list files matching `file_filter` → run once per file → per-file outputs under `outputs/<agent>/<timestamp>/`). One bad file in a folder run doesn't abort the batch. New `read_io_contract()` and `preview()` helpers in `dispatch.py`; new `GET /agents/<id>/io_contract` and `POST /preview` routes in `app.py`; `templates/index.html` swaps input controls based on the contract and shows a confirm dialog before folder runs. `runner.py` was not touched — security boundary preserved. Smoke-tested end-to-end through Ollama (2-file folder run wrote 2 outputs correctly). Knowledge folder (`slm_right_sizing.md` + `llm_first_agent_engineering.md`) seeded alongside the build. Default Ollama model swapped to `qwen2.5:7b-instruct` (SLM band per the right-sizing knowledge file). Manual walkthrough captured in `walkthrough_readme.md`; two walkthrough-discovered UI bugs fixed (input-path width + clear-stale-output ordering).
- **AGENTS.md v3.6 refresh** — Working Style discipline pointer rewritten to resolve via the `Make-AI-Agents/` clone (condition (b)); Migration Notes section dropped (both items resolved); new Knowledge Index section added; audit-trail handoff kept at `handoffs/2026-05-13_AGENTS_md_v3.6_refresh.md`.

**Next likely:**
- **Code Sprint 3b** — same spec-driven controls inside the schedule form. `schedules.json` gains `input_mode` (`string`/`file`/`folder`), `input_path`, `output_path`. Cron-fired folder runs reuse the Sprint 3a dispatch path so per-file outputs land under `outputs/<agent>/<ts>/` on every fire. Schedule UI renders the textarea/file-path/folder-path control based on the selected agent's `io_contract`.
- **Sprint 3c** — auto-suggest spec fix for legacy specs that look folder-shaped but declare `string` (deterministic templated edit, no LLM call)
- **Sprint 3d** — trust UX (per-file output paths in run log; UI shows source + destination + file count before every batch)
- SSE progress streaming for batch folder runs (post-Sprint 3 polish list — most visible UX gap once 3a/3b ship)
- **Sprint 4** — QC + Deploy: drop `make_agent_qc` spec into `agents/` so users can validate specs in the UI, then add a Deploy button (deterministic Python script, not an agent) that moves validated specs from `outputs/` into `agents/`

**Ecosystem-level open work:**
- Make-AI-Agents has a parallel TODO for the deployable-agent convention so its specs drop directly into `agents/` without restructuring
- The **Library** tier is post-MVP; tracked in `ecosystem.md`

## Knowledge Index

| Topic | File | When to load (trigger summary) |
|---|---|---|
| Right-sizing the brain — SLM vs LLM decision rule | `knowledge/slm_right_sizing.md` | When deciding which provider/model an agent targets, reviewing whether an existing spec is over-modeled, or scoping a new spec's tasks against the NVIDIA SLM-suitable list (tool calling, structured extraction, templated generation, classification/rewriting/summarization). |
| LLM-first counter-perspective — strip workflow, trust the model | `knowledge/llm_first_agent_engineering.md` | When weighing whether AgentJ should add workflow scaffolding (orchestration, decomposition layers, rigid step pipelines) vs trusting a single LLM call with tools — any moment the temptation is to "structure the agent's reasoning for it." Read alongside `slm_right_sizing.md` before settling architectural calls. |

## Existing Tooling

Before adding new code or scripts, check whether one of these already covers the operation.

| Tool / File | Purpose | When to use |
|---|---|---|
| `runner.py` | Stateless agent runner — `run_agent(name, input, provider)` returns a string | The core. Anything that runs an agent goes through this. |
| `dispatch.py` | Single trigger entry point — calls `run_agent`, routes output, appends to `outputs/runs.json` | Anything calling `run_agent` from outside should call `dispatch` instead, never `run_agent` directly |
| `scheduler.py` | APScheduler `BackgroundScheduler`; persists schedules to `schedules/schedules.json`; staggers simultaneous jobs by 3s | Adding/removing recurring runs; reads on app startup |
| `app.py` | Flask routes (`/`, `/agents`, `/run`, `/schedules`) + `_provider_status` (Ollama ping, env-var check) | HTTP API surface and UI rendering |
| `agents/<name>/<name>.md` + `.json` | Make-AI-Agents Tier 1+ spec format — `.md` is the system prompt verbatim, `.json` provides metadata + parameters + `io_contract` | One subfolder per agent; appears in dropdown via `_metadata.agent_details.agent_name` |
| `config.json` | Provider routing — model + API-key env-var name per provider | Change which AI brain runs an agent. Never put keys here. |
| `.env` (gitignored) | API keys: `GEMINI_API_KEY`, `ANTHROPIC_API_KEY` | Ollama needs no key. Copy `example.env` to start. |
| `outputs/runs.json` | Append-only audit log of every run (manual + cron) | Verify a scheduled run actually fired |
| `Make-AI-Agents/` (sibling clone, gitignored) | Reference for the spec format, `make_agent` and `make_agent_qc` skills | When building or QC'ing a spec destined for AgentJ |

**Smoke test:** `uv run python runner.py example_agent "What is 2 + 2?"` — bypasses the UI and exercises the runner core against the default provider.

**Web UI:** `uv run python app.py` then http://localhost:8765 — port 8765 avoids macOS AirPlay (5000) and contested dev ports; override with the `PORT` env var.

## Domain Terms

| Term | Definition |
|---|---|
| **Spec** | A Make-AI-Agents `.md` + `.json` pair living in `agents/<name>/`. The `.md` is the system prompt verbatim; the `.json` carries `_metadata`, `implementation.llm_agent.parameters`, and the `io_contract`. |
| **`io_contract`** | The Make-AI-Agents JSON section declaring an agent's inputs and outputs by type (`string`, `file`, `folder`). Sprint 3 uses this to render matching UI controls. |
| **Trigger** | Why a run happened — `manual` (web UI) or `cron` (schedule). `dispatch.py` routes output differently per trigger; both write to the audit log. |
| **Brain-agnostic** | Architectural principle that the AI provider is a config swap — same spec runs on Ollama, Gemini, or Claude with no edits. |
| **Library → Antigravity → AgentJ** | The three-tier ecosystem: specs are distributed via library, optionally tweaked in Antigravity, run in AgentJ. See `ecosystem.md`. |
| **HANDOFF_** | Filename prefix for cross-repo coordination documents authored in one repo and dropped into another for execution. The convention is being formalized in the standalone `handoff` repo. |
| **Stagger seconds** | When multiple schedules share an identical cron expression, AgentJ offsets each by 3 seconds (`0, 3, 6, …`) so simultaneous AI provider calls don't pile up. |

---

_AGENTS.md originally regenerated 2026-04-30 using `make_AGENTS.md` v1.0 from Make-AI-Agents; refreshed 2026-05-13 to v3.6 conformance (Working Style pointer rewrite, Migration Notes drop, Knowledge Index add) per the handoff in `handoffs/2026-05-13_AGENTS_md_v3.6_refresh.md`. Maintenance: update Active Context after major shipped work or sprint completions; refresh other sections only when the underlying truth changes._
