# Right-Sizing the SLM to the Agent

> **Counterpoint:** [`llm_first_agent_engineering.md`](llm_first_agent_engineering.md) captures the LangChain perspective (Lance Martin, Harrison Chase) that pulls in the opposite direction: lean into the LLM, strip out workflow scaffolding, and treat traces — not specs — as the source of truth. Read both before settling on a course.

A working principle for AgentJ — and for every agent spec it runs — drawn from two converging perspectives in 2024–2025: NVIDIA's case for small language models (SLMs) as the default substrate of agentic systems, and Andrew Ng's case that workflow design dwarfs raw model size.

---

## The two perspectives

### NVIDIA — *Small Language Models are the Future of Agentic AI* (Belcak et al., June 2025)

The paper's core thesis: agentic systems "involve a small number of specialized tasks repetitively and with little variation," which is precisely the workload SLMs are good at. The authors argue SLMs are "**sufficiently powerful, inherently more suitable, and necessarily more economical** for many invocations in agentic systems, and are therefore the future of agentic AI."

Working definition the paper uses: **SLM ≈ models below ~10B parameters**.

The supporting numbers from the companion NVIDIA Developer Blog and surrounding analysis:

| Claim | Number |
|---|---|
| Inference cost per token, SLM vs. comparable LLM | **10× to 30× cheaper** |
| Throughput advantage for purpose-built SLMs | **6× higher** |
| Concrete example | "Running a Llama 3.1B SLM can be 10× to 30× cheaper than running its highest-performing sibling, Llama 3.3 405B" |

The architecture they recommend is **heterogeneous**: "SLMs as the workers in a digital factory (efficient, specialized, and reliable)" handling the bulk of agent invocations, with "LLMs as consultants called in when broad expertise is required."

Tasks the paper identifies as squarely SLM territory:
- Tool calling
- Structured extraction (e.g. JSON for tool args)
- Code orchestration
- Templated generation
- Short-context reasoning amenable to fine-tuning
- Classification, rewriting, summarization, routine Q&A
- Parsing commands, producing summaries

Tasks the paper says still warrant a frontier LLM:
- Open-ended dialogue
- Cross-domain abstraction and transfer
- Complex, multi-step problem solving requiring broad world knowledge

The paper also outlines a general "LLM-to-SLM agent conversion algorithm" — the practical move of taking an existing agent built against a frontier LLM and progressively replacing nodes with SLMs as you identify which ones are doing narrow, repeatable work.

### Andrew Ng — *Agentic workflows dwarf model choice* (2024)

Ng's headline finding from his "What's next for AI agentic workflows" talk and his subsequent DeepLearning.AI columns: **GPT-3.5 wrapped in an agentic workflow outperformed plain GPT-4** on the HumanEval coding benchmark.

| Setup | HumanEval accuracy |
|---|---|
| GPT-3.5 (zero-shot) | 48% |
| GPT-4 (zero-shot) | 67% |
| **GPT-3.5 + agentic workflow** | **up to 95%** |

The implication: the lift from designing the workflow well — Reflection, Tool use, Planning, Multi-agent collaboration — was larger than the lift from upgrading the underlying model. Ng's practical advice: when an agent underperforms, the first place to look is the workflow and the prompts, not the model size. In his own course experiments he found "little uplift from switching models" because most are "good enough" for typical use, while "improving prompts and splitting steps into smaller parts delivered noticeable performance gains."

---

## The synthesis: right-size the SLM to the agent

The two perspectives align on one principle: **the model should be the smallest one that reliably executes the specific narrow task the agent is built for, and the workflow should carry the rest.**

NVIDIA gives the economic and architectural case (SLMs are 10–30× cheaper, fast, deployable, and good enough for the bulk of agent invocations). Ng gives the engineering case (the workflow matters more than the model). Both arrive at the same conclusion from opposite directions: stop reaching for the biggest model first.

### Decision rule

For any agent spec — including every Make-AI-Agents spec deployed into AgentJ — ask, in this order:

1. **What does this agent actually do?** Is it one narrow specialized job (rewrite, summarize, score, extract, classify, format), or does it require open-ended reasoning across many domains?
2. **If narrow → start with an SLM under ~10B parameters.** That's the NVIDIA-defined sweet spot. Examples that fit: Qwen 2.5 7B, Llama 3.1 8B, Nemotron Nano 2 9B, Gemma 3 4B.
3. **If the SLM struggles → fix the workflow first.** Tighter prompt, examples in the spec, split into smaller sub-steps, add a Reflection pass. Per Ng, this typically beats jumping to a larger model.
4. **Only escalate to a frontier LLM (Gemini Pro / Claude Opus / GPT-4-class) if the task genuinely requires** broad world knowledge, open-ended dialogue, or long-context multi-domain reasoning.
5. **Heterogeneous is normal, not exotic.** A single user-facing agent can route narrow sub-steps to an SLM and reserve frontier-LLM calls for the genuinely hard moments.

