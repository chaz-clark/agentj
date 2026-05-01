# LLM-First Agent Engineering — The LangChain Counter-Perspective

A deliberate counterweight to [`slm_right_sizing.md`](slm_right_sizing.md). Where NVIDIA and Andrew Ng converge on *"shrink the model, tighten the workflow,"* the writing coming out of LangChain in 2024–2025 (Lance Martin, Harrison Chase) argues something close to the opposite: **lean into the LLM, strip out workflow scaffolding, and treat agents as a separate engineering discipline with its own rituals — traces, evals, CAIR.**

The two perspectives are not strictly contradictory. They're optimizing for different bets about how fast frontier models will keep improving, and how quickly today's scaffolding will become tomorrow's bottleneck. But they pull in opposite directions on day-to-day engineering decisions, so it is worth reading both before settling on a course.

This file captures the LangChain view faithfully — without dismissing it as a vendor pitch — so AgentJ can be informed by it without being beholden to it.

---

## The four written pieces

### 1. Lance Martin — *Learning the Bitter Lesson* (Jul 2025)

The article applies Rich Sutton's "Bitter Lesson" — that general methods leveraging computation outperform hand-crafted structures — to AI engineering. The crisp distinction:

- **Workflow** = predefined code paths with embedded LLM calls (e.g. *decompose → parallelize → combine*). Fixed strategy regardless of the task.
- **Agent** = a flexible system using tool calling where the LLM autonomously plans. No rigid predetermined paths; leverages improving tool ecosystems like MCP.

Martin's own postmortem: he built an orchestrator-worker design that baked in three constraining assumptions (decompose into report sections, parallelize work, avoid tool calling). When tool calling improved and MCP emerged in winter 2024–2025, the rigid workflow structure prevented him from leveraging those advances. The workflow couldn't adapt to different problem types. Switching to a multi-agent design with flexible planning let him hit 43.5 on Deep Research Bench (top 10).

The three prescriptive lessons:

1. Understand what LLM-capability assumptions are baked into your design.
2. Re-evaluate those assumptions as models improve.
3. **Make structure easy to remove.**

The line that captures the whole essay: *"Build things that don't quite work yet because the models will catch up"* (Jared Kaplan, Anthropic).

### 2. Harrison Chase — *Agent Engineering: A New Discipline* (LangChain Blog, 2025)

Defines agent engineering as **"the iterative process of refining non-deterministic LLM systems into reliable production experiences."** The discipline operates as a cycle: build → test → ship → observe → refine → repeat. Critically, **shipping is not the endpoint but the primary learning mechanism.**

Three integrated skillsets are required:
- **Product thinking** — prompt crafting and defining evaluations aligned to outcomes
- **Engineering** — building tools, UI/UX infrastructure, durable runtimes
- **Data science** — measuring performance and analyzing failure patterns

The article frames the spectrum between **workflow (deterministic step-by-step)** and **agency (LLM-driven decisions)** and explicitly advocates for trusting LLM judgment within defined tool boundaries rather than rigid predetermined workflows. LangSmith is positioned as the platform for this discipline; LangGraph as the low-level building-block library used precisely because it doesn't lock in high-level abstractions.

### 3. Harrison Chase — *In software, the code documents the app. In AI, the traces do.* (LangChain Blog)

The headline claim: **"In traditional software, the code documents the app. In AI, the traces do."** In conventional software, decision logic lives in the codebase and is deterministic. With AI agents, "code is just scaffolding" — the actual intelligence happens inside the LLM at runtime, and the trace is the only authentic record of what the system did.

Implications:
- **Debugging.** Bugs are usually not in orchestration code; they're in the agent's reasoning. Found by reading traces, not setting breakpoints.
- **Testing.** Tests have to run continuously against production traces, because behavior is non-deterministic. Test datasets are *built* from production traces, not authored up front.
- **Monitoring.** "Uptime" and "no errors" are insufficient — an agent can run cleanly while making poor decisions. Quality metrics (task success, reasoning quality, tool-usage efficiency) are only visible in trace analysis.
- **Collaboration.** The observability platform becomes the team's collaboration artifact: people talk about specific decision points by pointing at trace IDs.

The implicit critique of spec-driven approaches is direct: **"specifications only describe the scaffolding, not the actual decision-making."**

### 4. Harrison Chase — *The Hidden Metric That Determines AI Product Success* (CAIR)

Defines **CAIR (Confidence in AI Results)** as:

> **CAIR = Value ÷ (Risk × Correction)**

Where Value is the benefit when AI succeeds, Risk is the consequence of error, and Correction is the effort to fix mistakes. The central claim: **CAIR is primarily determined by product design decisions, not by underlying AI capabilities.**

The killer line: *"An 85% accurate AI in a high-CAIR design will consistently outperform a 95% accurate AI in a low-CAIR design in terms of user adoption and satisfaction."*

