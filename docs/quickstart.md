---
title: Quickstart
description: Scaffold a project, author a suite, run it, and read the report.
bucket: guides
order: 2
---

# Quickstart

evalctl treats eval cases as files, runners as shell commands, and results as
durable artifacts. This walks the full loop: scaffold, author, run, report.

## 1. Scaffold

```bash
evalctl init --json
```

`init` writes an `evals/` tree with a sample code-review suite. Re-running is a
conflict unless you pass `--force`.

## 2. Author a suite

You can build a suite without hand-editing `suite.json` or `cases.jsonl`:

```bash
evalctl suite add demo --runner-argv 'python3 $EVALCTL_WORKSPACE/r.py' --json
mkdir -p evals/suites/demo/fixtures/x
echo 'print("ok", end="")' > evals/suites/demo/fixtures/x/r.py
evalctl case add demo --task "do X" --workspace fixtures/x --expect-json '{"exact":"ok"}' --json
evalctl scorer add demo --name exact --required --json
```

Keep the single quotes around the runner argument. With double quotes your shell
expands `$EVALCTL_WORKSPACE` before evalctl can store it.

Authoring verbs are idempotent: re-adding the same canonical object returns
`created:false`; reusing a key with different content returns `E_RUN_CONFLICT`.

## 3. Validate

Always validate before executing local code:

```bash
evalctl validate demo --json
```

This checks `suite.json`, `cases.jsonl`, fixtures, scorer references, and runner
config.

## 4. Run

```bash
evalctl run demo --run-id demo-1 --acknowledge-unsandboxed-runner --json
```

`--run-id` names the run. Without it, evalctl makes an id from the time and the
suite name, and returns it as `data.run_id`.

The runner is arbitrary local code — **evalctl is not a sandbox**. `run` and
`replay` refuse with exit `2` until the invoker acknowledges this, either with
`--acknowledge-unsandboxed-runner` or by setting
`EVALCTL_ACKNOWLEDGE_UNSANDBOXED_RUNNER=1`. Once acknowledged, the run produces a
portable, resumable run directory, and the envelope still carries the
`W_UNSANDBOXED_RUNNER` warning.

## 5. Inspect and report

```bash
evalctl status demo-1 --json
evalctl report demo-1 --format json
```

Use `--format markdown` for a human-readable report instead.

## The full loop

Run this in an empty directory. The `export` line acknowledges the unsandboxed
runner for the whole shell session.

```bash
export EVALCTL_ACKNOWLEDGE_UNSANDBOXED_RUNNER=1
evalctl init --json
evalctl suite add demo --runner-argv 'python3 $EVALCTL_WORKSPACE/r.py' --json
mkdir -p evals/suites/demo/fixtures/x
echo 'print("ok", end="")' > evals/suites/demo/fixtures/x/r.py
evalctl case add demo --task "do X" --workspace fixtures/x --expect-json '{"exact":"ok"}' --json
evalctl scorer add demo --name exact --required --json
evalctl run demo --run-id demo-1 --json
evalctl jobs list --json
evalctl run --resume demo-1 --json
evalctl replay --failed demo-1 --json
evalctl report demo-1 --format json
```

This run finishes and passes, so `run --resume` returns
`W_RESUME_NOTHING_PENDING` and `replay --failed` returns `W_NOTHING_TO_REPLAY`.
They do work only after an interrupted run or a failed case.

To run the cases through the optional [spoolctl queue](/docs/spoolctl-queue/),
install spoolctl first. Without it, `--queue spoolctl` exits `3`.

Next: the full [command surface](/docs/commands/), or how to drive evalctl
[from an agent](/docs/agent-guide/).
