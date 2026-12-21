---
title: evalctl and Letta Trajectory
description: Letta Trajectory is a short record of an agent session, made for another agent to read. evalctl is a tool that runs an agent and checks the result.
bucket: project
order: 20
draft: false
---

# evalctl and Letta Trajectory

Letta Trajectory and evalctl do different jobs. Trajectory is a file format: a short
record of an agent session, made for another agent to read. evalctl is a tool: it runs
an agent and checks the result.

If one agent must read what another agent did, use Trajectory. If you need to know
whether the result is correct, use evalctl.

## Choose Trajectory if you want to

- give an agent a short record of an earlier session
- convert sessions from different agent tools into one format
- use fewer tokens than the raw session logs

## Choose evalctl if you want to

- run your agent on a set of test cases
- get a pass or fail result for each case
- see which files the agent changed

## Side by side

| | evalctl | Trajectory |
| --- | --- | --- |
| What it is | A command-line tool | A record format |
| Runs an agent | Yes | No |
| Scores the result | Yes | No |
| Records each step | No. It saves the agent's printed output and the changed files. | Yes, in a short form |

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

- [evalctl vs Harbor ATIF](/docs/comparisons/evalctl-vs-harbor-atif/): a JSON format that records what an agent did
- [evalctl vs Harbor](/docs/comparisons/evalctl-vs-harbor/): agent benchmarks in containers, at scale
- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/): a tracing and evaluation platform that you can self-host
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Trajectory come from these pages.

- Letta Trajectory (Apache-2.0 format for recording agent runs, token-efficient
  for agent consumption, ~5.6x token reduction, explicitly not replay/benchmark),
  `letta-ai/trajectory` main at commit `21ae92d`, 2026-09-20:
  [github.com/letta-ai/trajectory](https://github.com/letta-ai/trajectory/tree/21ae92d10579499b183d93929c85da0b91233167),
  [announcement](https://www.letta.com/blog/trajectory)