---

## What this means for AgentJ

AgentJ's design is already aligned with the right-sizing principle, sometimes by accident:

- **Brain-agnostic provider swap.** `config.json` lets a deployer pick Ollama (local SLM), Gemini (cloud SLM/LLM blend), or Claude (frontier LLM) without touching specs. That is the heterogeneous architecture NVIDIA advocates, exposed as a one-line config knob.
- **Folder-mode dispatch (Sprint 3a).** When an agent processes 30 student submissions, that is 30 narrow specialized invocations of the same task — exactly the SLM workload NVIDIA describes. The economic case for keeping that on a local SLM is strong: 10–30× cheaper *and* FERPA-friendly *and* no rate limits.
- **One spec per run.** AgentJ deliberately doesn't do sub-agent orchestration. Each spec is a single narrow task. This makes every AgentJ-deployed agent a candidate for SLM-first sizing.

### The default Ollama model question

Given the 32 GB Apple Silicon target and the right-sizing principle, the default local model should sit **squarely inside the SLM band, not above it.** Going larger than ~10B trades real money (slower first-token, more RAM pressure) for capability the agentic workflow doesn't need.

Recommended local default, in priority order:

1. **`qwen2.5:7b-instruct`** (~4.7 GB) — strong instruction following, well inside the SLM band, NVIDIA's argument applies cleanly. **Default candidate.**
2. **`llama3.1:8b-instruct`** (~4.9 GB) — comparable alternative; pick whichever benchmarks better on your specs.
3. **`nemotron-nano:9b`** (if/when on Ollama) — explicitly engineered for agentic workflows by NVIDIA; would be the literal embodiment of the paper's argument.
4. `llama3.2:3b` — kept as a fast/cheap fallback for trivial agents (rewrites, casual summaries) where instruction-following stakes are low.

Notable absence from the recommendation: **anything above ~10B**. Per the right-sizing principle, jumping to a 14B/32B/70B local model only makes sense if you have evidence that a specific spec genuinely needs broader reasoning — and at that point, escalating to a cloud frontier model (Gemini, Claude) is usually a better bet than running a mid-tier local model that gives you neither the SLM economics nor the frontier capability.

### Implication for spec authoring

When writing a Make-AI-Agents spec destined for AgentJ:

- **Default to assuming an SLM will run it.** Write the system prompt to be explicit, narrow, and tightly scoped, with concrete examples. SLMs reward this; frontier LLMs tolerate vagueness that SLMs cannot.
- **If the spec naturally needs a frontier LLM, name that.** Add a note in the spec's `_metadata.agent_details.description` or `validation.pre_run_checklist` that flags the spec as LLM-dependent. AgentJ users can then route it to Gemini or Claude rather than Ollama by selecting that provider in the UI.
- **Folder mode is SLM territory by default.** A folder-mode spec that processes 50 files will incur 50 model calls. Multiply your provider's per-call cost by 50 before deciding which brain to point at it. SLMs win this multiplication almost every time.

---

## Sources

- NVIDIA Research project page: [Small Language Models are the Future of Agentic AI](https://research.nvidia.com/labs/lpr/slm-agents/)
- arXiv preprint: [arXiv:2506.02153 — Belcak et al., 2025](https://arxiv.org/abs/2506.02153)
- NVIDIA Developer Blog: [How Small Language Models Are Key to Scalable Agentic AI](https://developer.nvidia.com/blog/how-small-language-models-are-key-to-scalable-agentic-ai/)
- Arize summary of the paper: [NVIDIA's Peter Belcak Distills Why Small Language Models are the Future of Agentic AI](https://arize.com/blog/nvidias-small-language-models-are-the-future-of-agentic-ai-paper/)
- Andrew Ng on agentic design patterns: [LinkedIn post — four patterns: Reflection, Tool use, Planning, Multi-agent collaboration](https://www.linkedin.com/posts/andrewyng_one-agent-for-many-worlds-cross-species-activity-7179159130325078016-_oXr)
- DeepLearning.AI: [Agentic AI course landing page](https://www.deeplearning.ai/courses/agentic-ai/)

---

_Last updated: 2026-04-30. Update when a new SLM benchmark materially shifts the recommended local default, or when AgentJ itself adopts a heterogeneous-routing capability (e.g. per-spec provider override)._
