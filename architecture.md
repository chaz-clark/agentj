# AgentJ — Architecture

Patterns extracted from OpenClaw (our Anaconda reference) and adapted for AgentJ's lightweight use case.

---

## Core principle

One trigger path. One runner. One output router. Every component crosses into the next through an explicit contract — not a direct import.

```
trigger (web UI / cron / future: SMS, REST)
    ↓
dispatch() — single entry point, normalizes to {agent_name, input, context}
    ↓
runner.run_agent() — stateless, pure, returns a string
    ↓
route(output, context) — decides: display / save to file / future: send SMS
```

---

## Component contracts

### `runner.py`
- Exposes one public function: `run_agent(agent_name, user_input, provider)`
- Stateless — no side effects, no file writes, no global state
- Returns a string or raises an exception
- Nothing imports its internals — only `run_agent()`

### `dispatch.py` (lightweight gateway)
- Single entry point called by both `app.py` and `scheduler.py`
- Normalizes input to `{agent_name, input, context}`
- Context carries trigger type (`manual` / `cron`) and output destination
- Calls `runner.run_agent()`, then passes result to output router

### `app.py`
- Web routes only — no agent logic
- Calls `dispatch()`, not `runner.py` directly
- Handles streaming/polling if run takes >5s (job ID pattern, future)

### `scheduler.py`
- Cron trigger only — no agent logic
- Calls `dispatch()`, not `runner.py` directly
- Staggers jobs firing at the same time (few seconds between them) to avoid simultaneous API calls

### Output router (inside `dispatch.py`)
- Receives `(output_string, context)`
- Context decides destination: return to web UI, write to `/outputs/`, future channels
- Runner never decides where output goes — that's the router's job

---

## Run log

Every execution writes a lightweight entry to `outputs/runs.json`:

```json
{
  "timestamp": "2026-04-01T07:00:00",
  "agent": "grading_feedback",
  "trigger": "cron",
  "provider": "gemini",
  "success": true,
  "output_file": "outputs/grading_feedback/grading_feedback_20260401_0700.md"
}
```

Separate from the output content. Answers: "Did my Monday run actually happen?" for a non-technical user.

---

## Config hierarchy

Resolution order (later overrides earlier):

1. Built-in defaults (temperature: 0.3, max_tokens: 2000)
2. `config.json` — provider + model selection
3. Agent's `.json` — per-agent temperature, max_tokens overrides

Runner applies this order explicitly. No silent fallbacks.

---

## What we deliberately did not take from OpenClaw

| OpenClaw pattern | Why we skipped it |
|---|---|
| WebSocket gateway | We have one UI, not 20 channels — HTTP is sufficient |
| Session lifecycle management | No conversation history by design |
| Device auth / connection auth | Single-user local app for MVP |
| Plugin SDK with versioned contracts | One codebase, no external plugin authors |
| Channel health monitors | No persistent channels to monitor |

OpenClaw's complexity comes from supporting 20+ messaging channels simultaneously with multi-user sessions. AgentJ's simplicity is the product — these patterns are the signal extracted from that complexity, not the complexity itself.

---

## Reference

- OpenClaw source: [github.com/openclaw/openclaw](https://github.com/openclaw/openclaw)
- Key files studied: `src/cron/isolated-agent.ts`, `src/routing/resolve-route.ts`, `src/gateway/server.ts`, `AGENTS.md`
