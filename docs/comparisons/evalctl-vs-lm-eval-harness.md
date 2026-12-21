---
title: evalctl vs lm-evaluation-harness
description: lm-evaluation-harness measures a language model on public benchmarks. evalctl tests your agent on your own tasks and checks which files it changed.
bucket: project
order: 18
draft: false
---

# evalctl vs lm-evaluation-harness

lm-evaluation-harness, from EleutherAI, measures a language model on standard
benchmarks such as MMLU, HellaSwag and GSM8K. evalctl tests an agent on tasks that you
write.

To choose or publish a model, use lm-evaluation-harness. To check that your own agent
does its job, use evalctl.

## Choose lm-evaluation-harness if you want to

- compare models on well-known public benchmarks
- get scores that other people can reproduce, from the same public prompts
- measure a model that you trained or fine-tuned

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- score results without a model call

## Side by side

| | evalctl | lm-evaluation-harness |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Measure a language model |
| What it scores | Files changed, text output, exit code | The model's answers to benchmark questions |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Comparison with the benchmark's answers |
| Where tests come from | You write them | 60+ public benchmarks |
| What you set up | `pip install evalctl`, then write a suite of test cases | The harness, and a model to run |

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

- [evalctl vs OpenAI Evals](/docs/comparisons/evalctl-vs-openai-evals/): a framework that scores model answers to a dataset
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/): a Python framework for model and agent evaluations
- [evalctl vs SWE-bench](/docs/comparisons/evalctl-vs-swe-bench/): a public benchmark of real GitHub issues
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about lm-evaluation-harness come from these pages.

- lm-evaluation-harness repository (60+ benchmarks, request types, public prompts,
  Open LLM Leaderboard backend), main at commit `d6de816`, 2026-09-20:
  [github.com/EleutherAI/lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness/tree/d6de81643928d653435c431bae19945d41d32520)
