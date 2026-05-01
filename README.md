# AgentJ

A lightweight local agent runner for [Make-AI-Agents](https://github.com/Intelligencia-AI/Make-AI-Agents) specs. Drop in a spec folder, open a browser, run your agent. Optionally schedule it.

---

## Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) — Python package manager

```bash
brew install uv        # macOS
pip install uv         # any platform
```

---

## Setup

**1. Clone the repo**

```bash
git clone https://github.com/your-org/agentj.git
cd agentj
```

**2. Install dependencies**

```bash
uv sync
```

**3. Configure your API key**

Copy the example env file and add your key:

```bash
cp example.env .env
```

Open `.env` and fill in the key for your chosen provider. See [Providers](#providers) below.

**4. Smoke test**

```bash
uv run runner.py example_agent "What is 2 + 2?"
```

You should see a response from your configured AI provider.

---

## Adding agents

Each agent lives in its own folder under `agents/`:

```
agents/
  your_agent/
    your_agent.md     ← system prompt (verbatim)
    your_agent.json   ← agent config (Make-AI-Agents format)
```

Drop your Make-AI-Agents spec folder into `agents/` and it's ready to run. No additional configuration needed.

---

## Providers

AgentJ is **brain-agnostic** — swap your AI provider in `config.json` without touching a single spec file. Use whatever model fits your budget, privacy requirements, or institutional policy.

This is more than a convenience. It is the **heterogeneous, SLM-first architecture** that NVIDIA Research calls "the future of agentic AI" ([Belcak et al. 2025](https://arxiv.org/abs/2506.02153)): run the bulk of your agent invocations on a small local language model (cheap, fast, FERPA-friendly, no rate limits), and escalate any individual spec to a frontier cloud LLM with a single config change when the task genuinely needs it. Andrew Ng's research on agentic workflows reaches the same conclusion from the engineering side — workflow design and prompt quality typically matter more than raw model size, so reaching for a bigger model first is usually the wrong move ([DeepLearning.AI](https://www.deeplearning.ai/courses/agentic-ai/)).

The default Ollama model (`qwen2.5:7b-instruct`) is chosen on these grounds: solidly inside NVIDIA's ~10B-parameter SLM band, strong instruction following, ~5 GB on disk, runs comfortably on consumer hardware. If a specific spec needs broader reasoning, switch the provider to Gemini or Claude — don't size up the local model.

For the full reasoning, see [`knowledge/slm_right_sizing.md`](knowledge/slm_right_sizing.md).

---

### Ollama (local — free, no account required)

The fastest way to get started. Runs entirely on your machine. No API key, no cost, no data leaving your network.

```bash
# Install from ollama.com (download the app directly — don't use brew)
# Then pull the AgentJ default SLM:
ollama pull qwen2.5:7b-instruct

# Start the server (keep this terminal open):
ollama serve
```

> Why `qwen2.5:7b-instruct` instead of `llama3.2`? It sits in NVIDIA's ~10B-parameter SLM sweet spot for agentic workloads, with materially better instruction following ("output X and nothing else" prompts behave more reliably). See [`knowledge/slm_right_sizing.md`](knowledge/slm_right_sizing.md) for the full reasoning. Any Ollama model will work — change `config.json` to use whatever you've pulled.

Set in `config.json`:
```json
"default_provider": "ollama"
```

---

### Gemini

```bash
# Get your key at: https://aistudio.google.com/app/apikey
# Add to .env:
GEMINI_API_KEY=your_key_here
```

Set in `config.json`:
```json
"default_provider": "gemini"
```

---

### Claude (Anthropic)

```bash
# Get your key at: https://console.anthropic.com/
# Add to .env:
ANTHROPIC_API_KEY=your_key_here
```

Set in `config.json`:
```json
"default_provider": "claude"
```

---

### ChatGPT / OpenAI *(coming soon)*

### Groq *(coming soon)*

### Mistral *(coming soon)*

---

Override the provider for a single run without changing `config.json`:

```bash
uv run runner.py example_agent "What is 2 + 2?" claude
uv run runner.py example_agent "What is 2 + 2?" ollama
uv run runner.py example_agent "What is 2 + 2?" gemini
```

---

## Project structure

```
agentj/
  ├── agents/           ← drop spec folders here
  ├── outputs/          ← scheduled run outputs saved here
  ├── schedules/        ← cron config (written by UI)
  ├── templates/        ← HTML templates
  ├── static/           ← CSS
  ├── runner.py         ← core: spec loader + AI caller
  ├── dispatch.py       ← input normalizer + output router
  ├── app.py            ← Flask web UI
  ├── scheduler.py      ← APScheduler cron integration
  ├── config.json       ← provider config
  └── .env              ← API keys (never committed)
```

---

## Running the web UI

```bash
uv run python app.py
```

Open `http://localhost:8765` in your browser.

You'll see two sections:

**Run an agent** — pick an agent from the dropdown, choose a provider, paste your input, click **Run Agent**. The output appears below with a one-click copy button.

> Note: type a real prompt, not just "test". Small local models (e.g. llama3.2) interpret one-word inputs as conversational and may respond with a generic greeting.

**Schedules** — run an agent on a recurring schedule. Pick the agent and provider, choose a preset (daily, weekly, hourly, every 5 minutes for testing) or supply a custom 5-field cron expression, paste the static input the agent should run against, and click **Add Schedule**.

Scheduled output is saved to `outputs/<agent>/<agent>_<timestamp>.md`. Every run (manual or scheduled) is appended to `outputs/runs.json` as an audit trail.

Schedules persist in `schedules/schedules.json` and resume automatically the next time you start the app. Delete a schedule from the UI to stop it.

---

## Logs and outputs

AgentJ writes everything to plain files you can open with any editor — no database, no external service.

| What | Where |
|---|---|
| Run audit log (every run, manual or scheduled) | `outputs/runs.json` |
| Cron run output files | `outputs/<agent_name>/<agent_name>_<timestamp>.md` |
| Schedule definitions | `schedules/schedules.json` |
| Flask + scheduler errors (current session only) | terminal where you ran `uv run python app.py` |

`outputs/runs.json` is the file to check first if you're verifying that your scheduled runs actually fired. Each entry includes timestamp, agent, trigger (`manual` or `cron`), provider, success flag, and the output file path for cron runs.

> Note: persistent application logs (errors, scheduler events, stack traces written to a file) are on the post-MVP polish list. For now, keep the terminal window visible if you need to diagnose a failure.
