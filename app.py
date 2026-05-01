"""
app.py — Flask web layer for AgentJ.

Exposes a small HTTP API and renders the single-page UI. Per
architecture.md, this file does not contain any agent logic — it only
translates HTTP requests into calls to dispatch.dispatch() and shapes the
responses for the browser.

Routes:
    GET  /                       Render the main UI (templates/index.html)
    GET  /agents                 JSON list of agents available in agents/
    POST /run                    Run an agent manually, return output inline
    GET  /schedules              List persisted schedules
    POST /schedules              Create a new cron schedule
    DELETE /schedules/<id>       Delete a schedule by id

Why Flask (not FastAPI): per CLAUDE.md decisions, we picked Flask so faculty
or IT staff can read the code without learning async patterns first.
"""

import json
import os
from pathlib import Path

import requests
from flask import Flask, jsonify, render_template, request

from dispatch import dispatch, read_io_contract, preview
import scheduler

app = Flask(__name__)


def _list_agents():
    """
    Discover agents by scanning the agents/ directory.

    Each subfolder is treated as one agent. We try to read the agent's
    .json spec to pull the human-readable display name from
    _metadata.agent_details.agent_name; if the JSON is missing or
    malformed, we fall back to the folder name.

    Returns:
        list of {"id": folder_name, "name": display_name} dicts, sorted
        alphabetically by folder name for stable UI ordering.
    """
    agents_path = Path("agents")
    if not agents_path.exists():
        return []

    agents = []
    for folder in sorted(agents_path.iterdir()):
        # Skip any non-directory entries (e.g. a stray .DS_Store).
        if not folder.is_dir():
            continue

        json_files = list(folder.glob("*.json"))
        name = folder.name
        display_name = name

        # Try to upgrade the display name to the spec's agent_name field.
        if json_files:
            try:
                cfg = json.loads(json_files[0].read_text(encoding="utf-8"))
                display_name = (
                    cfg.get("_metadata", {})
                    .get("agent_details", {})
                    .get("agent_name", name)
                )
            except (json.JSONDecodeError, ValueError):
                # Malformed JSON shouldn't hide the agent from the dropdown —
                # just show the folder name and let the run-time errors
                # surface the spec problem.
                pass

        agents.append({"id": name, "name": display_name})

    return agents


def _default_provider():
    """
    Read default_provider from config.json.

    Falls back to "ollama" if config.json is missing or malformed, since
    that's the only provider that works without an API key.
    """
    config_path = Path("config.json")
    if config_path.exists():
        try:
            return json.loads(config_path.read_text(encoding="utf-8")).get(
                "default_provider", "ollama"
            )
        except (json.JSONDecodeError, ValueError):
            pass
    return "ollama"


def _provider_status():
    """
    Detect which providers are actually usable right now.

    - Ollama is "ready" if it's running and answering on its base URL
      (default http://localhost:11434). We use a 0.5s timeout so a missing
      Ollama doesn't slow down page renders.
    - Gemini and Claude are "ready" if their configured API key env var
      is set (and non-empty). We don't ping the cloud APIs — too slow,
      not worth the latency for a UI hint.

    Returns a dict of provider_id -> bool.
    """
    config_path = Path("config.json")
    config = {}
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, ValueError):
            pass
    providers_cfg = config.get("providers", {})

    status = {"ollama": False, "gemini": False, "claude": False}

    # Gemini: env var present?
    gem_env = providers_cfg.get("gemini", {}).get("api_key_env", "GEMINI_API_KEY")
    status["gemini"] = bool(os.environ.get(gem_env))

    # Claude: env var present?
    claude_env = providers_cfg.get("claude", {}).get("api_key_env", "ANTHROPIC_API_KEY")
    status["claude"] = bool(os.environ.get(claude_env))

    # Ollama: actually reachable on the local network?
    base_url = providers_cfg.get("ollama", {}).get("base_url", "http://localhost:11434")
    try:
        r = requests.get(base_url, timeout=0.5)
        status["ollama"] = r.status_code == 200
    except requests.RequestException:
        status["ollama"] = False

    return status


def _provider_options():
    """
    Build dropdown option records, with friendly hints when a provider
    isn't ready (e.g. "Ollama (not running — run 'ollama serve')").

    Returns a list of {id, label, ready} dicts in the order they should
    appear in the UI.
    """
    status = _provider_status()
    return [
        {
            "id": "ollama",
            "label": "Ollama (local)" if status["ollama"]
                else "Ollama (not running — run 'ollama serve')",
            "ready": status["ollama"],
        },
        {
            "id": "gemini",
            "label": "Gemini" if status["gemini"]
                else "Gemini (set GEMINI_API_KEY in .env)",
            "ready": status["gemini"],
        },
        {
            "id": "claude",
            "label": "Claude" if status["claude"]
                else "Claude (set ANTHROPIC_API_KEY in .env)",
            "ready": status["claude"],
        },
    ]


@app.route("/")
def index():
    """Render the main UI. Agents, default provider, and per-provider
    readiness are passed to Jinja so the dropdowns are populated and
    badged server-side on first load."""
    return render_template(
        "index.html",
        agents=_list_agents(),
        default_provider=_default_provider(),
        providers=_provider_options(),
    )


@app.route("/agents")
def agents():
    """Return the agent list as JSON. Currently unused by the UI (which
    gets the list via Jinja) but exposed for potential future REST clients."""
    return jsonify(_list_agents())


