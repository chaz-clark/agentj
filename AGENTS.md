# AGENTS.md
## AgentJ — Project Context

Read this before doing anything. This is the source of truth for the project.

This file follows the [AGENTS.md convention](https://agents.md) — a tool-agnostic project context file readable by Claude Code, Cursor, Aider, Antigravity, and any other agentic dev tool that supports it.

---

## What this is

**AgentJ** is a lightweight, open source agent runner. A simple web UI that loads Make-AI-Agents spec files (`.md` + `.json`), runs them against a configurable AI provider (Gemini, Claude, or Ollama), and optionally schedules them via cron.

**Target users:**
- Universities and faculty who want to run agent specs without developer tooling
- Companies who want a simple internal agent runner without OpenClaw's security surface
- Anyone using the Make-AI-Agents spec format who wants scheduled, repeatable agent execution
- IT teams who want something they can host and govern for an entire organization

**The positioning:**
- Simpler than OpenClaw — no personality, no marketplace, no messaging gateway
- Lighter than n8n — no pipeline builder, no server infrastructure required for single-user use
- More structured than running scripts manually — UI, scheduling, output management
- Brain-agnostic — swap AI providers without changing a single spec file

**The name:** Agent J — Men in Black, JARVIS, institutional calm vs OpenClaw chaos. Three layers. Leave it.

---

## Origin

Born from AI 201 course development for BYUI faculty — but designed from the start to be useful for any university, company, or individual who wants to run Make-AI-Agents spec files without OpenClaw's complexity or n8n's infrastructure requirements.

This is an open source project. The BYUI/education context is the origin story, not the scope. Any organization building with the Make-AI-Agents spec pattern is the target user.

**Born from:** `agentj.md` (design rationale + architecture decisions)  
**Architecture contracts:** `architecture.md` (component boundaries, dispatch pattern, run log — follow this when building)  
**Tool ecosystem:** `ecosystem.md` (canonical positioning — Library → Antigravity → AgentJ; what each tier owns and what AgentJ deliberately does NOT do)  
**Sprint plan + backlog:** `project.md`  
**Viability analysis:** `agentj_viability.md` (competitive landscape, shelf life conditions, strategic positioning vs Claude/Gemini/ChatGPT)  
**Cross-repo handoff:** `make_ai_agents_update.md` (changes the Make-AI-Agents repo needs to make so its specs declare folder I/O cleanly for AgentJ to consume)  
**Runs independently of:** the AI 201 course program at BYUI

---

## What it does

1. Reads agent specs from `/agents/` folder — each subfolder is one agent (`.md` + `.json` from Make-AI-Agents format)
2. Provides a simple browser UI — select agent, provide input, run, see output
3. Calls a configurable AI API using the spec as the system prompt
4. Optionally runs agents on a cron schedule, saves output to `/outputs/`
5. Brain-agnostic — swap Gemini, Claude, or Ollama in `config.json`

---

## Repo structure

```
project_agentj/
  ├── AGENTS.md              ← this file
  ├── README.md              ← user-facing setup guide
  ├── config.json            ← AI provider + API key config
  ├── requirements.txt
  ├── app.py                 ← Flask web server + UI routes
  ├── runner.py              ← spec loader + AI API caller (core logic)
  ├── scheduler.py           ← APScheduler cron integration
  ├── agents/                ← faculty drop spec folders here
  │   └── example_agent/
  │       ├── example_agent.md
  │       └── example_agent.json
  ├── outputs/               ← scheduled run outputs saved here
  ├── schedules/
  │   └── schedules.json     ← written by UI, read by scheduler
  ├── templates/
  │   └── index.html         ← main UI template
  └── static/
      └── style.css
```

---

## Tech stack

- **Python** — Flask, APScheduler, Pathlib, Requests
- **AI providers** — google-generativeai, anthropic, ollama (via HTTP)
- **Frontend** — plain HTML + minimal CSS, no framework
- **Scheduling** — APScheduler (cross-platform, no system cron needed)
- **Storage** — filesystem only, no database for MVP

---

## Build order

Build in this sequence — don't skip ahead:

1. `runner.py` — spec loader + AI API call. Test from CLI first. This is the core.
2. `config.json` — provider config. Gemini default.
3. `app.py` — Flask routes. Start with `/run` endpoint only.
4. `templates/index.html` — minimal UI. Agent dropdown + input + run button + output.
5. `scheduler.py` — add cron after the manual run path works perfectly.
6. Schedule UI — add to `index.html` last.

**Scope discipline:** If an idea comes up mid-session that isn't in this list, it goes in `TODO.md`, not in the code. Tony always ends up adding repulsors when he said he was just doing power. Stay on the Mark I.

---

## Spec file format (Make-AI-Agents)

AgentJ reads these directly — no translation needed:

```
agents/
  grading_feedback/
    grading_feedback.md    → becomes the system prompt verbatim
    grading_feedback.json  → supplies temperature, max_tokens, agent_name
```

**From the JSON, extract:**
```python
config["_metadata"]["agent_details"]["agent_name"]     # display name
config["implementation"]["llm_agent"]["parameters"]["temperature"]
config["implementation"]["llm_agent"]["parameters"]["max_tokens"]
```

If a field is missing, use sensible defaults — don't break. Specs may be Tier 1 only (minimal fields).

---

## AI provider config

```json
{
  "default_provider": "gemini",
  "providers": {
    "gemini": {
      "api_key_env": "GEMINI_API_KEY",
      "model": "gemini-2.0-flash"
    },
    "claude": {
      "api_key_env": "ANTHROPIC_API_KEY",
      "model": "claude-sonnet-4-20250514"
    },
    "ollama": {
      "base_url": "http://localhost:11434",
      "model": "llama3"
    }
  }
}
```

API keys are read from environment variables — never hardcoded, never committed. `.env` file for local dev, environment vars for hosted deployment.

---

## Key decisions — do not re-open

| Decision | What | Why |
|---|---|---|
| No personality layer | AgentJ is a tool, not a person | Faculty need reliability, not a chatbot |
| No skills marketplace | Specs only, no external installs | Eliminates OpenClaw's security surface |
| Filesystem only (MVP) | No database | Simplicity — SQLite later if needed |
| APScheduler not system cron | Cross-platform, Python-native | Works on Windows, Mac, Linux without system config |
| Brain-agnostic | Provider is a config swap | BYUI uses Gemini today, may change |
| Read input files + write output files only | No bash execution, no browser control | Institutional security requirement |
| Flask not FastAPI | Simpler for MVP, easier to read | Faculty or IT should be able to understand the code |
| Plain HTML not React | No build step, no node_modules | One less thing to break |

---

## What AgentJ is NOT

- Not OpenClaw — no personality, no messaging channels, no skills marketplace
- Not n8n — no visual pipeline builder, no webhook triggers, no multi-step workflows
- Not a chatbot — no conversation history, no memory between runs
- Not a sub-agent orchestrator — one spec per run
- Not a replacement for Antigravity — that's still where specs are built. **Antigravity builds, AgentJ runs.** See `ecosystem.md` for the full Library → Antigravity → AgentJ picture.

---

## MVP success criteria

A non-technical user — a faculty member, a department admin, an HR manager — can:
1. Drop their spec folder into `/agents/`
2. Open the web UI in a browser
3. Select their agent from a dropdown
4. Paste or upload their input
5. Click run and see output within 30 seconds
6. Optionally set a recurring schedule and have output waiting for them

That's it. That's the whole MVP. Everything else is future.

**The open source goal:** any organization that builds Make-AI-Agents specs should be able to drop them into AgentJ and run them immediately. No configuration beyond API keys. No new spec format to learn.

---

## TODO.md — parking lot for good ideas

When a feature idea comes up that's out of scope for MVP, add it here. Do not add it to the code.

**University / education specific:**
- [ ] Canvas API read integration — pull submissions directly
- [ ] Canvas API write integration — post feedback directly
- [ ] BYUI SSO / institutional SSO authentication for hosted deployment

**General open source:**
- [ ] Multi-file batch input — run against 30 documents at once
- [ ] Output history / run log with timestamps
- [ ] Email or Slack notification when scheduled run completes
- [ ] Per-agent API key override
- [ ] Docker container for easy self-hosting
- [ ] Multi-user support with isolated agent folders
- [ ] GitHub Actions runner — run agents in CI/CD
- [ ] REST API endpoint — call AgentJ from other tools
- [ ] MCP server wrapper — expose agents as MCP tools
- [ ] Dark mode
- [ ] AgentJ hosted cloud option (future — not MVP)

---

## Session startup

When starting a new build session, say:

> "JARVIS, open project_agentj — we're working on [runner.py / app.py / scheduler.py / UI]. Current status: [what's done]. Today's goal: [what we're building]."

That's enough context to get moving without re-reading everything.
