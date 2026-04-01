import os
import json
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DEFAULTS = {
    "temperature": 0.3,
    "max_tokens": 2000,
}


def load_spec(agent_name):
    agent_path = Path("agents") / agent_name

    md_files = list(agent_path.glob("*.md"))
    json_files = list(agent_path.glob("*.json"))

    if not agent_path.exists():
        raise FileNotFoundError(f"Agent folder not found: agents/{agent_name}/")
    if not md_files:
        raise FileNotFoundError(f"No .md spec file found in agents/{agent_name}/")

    system_prompt = md_files[0].read_text(encoding="utf-8")
    config = json.loads(json_files[0].read_text(encoding="utf-8")) if json_files else {}

    return system_prompt, config


def _get_params(agent_config):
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
    config_path = Path("config.json")
    if not config_path.exists():
        raise FileNotFoundError("config.json not found")
    return json.loads(config_path.read_text(encoding="utf-8"))


def run_agent(agent_name, user_input, provider=None):
    system_prompt, agent_config = load_spec(agent_name)
    provider_config = _load_provider_config()

    if provider is None:
        provider = provider_config.get("default_provider", "gemini")

    params = _get_params(agent_config)
    providers = provider_config.get("providers", {})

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
        return response.content[0].text

    elif provider == "ollama":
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
                    "num_predict": params["max_tokens"],
                },
            },
        )
        r.raise_for_status()
        return r.json()["response"]

    else:
        raise ValueError(f"Unknown provider: '{provider}'. Choose from: gemini, claude, ollama")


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
