---
title: evalctl vs Judgment Labs (judgeval)
description: Judgment Labs traces agents and judges the traces, in production or in tests. evalctl runs your agent on test cases and checks which files it changed.
bucket: project
order: 24
draft: false
---

# evalctl vs Judgment Labs (judgeval)

Judgment Labs makes a hosted platform for agents that already run in production. Its
SDK, judgeval, sends traces to Judgment, where judges label them. evalctl is a
command-line tool that you use before release. It runs your agent on test cases and
checks which files it changed.

If you need to catch failures in live traffic, use Judgment. If you need to test a
coding agent before you ship a change, use evalctl. You can use both.

## Choose Judgment if you want to

- judge live traces, and get a Slack alert when a judge finds a problem
- run a judge on old production traces to check a fix
- compare a test run with an earlier baseline
- give tools fixed results, to simulate an outage for example

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- score results without a model call

## Side by side

| | evalctl | judgeval |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Trace an agent, and judge the traces |
| What it scores | Files changed, text output, exit code | Traces and conversations, with their tool calls |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | LLM judges, or Python judges that run on Judgment's servers |
| Where results go | A folder on your machine | The Judgment platform |
| What you set up | `pip install evalctl`, then write a suite of test cases | An account, an API key and an organization ID |
| CI | `evalctl run --fail-on-fail` exits 6 when a case fails | `judgeval test run` exits 1 when a case fails |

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

- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/): a tracing and evaluation platform that you can self-host
- [evalctl vs LangSmith](/docs/comparisons/evalctl-vs-langsmith/): a hosted platform for datasets, experiments and tracing
- [evalctl vs Patronus AI](/docs/comparisons/evalctl-vs-patronus/): hosted evaluators for LLM output
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about judgeval come from these pages.

- judgeval repository, main at commit `5285f62`, 2026-12-18:
  [github.com/JudgmentLabs/judgeval](https://github.com/JudgmentLabs/judgeval/tree/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1)
- judgeval README (tracing, judges, monitoring, credentials):
  [README.md](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/README.md)
- judgeval test runner (`judgeval test run`, CI metadata):
  [src/judgeval/testing/_runner.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/testing/_runner.py)
- judgeval test suites and environments:
  [src/judgeval/testing/__init__.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/testing/__init__.py)
- judgeval function judges:
  [src/judgeval/judges/function_judge.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/judges/function_judge.py)
- judgeval CLI (exit codes, `scorer test`):
  [src/judgeval/cli/__init__.py](https://github.com/JudgmentLabs/judgeval/blob/5285f62b0a1d26359fc8f2d9fe22fc1d4a1246b1/src/judgeval/cli/__init__.py)