@app.route("/agents/<agent_id>/io_contract")
def agent_io_contract(agent_id):
    """
    Return an agent's io_contract shape so the UI can render the right
    input/output controls.

    Sprint 3a: the UI fetches this on agent-select and switches between
    textarea (string), file-path input (file), or folder-path input (folder)
    based on input_type. Same idea on the output side. See dispatch.py's
    read_io_contract for the full shape and defaults.

    Errors are returned as 200 with input_type="string" so a malformed spec
    still renders the legacy textarea instead of breaking the page. The
    actual run will then fail with a useful error.
    """
    try:
        return jsonify(read_io_contract(agent_id))
    except Exception:
        return jsonify({
            "input_type": "string",
            "input_format": "",
            "input_name": "",
            "file_filter": "",
            "output_type": "string",
            "output_format": "",
        })


@app.route("/preview", methods=["POST"])
def run_preview():
    """
    Show what a folder/file run will do before the user commits to running it.

    Expects JSON body: {agent_name, input}. Returns the file count, the file
    names that would be processed, and the destination folder pattern. The
    UI uses this to render a "you are about to process N files, continue?"
    confirmation step before calling /run.

    String-mode agents return count=0 — the UI skips the preview step in
    that case.
    """
    data = request.get_json(silent=True) or {}
    agent_name = data.get("agent_name", "").strip()
    user_input = data.get("input", "").strip()

    if not agent_name:
        return jsonify({"error": "agent_name is required"}), 400
    if not user_input:
        return jsonify({"error": "input is required"}), 400

    try:
        return jsonify(preview(agent_name, user_input))
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/run", methods=["POST"])
def run():
    """
    Run an agent manually and return the output.

    Expects JSON body: {agent_name, input, provider?}. The meaning of
    `input` depends on the agent's io_contract: a literal text prompt for
    string-mode agents, or a filesystem path for file/folder-mode agents.
    The dispatch layer reads the spec and routes accordingly.

    Returns:
        200 {"output": "..."} for legacy string-mode agents (a plain string)
        200 {"output": "...", "summary": "...", "output_dir": "...",
             "output_files": [...]}
            for file/folder-mode agents
        400 {"error": "..."} on missing fields
        500 {"error": "..."} on runner/provider errors
    """
    data = request.get_json(silent=True) or {}
    agent_name = data.get("agent_name", "").strip()
    user_input = data.get("input", "").strip()
    # Empty string from the dropdown means "use default" — convert to None
    # so dispatch/runner falls through to config.json.
    provider = data.get("provider") or None

    if not agent_name:
        return jsonify({"error": "agent_name is required"}), 400
    if not user_input:
        return jsonify({"error": "input is required"}), 400

    try:
        result = dispatch(agent_name, user_input, trigger="manual", provider=provider)
    except Exception as e:
        # We surface the error string directly to the UI so faculty can
        # see what went wrong (e.g. "Environment variable GEMINI_API_KEY
        # not set"). For a production deployment you'd sanitize this.
        return jsonify({"error": str(e)}), 500

    # String-mode dispatch still returns a plain string. File/folder modes
    # return a dict with summary + output_dir + output_files. We normalize
    # both to a JSON object the UI can introspect — the `output` key is
    # always present for inline display.
    if isinstance(result, dict):
        return jsonify(result)
    return jsonify({"output": result})


@app.route("/schedules", methods=["GET"])
def schedules_list():
    """Return all persisted schedules so the UI can render the active list."""
    return jsonify(scheduler.list_schedules())


@app.route("/schedules", methods=["POST"])
def schedules_create():
    """
    Create a new cron schedule.

    Expects JSON body: {agent_name, input, cron, provider?}.
    The cron expression is the 5-field standard form (e.g. "0 9 * * *").
    On success the schedule is persisted to schedules/schedules.json AND
    registered live with APScheduler so it starts firing immediately.
    """
    data = request.get_json(silent=True) or {}
    agent_name = data.get("agent_name", "").strip()
    user_input = data.get("input", "").strip()
    cron_expr = data.get("cron", "").strip()
    provider = data.get("provider") or None

    if not agent_name:
        return jsonify({"error": "agent_name is required"}), 400
    if not user_input:
        return jsonify({"error": "input is required"}), 400
    if not cron_expr:
        return jsonify({"error": "cron is required"}), 400

    try:
        new = scheduler.add_schedule(agent_name, user_input, cron_expr, provider)
        return jsonify(new), 201
    except Exception as e:
        # Most likely a malformed cron expression — surface that to the UI.
        return jsonify({"error": str(e)}), 400


@app.route("/schedules/<schedule_id>", methods=["DELETE"])
def schedules_delete(schedule_id):
    """Remove a schedule by id. Tolerant of unknown ids (no-op delete)."""
    scheduler.remove_schedule(schedule_id)
    return jsonify({"deleted": schedule_id})


# ---- Local dev entry point ----
# Production deployments should run this app via a real WSGI server (gunicorn,
# waitress) and start the scheduler explicitly there. For local use:
#
#     uv run python app.py
#
# use_reloader=False is critical: Flask's debug auto-reloader spawns a child
# process, which would create a SECOND APScheduler instance — every job
# would fire twice. Disabling the reloader prevents that double-fire bug.
#
# Port 8765 by default: chosen to avoid common collisions across platforms.
# macOS reserves 5000 (AirPlay Receiver) and 7000 (AirPlay control). Common
# dev ports like 3000, 4000, 8000, 8080, and 8888 are heavily contested by
# Node/Django/Java/Jupyter. 8765 is registered but unused in practice and
# not claimed by any major developer tool. Override with the PORT env var
# if it conflicts on your machine.
if __name__ == "__main__":
    import os
    scheduler.start()
    app.run(debug=True, use_reloader=False, port=int(os.environ.get("PORT", 8765)))
