---
title: evalctl vs OpenAI Evals
description: OpenAI Evals scores a model's answers to a dataset. evalctl runs your agent on test cases and checks which files it changed.
bucket: project
order: 5
draft: false
---

# evalctl vs OpenAI Evals

OpenAI Evals measures how well a model answers a set of prompts. evalctl measures
whether an agent did a task correctly: which files it changed, what it printed, and
how it exited.

To compare models on questions and answers, use OpenAI Evals. To test an agent that
edits files, use evalctl.

Before you start with OpenAI Evals, note its status. On 2026-09-20, the last commit to
the open-source repository was from 2026-04-14, and its
[README](https://github.com/openai/evals) pointed to the evals feature in the OpenAI
Dashboard.

## Choose OpenAI Evals if you want to

- score a model on a dataset of prompts and reference answers
- use ready-made evals from its registry, including academic benchmarks
- compare several models on the same questions

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- score results without a model call

## Side by side

| | evalctl | OpenAI Evals |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Score a model on a dataset |
| What it scores | Files changed, text output, exit code | The model's answer |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Text and JSON matching, or a model |
| Model API key | Not for scoring. Your agent may need one. | `OPENAI_API_KEY` |
| What you set up | `pip install evalctl`, then write a suite of test cases | A YAML file and a dataset, or an eval from the registry |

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

- [evalctl vs lm-evaluation-harness](/docs/comparisons/evalctl-vs-lm-eval-harness/): standard academic benchmarks for models
- [evalctl vs Inspect AI](/docs/comparisons/evalctl-vs-inspect/): a Python framework for model and agent evaluations
- [evalctl vs promptfoo](/docs/comparisons/evalctl-vs-promptfoo/): prompt and model comparison from the command line
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about OpenAI Evals come from these pages.

- OpenAI Evals repository, main at commit `8eac7a7`, dated 2026-04-14, checked
  2026-09-20:
  [github.com/openai/evals](https://github.com/openai/evals/tree/8eac7a7de5215c907fbddc30efdaf316913eccdd)
- OpenAI Evals templates (basic deterministic templates, model-graded template,
  completion `a` vs answers `B`):
  [docs/eval-templates.md](https://github.com/openai/evals/blob/8eac7a7de5215c907fbddc30efdaf316913eccdd/docs/eval-templates.md)
