---
title: evalctl vs W&B Weave
description: W&B Weave scores outputs over a dataset and logs them to Weights & Biases. evalctl runs your agent on test cases and checks the files it changed.
bucket: project
order: 15
draft: false
---

# evalctl vs W&B Weave

Weave is the LLM tracing and evaluation product from Weights & Biases. It scores
outputs over a dataset and logs the results to the W&B platform. evalctl is a
command-line tool. It runs your agent on test cases and checks what the agent did to
the files.

If your team already works in Weights & Biases, Weave is the natural choice for
scoring outputs. If you need to know whether a coding agent changed the right files,
use evalctl. You can use both.

## Choose W&B Weave if you want to

- run the same evaluation on many versions, and compare them in a UI
- see the trace of each run next to its score
- keep LLM evaluations in the same place as your W&B experiments
- use a built-in LLM judge class

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- keep the results on your machine, with no evalctl account or server

## Side by side

| | evalctl | W&B Weave |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Evaluate a model or function on a dataset, and log traces |
| What it scores | Files changed, text output, exit code | Outputs for each example in a dataset |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Your own scoring functions, or its `LLMJudge` class |
| Where results go | A folder on your machine | The Weights & Biases platform |
| What you set up | `pip install evalctl`, then write a suite of test cases | A W&B account, a dataset and scoring functions |
| History | None. Each run is a separate folder. | Evaluations, traces and comparisons |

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

- [evalctl vs Braintrust](/docs/comparisons/evalctl-vs-braintrust/): a hosted platform for experiments on datasets
- [evalctl vs LangSmith](/docs/comparisons/evalctl-vs-langsmith/): a hosted platform for datasets, experiments and tracing
- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/): a tracing and evaluation platform that you can self-host
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about W&B Weave come from these pages.

- Weave evaluations (Evaluation, Dataset, Model, scoring functions, LLMJudge, UI):
  [docs.wandb.ai/weave/guides/core-types/evaluations](https://docs.wandb.ai/weave/guides/core-types/evaluations)
- Weave repository, main at commit `e49e576`, 2026-09-20:
  [github.com/wandb/weave](https://github.com/wandb/weave/tree/e49e576bde9602d19d505279949803c1b7b34f79)
