"""
scheduler.py — Cron scheduling for AgentJ.

Wraps APScheduler with a small persistence layer so schedules survive
restarts. Each schedule is stored in schedules/schedules.json and registered
as an APScheduler cron job at app startup.

Why APScheduler instead of system cron?
  - Cross-platform (Windows + Mac + Linux without extra setup)
  - Lives inside the Flask process — no external service to manage
  - Faculty/IT don't need to know what crontab is

Per architecture.md, scheduler.py never calls runner.py directly. All runs
go through dispatch.dispatch(..., trigger="cron") so the run log and output
routing stay consistent across triggers.
"""

import json
import uuid
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from dispatch import dispatch

# All schedules are persisted as a JSON array in this file. The file is
# created on first save; we tolerate it not existing on startup.
SCHEDULES_PATH = Path("schedules/schedules.json")

# Module-level singleton. BackgroundScheduler runs jobs in a background
# thread so it doesn't block Flask's request handling.
_scheduler = BackgroundScheduler()


def _load_schedules():
    """Read the schedules JSON file. Return [] if it's missing or corrupt."""
    if not SCHEDULES_PATH.exists():
        return []
    try:
        return json.loads(SCHEDULES_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return []


def _save_schedules(schedules):
    """Write the schedules array back to disk, creating the folder if needed."""
    SCHEDULES_PATH.parent.mkdir(parents=True, exist_ok=True)
    SCHEDULES_PATH.write_text(json.dumps(schedules, indent=2), encoding="utf-8")


def _run_scheduled(agent_name, user_input, provider):
    """
    Wrapper called by APScheduler when a job fires.

    We catch and print exceptions instead of letting them bubble up to
    APScheduler's default handler, which would log a stack trace but is
    less obvious in the console. (Proper logging is on the post-Sprint 3
    polish list.)
    """
    try:
        dispatch(agent_name, user_input, trigger="cron", provider=provider)
    except Exception as e:
        print(f"[scheduler] {agent_name} failed: {e}")


def _register_job(schedule):
    """
    Convert one schedule record into an APScheduler cron job.

    Cron expressions are 5-field standard form: "minute hour day month dow".
    We add a 'second' offset based on _stagger_seconds so multiple schedules
    sharing the exact same cron expression don't all fire at the same instant
    (which would hammer the AI provider with simultaneous requests).
    """
    cron_expr = schedule["cron"]
    parts = cron_expr.strip().split()
    if len(parts) != 5:
        raise ValueError(f"Invalid cron expression (expected 5 fields): {cron_expr}")
    minute, hour, day, month, day_of_week = parts

    # _stagger_seconds is set by _apply_stagger() before this function runs.
    # Default to 0 if not set (e.g. when called directly in tests).
    second = str(schedule.get("_stagger_seconds", 0))

    trigger = CronTrigger(
        second=second,
        minute=minute,
        hour=hour,
        day=day,
        month=month,
        day_of_week=day_of_week,
    )

    # replace_existing=True so re-registering the same id (e.g. on app
    # restart) doesn't raise a duplicate job error.
    _scheduler.add_job(
        _run_scheduled,
        trigger=trigger,
        args=[schedule["agent_name"], schedule["input"], schedule.get("provider")],
        id=schedule["id"],
        replace_existing=True,
    )


def _apply_stagger(schedules):
    """
    Group schedules by identical cron expression and offset each one's
    seconds field so they fire 3 seconds apart instead of all at once.

    Example: three schedules all set to "every 5 minutes" will fire at
    :00, :03, :06 within each window instead of three simultaneous calls.
    """
    groups = {}
    for s in schedules:
        groups.setdefault(s["cron"], []).append(s)
    for group in groups.values():
        for i, s in enumerate(group):
            s["_stagger_seconds"] = i * 3


def start():
    """
    Initialize the scheduler at app startup.

    Reads all persisted schedules, applies staggering, registers each one
    with APScheduler, then starts the background thread. Safe to call once
    at app boot — calling again would no-op since _scheduler.running guards
    re-start.
    """
    schedules = _load_schedules()
    _apply_stagger(schedules)
    for s in schedules:
        # Honor an explicit enabled=False if a future UI adds a pause toggle.
        # Defaults to True so older records without the field still register.
        if s.get("enabled", True):
            _register_job(s)
    if not _scheduler.running:
        _scheduler.start()


def add_schedule(agent_name, user_input, cron_expr, provider=None):
    """
    Persist a new schedule and register it with APScheduler.

    Returns the new schedule record (including the generated id) so the
    web UI can display it without round-tripping back to the server.
    """
    schedules = _load_schedules()
    new_schedule = {
        "id": str(uuid.uuid4()),
        "agent_name": agent_name,
        "input": user_input,
        "cron": cron_expr,
        "provider": provider,
        "enabled": True,
    }
    schedules.append(new_schedule)
    _save_schedules(schedules)

    # Re-stagger across the whole set, then register only the newly added
    # job (the others are already registered from start() or earlier adds).
    _apply_stagger(schedules)
    target = next(s for s in schedules if s["id"] == new_schedule["id"])
    _register_job(target)
    return new_schedule


def remove_schedule(schedule_id):
    """
    Delete a schedule from the file and unregister it from APScheduler.

    Tolerant of missing jobs — if the id isn't currently registered (e.g.
    the file was edited manually), we just skip the unregister step.
    """
    schedules = _load_schedules()
    schedules = [s for s in schedules if s["id"] != schedule_id]
    _save_schedules(schedules)
    try:
        _scheduler.remove_job(schedule_id)
    except Exception:
        pass


def list_schedules():
    """Return all persisted schedules. Used by the GET /schedules endpoint."""
    return _load_schedules()
