"""
dispatch.py — Single entry point for all agent runs.

Per architecture.md, every trigger (web UI button, cron schedule, future:
SMS, REST API) goes through dispatch() and nothing else. This keeps the
trigger surface decoupled from the runner.

Responsibilities:
  1. Read the agent spec's io_contract to determine input mode:
       - "string" → user_input is text, single run, single output (legacy path)
       - "file"   → user_input is a path to one file; read it, run once,
                    write one output file
       - "folder" → user_input is a path to a folder; list files matching
                    the spec's file_filter, run once per file, write one
                    output file per input file
  2. Call runner.run_agent() to actually produce output(s). The runner stays
     text-in/text-out — all file I/O happens here, in dispatch.py. This
     preserves the AGENTS.md security boundary (agents never get autonomous
     file access; the user explicitly hands a path to AgentJ).
  3. Route the output(s):
       - manual string runs → return inline so the web UI can display it
       - manual file/folder runs → write per-file outputs AND return paths
                                    + summary so the UI can show what landed
       - cron string runs → also write to outputs/<agent>/<agent>_<ts>.md
       - cron file/folder runs → write per-file outputs under
                                  outputs/<agent>/<ts>/
  4. Append a one-line entry to outputs/runs.json so there's an audit trail
     of every run, regardless of trigger or input mode.
"""

import fnmatch
import json
import re
from datetime import datetime
from pathlib import Path

from runner import load_spec, run_agent


# ---- io_contract reading ----------------------------------------------------
# These helpers extract the spec-declared I/O shape from an agent's JSON.
# Defaults match the legacy (Sprint 2 and earlier) behavior so any spec
# without an io_contract block — like the minimal example_agent — continues
# to work as a plain string-in / string-out agent.

def _read_io_contract(agent_config):
    """
    Pull the first input + output records from an agent's io_contract block.

    Returns a dict with keys:
        input_type:    "string" | "file" | "folder"
        input_format:  human-readable hint shown in the UI label
        input_name:    field name from the spec (used for UI label fallback)
        file_filter:   comma-separated glob string (folder mode only); ""
                       means "all files"
        output_type:   "string" | "file" | "folder"
        output_format: human-readable hint shown in the UI label

    Anything missing falls back to "string" so legacy specs keep working.
    """
    contract = agent_config.get("io_contract", {})
    inputs = contract.get("inputs") or [{}]
    outputs = contract.get("outputs") or [{}]

    first_input = inputs[0] if isinstance(inputs[0], dict) else {}
    first_output = outputs[0] if isinstance(outputs[0], dict) else {}

    input_type = first_input.get("type", "string")
    output_type = first_output.get("type", "string")

    # AgentJ only knows how to render and dispatch the three Make-AI-Agents
    # canonical types. Anything else (e.g. a future "json" type) is treated
    # as a string so the run still happens — the spec-builder UI on the
    # Make-AI-Agents side is where unusual types should be caught.
    if input_type not in ("string", "file", "folder"):
        input_type = "string"
    if output_type not in ("string", "file", "folder"):
        output_type = "string"

    return {
        "input_type": input_type,
        "input_format": first_input.get("format", ""),
        "input_name": first_input.get("name", ""),
        "file_filter": first_input.get("file_filter", "") or "",
        "output_type": output_type,
        "output_format": first_output.get("format", ""),
    }


def read_io_contract(agent_name):
    """
    Public wrapper used by app.py to render the right UI controls.

    Loading the full spec just to read the io_contract is cheap (two small
    file reads) and keeps the spec-loading rules in one place (runner.py).
    """
    _system_prompt, agent_config = load_spec(agent_name)
    return _read_io_contract(agent_config)


# ---- folder-mode helpers ----------------------------------------------------