Five practical levers product teams control (model vendors don't):
1. **Strategic human-in-the-loop** — oversight at critical decision points, not everywhere
2. **Reversibility** — easy undo reduces correction anxiety
3. **Consequence isolation** — sandboxes and previews separate testing from deployment mentally
4. **Transparency** — explanations help users assess reliability and identify fixes
5. **Control gradients** — let users calibrate risk tolerance progressively

Cursor is the case study for high CAIR (local env = low risk; "delete suggestion" = trivial correction; massive value). Monday.com AI is the moderate-CAIR case where adding preview interfaces would unlock adoption without any model improvement.

---

## Where this disagrees with `slm_right_sizing.md`

| Question | `slm_right_sizing.md` view | `llm_first_agent_engineering.md` view |
|---|---|---|
| What's the right model size? | As small as the task allows (~10B and under) | Whatever the smartest available model is — capability you don't use today, you'll need tomorrow |
| What gives the biggest performance lift? | Workflow design + smaller model + tighter prompts | The model itself; workflow scaffolding becomes obsolete |
| What's the source of truth? | The spec (declarative, versioned, portable) | The trace (empirical, observed, runtime) |
| When do you ship? | After the spec QC's clean | Shipping IS the test — observe in prod, refine from traces |
| Where does product success come from? | Tighter narrow tasks + cheaper inference | Product design that earns user confidence (CAIR) |
| What do you do about scaffolding? | Design it well; it's a feature | **Make it easy to remove** |

## Where they actually agree

Surprising amount, once you look past the rhetoric:

- **Both reject "use a bigger model" as the default reflex.** NVIDIA/Ng say "the workflow gets you there." LangChain says "the *product design* gets you there." Neither says "buy more compute."
- **Both treat the model as a substitutable component.** NVIDIA's heterogeneous architecture and LangChain's bet on rapidly improving frontier models both depend on being able to swap brains without rewriting the system.
- **Both elevate measurement.** Andrew Ng emphasizes evals; Harrison Chase emphasizes traces. They differ on what's being measured and when, but agree that "ship and pray" is unprofessional.
- **Both are skeptical of premature commitments.** Martin's "make structure easy to remove" and the SLM camp's "specs declare, don't hardcode" are the same instinct in different vocabulary.

## What this means for AgentJ — open questions, not decisions

AgentJ's current design (spec-driven, workflow-scaffolded, brain-agnostic, filesystem-only) sits squarely in the SLM-first / right-sizing camp. That is a deliberate choice for the BYUI pilot audience: faculty, IT, and admins who need a tool they can read, audit, and trust without learning a new discipline.

But the LangChain perspective surfaces real questions worth holding open:

- **Trace observability is genuinely missing.** AgentJ logs every run to `outputs/runs.json` (success/fail + paths), but that is a far cry from a trace. If a folder-mode batch run produces three subtly wrong outputs, the run log won't help — you'd have to open each output file by hand. This is a CAIR problem disguised as a logging problem. *Worth considering for the post-Sprint-3 polish list: per-run trace capture (input, full prompt, model response, timing), viewable in the UI.*
- **The "build elsewhere, run here" boundary may be too sharp.** AgentJ deliberately doesn't have a builder UI because Antigravity / Claude Code / Cursor handle that. But the LangChain "build → ship → observe → refine" loop assumes those activities live close together. *Worth considering: a "QC and tweak" mode in AgentJ that lets a user iterate on a spec's prompt against real production traces, then re-deploy. Sprint 4's QC + Deploy is a step in that direction.*
- **CAIR is the right lens for the BYUI pilot pitch.** Faculty trust is the actual product, not output quality. AgentJ's design already has high-CAIR properties (local-first, FERPA-friendly, run log per execution, files on disk users can inspect). Naming this explicitly in the README would sharpen the pitch — see [Sources] for the link.
- **"Make structure easy to remove" is a healthy stress test for every Sprint 3+ decision.** When folder-mode dispatch is added, when the schedule UI gets new fields, when a Deploy button lands — ask: *if frontier models become 10× better in 18 months, is this structure something we'll regret?* The answer might still be "ship it anyway" — there's a real audience that needs the scaffolding today — but the question should be asked.

## Further reading (curated by the user, not yet read in this file)

LangChain articles:
- [Lance Martin — *Learning the Bitter Lesson*](https://rlancemartin.github.io/2025/07/30/bitter_lesson/)
- [Harrison Chase — *Agent Engineering: A New Discipline*](https://www.langchain.com/blog/agent-engineering-a-new-discipline)
- [Harrison Chase — *In software, the code documents the app. In AI, the traces do.*](https://www.langchain.com/blog/in-software-the-code-documents-the-app-in-ai-the-traces-do)
- [Harrison Chase — *The Hidden Metric That Determines AI Product Success* (CAIR)](https://www.langchain.com/blog/the-hidden-metric-that-determines-ai-product-success)
- [Harrison Chase — *In the Loop* blog series (full archive — short articles, worth reading through eventually)](https://www.langchain.com/blog?8457a1db_page=1&category_equal=%5B%22Harrison%27s+In+the+Loop%22%5D)

Talks / podcasts (not summarized in this file — added for follow-up):
- [Importance of context engineering and agent behaviors (YouTube)](https://youtu.be/vtugjs2chdA)
- [Beyond context engineering — intent engineering (YouTube)](https://youtu.be/QWzLPn164w0)
- [Best practices, context engineering and agent behaviors (YouTube)](https://youtu.be/MJScoDgIcXg)
- [Types of context engineering (YouTube)](https://youtu.be/nyKvyRrpbyY)

---

_Last updated: 2026-04-30. This file is a snapshot of the LangChain POV at the time of authoring — Harrison Chase's "In the Loop" series in particular is worth re-reading periodically for shifts. Update when a piece materially changes the head-to-head with [`slm_right_sizing.md`](slm_right_sizing.md), or when AgentJ adopts (or explicitly rejects) one of the open questions above._
