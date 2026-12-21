---
title: evalctl vs Inspect AI
description: Inspect is a Python framework for evaluating models and agents on datasets. evalctl is a small CLI that tests your agent on your own files.
bucket: project
order: 6
draft: false
---

# evalctl vs Inspect AI

Inspect is a Python framework for evaluating models and agents, from the UK AI
Security Institute. It can run many samples, in Docker sandboxes if you want, and it
has over 200 ready-made evaluations. evalctl is a much smaller command-line tool. It
runs your agent on your own cases and checks which files it changed.

For research, benchmarks or untrusted code, use Inspect. For a quick test of your own
agent on your own files, use evalctl.

## Choose Inspect if you want to

- measure a model or agent on a large set of samples
- run tool-using agents inside a Docker sandbox
- use ready-made capability and safety evaluations
- write your own solvers and scorers in Python

## Choose evalctl if you want to

- add test cases from the command line, with no Python code
- check which files an agent changed, with a built-in check
- test the agent command that you already use

## Side by side

| | evalctl | Inspect |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Evaluate models and agents on datasets |
| What it scores | Files changed, text output, exit code | Model output. A scorer can also inspect the sandbox. |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Fixed scorers such as `match` and `exact`, or a model |
| Sandbox | None | Optional: Docker and others |
| Ready-made tests | None. You write the cases. | Over 200 evaluations |
| What you set up | `pip install evalctl`, then write a suite of test cases | A Python package, a task, and usually a model API key |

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

- [evalctl vs Harbor](/docs/comparisons/evalctl-vs-harbor/): agent benchmarks in containers, at scale
- [evalctl vs lm-evaluation-harness](/docs/comparisons/evalctl-vs-lm-eval-harness/): standard academic benchmarks for models
- [evalctl vs OpenAI Evals](/docs/comparisons/evalctl-vs-openai-evals/): a framework that scores model answers to a dataset
- [evalctl vs promptfoo](/docs/comparisons/evalctl-vs-promptfoo/): prompt and model comparison from the command line
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Inspect come from these pages.

- Inspect repository, version 0.3.266, main at commit `ec4dfc6`, dated
  2026-09-19, checked 2026-09-20:
  [github.com/UKGovernmentBEIS/inspect_ai](https://github.com/UKGovernmentBEIS/inspect_ai/tree/ec4dfc6953784dc45b79de3147530c89868c6e26)
- Inspect scorers (deterministic and model-graded), from the package's scorer
  module in that commit.
- Inspect sandbox providers (Docker, local, remote), from the package's sandbox
  module in that commit.
