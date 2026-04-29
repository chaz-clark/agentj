# AgentJ — Tool Ecosystem

This document describes how AgentJ fits into a larger three-tier workflow with two adjacent tools. AgentJ is one piece. The full picture is **Library → Antigravity → AgentJ**.

---

## The three-tier picture

```
┌─────────────────────────────────────────────────────────────────────┐
│  TIER 1 — Library (shared agent specs)                              │
│  Public or institutional repository of validated Make-AI-Agents     │
│  specs. Maintained by admins, course designers, or open contributors│
│  Examples: grading_feedback, syllabus_summarizer, email_rewriter    │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ download
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  TIER 2 — Antigravity (optional builder/editor)                     │
│  Conversational, tool-using, agentic CLI. Used to BUILD new specs   │
│  or TWEAK library specs for local needs. Runs make_agent and        │
│  make_agent_qc with full agentic capability.                        │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ export validated spec
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  TIER 3 — AgentJ (runner + scheduler)                               │
│  Lightweight web UI for non-technical users. Runs validated specs   │
│  on demand or on a cron schedule. Reads input folders, writes       │
│  output folders, audits every run. Local-first, FERPA-friendly.     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## What each tier owns

### Tier 1 — Library

**Purpose:** distribution layer for ready-to-run agent specs.

**Lives in:** the [Make-AI-Agents](https://github.com/chaz-clark/Make-AI-Agents) repo (in an `examples/` or `library/` folder, or as a sibling `agentj-library` repo). Not part of AgentJ.

**Maintained by:** admins, course designers, or community contributors. Each spec is QC'd before publishing.

**Format:** the same `.md` + `.json` Make-AI-Agents structure AgentJ runs.

### Tier 2 — Antigravity

**Purpose:** the build / edit environment.

**Why this tool:** spec-building is iterative, conversational, and benefits from tool use (web search, file operations, multi-turn refinement). Antigravity has all of that. AgentJ does not, by design.

**When you use it:**
- Building a brand-new agent from scratch
- Customizing a library spec for local needs (changing tone, swapping examples, adding pitfalls)
- Running `make_agent_qc` against a draft before deploying
- Updating an existing spec's contract (e.g. switching from text to folder I/O)

**Important:** AgentJ does not depend on Antigravity. A faculty member who only wants to run pre-built library specs never has to install or open Antigravity.

### Tier 3 — AgentJ

**Purpose:** the run / schedule / audit environment.

**Why this tool:** running specs reliably, on a schedule, against local files, with an audit trail and a UI a non-developer can use. None of the other tiers do this.

**What it explicitly does NOT do:**
- Build specs (that's Tier 2)
- Give agents tool / browser / autonomous file access
- Maintain conversational state between runs
- Distribute specs (that's Tier 1)

**What it does well:**
- Single-purpose, deterministic execution
- Cron / weekly / daily / custom scheduling via APScheduler
- Spec-driven UI (Sprint 3) — folder pickers appear when the spec declares folder I/O
- Per-run audit log (`outputs/runs.json`)
- Local-first inference (Ollama) for FERPA-sensitive data

---

## Three user paths

### Path A — "I just want to run something"

The faculty / admin / individual contributor who has zero interest in building agents.

```
Library → AgentJ
```

1. Browse the library
2. Download the spec folder
3. Drop it in `agents/`
4. Run or schedule it

Never opens Antigravity. Never sees a CLI. Never edits a `.json` file.

### Path B — "I want to customize a library spec"

The faculty member who found a close-enough spec but wants to tweak the tone, swap examples, or change the I/O contract.

```
Library → Antigravity → AgentJ
```

1. Download the spec from the library
2. Open it in Antigravity, run `make_agent` to refine
3. Run `make_agent_qc` to validate the refinement
4. Export the updated `.md` + `.json` to AgentJ's `agents/` folder
5. Run / schedule

### Path C — "I'm building from scratch and distributing"

The course designer or department admin building a new spec for their team.

```
Antigravity → AgentJ → Library (publish)
```

1. Build the spec in Antigravity (`make_agent`)
2. QC it (`make_agent_qc`)
3. Test it in AgentJ — run it manually, then schedule it, watch the audit log
4. Once stable, publish to the library so others can download
5. Other faculty take Path A or Path B from there

---

## Why this separation works

**Each tool plays to its strengths.** Antigravity is great at conversational, tool-using build flows. It is overkill for non-technical users who just want to run something. AgentJ is great at running things reliably and locally. It is the wrong tool for spec-building because text-in/text-out can't host the iterative conversation `make_agent` needs.

**Shared contract, decoupled implementation.** All three tiers exchange the same Make-AI-Agents spec format. None of them imports the others as a code dependency. A library spec built in Antigravity in 2026 will still run in AgentJ in 2030 because the contract is the only coupling.

**Audience-specific entry points.** Different users enter at different tiers and never have to climb above their comfort level. A faculty member can live entirely in Tier 3. A course designer lives in Tier 2 and Tier 1. Open-source contributors maintain Tier 1.

**Security by separation.** AgentJ's "no autonomous tool use" stance is enforceable because building lives somewhere else. If AgentJ tried to also build, you'd have to either weaken its security model or build a worse-than-Antigravity build experience.

---

## What lives in which repo

| Concern | Repo |
|---|---|
| Spec format / templates / QC rules | `Make-AI-Agents` |
| `make_agent` and `make_agent_qc` agent specs | `Make-AI-Agents` |
| Library of ready-to-run agent specs | `Make-AI-Agents` (in `library/` or `examples/`) — or a separate `agentj-library` repo if it grows |
| Web UI / runner / scheduler / dispatch | `AgentJ` (this repo) |
| Cross-repo handoff documents | Whichever repo is consumed downstream |

AgentJ depends on the *contract* of Make-AI-Agents, not its code. Make-AI-Agents has no AgentJ dependency.

---

## Roadmap implications

**MVP (Sprints 0–4):** AgentJ as Tier 3 only. Library and Antigravity exist; AgentJ doesn't try to integrate with them yet beyond reading specs that conform to the format.

**Post-MVP (Sprint 5+):** library integration — a "Browse Library" tab in AgentJ that pulls specs from a configurable URL and one-click installs into `agents/`. This makes Path A truly frictionless: faculty never even has to clone or download manually.

**Make-AI-Agents work (separate repo, separate timeline):** assemble the initial library, validate each entry against `make_agent_qc`, structure as `library/<category>/<agent_name>/`. Tracked in [`make_ai_agents_update.md`](make_ai_agents_update.md) and any future handoff documents.

---

## Known parallel work (Make-AI-Agents repo — TODO)

Tracked here so future sessions know what's coming on the build side without having to spelunk both repos:

- **Deployable-agent convention.** Make-AI-Agents specs should one day be structured so they drop directly into AgentJ's `agents/` folder (or a future `.agents/` convention) without renaming or restructuring. Today this works by manual copy; the goal is for the build process to emit a folder that's already shaped for the runner to consume.
- **Folder I/O declaration in specs.** See [`make_ai_agents_update.md`](make_ai_agents_update.md) — adds `type: "file"` and `type: "folder"` to `io_contract`, plus matching `make_agent_qc` rules.
- **Library folder.** Adding `library/<category>/<agent_name>/` to host validated, ready-to-run examples (Tier 1 above).

These are not AgentJ tasks. They are noted here so the cross-repo workflow stays coherent.
