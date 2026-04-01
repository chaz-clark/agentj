# AgentJ — Viability Analysis
## Will it be made obsolete by Claude, Gemini, or ChatGPT?

**Question:** Is AgentJ DOA? Can Claude, Gemini, or ChatGPT already run local scheduled agents — making this idea redundant before it's built?

**Short answer:** Not DOA. But it has a shelf life condition.

---

## What the platforms are actually doing

All three major platforms have shipped or are shipping scheduled agent execution:

| Platform | Feature | Status | Reality |
|---|---|---|---|
| **Claude** | Scheduled Tasks via Cowork | Shipped 2026 | Strongest implementation — runs Claude Code under the hood with full MCP access |
| **Gemini** | Scheduled Actions | Shipped June 2025 | Half-baked — limited to Google Workspace integrations |
| **ChatGPT** | Tasks | Shipped Jan 2025 | Glorified reminder app — not real agent scheduling |
| **Microsoft Copilot** | Cowork + HITL | Frontier preview Mar 2026 | Enterprise-grade but behind Microsoft licensing wall |

Claude's implementation is the most credible threat. Scheduled Tasks running Claude Code with full MCP access is genuinely powerful — not a toy. That's the one to watch.

---

## The case that AgentJ IS headed toward obsolescence

- Claude Cowork runs scheduled tasks with full tool access — browse, read files, call APIs, write outputs — on a timer. That's real.
- The platforms are converging on exactly the capability AgentJ provides.
- If the big platforms get there, they bring better models, bigger ecosystems, and consumer-level polish that a small open source project can't match.

This is a real risk. Don't dismiss it.

---

## The case that AgentJ is NOT obsolete — five durable advantages

### 1. Spec file portability — the core moat

Claude Scheduled Tasks run in Claude's ecosystem. Gemini Scheduled Actions run in Google's ecosystem. ChatGPT Tasks run in OpenAI's ecosystem. **None of them read a `make_agent.md` file sitting in a folder.**

AgentJ's value is that the spec is the asset, not the platform. A `grading_feedback_agent.md` runs on Gemini today, Claude tomorrow, local Ollama if the budget changes — same file, swappable brain. No platform offers that portability because portability is against their interests.

### 2. Institutional governance — a deployment model the platforms don't target

Claude Cowork is a personal subscription. So is ChatGPT Plus. So is Gemini Advanced. None of them are:
- Deployable as a shared service for 200 faculty members under one institutional license
- IT-managed with centralized credential storage
- Auditable at the organization level
- Governed under an institution's data policy

AgentJ hosted on a university or company server, with SSO, with IT managing API credentials, with folder-per-user isolation — that's a fundamentally different deployment model. The consumer AI platforms are not building for this. Enterprise Copilot is, but it requires a Microsoft licensing commitment most organizations don't have.

### 3. Spec format standardization — the long game

The Make-AI-Agents framework is the key asset in this ecosystem. If that spec format gains adoption — and it's well-designed enough that it should — AgentJ becomes the runtime that any organization running those specs reaches for.

The platforms don't run your spec. They run their own proprietary task format. AgentJ runs Make-AI-Agents specs. If the spec format becomes a standard, AgentJ has a durable position as its reference runtime.

### 4. SLM research trends toward AgentJ's model

NVIDIA Research published a position paper (June 2025) arguing SLMs are "sufficiently powerful, inherently more suitable, and necessarily more economical" for agentic tasks — specifically because agents "perform a small number of specialized tasks repetitively and with little variation."

That is exactly what a Make-AI-Agents spec does. A grading feedback agent doesn't need GPT-4-level reasoning — it needs fast, consistent, private execution of a well-crafted prompt. A 7B local SLM via Ollama is 10–30× cheaper in latency and cost than a frontier LLM for this use case.

**Caveat:** This is a position paper, not a benchmark study. NVIDIA is making a directional argument. The alignment with AgentJ is real but treat it as a tailwind, not proof.

**Source:** [NVIDIA Research — Small Language Models are the Future of Agentic AI](https://research.nvidia.com/labs/lpr/slm-agents/)

### 5. The gap in the market is real and persistent

Consumer AI platforms keep building features that are either:
- **Too simple** — ChatGPT Tasks as a reminder app
- **Too complex** — full agentic systems requiring developer configuration and API key management

The gap AgentJ fills: run this specific spec on this schedule, show me the output, no setup beyond dropping a folder and entering one API key. That gap remains unfilled because it's too small for the platforms to prioritize and too useful for non-technical users to go without.

---

## The shelf life condition

AgentJ stays relevant as long as:

1. **The Make-AI-Agents spec format gets traction.** If organizations adopt it, AgentJ is the runtime. If it stays niche, the case weakens.
2. **The institutional deployment model matters.** Universities and companies that need governed, shared agent infrastructure are the target. If Copilot Studio gets cheap enough and Canvas integration gets native — that changes the calculus.
3. **Portability is valued.** As long as organizations want to run agents without being locked to a single AI provider, the brain-agnostic design matters.

---

## The strategic move

Make AgentJ and Make-AI-Agents **inseparable in people's minds.**

AgentJ isn't a generic agent runner — it's the runner for Make-AI-Agents specs specifically. The spec format is the moat. AgentJ is the execution layer for that format. Tight coupling between a well-designed open spec and a lightweight open runtime is a position the big platforms won't bother to occupy because it doesn't serve their ecosystem lock-in goals.

The Anaconda analogy: Conda didn't die when pip improved or when cloud notebooks appeared. It survived because it solved a specific environment management problem the general tools never quite nailed for its target users. AgentJ survives if it's the tool that makes Make-AI-Agents specs run simply, consistently, and portably in a way that no big platform bothers to do properly.

---

## The honest verdict

**Not DOA.** But build the course first.

Validate that the Make-AI-Agents spec format gets real traction with faculty and organizations. Watch whether BYUI's pilot surfaces actual demand for simpler agent execution. Then build AgentJ from observed friction rather than assumed friction.

If the spec format takes off — AgentJ has a clear, defensible position.  
If it doesn't — AgentJ is solving a problem nobody has at scale.

The course is the market test. Build it first.

---

## Monitoring signals — what to watch

- [ ] Claude Cowork scheduled tasks — does it add spec file portability? (killer if yes)
- [ ] Gemini Scheduled Actions — does it expand beyond Google Workspace? (threat if yes)
- [ ] Microsoft Copilot Studio pricing — does it get accessible to smaller institutions?
- [ ] Make-AI-Agents repo — does it get stars, forks, adoption outside BYUI?
- [ ] AI 201 pilot — do faculty ask "can this run without me opening Antigravity?"

That last one is the most important signal of all.

---

## Sources

- [NVIDIA Research — Small Language Models are the Future of Agentic AI](https://research.nvidia.com/labs/lpr/slm-agents/)
- [arXiv — Small Language Models are the Future of Agentic AI (paper)](https://arxiv.org/pdf/2506.02153)
- [NVIDIA Technical Blog — How Small Language Models Are Key to Scalable Agentic AI](https://developer.nvidia.com/blog/how-small-language-models-are-key-to-scalable-agentic-ai/)
- [Galileo — NVIDIA Research Proves Small Language Models Superior to LLMs](https://galileo.ai/blog/small-language-models-nvidia)
