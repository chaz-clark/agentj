"""
runner.py — Core agent runner for AgentJ.

This is the heart of AgentJ. It loads an agent spec from disk, sends the
agent's system prompt and the user's input to the configured AI provider,
and returns the response as a plain string.

The runner is intentionally stateless and side-effect free:
  - It does NOT write files (output routing happens in dispatch.py).
  - It does NOT log runs (logging happens in dispatch.py).
  - It does NOT manage schedules (that's scheduler.py).

This separation is deliberate. If something else above the runner breaks,
the runner itself still works and can be tested directly from the CLI:

    python runner.py example_agent "What is 2 + 2?"
"""

import os
import json
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env so API keys are available without
# requiring users to export them in their shell.
load_dotenv()

# Default LLM parameters used when an agent's spec does not provide its own.
# These are conservative values suitable for most use cases.
DEFAULTS = {
    "temperature": 0.3,
    "max_tokens": 2000,
}


def load_spec(agent_name):
    """
    Load an agent spec from the agents/ directory.

    Each agent lives in its own folder with a .md file (the system prompt /
    narrative) and a .json file (structured parameters).

    Returns:
        (system_prompt, config) tuple where:
          - system_prompt is the .md file contents (used as the LLM system prompt)
          - config is the parsed .json (or {} if no .json file exists)

    Raises:
        FileNotFoundError if the agent folder or its .md file is missing.
    """
    agent_path = Path("agents") / agent_name

    md_files = list(agent_path.glob("*.md"))
    json_files = list(agent_path.glob("*.json"))

    if not agent_path.exists():
        raise FileNotFoundError(f"Agent folder not found: agents/{agent_name}/")
    if not md_files:
        raise FileNotFoundError(f"No .md spec file found in agents/{agent_name}/")

    # The .md file is the source of truth for the agent's behavior — it's
    # passed verbatim as the LLM's system prompt.
    system_prompt = md_files[0].read_text(encoding="utf-8")

    # The .json is optional. If absent, we'll use DEFAULTS for everything.
    config = json.loads(json_files[0].read_text(encoding="utf-8")) if json_files else {}

    return system_prompt, config


def _get_params(agent_config):
    """
    Pull LLM parameters (temperature, max_tokens) from the agent's JSON spec.

    Make-AI-Agents specs nest these inside implementation.llm_agent.parameters.
    If any field is missing, fall back to the values in DEFAULTS so a minimal
    spec still runs.
    """
    params = (
        agent_config
        .get("implementation", {})
        .get("llm_agent", {})
        .get("parameters", {})
    )
    return {
        "temperature": params.get("temperature", DEFAULTS["temperature"]),
        "max_tokens": params.get("max_tokens", DEFAULTS["max_tokens"]),
    }


def _load_provider_config():
    """
    Load config.json — the project-wide AI provider configuration.

    This is where we look up which model + API key env var to use for each
    provider (gemini, claude, ollama).
    """
    config_path = Path("config.json")
    if not config_path.exists():
        raise FileNotFoundError("config.json not found")
    return json.loads(config_path.read_text(encoding="utf-8"))


def run_agent(agent_name, user_input, provider=None):
    """
    Run an agent against an AI provider and return the response.

    This is the only public entry point of this module. Everything outside
    this file (dispatch.py, scheduler.py, app.py) calls run_agent() and
    nothing else.

    Args:
        agent_name: folder name under agents/ (e.g. "email_rewriter")
        user_input: the user-provided text to send to the model
        provider:   "gemini" | "claude" | "ollama" | None
                    If None, default_provider from config.json is used.

    Returns:
        The model's response as a plain string.

    Raises:
        EnvironmentError if a required API key env var is missing.
        ValueError      if an unknown provider name is passed.
        Various network/API errors from the underlying provider SDK.
    """
    # Step 1: load the agent's spec (system prompt + per-agent parameters).
    system_prompt, agent_config = load_spec(agent_name)

    # Step 2: load the project-wide provider config (which model, which key).
    provider_config = _load_provider_config()

    # Step 3: figure out which provider to use. CLI/UI can override; otherwise
    # fall back to whatever is set in config.json.
    if provider is None:
        provider = provider_config.get("default_provider", "gemini")

    # Step 4: resolve the LLM parameters using the precedence:
    # spec values > DEFAULTS. (config.json doesn't currently override params.)
    params = _get_params(agent_config)
    providers = provider_config.get("providers", {})

    # ---- Provider dispatch ----
    # Each branch is responsible for: reading any required API key from env,
    # building the right SDK call, and returning the response as a string.
    # We import provider SDKs lazily so users aren't forced to install all
    # three to use one.

    if provider == "gemini":
        from google import genai
        from google.genai import types

        key_env = providers["gemini"]["api_key_env"]
        api_key = os.environ.get(key_env)
        if not api_key:
            raise EnvironmentError(f"Environment variable {key_env} not set")

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=providers["gemini"]["model"],
            contents=user_input,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=params["temperature"],
                max_output_tokens=params["max_tokens"],
            ),
        )
        return response.text

    elif provider == "claude":
        import anthropic

        key_env = providers["claude"]["api_key_env"]
        api_key = os.environ.get(key_env)
        if not api_key:
            raise EnvironmentError(f"Environment variable {key_env} not set")

        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=providers["claude"]["model"],
            max_tokens=params["max_tokens"],
            system=system_prompt,
            messages=[{"role": "user", "content": user_input}],
        )
        # Anthropic returns content as a list of blocks; we want the text of
        # the first block.
        return response.content[0].text

    elif provider == "ollama":
        # Ollama runs locally — no API key needed, just an HTTP call to
        # whatever host is configured (default: http://localhost:11434).
        import requests

        ollama_cfg = providers.get("ollama", {})
        base_url = ollama_cfg.get("base_url", "http://localhost:11434")
        model = ollama_cfg.get("model", "llama3")

        r = requests.post(
            f"{base_url}/api/generate",
            json={
                "model": model,
                "system": system_prompt,
                "prompt": user_input,
                "stream": False,
                "options": {
                    "temperature": params["temperature"],
                    # Ollama uses 'num_predict' for what other providers
                    # call max_tokens.
                    "num_predict": params["max_tokens"],
                },
            },
        )
        r.raise_for_status()
        return r.json()["response"]

    else:
        raise ValueError(f"Unknown provider: '{provider}'. Choose from: gemini, claude, ollama")


# ---- CLI entry point ----
# This block lets you smoke-test the runner from the terminal without
# starting Flask. Useful for verifying provider config and agent specs.
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python runner.py <agent_name> \"<input>\" [provider]")
        print("Example: python runner.py example_agent \"Hello\" gemini")
        sys.exit(1)

    agent_name = sys.argv[1]
    user_input = sys.argv[2]
    provider = sys.argv[3] if len(sys.argv) > 3 else None

    output = run_agent(agent_name, user_input, provider)
    print(output)
