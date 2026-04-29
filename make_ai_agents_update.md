# Make-AI-Agents — Folder I/O Update

This document specifies the changes to make in the **Make-AI-Agents** repo (`https://github.com/chaz-clark/Make-AI-Agents`) so that newly-built specs declare their file/folder I/O up front, and the QC agent enforces that declaration.

This update is the *build-side* counterpart of AgentJ's Sprint 3 (Spec-Driven File I/O). AgentJ reads what these specs declare; this document ensures the right things get declared.

---

## Why this update exists

AgentJ is a text-in / text-out runner — it does **not** give agents autonomous tool, file system, or browser access. But many real agent use cases (grading 30 student submissions, summarizing a folder of PDFs, rewriting drafts in a Documents folder) require **user-directed** folder I/O.

To make this clean across both repos:

- The **agent's spec** declares what kind of input it expects (text, single file, folder of files)
- **AgentJ** reads the spec and renders the right UI control (textarea, file path, folder path)
- **The user** supplies the actual path at run time, or stores it on a schedule
- **No paths are ever hardcoded into the spec** — that breaks portability across machines

For this to work, `make_agent` needs to ask the right question during spec building, and `make_agent_qc` needs to verify the answer.

---

## Change 1 — `make_agent.md` (and `make_agent.json`)

### What to add

During the conversational spec-building flow, after the I/O contract is being filled in, ask the user one question:

> **"Does this agent operate on a single text input, a single file, or a folder of files?"**

The answer drives two coordinated changes to the resulting spec.

### If the answer is "single text input" (default)

Existing behavior. `io_contract.inputs[0].type = "string"`. No system prompt changes.

### If the answer is "single file"

```json
"io_contract": {
  "inputs": [
    {
      "name": "<descriptive_name>",
      "type": "file",
      "format": "single file path; AgentJ will read the file and pass its contents as the input",
      "example": "/path/to/your/document.txt",
      "required": true
    }
  ],
  "outputs": [
    {
      "name": "<descriptive_output_name>",
      "type": "file",
      "format": "single output file written to the destination",
      "example": "outputs/<agent_name>/<timestamp>/output.md"
    }
  ]
}
```

Add to the top of the agent's `.md` system prompt:

> "You will be invoked once with the contents of a single file passed as your user input. Process it and return your output as plain text."

### If the answer is "folder of files"

```json
"io_contract": {
  "inputs": [
    {
      "name": "<descriptive_folder_name>",
      "type": "folder",
      "format": "folder path; AgentJ invokes the agent once per file in the folder",
      "example": "/path/to/your/folder/",
      "required": true,
      "file_filter": "*.docx,*.pdf,*.txt"
    }
  ],
  "outputs": [
    {
      "name": "<descriptive_output_folder>",
      "type": "folder",
      "format": "destination folder; AgentJ writes one output file per input file",
      "example": "outputs/<agent_name>/<timestamp>/"
    }
  ]
}
```

Add to the top of the agent's `.md` system prompt:

> "You will be invoked once per file in the input folder. The contents of one file will be passed as your user input on each invocation. Process that single file and return your output. Do not assume context from other files — each invocation is independent."

### Update to `make_agent.json` template

Add a new optional `file_filter` field to `io_contract.inputs[]`:

```json
{
  "name": "file_filter",
  "type": "string",
  "format": "comma-separated glob patterns (e.g. '*.docx,*.pdf'); empty = all files",
  "required": false
}
```

This lets a folder-mode agent declare which file types it expects, so AgentJ can skip non-matching files.

---

## Change 2 — `make_agent_qc.md` (and `make_agent_qc.json`)

Add a new validation rule and a new quality dimension.

### New validation rule (rule_id 11)

```json
{
  "rule_id": 11,
  "name": "I/O Contract Type Consistency",
  "condition": "If io_contract.inputs[].type is 'file' or 'folder', the agent's MD system prompt must contain language indicating per-file or single-file invocation context.",
  "action": "Flag missing per-file invocation language as a high-severity consistency issue.",
  "priority": "high",
  "weight": 0.10
}
```

### New quality dimension: `io_contract_consistency`

Add to `validation_rules_detailed.dimensions`:

```json
"io_contract_consistency": {
  "weight": 0.10,
  "checks": [
    "If io_contract.inputs[].type is 'file', MD prompt mentions single-file invocation",
    "If io_contract.inputs[].type is 'folder', MD prompt mentions per-file invocation and independence between invocations",
    "If io_contract.outputs[].type is 'file' or 'folder', the format field is present and descriptive",
    "file_filter field is present when type='folder' and the agent expects specific file types"
  ]
}
```

### New pitfall in `make_agent_qc.md`

Add a "Common Pitfall" section:

> **Pitfall: Folder-mode agent without per-file invocation language**
>
> **Problem:** Agent declares `io_contract.inputs[0].type: "folder"` but the system prompt is written as if the agent receives the entire folder as one input.
>
> **Why it happens:** Builder forgot to update the MD when toggling folder mode in the JSON.
>
> **Solution:** When folder mode is declared, the MD system prompt must explicitly tell the LLM that it will be invoked once per file. The contents of one file is passed as the user message on each invocation; there is no batched view of the folder.
>
> **Example fix:**
> ```markdown
> You will be invoked once per file in the input folder. The contents of one file will be passed as your user input on each invocation. Process that single file and return your output. Do not assume context from other files — each invocation is independent.
> ```

### Update Quality Dimensions count

`make_agent_qc.md` currently lists "10 Quality Dimensions" — update to 11 and include `io_contract_consistency` in the dimension list.

---

## Cross-repo handoff note

Once these changes are in Make-AI-Agents:

1. Re-run `make_agent_qc` against the existing `make_agent.md` and `make_agent_qc.md` to verify they QC clean against the new rule
2. AgentJ's Sprint 3a / 3b will read these new fields and render the right UI controls
3. AgentJ's Sprint 3c (auto-suggest spec fix) will use the same per-file invocation language as the templated insert when fixing legacy specs

If a faculty member builds an agent today with the old `make_agent.md` (no folder question), AgentJ's Sprint 3c "auto-suggest" flow will still catch that and offer to upgrade the spec. The Make-AI-Agents update is the proactive fix; the AgentJ auto-suggest is the safety net.

---

## Summary checklist

- [ ] Add the "single text / single file / folder" question to `make_agent.md` Quickstart
- [ ] Update `make_agent.json` to support `type: "file"` and `type: "folder"` in `io_contract.inputs[]`
- [ ] Add `file_filter` field to `io_contract.inputs[]` schema
- [ ] Add per-file / single-file system prompt boilerplate to the templates
- [ ] Add rule_id 11 to `make_agent_qc.json`
- [ ] Add `io_contract_consistency` dimension to `make_agent_qc.json`
- [ ] Add the new pitfall to `make_agent_qc.md`
- [ ] Update Quality Dimensions count from 10 to 11
- [ ] QC the updated `make_agent` and `make_agent_qc` against themselves
- [ ] Bump version + add changelog entry in both `.json` files
