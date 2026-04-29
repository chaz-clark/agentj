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
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from dispatch import dispatch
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


@app.route("/")
def index():
    """Render the main UI. Agents and default provider are passed to Jinja
    so the dropdowns are populated server-side on first load."""
    return render_template(
        "index.html",
        agents=_list_agents(),
        default_provider=_default_provider(),
    )


@app.route("/agents")
def agents():
    """Return the agent list as JSON. Currently unused by the UI (which
    gets the list via Jinja) but exposed for potential future REST clients."""
    return jsonify(_list_agents())


@app.route("/run", methods=["POST"])
def run():
    """
    Run an agent manually and return the output.

    Expects JSON body: {agent_name, input, provider?}.
    Validates required fields, then calls dispatch with trigger="manual".

    Returns:
        200 {"output": "..."} on success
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
        output = dispatch(agent_name, user_input, trigger="manual", provider=provider)
        return jsonify({"output": output})
    except Exception as e:
        # We surface the error string directly to the UI so faculty can
        # see what went wrong (e.g. "Environment variable GEMINI_API_KEY
        # not set"). For a production deployment you'd sanitize this.
        return jsonify({"error": str(e)}), 500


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
