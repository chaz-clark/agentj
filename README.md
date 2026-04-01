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

AgentJ is brain-agnostic — swap your AI provider in `config.json` without touching a single spec file. Use whatever model fits your budget, privacy requirements, or institutional policy.

---

### Ollama (local — free, no account required)

The fastest way to get started. Runs entirely on your machine. No API key, no cost, no data leaving your network.

```bash
# Install from ollama.com (download the app directly — don't use brew)
# Then pull a model:
ollama pull llama3.2

# Start the server (keep this terminal open):
ollama serve
```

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

*(Sprint 1 — coming soon)*

```bash
uv run app.py
```

Open `http://localhost:5000` in your browser.
