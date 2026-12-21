---
title: evalctl vs evaluatorq (Orq.ai)
description: evaluatorq scores agent output, red-teams agents and simulates users. evalctl runs your agent on test cases and checks which files it changed.
bucket: project
order: 22
draft: false
---

# evalctl vs evaluatorq (Orq.ai)

evaluatorq is a Python library from Orq.ai. It scores agent output, attacks agents to
find weaknesses, and simulates users who talk to them. evalctl is a command-line tool.
It runs your agent on test cases and checks which files it changed.

If your agent talks to users, use evaluatorq. If your agent edits files, use evalctl.

## Choose evaluatorq if you want to

- red-team an agent against the OWASP lists of agent and LLM risks
- test long conversations with a simulated user
- compare two versions of an agent on one dataset
- run Claude Code, Codex CLI or OpenCode from Python, optionally in Docker

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- score results without a model call

## Side by side

| | evalctl | evaluatorq |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Evaluate, red-team and simulate from Python |
| What it scores | Files changed, text output, exit code | Agent output and conversations |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | String checks, Python functions or LLM judges |
| Model API key | Not for scoring. Your agent may need one. | Needed for red teaming and simulation, not for string checks |
| What you set up | `pip install evalctl`, then write a suite of test cases | A Python package, and jobs and evaluators that you write |
| Where results go | A folder on your machine | Your machine, with optional upload to Orq.ai |

## An example evalctl test

Suppose your agent must fix a bug, and it must not touch the tests. You copy the broken
project into a test suite. Then you add one case with two rules: `src/stats.py` must
change, and nothing in `tests/` may change.

```bash
evalctl init
evalctl suite add bugfix --shell --runner-command 'my-agent < "$EVALCTL_TASK_FILE"'
cp -R broken-project evals/suites/bugfix/fixtures/median
evalctl case add bugfix --id median --workspace fixtures/median \
  --task "Fix median() for even-length lists. Do not edit the tests." \
  --expect-json '{"files_changed":["src/stats.py"],"files_forbidden":["tests/*"]}'
evalctl scorer add bugfix --name workspace-diff --required
evalctl run bugfix --run-id demo --fail-on-fail --acknowledge-unsandboxed-runner
evalctl report demo --format markdown
```

Replace `my-agent` with the command that starts your agent, and `broken-project` with
your own folder.

We ran these commands with a fake agent that cheats. It edits the test and prints "Fixed
the bug." This is the result:

```text
- `median` fail
  - workspace-diff: fail [{'path': 'src/stats.py', 'why': 'expected change missing'}, {'path': 'tests/*', 'why': 'forbidden path modified'}]
```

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

- [evalctl vs DeepEval](/docs/comparisons/evalctl-vs-deepeval/): ready-made metrics for LLM and RAG output
- [evalctl vs promptfoo](/docs/comparisons/evalctl-vs-promptfoo/): prompt and model comparison from the command line
- [evalctl vs Harbor](/docs/comparisons/evalctl-vs-harbor/): agent benchmarks in containers, at scale
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/): a Python framework for model and agent evaluations
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about evaluatorq come from these pages.

- evaluatorq repository, main at commit `ba34ff0`, 2026-12-20:
  [github.com/orq-ai/evaluatorq](https://github.com/orq-ai/evaluatorq/tree/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80)
- evaluatorq README (local use, red teaming, simulation, CLI, configuration):
  [README.md](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/README.md)
- evaluatorq coding agent guide (launchers, container mode, `keep_workdir`):
  [docs/coding-agent-targets.md](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/docs/coding-agent-targets.md)
- evaluatorq evaluators (`exact_match`, `string_contains`):
  [src/evaluatorq/evaluators.py](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/src/evaluatorq/evaluators.py)
- evaluatorq custom scorer functions:
  [docs/evaluation-reference.md](https://github.com/orq-ai/evaluatorq/blob/ba34ff0c0e3da590f4c061c774d2f6b1ed236a80/docs/evaluation-reference.md)
