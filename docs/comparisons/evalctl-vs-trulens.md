---
title: evalctl vs TruLens
description: TruLens is an open-source library that scores the output of LLM apps. evalctl runs your agent on test cases and checks the files it changed.
bucket: project
order: 16
draft: false
---

# evalctl vs TruLens

TruLens is an open-source Python library that scores the output of an LLM application,
such as a chatbot or a RAG pipeline. evalctl is a command-line tool. It runs your
agent on test cases and checks what the agent did to the files.

If your application produces answers, use TruLens. If your agent changes files, use
evalctl.

## Choose TruLens if you want to

- measure if answers are relevant, and if the sources support them
- score the steps inside a RAG pipeline
- compare versions on a local dashboard with a leaderboard

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- keep the results on your machine, with no evalctl account or server

## Side by side

| | evalctl | TruLens |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Measure the quality of an application's output |
| What it scores | Files changed, text output, exit code | Inputs, outputs and the steps between them |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Feedback functions: LLM judges or code |
| Where results go | A folder on your machine | A local database (SQLite by default) and a dashboard |
| What you set up | `pip install evalctl`, then write a suite of test cases | Python code that wraps your application, and a model key for LLM judges |
| History | None. Each run is a separate folder. | All recorded runs, with trends |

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
- [evalctl vs Arize Phoenix](/docs/comparisons/evalctl-vs-phoenix/): a trace viewer that also scores the traces
- [evalctl vs LLM-as-judge](/docs/comparisons/evalctl-vs-llm-judge/): when to use a fixed check and when to use a judge
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about TruLens come from these pages.

- TruLens getting started (feedback functions, local dashboard, stock metrics):
  [trulens.org/getting_started](https://www.trulens.org/getting_started/)
- TruLens repository, main at commit `33e4f66`, 2026-09-20:
  [github.com/truera/trulens](https://github.com/truera/trulens/tree/33e4f66126decd9db4161e6fc29b7e542106149a)
