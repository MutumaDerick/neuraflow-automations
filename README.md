# First Agentic Workflow

An automation project built on the **WAT framework** — **W**orkflows, **A**gents, **T**ools.
Probabilistic AI handles reasoning; deterministic Python handles execution. That split is
what keeps the system reliable. (See [AGENTS.md](AGENTS.md) for the full philosophy.)

## How it fits together

| Layer | Lives in | Role |
|-------|----------|------|
| **Workflows** | `workflows/*.md` | Plain-language SOPs: objective, inputs, which tools to run, expected output, edge cases. |
| **Agent** | An AI agent | Reads a workflow, runs the right tools in order, recovers from errors, asks when unsure. |
| **Tools** | `tools/*.py` | Deterministic scripts that do the real work: API calls, transforms, file ops. |

## Directory layout

```
.tmp/         Temporary / intermediate files. Disposable, regenerated as needed.
tools/        Python scripts for deterministic execution.
workflows/    Markdown SOPs defining what to do and how.
.env          API keys & secrets (gitignored — NEVER commit).
.env.example  Template for .env — copy it and fill in real values.
```

`credentials.json` / `token.json` (Google OAuth) are also gitignored if used.

## Setup

```powershell
# 1. Create and activate a virtual environment
py -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create your .env from the template, then fill in real values
copy .env.example .env
```

## Running a tool

Tools are standalone CLIs. For example:

```powershell
python tools/_template.py --name "World"
```

## Adding capability

1. Write or update a workflow in `workflows/` describing the goal and steps.
2. Check `tools/` for an existing script before building a new one.
3. Build the tool as a small, single-purpose CLI (start from `tools/_template.py`).
4. Add any new dependency to `requirements.txt` and any new secret to `.env.example`.
5. When something breaks, fix the tool **and** update the workflow so it doesn't recur.