def _safe_name(name):
    """Strip filesystem-unfriendly characters from agent names and basenames."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", name)


def _list_input_files(folder_path, file_filter):
    """
    List the files inside folder_path that match file_filter.

    file_filter is a comma-separated glob string (e.g. "*.docx,*.pdf").
    An empty string means "all files". We only return regular files —
    subdirectories are ignored at this stage; recursion is a Sprint 3+
    decision the user hasn't asked for yet.
    """
    folder = Path(folder_path)
    if not folder.exists():
        raise FileNotFoundError(f"Input folder not found: {folder_path}")
    if not folder.is_dir():
        raise NotADirectoryError(f"Input path is not a folder: {folder_path}")

    patterns = [p.strip() for p in (file_filter or "").split(",") if p.strip()]
    files = sorted(p for p in folder.iterdir() if p.is_file())

    if patterns:
        files = [
            f for f in files
            if any(fnmatch.fnmatch(f.name, pat) for pat in patterns)
        ]
    return files


def _make_batch_output_dir(agent_name):
    """
    Build the per-run destination folder: outputs/<agent>/<timestamp>/.

    File and folder modes both write here. The timestamped subfolder means
    re-running an agent on the same input folder never overwrites the
    previous run — the audit trail is preserved by default.
    """
    safe = _safe_name(agent_name)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path("outputs") / safe / timestamp
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def _write_per_file_output(out_dir, source_path, output_text):
    """
    Write one input file's output as <basename>.md inside out_dir.

    Using the source basename (not a counter) makes it obvious which input
    each output came from when a faculty member opens the destination folder.
    """
    base = _safe_name(Path(source_path).stem)
    out_path = out_dir / f"{base}.md"
    out_path.write_text(output_text, encoding="utf-8")
    return out_path


# ---- preview (used by the UI's confirmation step) --------------------------

def preview(agent_name, input_path):
    """
    Look at what a folder/file run would actually do, without running it.

    Used by the web UI to show "you're about to process N files from X
    into Y, confirm?" before kicking off a batch. Returns a dict with the
    file count, file names, and the destination folder that *would* be
    created if the user confirms.

    For non-folder modes, this is a no-op preview (returns count=1 for
    file mode, count=0 for string mode).
    """
    contract = read_io_contract(agent_name)
    input_type = contract["input_type"]

    safe = _safe_name(agent_name)
    timestamp_pattern = "outputs/" + safe + "/<timestamp>/"

    if input_type == "string":
        return {
            "input_type": "string",
            "count": 0,
            "files": [],
            "output_dir": None,
        }

    if input_type == "file":
        path = Path(input_path)
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"Input file not found: {input_path}")
        return {
            "input_type": "file",
            "count": 1,
            "files": [path.name],
            "output_dir": timestamp_pattern,
        }

    # folder mode
    files = _list_input_files(input_path, contract["file_filter"])
    return {
        "input_type": "folder",
        "count": len(files),
        "files": [f.name for f in files],
        "file_filter": contract["file_filter"],
        "output_dir": timestamp_pattern,
    }


# ---- main entry point ------------------------------------------------------

def dispatch(agent_name, user_input, trigger="manual", provider=None):
    """
    Run an agent and route its output based on its io_contract input type.

    Args:
        agent_name:  folder name under agents/ (e.g. "email_rewriter")
        user_input:  meaning depends on the spec's io_contract.inputs[0].type:
                       - "string": the literal text to send to the model
                       - "file":   path to a single file whose contents are
                                   read and passed as the model's user input
                       - "folder": path to a folder; the agent runs once per
                                   file in the folder (filtered by file_filter)
        trigger:     "manual" (web UI) or "cron" (scheduler). Determines
                     whether string-mode output is also written to a file.
        provider:    optional provider override ("gemini" | "claude" | "ollama").
                     If None, runner.py uses the default from config.json.

    Returns:
        For string-mode input: the agent's output as a plain string.
        For file/folder input: a dict with:
          - "summary":      one-line human-readable result, e.g. "Processed
                            12 of 12 files."
          - "output_dir":   path to the folder containing per-file outputs
          - "output_files": list of paths written, one per input file
          - "output":       concatenated text preview for inline display
                            (full text for file mode; truncated banner +
                            list for folder mode)

    Raises:
        RuntimeError wrapping any underlying error from the runner. We log
        the failure first so we still capture an entry in runs.json.
    """
    # Step 1: read the spec to figure out which dispatch path to take.
    # We tolerate spec-loading failures here so the run log still gets
    # an entry — if the spec is broken, that's the meaningful error to
    # surface to the caller.
    try:
        _system_prompt, agent_config = load_spec(agent_name)
        contract = _read_io_contract(agent_config)
    except Exception as e:
        _log_run(agent_name, trigger, provider, success=False)
        raise RuntimeError(f"Failed to load agent spec: {e}")

    input_type = contract["input_type"]

    # Step 2: branch on input type. Each branch is responsible for calling
    # run_agent(), writing any output files, and assembling the return value.
    if input_type == "string":
        return _dispatch_string(agent_name, user_input, trigger, provider)
    if input_type == "file":
        return _dispatch_file(agent_name, user_input, trigger, provider)
    if input_type == "folder":
        return _dispatch_folder(
            agent_name, user_input, trigger, provider, contract["file_filter"]
        )

    # _read_io_contract() normalizes unknown types to "string", so this is
    # defensive and shouldn't be reachable in practice.
    raise RuntimeError(f"Unsupported input_type: {input_type}")


def _dispatch_string(agent_name, user_input, trigger, provider):
    """
    Legacy Sprint 1/2 path: one call, one string output.

    Manual triggers return the string for inline display. Cron triggers
    additionally write a single .md file under outputs/<agent>/ so the
    user can find it later (no UI is open to capture the result).
    """
    success = False
    output = None
    output_file = None
    error = None

    try:
        output = run_agent(agent_name, user_input, provider)
        success = True
    except Exception as e:
        error = str(e)

    if success and trigger == "cron":
        output_file = _write_string_cron_output(agent_name, output)

    _log_run(agent_name, trigger, provider, success, output_file)

    if not success:
        raise RuntimeError(error)
    return output


def _dispatch_file(agent_name, user_input, trigger, provider):
    """
    Single-file mode: read one file, run the agent once, write one output.

    user_input is the path to the input file. The file's contents become
    the agent's prompt. The output is always written to disk (even for
    manual runs) under outputs/<agent>/<timestamp>/<basename>.md, since
    the user explicitly opted into file-mode by declaring it in the spec.
    """
    src = Path(user_input)
    if not src.exists() or not src.is_file():
        _log_run(agent_name, trigger, provider, success=False)
        raise RuntimeError(f"Input file not found: {user_input}")

    try:
        contents = src.read_text(encoding="utf-8")
        output = run_agent(agent_name, contents, provider)
    except Exception as e:
        _log_run(agent_name, trigger, provider, success=False)
        raise RuntimeError(str(e))

    out_dir = _make_batch_output_dir(agent_name)
    out_path = _write_per_file_output(out_dir, src, output)

    _log_run(
        agent_name, trigger, provider, success=True,
        output_file=str(out_path),
        input_path=str(src),
        output_dir=str(out_dir),
    )

    return {
        "summary": f"Processed 1 file → {out_path.name}",
        "output_dir": str(out_dir),
        "output_files": [str(out_path)],
        "output": output,
    }


def _dispatch_folder(agent_name, user_input, trigger, provider, file_filter):
    """
    Folder mode: iterate files in the source folder, run the agent once per
    file, write one output file per input.

    user_input is the path to the input folder. file_filter is the spec's
    declared glob (or "" = all files). Per the AGENTS.md security boundary,
    the agent itself is invoked once per file with that file's contents as
    text — it never sees the folder, the filesystem, or any other file.

    If a single file fails, we log the failure and continue with the rest.
    The summary will report how many succeeded vs. failed. This matches the
    "grade 30 student submissions" use case: one bad submission shouldn't
    abort the whole batch.
    """
    files = _list_input_files(user_input, file_filter)
    if not files:
        _log_run(agent_name, trigger, provider, success=False)
        raise RuntimeError(
            f"No files matching '{file_filter or '*'}' in {user_input}"
        )

    out_dir = _make_batch_output_dir(agent_name)
    output_files = []
    failures = []

    for src in files:
        try:
            contents = src.read_text(encoding="utf-8")
            output = run_agent(agent_name, contents, provider)
            out_path = _write_per_file_output(out_dir, src, output)
            output_files.append(str(out_path))
        except Exception as e:
            # Record the failure but keep going. The per-file error appears
            # in the summary, and the run log records overall success only
            # if every file succeeded.
            failures.append(f"{src.name}: {e}")

    success = len(failures) == 0
    _log_run(
        agent_name, trigger, provider, success=success,
        input_path=str(user_input),
        output_dir=str(out_dir),
        files_processed=len(output_files),
        files_failed=len(failures),
    )

    summary_lines = [
        f"Processed {len(output_files)} of {len(files)} files into {out_dir}/"
    ]
    if failures:
        summary_lines.append(f"{len(failures)} failed:")
        summary_lines.extend(f"  - {f}" for f in failures)

    return {
        "summary": summary_lines[0],
        "output_dir": str(out_dir),
        "output_files": output_files,
        "failures": failures,
        # Concatenated banner shown inline in the web UI so the user gets
        # immediate confirmation without opening every file.
        "output": "\n".join(summary_lines),
    }


# ---- output writers + run log ---------------------------------------------

def _write_string_cron_output(agent_name, output):
    """
    Save a cron string-mode run's output to outputs/<agent>/<agent>_<ts>.md.

    This is the Sprint 2 behavior — kept verbatim because string-mode cron
    output doesn't have an input file to name the output after. (File and
    folder modes use the timestamped subfolder pattern in
    _make_batch_output_dir instead.)
    """
    safe_name = _safe_name(agent_name)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    out_dir = Path("outputs") / safe_name
    out_dir.mkdir(parents=True, exist_ok=True)

    out_path = out_dir / f"{safe_name}_{timestamp}.md"
    out_path.write_text(output, encoding="utf-8")
    return str(out_path)


def _log_run(agent_name, trigger, provider, success, output_file=None,
             input_path=None, output_dir=None,
             files_processed=None, files_failed=None):
    """
    Append one entry to outputs/runs.json.

    The log is a single JSON array of run records. We read, append, write
    back. Fine for AgentJ's MVP single-user scope; would need an append-only
    log or DB for multi-user.

    Optional fields are only included when present so legacy string-mode
    entries stay compact and readable.
    """
    log_path = Path("outputs/runs.json")
    log_path.parent.mkdir(exist_ok=True)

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
    if output_file:
        entry["output_file"] = output_file
    if input_path:
        entry["input_path"] = input_path
    if output_dir:
        entry["output_dir"] = output_dir
    if files_processed is not None:
        entry["files_processed"] = files_processed
    if files_failed is not None:
        entry["files_failed"] = files_failed

    runs.append(entry)
    log_path.write_text(json.dumps(runs, indent=2), encoding="utf-8")
