---
title: Security posture
description: evalctl runs arbitrary local code and is not a sandbox. What that means, and the guarantees it does make.
bucket: project
order: 22
---

# Security posture

**evalctl is not a sandbox.** Runners and command scorers are arbitrary local
commands that evalctl executes on your machine with your privileges. Treat a
suite the way you'd treat any script you're about to run.

## The acknowledgment gate

`run` and `replay` execute the suite's runner and scorer commands as local code.
Before either runs a single command, the invoker must acknowledge this:

```bash
evalctl run demo --acknowledge-unsandboxed-runner --json
```

To acknowledge it for a whole shell session:

```bash
export EVALCTL_ACKNOWLEDGE_UNSANDBOXED_RUNNER=1
```

Without the flag or the env var, `run` and `replay` refuse with
`E_UNSANDBOXED_RUNNER_UNACK` and exit `2` (safety block) before any command
executes. The acknowledgment lives with the **invoker**, not in the suite file —
a field inside the suite would be controlled by whoever wrote the suite, so it
could not defend you against an untrusted one. Inspect the suite, then
acknowledge.

## The unsandboxed-runner warning

A `run` or `replay` that executes cases also returns `W_UNSANDBOXED_RUNNER`, as
does a `run` that reuses a completed run. It is a standing reminder that the
runner (and any command scorer) is unsandboxed local code. The warning is absent
when there is nothing to resume or replay. If you need
isolation, provide it around evalctl (containers, VMs, restricted users);
evalctl won't provide it for you.

## What evalctl does guard

- **Portable suite paths.** `case add` only writes paths under the suite tree.
  Absolute paths and `..` segments are rejected so generated suite files stay
  portable and can't escape the suite directory.
- **Process-group cleanup.** Runner process groups are killed on timeout, so
  child and grandchild processes don't survive a `E_RUNNER_TIMEOUT`.
- **Atomic artifact writes.** JSON artifacts are written to a same-directory temp
  file and moved into place with `os.replace`, so readers never see a
  half-written file. (This is atomicity, not full crash-durability — evalctl
  does not fsync.)
- **Limited environment.** Runners and command scorers receive only the
  variables that evalctl sets and those named in `runner.env_allowlist` (default
  `PATH` and `HOME`), with or without `--queue spoolctl`. **In evalctl 1.1.1 and
  earlier**, a queued runner receives your whole shell environment, including any
  API keys and tokens in it.
- **Output caps.** `EVALCTL_OUTPUT_FILE` is capped at `runner.max_output_bytes`
  (1 MiB in a suite made by `suite add`), with a truthful
  `runner.json.output_truncated` flag and a `W_OUTPUT_TRUNCATED` warning.
- **Robust serialization.** Non-UTF-8 workspace paths are skipped with
  `W_PATH_UNREADABLE` rather than crashing the run.

## No network, no account

evalctl has no gateway, dashboard, or SaaS account and no runtime dependencies
beyond the Python standard library. It does not phone home. The optional
[spoolctl queue](/docs/spoolctl-queue/) is local. The optional
[inferctl](https://inferctl.dev) preflight capture runs the `inferctl` binary
on your `PATH`, and only for a run you start with `--inferctl-task`.

## Reporting

Security issues belong on the
[evalctl repository](https://github.com/evalctl/evalctl). Do not include secrets
in eval fixtures or task files — the run directory is designed to be **copied and
shared**, and anything in a fixture travels with it.
