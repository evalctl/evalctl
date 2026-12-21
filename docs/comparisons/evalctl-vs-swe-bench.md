---
title: evalctl vs SWE-bench
description: SWE-bench is a public benchmark of real GitHub issues. evalctl is a tool that tests your own agent on your own tasks.
bucket: project
order: 17
draft: false
---

# evalctl vs SWE-bench

SWE-bench is a public benchmark. It asks how many real GitHub issues an agent can fix,
and it uses the same issues for everyone. evalctl is a tool for your own tests. It
asks if your agent does your tasks correctly.

To compare agents or models on a known scale, use SWE-bench. To test the agent that
you use on your own code, use evalctl.

## Choose SWE-bench if you want to

- get a score that you can compare with published results
- measure an agent on real issues, scored by each project's own tests
- run each task in its own Docker container

## Choose evalctl if you want to

- test your own agent on your own files
- set up a test in a few commands, with no Docker
- check which files the agent changed, with a built-in check

## Side by side

| | evalctl | SWE-bench |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Compare agents and models on real GitHub issues |
| What it scores | Files changed, text output, exit code | A patch |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | The project's own tests must pass after the patch |
| Where tests come from | You write them | 2,294 issues from 12 Python repositories, or a smaller set such as Verified (500) |
| Sandbox | None | A Docker container for each task |
| What you set up | `pip install evalctl`, then write a suite of test cases | Docker. The project recommends 120 GB of free disk, 16 GB of RAM and 8 CPU cores. |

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
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/): a Python framework for model and agent evaluations
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about SWE-bench come from these pages.

- SWE-bench overview (task definition, variants, harness):
  [swebench.com/SWE-bench](https://www.swebench.com/SWE-bench/)
- SWE-bench repository (2,294 instances, FAIL_TO_PASS/PASS_TO_PASS, Docker harness,
  resource requirements), main at commit `02e7a74`, 2026-09-20:
  [github.com/SWE-bench/SWE-bench](https://github.com/SWE-bench/SWE-bench/tree/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e)
