# AgentJ — Side Project Spec
## A lightweight local agent gateway for university faculty

**Status:** In active build (Sprints 0–2 complete; Sprint 3 designed)  
**Type:** Side project — not part of AI 201 course build  
**Origin:** Identified gap between Antigravity (too IDE-like) and OpenClaw (too complex/insecure) for non-technical faculty who want to run Make-AI-Agents specs simply and optionally on a schedule  
**Revisit trigger:** After AI 201 pilot — build based on observed faculty friction, not assumed friction

> **Canonical positioning:** This document is the original side-project spec from before the build started. For the current "what is AgentJ, what is it not, and how does it relate to the other tools" picture, read [`ecosystem.md`](ecosystem.md) — that's the source of truth now. Antigravity builds, AgentJ runs, the Make-AI-Agents library distributes.

---

## The problem it solves

Faculty completing AI 201 have working agent specs (`.md` + `.json`). Running them requires opening Antigravity, invoking the spec, reviewing output. That's fine for a developer. For a history professor it feels like opening a cockpit to send a text message.

The gap: a simple interface that feels like a tool, not an IDE. Drop in your spec, type your task, run it. Optionally, have it run automatically on a schedule.

No tool in this space hits the right point on the simplicity/capability tradeoff for a university faculty context:

| Tool | Problem for faculty |
|---|---|
| Antigravity | IDE — feels like a developer tool, not a faculty tool |
| OpenClaw | Too complex, security surface unacceptable for institutional use, 12% malware in skills registry |
| n8n | Requires server infrastructure, IT involvement, AI 301 territory |
| Microsoft Copilot Studio | Right direction but behind Microsoft licensing wall, Canvas integration not native |
| Raw Python script | Requires terminal, no UI, human-in-the-loop is broken in automation |

---

## What it is

A minimal local web application — or optionally a BYUI-hosted web app — that:

1. Reads agent specs from a folder (`/agents/`)
2. Provides a simple browser UI to select an agent, provide input, and run it
3. Calls a configurable AI API (Gemini, Claude, or local Ollama model) using the spec as the system prompt
4. Returns and displays output
5. Optionally runs agents on a cron schedule and saves output to a file or folder

**It is not:**
- A persistent AI personality or "employee"
- A multi-channel messaging gateway
- A skills marketplace
- A sub-agent orchestrator
- A replacement for n8n

**It is:**
- A thin wrapper that makes running Make-AI-Agents specs feel like using a web app
- A mini gateway — model-agnostic, spec-agnostic, no vendor lock-in
- A bridge between "I built a spec in AI 201" and "I run it regularly without thinking about it"

---

## Core concept: the spec IS the configuration

No new config format needed. Faculty already have `.md` + `.json` files from AI 201. AgentJ reads those directly:

```
make_agent.md   → system prompt (the agent's instructions)
make_agent.json → structured config (primary_data, io_contract, parameters)
```

The runner extracts:
- `agent_name` from JSON metadata
- `system_prompt` from the MD file (full content)
- `temperature`, `max_tokens` from JSON parameters
- `io_contract` for input/output labeling in the UI

Faculty drop their spec folder into `/agents/` and it appears in the UI automatically. Zero additional configuration.

---

## UI — what faculty actually see

**Main screen:**
```
┌─────────────────────────────────────────┐
│  AgentJ                            │
│                                         │
│  Select agent:  [Grading Feedback  ▼]   │
│                                         │
│  Input:                                 │
│  ┌─────────────────────────────────┐    │
│  │ Paste student submission here   │    │
│  │ or drag and drop a file         │    │
│  └─────────────────────────────────┘    │
│                                         │
│  [ Run agent ]         [ Schedule ▼ ]   │
│                                         │
│  Output:                                │
│  ┌─────────────────────────────────┐    │
│  │                                 │    │
│  │                                 │    │
│  └─────────────────────────────────┘    │
│                                         │
│  [ Copy ]  [ Save to file ]             │
└─────────────────────────────────────────┘
```

That's the whole interface. No nodes. No channels. No personality configuration. A faculty member who has never seen it before should be able to use it in 30 seconds.

**Schedule panel (simple):**
```
Run this agent automatically:
○ Manually only
● Every week on:  [Monday ▼]  at  [07:00]
○ Every day at:   [07:00]
○ Custom (cron expression)

Input for scheduled runs: [path to input file or Canvas API call]
Output: save to [/outputs/grading_feedback/]

[ Save schedule ]
```

