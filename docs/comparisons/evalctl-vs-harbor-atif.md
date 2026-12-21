---
title: evalctl and Harbor ATIF
description: ATIF is a JSON format that records each step an agent took. evalctl is a tool that runs an agent and checks the result. They do different jobs.
bucket: project
order: 19
draft: false
---

# evalctl and Harbor ATIF

ATIF and evalctl do different jobs. ATIF is a file format: a standard way to write
down each step an agent took, as JSON. evalctl is a tool: it runs an agent and checks
the result.

If you need a full record of what an agent did, use ATIF. If you need to know whether
the result is correct, use evalctl. ATIF comes from the Harbor project, which also has
a [tool that runs benchmarks](/docs/comparisons/evalctl-vs-harbor/).

## Choose ATIF if you want to

- store agent runs from different tools in one format
- keep every message, tool call and token count
- prepare data for training a model

## Choose evalctl if you want to

- run your agent on a set of test cases
- get a pass or fail result for each case
- see which files the agent changed

## Side by side

| | evalctl | ATIF |
| --- | --- | --- |
| What it is | A command-line tool | A JSON format |
| Runs an agent | Yes | No |
| Scores the result | Yes | No |
| Records each step | No. It saves the agent's printed output and the changed files. | Yes |

## How evalctl works

evalctl copies the starting files to a new folder for each case, runs your agent there,
and compares the files before and after. Other built-in checks cover the agent's text
output and exit code. For anything else, such as running your tests, you write a
[scoring script](/docs/command-scorers/).

Before you start, note two limits. Your agent runs as a normal process on your machine,
not in a [sandbox](/docs/security/). And `evalctl run` reports failed cases but still
exits 0, unless you add `--fail-on-fail`.

If your agent needs an API key from an environment variable, add the variable's name to
`runner.env_allowlist` in the suite's `suite.json`. evalctl passes only `PATH` and
`HOME` by default.

To try it, start with the [quickstart](/docs/quickstart/).

## See also

- [evalctl vs Letta Trajectory](/docs/comparisons/evalctl-vs-letta-trajectory/): a compact record of an agent run
- [evalctl vs Harbor](/docs/comparisons/evalctl-vs-harbor/): agent benchmarks in containers, at scale
- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/): a tracing and evaluation platform that you can self-host
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about ATIF come from these pages.

- Harbor ATIF specification (RFC v1.8: JSON trajectory format for logging agent
  interaction histories, for debugging/visualization/SFT/RL), `harbor-framework/harbor`
  main at commit `71c77fd`, 2026-09-20:
  [rfcs/0001-trajectory-format.md](https://github.com/harbor-framework/harbor/blob/71c77fdd119df12eb6ab56e5bc0f29bf62fad338/rfcs/0001-trajectory-format.md)
