"""
dispatch.py — Single entry point for all agent runs.

Per architecture.md, every trigger (web UI button, cron schedule, future:
SMS, REST API) goes through dispatch() and nothing else. This keeps the
trigger surface decoupled from the runner.

Responsibilities:
  1. Call runner.run_agent() to actually produce output.
  2. Route the output:
       - manual triggers → return inline so the web UI can display it
       - cron triggers   → also write to outputs/<agent>/<agent>_<ts>.md
                            so the user can find it later
  3. Append a one-line entry to outputs/runs.json so there's an audit trail
     of every run, regardless of trigger.
"""

import json
import re
from datetime import datetime
from pathlib import Path

from runner import run_agent


def dispatch(agent_name, user_input, trigger="manual", provider=None):
    """
    Run an agent and route its output based on the trigger type.

    Args:
        agent_name:  folder name under agents/ (e.g. "email_rewriter")
        user_input:  the input text to send to the agent
        trigger:     "manual" (web UI) or "cron" (scheduler). Determines
                     whether output is written to a file in addition to
                     being returned.
        provider:    optional provider override ("gemini" | "claude" | "ollama").
                     If None, runner.py uses the default from config.json.

    Returns:
        The agent's output as a string.

    Raises:
        RuntimeError wrapping any underlying error from the runner. We log
        the failure first so we still capture an entry in runs.json.
    """
    success = False
    output = None
    output_file = None
    error = None

    # We catch broadly here so that even on failure we still log a runs.json
    # entry. The actual exception is re-raised below for the caller to handle.
    try:
        output = run_agent(agent_name, user_input, provider)
        success = True
    except Exception as e:
        error = str(e)

    # Cron-triggered runs need their output saved to disk — there is no live
    # UI to display it. Manual runs skip this and rely on the caller (Flask)
    # to return the string to the browser.
    if success and trigger == "cron":
        output_file = _write_output_file(agent_name, output)

    # Always log, even on failure. The audit trail is more valuable than the
    # output itself.
    _log_run(agent_name, trigger, provider, success, output_file)

    if not success:
        raise RuntimeError(error)

    return output


def _write_output_file(agent_name, output):
    """
    Save a cron run's output to outputs/<agent>/<agent>_<timestamp>.md.

    We sanitize the agent name in case a future agent folder uses unusual
    characters (spaces, slashes, etc.) — the path needs to be filesystem-safe.
    """
    # Strip anything that isn't a letter, digit, underscore, or hyphen.
    safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", agent_name)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    out_dir = Path("outputs") / safe_name
    out_dir.mkdir(parents=True, exist_ok=True)

    out_path = out_dir / f"{safe_name}_{timestamp}.md"
    out_path.write_text(output, encoding="utf-8")

    # Return the path as a string so it can be stored in the run log.
    return str(out_path)


def _log_run(agent_name, trigger, provider, success, output_file=None):
    """
    Append one entry to outputs/runs.json.

    The log is a single JSON array of run records. We read, append, write
    back. This is fine for AgentJ's MVP single-user scope, but would need
    to be replaced by a database or append-only log if multi-user support
    is ever added.
    """
    log_path = Path("outputs/runs.json")
    log_path.parent.mkdir(exist_ok=True)

    # Load existing log if it exists; tolerate corruption by starting fresh
    # rather than crashing the run that just succeeded.
    runs = []
    if log_path.exists():
        try:
            runs = json.loads(log_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, ValueError):
            runs = []

    entry = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "agent": agent_name,
        "trigger": trigger,
        "provider": provider,
        "success": success,
    }
    # Only include output_file if a file was actually written (cron runs).
    if output_file:
        entry["output_file"] = output_file

    runs.append(entry)
    log_path.write_text(json.dumps(runs, indent=2), encoding="utf-8")