---

## Technical architecture

Intentionally minimal. This is not a complex system.

```
agentj/
  ├── agents/                    ← faculty drop spec folders here
  │   ├── grading_feedback/
  │   │   ├── grading_feedback.md
  │   │   └── grading_feedback.json
  │   └── canvas_pulse/
  │       ├── canvas_pulse.md
  │       └── canvas_pulse.json
  ├── outputs/                   ← scheduled run outputs saved here
  ├── schedules/
  │   └── schedules.json         ← cron config, written by UI
  ├── app.py                     ← Flask web server + UI
  ├── runner.py                  ← spec loader + AI API caller
  ├── scheduler.py               ← cron job manager (APScheduler)
  ├── config.json                ← AI provider + API key config
  └── requirements.txt
```

### runner.py — the core logic

```python
import anthropic
import google.generativeai as genai
from pathlib import Path
import json

def load_spec(agent_folder):
    md_files  = list(Path(agent_folder).glob("*.md"))
    json_files = list(Path(agent_folder).glob("*.json"))
    
    system_prompt = md_files[0].read_text() if md_files else ""
    config = json.loads(json_files[0].read_text()) if json_files else {}
    
    return system_prompt, config

def run_agent(agent_name, user_input, provider="gemini"):
    spec_path = Path(f"agents/{agent_name}")
    system_prompt, config = load_spec(spec_path)
    
    params = config.get("implementation", {}).get("llm_agent", {}).get("parameters", {})
    temperature = params.get("temperature", 0.3)
    max_tokens  = params.get("max_tokens", 2000)
    
    if provider == "gemini":
        model = genai.GenerativeModel(
            model_name="gemini-2.0-flash",
            system_instruction=system_prompt
        )
        response = model.generate_content(user_input)
        return response.text
    
    elif provider == "claude":
        client = anthropic.Anthropic()
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_input}]
        )
        return response.content[0].text
    
    elif provider == "ollama":
        # local model via Ollama API
        import requests
        r = requests.post("http://localhost:11434/api/generate", json={
            "model": config.get("model", "llama3"),
            "system": system_prompt,
            "prompt": user_input,
            "stream": False
        })
        return r.json()["response"]
```

### scheduler.py — cron without the complexity

```python
from apscheduler.schedulers.background import BackgroundScheduler
import json
from runner import run_agent
from pathlib import Path

scheduler = BackgroundScheduler()

def load_schedules():
    schedules_file = Path("schedules/schedules.json")
    if not schedules_file.exists():
        return []
    return json.loads(schedules_file.read_text())

def run_scheduled_agent(agent_name, input_source, output_folder, provider):
    # read input (file path or static text)
    if Path(input_source).exists():
        user_input = Path(input_source).read_text()
    else:
        user_input = input_source
    
    output = run_agent(agent_name, user_input, provider)
    
    # save output
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M")
    out_path = Path(output_folder) / f"{agent_name}_{timestamp}.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(output)

def init_scheduler():
    for schedule in load_schedules():
        scheduler.add_job(
            run_scheduled_agent,
            "cron",
            day_of_week=schedule.get("day", "mon"),
            hour=schedule.get("hour", 7),
            minute=schedule.get("minute", 0),
            args=[
                schedule["agent_name"],
                schedule["input_source"],
                schedule["output_folder"],
                schedule.get("provider", "gemini")
            ]
        )
    scheduler.start()
```

---

## The "brain agnostic" design

This is intentional and important. The AI provider is just a config setting:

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

For BYUI: default to Gemini (institutional contract).  
For a privacy-sensitive faculty member: switch to Ollama local.  
For a faculty member with a Claude subscription: switch to Claude.  
The spec files don't change. Only the brain changes.

This is the "open as far as the brain goes" requirement — satisfied by making the provider a swappable config, not a hard dependency.

---

## University hosting model

The cleanest deployment for BYUI isn't local install — it's a single hosted instance:

```
BYUI IT runs AgentJ on a small server
Faculty log in with their BYUI credentials (SSO)
Each faculty member has their own /agents/ folder
Schedules run server-side — no machine needs to be on
Output folders are accessible via web UI
```

