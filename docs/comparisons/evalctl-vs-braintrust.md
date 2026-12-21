---
title: evalctl vs Braintrust
description: Braintrust is a hosted platform for evals, datasets and team experiments. evalctl is a local CLI that checks what an agent changed, with no account.
bucket: project
order: 11
draft: false
---

# evalctl vs Braintrust

Braintrust is a hosted platform. Your team runs a task on a dataset, scores the
outputs, and compares the results in a shared dashboard. evalctl is a command-line
tool. It runs your agent on test cases and checks what the agent did to the files.

If you need a shared history of experiments, use Braintrust. If you need to know
whether a coding agent changed the right files, use evalctl. You can use both.

## Choose Braintrust if you want to

- store datasets, and compare experiments across prompts and models
- share the results with a team in a dashboard
- use ready-made scorers from its
  [`autoevals`](https://github.com/braintrustdata/autoevals) library, including LLM
  judges
- trace your application in production

## Choose evalctl if you want to

- test an agent that edits files, such as a coding agent
- check which files it changed, and which it left alone
- keep the results on your machine, with no evalctl account or server

## Side by side

| | evalctl | Braintrust |
| --- | --- | --- |
| Main job | Test your agent on your own cases | Run experiments on datasets, and compare them |
| What it scores | Files changed, text output, exit code | What your task returns for each dataset row |
| How it scores | Built-in checks, or your own script. No built-in LLM judge. | Code scorers such as `ExactMatch`, LLM judges, or your own function |
| Where results go | A folder on your machine | Braintrust's cloud by default |
| What you set up | `pip install evalctl`, then write a suite of test cases | An account, an API key, a dataset, a task and scorers |
| History | None. Each run is a separate folder. | Experiments, datasets and traces |
| Price | Free, Apache 2.0 license | Free plan and [paid plans](https://www.braintrust.dev/pricing) |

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

## Where the two overlap

Both tools can run in continuous integration. Braintrust has a [GitHub
Action](https://docs.braintrust.dev/evaluate/run-in-ci) that runs your evaluations and
can fail the job when scores regress. evalctl [fails the
job](/docs/comparisons/evalctl-vs-github-actions/) when a case fails, if you add
`--fail-on-fail`.

A Braintrust task and scorer are functions that you write, so you can also check files
there. You write that code yourself. evalctl has it built in, but it has no dashboard
and no LLM judge.

## See also

- [Braintrust alternatives](/docs/comparisons/braintrust-alternatives/): other tools, sorted by the job you need done
- [evalctl vs LangSmith](/docs/comparisons/evalctl-vs-langsmith/): a hosted platform for datasets, experiments and tracing
- [evalctl vs W&B Weave](/docs/comparisons/evalctl-vs-weave/): evaluations and traces in Weights & Biases
- [evalctl vs Langfuse](/docs/comparisons/evalctl-vs-langfuse/): a tracing and evaluation platform that you can self-host
- [All comparisons](/docs/comparisons/)

## Sources

evalctl is our tool. Facts about Braintrust come from these pages.

- [Run evaluations in code](https://docs.braintrust.dev/evaluate/run-in-code), checked 2026-12-21
- [Run evaluations in CI](https://docs.braintrust.dev/evaluate/run-in-ci), checked 2026-12-21
- [`autoevals` scorers](https://github.com/braintrustdata/autoevals/blob/main/SCORERS.md), checked 2026-12-21
- [Pricing](https://www.braintrust.dev/pricing), checked 2026-12-21
