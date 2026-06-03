# Workflow: <Name>

> Template SOP. Copy this file to `workflows/<your_workflow>.md` and fill it in.
> Workflows are instructions for the agent (you), written in plain language.
> Keep them current: when you learn a better method or hit a constraint, update this file.

## Objective
One or two sentences: what this workflow accomplishes and why.

## Required Inputs
- `input_name` — what it is, where it comes from, example value.
- (add more as needed)

## Tools to Use
List the `tools/*.py` scripts to run, in order. Check `tools/` for existing
scripts before building anything new.

1. `tools/<script>.py` — what it does, how to call it (args/flags).
2. ...

## Steps
1. Step-by-step orchestration the agent should follow.
2. Note any sequencing or dependencies between tool calls.

## Expected Output
- What gets produced and **where it lands** (e.g. a Google Sheet URL, a file in `.tmp/`).
- Remember: deliverables go to cloud services; `.tmp/` is for intermediates only.

## Edge Cases & Failure Handling
- What can go wrong (rate limits, missing data, auth expiry) and how to recover.
- Document quirks you discover here so the system gets more robust over time.