This solves the "machine must be on" cron problem without n8n's complexity. A Flask app with SQLite for schedule storage and folder-per-user isolation is enough for a university pilot. Nothing exotic.

**Faculty experience:**
1. Log in to agentj.byui.edu
2. Upload their spec files from AI 201
3. Run agents via the web UI
4. Set schedules — Monday 7am for weekly pulse, start of semester for announcement batch
5. Check outputs folder when ready

---

## What makes this different from OpenClaw

| Dimension | OpenClaw | AgentJ |
|---|---|---|
| Interface | Messaging apps (WhatsApp, Telegram) | Simple web UI |
| Personality | soul.md, identity.md, memory | None — it's a tool, not a person |
| Skills marketplace | 33k+ skills, 12% malware | No marketplace — specs only |
| Sub-agents | Yes — complex orchestration | No — one spec per run |
| Local file/bash access | Yes — full system access | Read input files, write output files only |
| Security surface | Large — gateway, channels, skills | Minimal — web UI + AI API calls |
| Install complexity | High — Node.js, gateway, channels | Low — Python + pip install |
| For institutions | Risky | Designed for it |
| Spec format | soul.md / identity.md (OpenClaw specific) | Make-AI-Agents .md + .json (already built) |

---

## What makes this different from n8n

| Dimension | n8n | AgentJ |
|---|---|---|
| Primary use | Visual workflow pipelines | Running agent specs |
| Scheduling | Yes — always on | Yes — same capability |
| Human-in-the-loop | Wait node → email link | Run button in web UI |
| Canvas API integration | Native HTTP nodes | Possible via spec design |
| Visual workflow builder | Yes | No — specs define behavior |
| Multi-step pipelines | Yes | No — single spec per run |
| Appropriate for | AI 301 | Faculty who completed AI 201 |
| Setup | Medium (server) | Low (Python web app) |

AgentJ is not a replacement for n8n. It's what faculty use before they need n8n — when they want to run their specs simply and occasionally on a schedule, without building pipelines.

---

## Build estimate

This is genuinely a small project for someone comfortable with Python web development.

| Component | Effort |
|---|---|
| `runner.py` — spec loader + AI API calls | 1–2 days |
| `app.py` — Flask UI with agent selector + output display | 2–3 days |
| `scheduler.py` — APScheduler cron integration | 1 day |
| Simple HTML/CSS UI | 1–2 days |
| Config + install documentation | 1 day |
| BYUI SSO integration (if hosted) | 2–3 days (IT involvement) |
| **Total MVP** | **~1–2 weeks** |

This is a weekend project for a developer. It is not a startup. It is packaging for tools that already exist.

---

## Open questions to resolve before building

- [ ] Does AI 201 pilot surface actual demand for this? (Build after pilot, not before)
- [ ] Is BYUI IT willing to host a simple Flask app? Or does each faculty member run locally?
- [ ] If local: Windows support needed? (Flask runs on Windows but cron via APScheduler behaves differently)
- [ ] If hosted: what's the auth story? BYUI SSO, or simple username/password?
- [ ] Canvas API write operations — should the runner ever POST to Canvas, or only read?
- [ ] Does this need to live in the Make-AI-Agents repo as a companion tool, or its own repo?
- [ ] Name: AgentJ is a working name — something more faculty-friendly for a BYUI context?

---

## Relationship to the course program

```
AI 101  →  learn to prompt
AI 201  →  build agent specs in Antigravity
             ↓ friction: "I don't want to open an IDE every time"
AgentJ  →  run those same specs from a simple web UI + schedule them
             ↓ friction: "I want this to run even when my machine is off"
AI 301  →  n8n for always-on, institutionally-managed pipelines
```

AgentJ fills the gap between AI 201 and AI 301. It's the tool that makes AI 201 graduates feel like they have a working system, not just a set of spec files.

---

## Build trigger

**Do not build this before the AI 201 pilot.** After week 7 of the first pilot cohort, ask:
- How often did faculty open Antigravity just to run their agent?
- Did anyone express frustration with the manual invocation step?
- Did anyone ask "can this run automatically?"

If the answer to any of those is yes from more than a few faculty — build it. If they're satisfied with Antigravity — this project stays parked. The spec format is already right. The runner is just packaging, and packaging should follow validated need, not assumed need.
